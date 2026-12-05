from __future__ import annotations

import pandas as pd

from src.ui.history import (
    MAX_HISTORY_ENTRIES,
    analysis_report_markdown,
    append_history_entry,
    clear_history,
    dataframe_to_csv,
    new_history_entry,
)


def test_csv_export_preserves_headers_and_values() -> None:
    frame = pd.DataFrame({"nom": ["École"], "montant": [12.5]})
    exported = dataframe_to_csv(frame)
    assert exported.startswith(b"\xef\xbb\xbf")
    assert "nom,montant" in exported.decode("utf-8-sig")
    assert "École,12.5" in exported.decode("utf-8-sig")


def test_empty_result_export_keeps_column_headers() -> None:
    exported = dataframe_to_csv(pd.DataFrame(columns=["beneficiaire", "total"]))
    assert exported.decode("utf-8-sig").strip() == "beneficiaire,total"


def test_csv_export_neutralizes_spreadsheet_formulas_without_changing_numeric_cells() -> None:
    frame = pd.DataFrame({"label": ["=1+1", "  @SUM(A1:A2)"], "amount": [-12.5, 10.0]})
    text = dataframe_to_csv(frame).decode("utf-8-sig")
    assert "'=1+1" in text
    assert "'  @SUM(A1:A2)" in text
    assert "-12.5" in text
    assert frame.loc[0, "label"] == "=1+1"  # Export safety does not mutate source results.


def test_history_appends_multiple_questions_and_can_be_cleared() -> None:
    state: dict[str, object] = {"ai_history": []}
    append_history_entry(state, new_history_entry("Question 1", status="ready", sql="SELECT 1"))
    append_history_entry(state, new_history_entry("Question 2", status="rejected", sql="DROP TABLE"))

    history = state["ai_history"]
    assert len(history) == 2
    assert [item["question"] for item in history] == ["Question 1", "Question 2"]
    assert all(item["timestamp"].endswith("+00:00") for item in history)
    assert history[1]["status"] == "rejected"

    clear_history(state)
    assert state["ai_history"] == []


def test_history_is_capped_to_recent_session_entries() -> None:
    state: dict[str, object] = {"ai_history": []}
    for index in range(MAX_HISTORY_ENTRIES + 2):
        append_history_entry(state, new_history_entry(str(index), status="ready"))
    assert len(state["ai_history"]) == MAX_HISTORY_ENTRIES
    assert state["ai_history"][0]["question"] == "2"


def test_analysis_report_includes_result_and_omits_paths_and_credentials() -> None:
    entry = new_history_entry(
        "Quel montant ?",
        status="ready",
        validation_status="Validée et exécutée",
        sql="SELECT SUM(montant) FROM dataset",
        explanation="Somme calculée.",
        results=pd.DataFrame({"total": [42]}),
        summary={"direct_answer": "Le total calculé est 42.", "main_findings": [], "interpretation": "Sur les lignes chargées.", "limitations": []},
    )
    report = analysis_report_markdown(dataset_name=r"C:\secret\subventions.csv", entry=entry)
    assert "subventions.csv" in report
    assert "C:\\secret" not in report
    assert "42" in report
    assert "GROQ_API_KEY" not in report


def test_empty_result_report_is_explicit() -> None:
    report = analysis_report_markdown(
        dataset_name="vide.csv",
        entry=new_history_entry("Sans lignes", status="ready", results=pd.DataFrame(columns=["x"])),
    )
    assert "Aucune ligne retournée" in report
