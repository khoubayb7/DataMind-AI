from __future__ import annotations

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.database.duckdb_manager import DuckDBManager


def test_dataset_reset_requires_confirmation() -> None:
    manager = DuckDBManager()
    frame = pd.DataFrame({"amount": [10]})
    manager.register_dataframe(frame)
    page_path = Path(__file__).resolve().parents[1] / "pages" / "0_Accueil.py"
    app = AppTest.from_file(page_path)
    app.session_state["active_dataframe"] = frame
    app.session_state["duckdb_manager"] = manager
    app.session_state["dataset_name"] = "test.csv"

    app.run()
    app.button[0].click().run()
    assert "active_dataframe" in app.session_state
    assert len(app.checkbox) == 1

    app.checkbox[0].check().run()
    confirm = next(button for button in app.button if button.label == "Confirmer")
    confirm.click().run()

    assert "active_dataframe" not in app.session_state
    assert manager._closed
