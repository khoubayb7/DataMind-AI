"""Dataset schema, quality profile, and anomaly review page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.profiling.anomaly_detector import anomalies_to_dict, detect_anomalies
from src.profiling.profiler import profile_dataframe, profile_to_json, profile_to_markdown
from src.ui.layout import apply_theme, empty_state, light_table, page_header, render_sidebar_status, section_header


apply_theme()
render_sidebar_status()
page_header("Profil des données", "Comprenez la structure, la complétude et les signaux de qualité avant toute transformation.")

dataframe = st.session_state.get("active_dataframe")
if not isinstance(dataframe, pd.DataFrame):
    empty_state("Aucun jeu de données actif", "Importez un fichier depuis Accueil / Import pour consulter son profil et ses contrôles qualité.")
    st.stop()

st.caption(
    f"Fichier : {st.session_state.get('dataset_name', 'fichier chargé')} · "
    f"Version analysée : {st.session_state.get('dataset_revision', 0)}"
)
profile = profile_dataframe(dataframe)
anomalies = anomalies_to_dict(detect_anomalies(dataframe))
dataset_name = str(st.session_state.get("dataset_name", "fichier chargé"))

summary = st.columns(5)
summary[0].metric("Lignes", f"{profile.row_count:,}")
summary[1].metric("Colonnes", f"{profile.column_count:,}")
summary[2].metric("Cellules manquantes", f"{profile.missing_cells:,}")
summary[3].metric("Doublons exacts", f"{profile.exact_duplicate_rows:,}")
summary[4].metric(
    "Complétude",
    "Non définie" if profile.completeness_rate is None else f"{profile.completeness_rate:.1%}",
)
st.caption(f"Formule : `{profile.completeness_formula}`")

columns_tab, quality_tab, anomaly_tab, report_tab = st.tabs(
    ("Schéma et types", "Valeurs manquantes", "Anomalies et recommandations", "Exporter le rapport")
)

with columns_tab:
    columns_frame = pd.DataFrame(
        [
            {
                "Colonne": item.name,
                "Type physique": item.physical_type,
                "Type probable": item.detected_type,
                "Confiance": item.type_confidence,
                "Valeurs distinctes": item.distinct_count,
                "Constante": item.is_constant,
                "Entièrement vide": item.is_entirely_empty,
                "Exemples": " · ".join(item.examples),
                "Note": item.type_note or "",
            }
            for item in profile.columns
        ]
    )
    st.dataframe(light_table(columns_frame), width="stretch", hide_index=True)
    numeric = [item for item in profile.columns if item.numeric_statistics is not None]
    if numeric:
        section_header("Statistiques numériques descriptives", "Calculées sur les valeurs interprétées comme numériques, sans modifier le fichier.")
        rows = [{"Colonne": item.name, **item.numeric_statistics} for item in numeric]
        st.dataframe(light_table(pd.DataFrame(rows)), width="stretch", hide_index=True)
    else:
        st.info("Aucune colonne numérique n’a été détectée sans conversion de données.")

with quality_tab:
    missing_frame = pd.DataFrame(
        [
            {
                "Colonne": item.name,
                "Valeurs manquantes": item.missing_count,
                "Taux manquant": item.missing_rate,
                "Valeurs renseignées": item.non_missing_count,
                "Entièrement vide": item.is_entirely_empty,
            }
            for item in profile.columns
        ]
    ).sort_values("Valeurs manquantes", ascending=False)
    st.dataframe(light_table(missing_frame), width="stretch", hide_index=True)
    st.caption("Les cellules vides ou contenant seulement des espaces sont comptées comme manquantes. Les données d’origine ne sont pas modifiées.")
    categorical = [item for item in profile.columns if item.category_frequencies]
    if categorical:
        selected = st.selectbox("Fréquences catégorielles", [item.name for item in categorical])
        item = next(column for column in categorical if column.name == selected)
        st.dataframe(
            light_table(pd.DataFrame([frequency.__dict__ for frequency in item.category_frequencies])),
            width="stretch",
            hide_index=True,
        )
        if item.category_frequencies_truncated:
            st.caption(f"Fréquences limitées aux catégories les plus fréquentes sur {item.distinct_count}.")

with anomaly_tab:
    if anomalies:
        anomaly_frame = pd.DataFrame(
            [
                {
                    "Signal": item["anomaly_type"],
                    "Colonne": item["column"],
                    "Lignes concernées": item["affected_rows"],
                    "Gravité indicative": item["severity"],
                    "Exemples": " · ".join(str(value) for value in item["examples"]),
                    "Explication": item["explanation"],
                    "Recommandation": item["recommendation"],
                }
                for item in anomalies
            ]
        )
        st.dataframe(light_table(anomaly_frame), width="stretch", hide_index=True)
        st.caption("Une anomalie détectée est un signal de vérification, pas une erreur métier établie.")
    else:
        st.success("Aucun signal d’anomalie n’a été produit par les règles actuelles.")

with report_tab:
    report_json = profile_to_json(profile, anomalies=anomalies, dataset_name=dataset_name)
    report_markdown = profile_to_markdown(profile, anomalies=anomalies, dataset_name=dataset_name)
    json_col, markdown_col = st.columns(2)
    json_col.download_button(
        "Télécharger JSON", report_json, "rapport_profilage.json", "application/json", width="stretch"
    )
    markdown_col.download_button(
        "Télécharger Markdown", report_markdown, "rapport_profilage.md", "text/markdown", width="stretch"
    )
