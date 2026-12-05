from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from src.ai.result_summarizer import summarize_results
from src.ai.text_to_sql import AssistantStatus, TextToSQLService
from src.cleaning.cleaner import CleaningSession
from src.database.duckdb_manager import DuckDBManager
from src.database.query_executor import QueryExecutor
from src.database.sql_validator import SQLValidator
from src.ingestion.file_loader import load_dataset
from src.profiling.profiler import profile_dataframe
from src.ui.session_state import install_dataset
from src.visualization.chart_generator import generate_chart


ROOT = Path(__file__).resolve().parents[1]
REAL_CSV = ROOT / "fichier-subvdeg-2025-au-format-data-gouv.csv"


class PipelineModel:
    """Deterministic test double; never contacts an external provider."""

    def __init__(self, sql: str) -> None:
        self.responses = [
            {
                "status": "ready",
                "sql": sql,
                "explanation": "Comptage descriptif des lignes par catégorie.",
                "chart_type": "bar",
                "clarification_question": None,
            },
            {
                "direct_answer": "Le tableau présente les catégories et leurs effectifs calculés.",
                "main_findings": [],
                "interpretation": "Cette description porte uniquement sur le jeu de test chargé.",
                "limitations": [],
                "follow_up_question": "Souhaitez-vous comparer une autre variable ?",
            },
        ]

    def generate_json(self, _messages) -> str:
        return json.dumps(self.responses.pop(0), ensure_ascii=False)


@pytest.fixture(params=["real", "synthetic"])
def dataset_case(request, tmp_path):
    if request.param == "real":
        content_before = hashlib.sha256(REAL_CSV.read_bytes()).digest()
        dataframe, metadata = load_dataset(REAL_CSV)
        assert hashlib.sha256(REAL_CSV.read_bytes()).digest() == content_before
        category = "conditionsVersement"
        source_path = REAL_CSV
        source_hash = content_before
    else:
        # Explicitly synthetic data, structurally different from the grants CSV.
        source_path = tmp_path / "SYNTHETIC_test_mixed_dataset.csv"
        source_path.write_text(
            "record_id,observed_at,segment,measure,comment\n"
            "000000000000000123,2025-01-01,A,10.5,synthetic alpha\n"
            "000000000000000124,2025-01-02,B,20.0,synthetic beta\n"
            "000000000000000125,2025-01-03,A,7.5,synthetic gamma\n",
            encoding="utf-8",
        )
        source_hash = hashlib.sha256(source_path.read_bytes()).digest()
        dataframe, metadata = load_dataset(source_path)
        category = "segment"
    return dataframe, metadata, category, source_path, source_hash


def test_complete_data_pipeline_on_real_and_synthetic_sources(dataset_case) -> None:
    dataframe, metadata, category, source_path, original_hash = dataset_case
    original_copy = dataframe.copy(deep=True)
    state: dict[str, object] = {}
    manager, _schema = install_dataset(state, dataframe, metadata)
    try:
        profile = profile_dataframe(state["active_dataframe"])
        assert profile.row_count == len(dataframe)
        assert profile.column_count == len(dataframe.columns)

        cleaning = CleaningSession(dataframe)
        preview = cleaning.preview_trim_whitespace(columns=(category,))
        pd.testing.assert_frame_equal(preview.before_dataframe, dataframe)
        assert cleaning.revision == 0  # Preview alone never changes active data.

        sql = (
            f'SELECT "{category}", COUNT(*) AS effectif FROM dataset '
            f'GROUP BY "{category}" ORDER BY "{category}"'
        )
        validator = SQLValidator(manager)
        executor = QueryExecutor(manager, validator=validator)
        service = TextToSQLService(manager, dataframe, PipelineModel(sql), validator=validator, executor=executor)
        response = service.ask("Combien de lignes par catégorie ?")
        assert response.status == AssistantStatus.READY
        assert response.results is not None

        expected = dataframe[category].value_counts(dropna=False).sort_index()
        actual = response.results.set_index(category)["effectif"].sort_index()
        pd.testing.assert_series_equal(actual.astype("int64"), expected.astype("int64"), check_names=False)

        chart = generate_chart(response.results, suggested_type="bar")
        assert chart.figure is not None
        assert chart.chart_type == "bar"

        summary_model = PipelineModel(sql)
        summary_model.responses = [
            {
                "direct_answer": "Le tableau présente les catégories et leurs effectifs calculés.",
                "main_findings": [],
                "interpretation": "Cette description porte uniquement sur le jeu de test chargé.",
                "limitations": [],
                "follow_up_question": "Souhaitez-vous comparer une autre variable ?",
            }
        ]
        summary = summarize_results(
            summary_model,
            question="Combien de lignes par catégorie ?",
            validated_sql=response.sql or "",
            execution_status="succeeded",
            results=response.results,
            metadata={"dataset_name": metadata.file_name},
        )
        assert summary.direct_answer == "Le tableau présente les catégories et leurs effectifs calculés."
        assert summary.verified
        assert summary.removed_claims == ()

        pd.testing.assert_frame_equal(dataframe, original_copy)
        assert hashlib.sha256(source_path.read_bytes()).digest() == original_hash
        if category == "segment":
            assert dataframe["record_id"].tolist() == [
                "000000000000000123", "000000000000000124", "000000000000000125"
            ]
            assert not any(pd.api.types.is_float_dtype(dataframe[column]) for column in ["record_id"])
    finally:
        manager.close()


def test_streamlit_pages_render_with_real_dataset_without_provider_calls(monkeypatch) -> None:
    from streamlit.testing.v1 import AppTest

    import src.ai.llm_engine as llm_engine

    monkeypatch.setattr(llm_engine, "load_dotenv", lambda **_kwargs: False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    dataframe, metadata = load_dataset(REAL_CSV)
    page_names = (
        "0_Accueil.py",
        "1_Dashboard.py",
        "2_Data_Profiling.py",
        "3_Data_Cleaning.py",
        "4_AI_Assistant.py",
    )
    for page_name in page_names:
        manager = DuckDBManager()
        manager.register_dataframe(dataframe)
        page_path = ROOT / "pages" / page_name
        app = AppTest.from_file(page_path)
        app.session_state["active_dataframe"] = dataframe.copy(deep=True)
        app.session_state["raw_dataframe"] = dataframe.copy(deep=True)
        app.session_state["dataset_name"] = metadata.file_name
        app.session_state["import_metadata"] = metadata
        app.session_state["duckdb_manager"] = manager
        app.session_state["cleaning_session"] = CleaningSession(dataframe)
        app.session_state["ai_history"] = []
        app.run()
        assert not app.exception, f"Erreur Streamlit dans {page_name}: {app.exception}"
        manager.close()
