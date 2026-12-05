from __future__ import annotations

import pandas as pd

from src.database.duckdb_manager import DuckDBManager
from src.ingestion.file_loader import load_dataset
from src.ui.session_state import clear_dataset, install_dataset, sync_cleaning_revision
from src.ui.history import clear_history, new_history_entry, append_history_entry


def test_install_replaces_dataset_and_resets_session_context(tmp_path) -> None:
    path = tmp_path / "upload.csv"
    path.write_text("name;amount\nA;10\n", encoding="utf-8")
    dataframe, metadata = load_dataset(path)
    previous = DuckDBManager()
    previous.register_dataframe(pd.DataFrame({"old": [1]}))
    state = {
        "duckdb_manager": previous,
        "ai_history": [{"question": "old context"}],
        "ai_last_response": {"sql": "old query"},
        "cleaning_preview": object(),
    }
    manager, schema = install_dataset(state, dataframe, metadata)
    assert previous._closed
    assert state["ai_history"] == []
    assert "ai_last_response" not in state
    assert "cleaning_preview" not in state
    assert state["dataset_name"] == "upload.csv"
    assert tuple(column.name for column in schema) == ("name", "amount")
    pd.testing.assert_frame_equal(state["raw_dataframe"], dataframe)
    manager.close()


def test_new_upload_replaces_dataset_and_drops_old_history(tmp_path) -> None:
    first_path = tmp_path / "first.csv"
    second_path = tmp_path / "second.csv"
    first_path.write_text("x\n1\n", encoding="utf-8")
    second_path.write_text("y\n2\n", encoding="utf-8")
    first_frame, first_metadata = load_dataset(first_path)
    second_frame, second_metadata = load_dataset(second_path)
    state = {}
    first_manager, _ = install_dataset(state, first_frame, first_metadata)
    append_history_entry(state, new_history_entry("ancienne question", status="ready"))

    second_manager, _ = install_dataset(state, second_frame, second_metadata)
    assert first_manager._closed
    assert state["dataset_name"] == "second.csv"
    assert state["ai_history"] == []
    pd.testing.assert_frame_equal(state["active_dataframe"], second_frame)
    second_manager.close()


def test_clear_history_removes_session_conversation_only() -> None:
    state = {"ai_history": [new_history_entry("question", status="ready")], "dataset_name": "data.csv"}
    clear_history(state)
    assert state["ai_history"] == []
    assert state["dataset_name"] == "data.csv"


def test_approved_cleaning_revision_updates_active_duckdb_table() -> None:
    state = {}
    path_frame = pd.DataFrame({"category": [" A ", "B"]})
    from src.cleaning.cleaner import CleaningSession

    manager = DuckDBManager()
    manager.register_dataframe(path_frame)
    state.update(
        duckdb_manager=manager,
        cleaning_session=CleaningSession(path_frame),
        active_dataframe=path_frame.copy(deep=True),
        ai_history=[{"question": "old version"}],
        ai_last_response={"sql": "old version"},
    )
    cleaning = state["cleaning_session"]
    preview = cleaning.preview_trim_whitespace(columns=("category",))
    cleaning.apply(preview, confirmed=True)
    sync_cleaning_revision(state)
    assert state["active_dataframe"].loc[0, "category"] == "A"
    assert state["ai_history"] == []
    assert "ai_last_response" not in state
    manager.close()


def test_clear_dataset_closes_manager_and_clears_session() -> None:
    manager = DuckDBManager()
    manager.register_dataframe(pd.DataFrame({"x": [1]}))
    state = {"duckdb_manager": manager, "active_dataframe": pd.DataFrame({"x": [1]})}
    clear_dataset(state)
    assert state == {}
    assert manager._closed
