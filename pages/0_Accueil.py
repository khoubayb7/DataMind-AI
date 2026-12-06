"""Dataset import and session landing page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.database.duckdb_manager import DatabaseError, DuckDBManager
from src.ingestion.file_loader import IngestionError, get_excel_sheet_names, load_dataset
from src.ui.layout import apply_theme, empty_state, light_table, page_header, render_sidebar_status, section_header
from src.ui.session_state import install_dataset


apply_theme()
render_sidebar_status()

page_header(
    "Importez et explorez vos données",
    "Analysez la qualité d’un fichier, explorez ses indicateurs et posez vos questions en français. "
    "Chaque résultat reste traçable jusqu’aux données et à la requête SQL qui l’a produit.",
    eyebrow="DATAMIND AI · ESPACE D’ANALYSE",
)
st.caption("Le fichier d’origine n’est pas modifié. Les données sont gardées en mémoire pendant cette session.")

active = st.session_state.get("active_dataframe")
has_dataset = isinstance(active, pd.DataFrame)
if has_dataset:
    st.info(
        f"Fichier actuellement chargé : **{st.session_state.get('dataset_name', 'fichier importé')}** — "
        f"{len(active):,} lignes × {len(active.columns):,} colonnes."
    )

with st.container(border=True):
    section_header("Importer un fichier", "Formats acceptés : CSV et XLSX. L’import et les analyses sont effectués en mémoire.")
    uploaded = st.file_uploader(
        "Fichier CSV ou Excel à analyser",
        type=("csv", "xlsx"),
        accept_multiple_files=False,
        help="Déposez votre fichier dans la zone ou utilisez le bouton de sélection. Il n’est pas enregistré par DataMind AI.",
    )
    st.caption("Sélectionnez un fichier, puis lancez son import pour commencer l’analyse.")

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
            "Remplacer le fichier chargé et effacer son historique et ses transformations",
            key="confirm_dataset_replacement",
        )

    if st.button(
        "Charger le fichier et commencer l’analyse",
        type="primary",
        disabled=has_dataset and not confirmed_replacement,
        width="content",
    ):
        try:
            dataframe, metadata = load_dataset(uploaded, delimiter=delimiter, sheet_name=sheet)
            _, schema = install_dataset(st.session_state, dataframe, metadata)
            st.success(
                f"Fichier chargé : {metadata.row_count:,} lignes et {metadata.column_count:,} colonnes. "
                "Vous pouvez maintenant consulter le profil et le tableau de bord."
            )
            if metadata.delimiter:
                delimiter_label = {";": "point-virgule", ",": "virgule", "\t": "tabulation"}.get(
                    metadata.delimiter, metadata.delimiter
                )
                encoding_label = {
                    "cp1252": "Windows-1252",
                    "utf-8-sig": "UTF-8 avec signature",
                    "utf-8": "UTF-8",
                }.get((metadata.encoding or "").lower(), metadata.encoding or "détecté automatiquement")
                st.caption(
                    f"{metadata.file_name} · {uploaded.size / 1024:.1f} Ko · "
                    f"texte séparé par {delimiter_label} · encodage {encoding_label}"
                )
            else:
                sheet_label = f" · Feuille : {metadata.sheet_name}" if metadata.sheet_name else ""
                st.caption(f"{metadata.file_name} · {uploaded.size / 1024:.1f} Ko · classeur Excel{sheet_label}")
            if metadata.warnings:
                for warning in metadata.warnings:
                    st.warning(warning)
        except (IngestionError, DatabaseError, ValueError) as error:
            st.error(f"Import impossible : {error}")

metadata = st.session_state.get("import_metadata")
dataframe = st.session_state.get("active_dataframe")
if isinstance(dataframe, pd.DataFrame) and dataframe.shape[1] > 0:
    st.divider()
    section_header("Aperçu des données", "Les dix premières lignes permettent de vérifier rapidement le contenu importé.")
    if metadata is not None:
        st.caption(
            f"{metadata.file_name} · {metadata.row_count:,} lignes · "
            f"{metadata.column_count:,} colonnes · table locale d’analyse : `dataset`"
        )
    st.dataframe(light_table(dataframe.head(10)), width="stretch", hide_index=True)
    with st.expander("Schéma physique DuckDB"):
        manager = st.session_state.get("duckdb_manager")
        if isinstance(manager, DuckDBManager):
            st.dataframe(
                light_table(pd.DataFrame([column.__dict__ for column in manager.get_schema()])),
                width="stretch",
                hide_index=True,
            )
    st.markdown("Utilisez le menu à gauche pour ouvrir le **Tableau de bord**, le **Profil des données**, le **Nettoyage** ou l’**Assistant IA**.")
else:
    empty_state("Votre espace d’analyse est prêt", "Chargez un fichier CSV ou Excel pour créer une session et découvrir les outils disponibles.")
    st.markdown("**Étapes conseillées**  \n1. Importez un fichier.  \n2. Examinez son profil et sa qualité.  \n3. Explorez le tableau de bord ou interrogez l’assistant.")
