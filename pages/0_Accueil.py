"""Dataset import and session landing page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.database.duckdb_manager import DatabaseError, DuckDBManager
from src.ingestion.file_loader import IngestionError, get_excel_sheet_names, load_dataset
from src.ui.layout import apply_theme, render_sidebar_status
from src.ui.session_state import install_dataset


apply_theme()
render_sidebar_status()

st.title("DataMind AI")
st.markdown("### Explorez vos données, avec des résultats traçables")
st.write(
    "Importez un fichier tabulaire pour en examiner la qualité, préparer les données de façon contrôlée, "
    "puis poser des questions analytiques en langage naturel."
)
st.caption("CSV et XLSX · traitement en mémoire · aucune modification du fichier d’origine")

active = st.session_state.get("active_dataframe")
has_dataset = isinstance(active, pd.DataFrame)
if has_dataset:
    st.info(
        f"Dataset actif : **{st.session_state.get('dataset_name', 'fichier importé')}** — "
        f"{len(active):,} lignes × {len(active.columns):,} colonnes."
    )

uploaded = st.file_uploader(
    "Choisir un fichier à analyser",
    type=("csv", "xlsx"),
    accept_multiple_files=False,
    help="Le fichier est lu dans la session courante et n’est pas enregistré par DataMind AI.",
)

if uploaded is not None:
    extension = uploaded.name.rsplit(".", maxsplit=1)[-1].lower()
    delimiter: str | None = None
    sheet: str | None = None
    if extension == "csv":
        choice = st.selectbox(
            "Séparateur CSV",
            ("Détection automatique", "Point-virgule ;", "Virgule ,", "Tabulation"),
            key="import_delimiter",
        )
        delimiter = {
            "Détection automatique": None,
            "Point-virgule ;": ";",
            "Virgule ,": ",",
            "Tabulation": "\t",
        }[choice]
    else:
        try:
            sheet_names = get_excel_sheet_names(uploaded)
            sheet = st.selectbox("Feuille Excel", sheet_names, key="import_sheet")
        except IngestionError as error:
            st.error(str(error))

    confirmed_replacement = True
    if has_dataset:
        confirmed_replacement = st.checkbox(
            "Remplacer le dataset actif et réinitialiser son historique et ses transformations",
            key="confirm_dataset_replacement",
        )

    if st.button(
        "Importer le fichier",
        type="primary",
        disabled=has_dataset and not confirmed_replacement,
        width="content",
    ):
        try:
            dataframe, metadata = load_dataset(uploaded, delimiter=delimiter, sheet_name=sheet)
            _, schema = install_dataset(st.session_state, dataframe, metadata)
            st.success(
                f"Import réussi : {metadata.row_count:,} lignes et {metadata.column_count:,} colonnes. "
                "Le dataset est prêt pour le profilage."
            )
            st.caption(
                f"{metadata.file_name} · {uploaded.size:,} octets · "
                f"Encodage : {metadata.encoding or 'non applicable'} · "
                f"Séparateur : {metadata.delimiter or 'non applicable'} · "
                f"Feuille : {metadata.sheet_name or 'non applicable'}"
            )
            if metadata.warnings:
                for warning in metadata.warnings:
                    st.warning(warning)
        except (IngestionError, DatabaseError, ValueError) as error:
            st.error(f"Import impossible : {error}")

metadata = st.session_state.get("import_metadata")
dataframe = st.session_state.get("active_dataframe")
if isinstance(dataframe, pd.DataFrame) and dataframe.shape[1] > 0:
    st.divider()
    st.subheader("Aperçu des données")
    if metadata is not None:
        st.caption(
            f"{metadata.file_name} · {metadata.row_count:,} lignes · "
            f"{metadata.column_count:,} colonnes · table analytique DuckDB : `dataset`"
        )
    st.dataframe(dataframe.head(10), width="stretch", hide_index=True)
    with st.expander("Schéma physique DuckDB"):
        manager = st.session_state.get("duckdb_manager")
        if isinstance(manager, DuckDBManager):
            st.dataframe(
                pd.DataFrame([column.__dict__ for column in manager.get_schema()]),
                width="stretch",
                hide_index=True,
            )
    st.markdown("Utilisez la navigation latérale pour consulter le **Dashboard**, le **Profiling**, le **Cleaning** ou l’**Assistant IA**.")
else:
    st.markdown("#### Pour commencer")
    st.write("1. Importez un CSV ou un classeur Excel.  2. Consultez le diagnostic.  3. Explorez ou questionnez vos données.")
