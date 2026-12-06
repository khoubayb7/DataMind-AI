"""Interactive analytical dashboards for the active dataset."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard.dashboard_service import build_dashboard_snapshot
from src.ingestion.schema_detector import detect_schema
from src.ui.layout import apply_theme, empty_state, format_number, light_table, page_header, render_sidebar_status
from src.ui.theme import CHART_COLORS, style_plotly_figure

_chart_counter = 0


def show_chart(figure) -> None:
    global _chart_counter
    _chart_counter += 1
    style_plotly_figure(figure)
    if any(trace.type == "pie" for trace in figure.data):
        figure.update_traces(
            textposition="outside",
            textfont_color="#243238",
            marker_line_color="#FFFFFF",
            marker_line_width=2,
        )
    st.plotly_chart(figure, width="stretch", key=f"dashboard_plot_{_chart_counter}")


apply_theme()
render_sidebar_status()
page_header("Tableau de bord", "Explorez les indicateurs calculés sur le jeu de données actif et les filtres sélectionnés.")
dataframe = st.session_state.get("active_dataframe")
if not isinstance(dataframe, pd.DataFrame):
    empty_state("Aucun jeu de données actif", "Importez un fichier depuis Accueil / Import pour afficher les indicateurs et les visualisations.")
    st.stop()

st.caption(f"Fichier analysé : {st.session_state.get('dataset_name', 'fichier chargé')} · Version {st.session_state.get('dataset_revision', 0)}")
schema = detect_schema(dataframe)
categories = [item.name for item in schema if item.logical_type == "categorical" and item.distinct_count > 1]
amount_candidates = [item.name for item in schema if item.logical_type == "numeric_measure"]
beneficiary = next((str(c) for c in dataframe.columns if any(x in str(c).lower() for x in ("beneficiaire", "recipient", "beneficiary"))), None)
date_column = next((str(c) for c in dataframe.columns if "date" in str(c).lower() and "reference" not in str(c).lower() and "ref" not in str(c).lower()), None)

filters: dict[str, tuple[str, ...]] = {}
amount_min = amount_max = None
date_range = None
with st.expander("Filtres du dashboard", expanded=False):
    columns = st.columns(min(max(len(categories), 1), 3))
    for index, column in enumerate(categories):
        with columns[index % len(columns)]:
            options = sorted(str(value) for value in dataframe[column].dropna().unique() if str(value).strip())
            selected = st.multiselect(column, options, key=f"dashboard_filter_{column}")
            if selected:
                filters[column] = tuple(selected)

    if amount_candidates:
        amount_column = next((c for c in amount_candidates if any(k in c.lower() for k in ("montant", "amount", "total", "value"))), amount_candidates[0])
        raw_amounts = pd.to_numeric(dataframe[amount_column].astype("string").str.replace(",", ".", regex=False), errors="coerce").dropna()
        if not raw_amounts.empty:
            low, high = float(raw_amounts.min()), float(raw_amounts.max())
            if low < high:
                amount_min, amount_max = st.slider("Plage de montant", min_value=low, max_value=high, value=(low, high), key="dashboard_amount_range")
    if date_column:
        series = dataframe[date_column]
        parsed = pd.to_datetime(series, format="%d/%m/%Y", errors="coerce")
        iso = parsed.isna()
        parsed.loc[iso] = pd.to_datetime(series.loc[iso], format="%Y-%m-%d", errors="coerce")
        valid_dates = parsed.dropna()
        if valid_dates.nunique() > 1:
            date_range = st.date_input("Période", value=(valid_dates.min().date(), valid_dates.max().date()), key="dashboard_date_range")
            if isinstance(date_range, tuple) and len(date_range) == 2:
                date_range = (date_range[0].isoformat(), date_range[1].isoformat())
            else:
                date_range = None

    if st.button("Réinitialiser les filtres", key="dashboard_reset_filters"):
        for key in list(st.session_state):
            if key.startswith("dashboard_filter_") or key in {"dashboard_amount_range", "dashboard_date_range"}:
                st.session_state.pop(key, None)
        st.rerun()

try:
    snapshot = build_dashboard_snapshot(dataframe, filters=filters, amount_min=amount_min, amount_max=amount_max, date_range=date_range)
except (ValueError, TypeError) as error:
    st.error(f"Impossible de calculer le dashboard : {error}")
    st.stop()

st.caption(f"Données affichées : {snapshot.profile.row_count:,} lignes · {len(snapshot.frame.columns)} colonnes · filtres : {', '.join(snapshot.filters_applied) or 'aucun'}")
money = lambda value: "Non disponible" if value is None else format_number(value)
beneficiary_count = snapshot.distinct_count if snapshot.beneficiary_column else None
nature_column = next((str(c) for c in dataframe.columns if "nature" in str(c).lower()), None)
category_count = snapshot.frame[nature_column].replace("", pd.NA).nunique(dropna=True) if nature_column else (snapshot.frame[snapshot.category_column].replace("", pd.NA).nunique(dropna=True) if snapshot.category_column else None)
metric_row_one = st.columns(3)
metric_row_one[0].metric("Lignes analysées", f"{snapshot.profile.row_count:,}")
metric_row_one[1].metric(f"Montant total · {snapshot.numeric_column or '—'}", money(snapshot.total))
metric_row_one[2].metric("Montant moyen", money(snapshot.average))
metric_row_two = st.columns(3)
metric_row_two[0].metric("Montant médian", money(snapshot.median))
metric_row_two[1].metric("Bénéficiaires distincts", "Non disponible" if beneficiary_count is None else f"{beneficiary_count:,}")
metric_row_two[2].metric("Natures / catégories", "Non disponible" if category_count is None else f"{category_count:,}")

if snapshot.profile.row_count == 0:
    st.warning("Aucune ligne ne correspond aux filtres sélectionnés. Élargissez ou réinitialisez les filtres.")
    st.stop()

def render_bar(frame: pd.DataFrame, x: str, y: str, title: str, *, horizontal: bool = False, color: str | None = None, height: int = 390) -> None:
    if frame.empty or x not in frame or y not in frame:
        st.info("Les données disponibles ne permettent pas ce graphique.")
        return
    plot = frame.dropna(subset=[x, y]).copy()
    if plot.empty:
        st.info("Aucune valeur exploitable pour ce graphique.")
        return
    if horizontal:
        plot = plot.sort_values(y, ascending=True)
        fig = px.bar(plot, x=y, y=x, orientation="h", title=title, color=color if color in plot else None, color_discrete_sequence=CHART_COLORS, height=height, hover_data=[c for c in ("nombre", "montant_total", "montant_moyen") if c in plot])
        fig.update_layout(xaxis_title=y, yaxis_title=x)
    else:
        fig = px.bar(plot, x=x, y=y, title=title, color=color if color in plot else None, color_discrete_sequence=CHART_COLORS, height=height, hover_data=[c for c in ("nombre", "montant_total", "montant_moyen") if c in plot])
        fig.update_layout(xaxis_title=x, yaxis_title=y)
    fig.update_layout(margin=dict(l=15, r=15, t=55, b=15), title_font_size=18, hoverlabel_namelength=-1)
    show_chart(fig)


def ranked_title(label: str, frame: pd.DataFrame) -> str:
    return f"{label} · top 10" if len(frame) >= 10 else label

overview, financial, recipients, nature_tab, temporal, table_tab = st.tabs([
    "Vue d’ensemble", "Analyse financière", "Bénéficiaires", "Natures et catégories", "Analyse temporelle", "Tableau détaillé"
])

with overview:
    first, second = st.columns(2)
    with first:
        if not snapshot.by_beneficiary.empty and snapshot.beneficiary_column and snapshot.numeric_column:
            render_bar(snapshot.by_beneficiary, snapshot.beneficiary_column, "montant_total", "Montant total par bénéficiaire", horizontal=True)
        else:
            st.info("Aucune colonne de bénéficiaire ou de montant n’a été reconnue.")
    with second:
        if not snapshot.by_category.empty and snapshot.category_column:
            render_bar(snapshot.by_category, snapshot.category_column, "nombre", f"Nombre de subventions par {snapshot.category_column}")
        else:
            st.info("Aucune catégorie exploitable pour répartir les subventions.")
    if snapshot.numeric_column and snapshot.numeric.notna().any():
        fig = px.histogram(pd.DataFrame({snapshot.numeric_column: snapshot.numeric.dropna()}), x=snapshot.numeric_column, nbins=int(min(20, max(5, snapshot.numeric.notna().sum()))), title="Distribution des montants", labels={snapshot.numeric_column: snapshot.numeric_column}, color_discrete_sequence=CHART_COLORS, height=350)
        fig.update_layout(yaxis_title="Nombre de subventions", margin=dict(l=15, r=15, t=55, b=15))
        show_chart(fig)

with financial:
    if snapshot.numeric_column and snapshot.numeric.notna().any():
        low, high = float(snapshot.numeric.min()), float(snapshot.numeric.max())
        left, right = st.columns(2)
        with left:
            if not snapshot.by_category.empty and snapshot.category_column:
                render_bar(snapshot.by_category, snapshot.category_column, "montant_total", f"Montant total par {snapshot.category_column}", horizontal=True)
            elif not snapshot.by_beneficiary.empty and snapshot.beneficiary_column:
                render_bar(snapshot.by_beneficiary.head(10), snapshot.beneficiary_column, "montant_total", "Montant total par bénéficiaire", horizontal=True)
            else:
                st.info("Aucune catégorie disponible pour comparer les montants.")
        with right:
            if snapshot.average is not None and snapshot.median is not None:
                comparison = pd.DataFrame({"Statistique": ["Moyenne", "Médiane"], "Montant": [snapshot.average, snapshot.median]})
                show_chart(px.bar(comparison, x="Statistique", y="Montant", title="Montant moyen et médian", color="Statistique", color_discrete_sequence=CHART_COLORS, height=390))
            st.metric("Montant le plus faible", format_number(low))
            st.metric("Montant le plus élevé", format_number(high))
        if snapshot.total and not snapshot.by_beneficiary.empty:
            shares = snapshot.by_beneficiary.head(5).copy()
            shares["part_pct"] = shares["montant_total"] / snapshot.total * 100
            if len(shares) <= 5:
                fig = px.pie(shares, names=snapshot.beneficiary_column, values="montant_total", hole=0.48, title="Part du montant total · principaux bénéficiaires", height=390, color_discrete_sequence=CHART_COLORS)
                fig.update_traces(textposition="inside", textinfo="percent")
                show_chart(fig)
    else:
        st.info("Aucune mesure numérique disponible pour l’analyse financière.")

with recipients:
    if snapshot.by_beneficiary.empty or not snapshot.beneficiary_column:
        st.info("Aucune colonne bénéficiaire identifiable dans ce dataset.")
    else:
        st.caption("Le classement agrège les lignes par libellé de bénéficiaire ; les identifiants ne sont pas utilisés comme nombres.")
        render_bar(snapshot.by_beneficiary.head(10), snapshot.beneficiary_column, "montant_total", ranked_title("Classement par montant total reçu", snapshot.by_beneficiary), horizontal=True)
        left, right = st.columns(2)
        with left:
            render_bar(snapshot.by_beneficiary.head(10), snapshot.beneficiary_column, "nombre", ranked_title("Nombre de subventions par bénéficiaire", snapshot.by_beneficiary), horizontal=True)
        with right:
            render_bar(snapshot.by_beneficiary.head(10), snapshot.beneficiary_column, "montant_moyen", ranked_title("Montant moyen par subvention", snapshot.by_beneficiary), horizontal=True)
        if snapshot.total and snapshot.total > 0:
            top_share = float(snapshot.by_beneficiary.head(5)["montant_total"].sum() / snapshot.total * 100)
            st.metric("Part du total reçue par les 5 premiers", f"{top_share:.1f} %")

with nature_tab:
    if snapshot.by_category.empty or not snapshot.category_column:
        st.info("Aucune colonne de nature ou catégorie suffisamment renseignée n’a été détectée.")
    else:
        one, two = st.columns(2)
        with one:
            render_bar(snapshot.by_category, snapshot.category_column, "nombre", f"Nombre de subventions par {snapshot.category_column}")
        with two:
            render_bar(snapshot.by_category, snapshot.category_column, "montant_total", f"Montant total par {snapshot.category_column}")
        st.dataframe(light_table(snapshot.by_category), width="stretch", hide_index=True)

with temporal:
    if snapshot.date_column is None or snapshot.date_summary.empty:
        st.info("Aucune date métier suffisamment renseignée et interprétable n’est disponible. Les références de décision ne sont pas considérées comme des dates.")
    else:
        st.caption(f"Période calculée à partir de « {snapshot.date_column} » ; agrégation par année civile.")
        left, right = st.columns(2)
        with left:
            show_chart(px.line(snapshot.date_summary, x="année", y="montant_total", markers=True, title="Évolution annuelle du montant total", color_discrete_sequence=CHART_COLORS, height=390))
        with right:
            render_bar(snapshot.date_summary, "année", "nombre_subventions", "Nombre de subventions par année")
        st.dataframe(light_table(snapshot.date_summary), width="stretch", hide_index=True)

with table_tab:
    st.caption("Recherche textuelle sur les lignes filtrées. Le tableau accepte le tri par en-tête et l’utilisateur peut choisir les colonnes à afficher.")
    query = st.text_input("Rechercher dans les données", key="dashboard_table_search")
    selected_columns = st.multiselect("Colonnes affichées", list(snapshot.frame.columns), default=list(snapshot.frame.columns), key="dashboard_table_columns")
    table = snapshot.frame.loc[:, selected_columns].copy() if selected_columns else pd.DataFrame(index=snapshot.frame.index)
    if query.strip() and not table.empty:
        matches = table.astype("string").apply(lambda column: column.str.contains(query.strip(), case=False, regex=False, na=False)).any(axis=1)
        table = table.loc[matches]
    st.caption(f"{len(table):,} ligne(s) affichée(s) après filtres et recherche.")
    st.dataframe(light_table(table), width="stretch", hide_index=True, height=500)
    st.download_button("Télécharger les lignes affichées (CSV)", data=table.to_csv(index=False).encode("utf-8-sig"), file_name="datamind_donnees_filtrees.csv", mime="text/csv", disabled=table.empty)

st.caption(f"Complétude de la vue filtrée : {snapshot.profile.completeness_rate:.1%}" if snapshot.profile.completeness_rate is not None else "Complétude non disponible.")
st.caption("Calculs descriptifs sur les lignes actuellement filtrées. Les valeurs manquantes des mesures restent exclues des agrégations ; aucune ligne source n’est modifiée. Les constats ne sont pas généralisables au-delà du périmètre observé.")
