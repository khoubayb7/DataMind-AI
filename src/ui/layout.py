"""Shared visual style and session controls for the Streamlit pages."""

from __future__ import annotations

import streamlit as st

from src.database.duckdb_manager import DuckDBManager
from src.ui.session_state import clear_dataset


def format_count(value: int) -> str:
    return f"{int(value):,}".replace(",", "\u202f")


def format_number(value: float, decimals: int = 2) -> str:
    rendered = f"{float(value):,.{decimals}f}"
    return rendered.replace(",", "\u202f").replace(".", ",")


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        :root { --dm-ink: #172b4d; --dm-muted: #62728a; --dm-accent: #176b87; }
        .stApp { background: #f7f9fc; color: var(--dm-ink); }
        [data-testid="stHeader"] { background: rgba(247,249,252,.92); }
        [data-testid="stSidebar"] { background: #f0f4f8; border-right: 1px solid #dce4ed; }
        .block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem; }
        [data-testid="stMetric"] { background: #fff; border: 1px solid #e2e9f0; padding: 1rem 1.1rem; border-radius: 12px; }
        h1, h2, h3 { color: var(--dm-ink); letter-spacing: -.02em; }
        p, label, .stCaption { color: var(--dm-muted); }
        @media (max-width: 720px) { .block-container { padding: 1rem .75rem 2rem; } }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_status() -> None:
    with st.sidebar:
        st.markdown("### DataMind AI")
        st.caption("Analyse de données, étape par étape")
        dataframe = st.session_state.get("active_dataframe")
        if dataframe is None:
            st.info("Aucun dataset chargé")
        else:
            st.success("Dataset actif")
            st.caption(str(st.session_state.get("dataset_name", "Dataset importé")))
            st.caption(f"{format_count(len(dataframe))} lignes · {format_count(len(dataframe.columns))} colonnes")
        if dataframe is not None:
            if st.button("Réinitialiser le dataset actif", width="stretch"):
                st.session_state["confirm_dataset_reset"] = True
            if st.session_state.get("confirm_dataset_reset", False):
                st.warning("Cette action ferme la base en mémoire et efface les données et l’historique de cette session.")
                confirmed = st.checkbox("Je confirme la réinitialisation", key="confirm_dataset_reset_checkbox")
                confirm_col, cancel_col = st.columns(2)
                if confirm_col.button("Confirmer", disabled=not confirmed, width="stretch"):
                    clear_dataset(st.session_state)
                    st.rerun()
                if cancel_col.button("Annuler", width="stretch"):
                    st.session_state.pop("confirm_dataset_reset", None)
                    st.session_state.pop("confirm_dataset_reset_checkbox", None)
                    st.rerun()
