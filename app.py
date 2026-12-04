"""Minimal Streamlit entry point for exercising Phase 1 ingestion."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.ingestion.file_loader import IngestionError, get_excel_sheet_names, load_dataset
from src.ingestion.schema_detector import detect_schema
from src.cleaning.cleaner import CleaningSession
from src.database.duckdb_manager import DatabaseError, DuckDBManager
from src.profiling.anomaly_detector import anomalies_to_dict, detect_anomalies
from src.profiling.profiler import profile_dataframe, profile_to_json, profile_to_markdown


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
            manager = st.session_state.get("duckdb_manager")
            created_manager = not isinstance(manager, DuckDBManager)
            if created_manager:
                manager = DuckDBManager()
            try:
                database_schema = manager.register_dataframe(dataframe)
            except DatabaseError:
                if created_manager:
                    manager.close()
                raise
            st.session_state["duckdb_manager"] = manager
            st.session_state["active_dataframe"] = dataframe.copy(deep=True)
            st.session_state["cleaning_session"] = CleaningSession(dataframe)
            st.session_state["dataset_name"] = metadata.file_name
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
            st.subheader("Schéma DuckDB actif")
            st.dataframe(
                pd.DataFrame([item.__dict__ for item in database_schema]),
                use_container_width=True,
                hide_index=True,
            )
            profile = profile_dataframe(dataframe)
            anomalies = anomalies_to_dict(detect_anomalies(dataframe))
            st.subheader("Qualité des données")
            metric_columns = st.columns(4)
            metric_columns[0].metric("Lignes", profile.row_count)
            metric_columns[1].metric("Colonnes", profile.column_count)
            completeness_label = (
                "Non définie"
                if profile.completeness_rate is None
                else f"{profile.completeness_rate:.1%}"
            )
            metric_columns[2].metric("Complétude", completeness_label)
            metric_columns[3].metric("Doublons complets", profile.exact_duplicate_rows)
            st.caption(f"Formule de complétude : {profile.completeness_formula}.")
            st.dataframe(
                pd.DataFrame([column.__dict__ for column in profile.columns]),
                use_container_width=True,
                hide_index=True,
            )
            st.subheader("Anomalies à vérifier")
            if anomalies:
                st.dataframe(pd.DataFrame(anomalies), use_container_width=True, hide_index=True)
            else:
                st.info("Aucun signal d’anomalie n’a été détecté selon les règles actuelles.")
            report_json = profile_to_json(profile, anomalies=anomalies)
            report_markdown = profile_to_markdown(profile, anomalies=anomalies)
            download_columns = st.columns(2)
            download_columns[0].download_button(
                "Télécharger le rapport JSON",
                data=report_json,
                file_name="rapport_profilage.json",
                mime="application/json",
            )
            download_columns[1].download_button(
                "Télécharger le rapport Markdown",
                data=report_markdown,
                file_name="rapport_profilage.md",
                mime="text/markdown",
            )
            if metadata.warnings:
                for warning in metadata.warnings:
                    st.info(warning)
        except (IngestionError, DatabaseError) as error:
            st.error(str(error))
