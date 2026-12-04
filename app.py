"""Minimal Streamlit entry point for exercising Phase 1 ingestion."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.ingestion.file_loader import IngestionError, get_excel_sheet_names, load_dataset
from src.ingestion.schema_detector import detect_schema


st.set_page_config(page_title="DataMind AI — Import", layout="wide")
st.title("DataMind AI")
st.caption("Import et première lecture des données — Phase 1")

uploaded = st.file_uploader("Choisissez un fichier CSV ou XLSX", type=("csv", "xlsx"))
if uploaded is not None:
    extension = uploaded.name.rsplit(".", maxsplit=1)[-1].lower()
    selected_delimiter: str | None = None
    selected_sheet: str | None = None

    if extension == "csv":
        delimiter_choice = st.selectbox(
            "Séparateur CSV",
            options=("Détection automatique", ";", ",", "Tabulation"),
        )
        selected_delimiter = {
            "Détection automatique": None,
            ";": ";",
            ",": ",",
            "Tabulation": "\t",
        }[delimiter_choice]
    else:
        try:
            sheets = get_excel_sheet_names(uploaded)
            selected_sheet = st.selectbox("Feuille Excel", options=sheets)
        except IngestionError as error:
            st.error(str(error))

    if st.button("Importer", type="primary"):
        try:
            dataframe, metadata = load_dataset(
                uploaded,
                delimiter=selected_delimiter,
                sheet_name=selected_sheet,
            )
            st.success(f"Import réussi : {metadata.row_count} lignes × {metadata.column_count} colonnes.")
            st.caption(
                f"Fichier : {metadata.file_name} · Encodage : {metadata.encoding or 'sans objet'} · "
                f"Séparateur : {metadata.delimiter or 'sans objet'} · "
                f"Feuille : {metadata.sheet_name or 'sans objet'}"
            )
            st.subheader("Aperçu")
            st.dataframe(dataframe.head(10), use_container_width=True)
            schema_frame = pd.DataFrame([item.__dict__ for item in detect_schema(dataframe)])
            st.subheader("Types probables")
            st.dataframe(schema_frame, use_container_width=True, hide_index=True)
            if metadata.warnings:
                for warning in metadata.warnings:
                    st.info(warning)
        except IngestionError as error:
            st.error(str(error))
