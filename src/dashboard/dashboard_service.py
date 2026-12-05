"""Dynamic, non-mutating calculations used by the exploratory dashboard."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

from src.ingestion.schema_detector import detect_schema
from src.profiling.profiler import DatasetProfile, profile_dataframe


@dataclass(frozen=True)
class DashboardSnapshot:
    profile: DatasetProfile
    numeric_column: str | None
    total: float | None
    average: float | None
    median: float | None
    distinct_column: str | None
    distinct_count: int | None
    filter_column: str | None
    filter_values: tuple[str, ...]
    category_counts: pd.DataFrame | None
    value_by_category: pd.DataFrame | None
    frame: pd.DataFrame
    numeric: pd.Series
    category_column: str | None
    beneficiary_column: str | None
    date_column: str | None
    dates: pd.Series | None
    by_category: pd.DataFrame
    by_beneficiary: pd.DataFrame
    date_summary: pd.DataFrame
    filters_applied: tuple[str, ...]


_IDENTIFIER = re.compile(r"(^id|identifiant|siret|siren|rna|code)", re.I)
_DATE_NAME = re.compile(r"date|datetime|timestamp|\byear\b|annee|année", re.I)


def _number(series: pd.Series) -> pd.Series:
    """Parse measures conservatively; blank and invalid values stay missing."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    text = series.astype("string").str.strip().str.replace("\u00a0", "", regex=False).str.replace(" ", "", regex=False)
    comma_decimal = text.str.contains(",", na=False) & ~text.str.contains(r"\.", regex=True, na=False)
    text.loc[comma_decimal] = text.loc[comma_decimal].str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce")


def _best_column(columns: list[str], patterns: tuple[str, ...]) -> str | None:
    return next((column for pattern in patterns for column in columns if re.search(pattern, column, re.I)), None)


def _date_values(frame: pd.DataFrame, schemas: tuple) -> tuple[str | None, pd.Series | None]:
    # Semantic guard: generic references (e.g. referenceDecision) are excluded.
    candidates = [str(c) for c in frame.columns if _DATE_NAME.search(str(c)) and not re.search(r"reference|ref", str(c), re.I)]
    for column in candidates:
        series = frame[column]
        if pd.api.types.is_datetime64_any_dtype(series):
            parsed = pd.to_datetime(series, errors="coerce")
        else:
            parsed = pd.to_datetime(series, format="%d/%m/%Y", errors="coerce")
            iso = parsed.isna()
            parsed.loc[iso] = pd.to_datetime(series.loc[iso], format="%Y-%m-%d", errors="coerce")
        valid = parsed.notna().sum()
        if valid >= 2 and valid / max(series.notna().sum(), 1) >= 0.7:
            return column, parsed
    return None, None


def build_dashboard_snapshot(
    dataframe: pd.DataFrame,
    *,
    filter_column: str | None = None,
    selected_values: tuple[str, ...] = (),
    filters: dict[str, tuple[str, ...]] | None = None,
    amount_min: float | None = None,
    amount_max: float | None = None,
    date_range: tuple[str, str] | None = None,
    top_categories: int = 20,
) -> DashboardSnapshot:
    """Calculate all dashboard views from a filtered copy; never mutate source data."""
    if top_categories < 1:
        raise ValueError("top_categories doit être positif.")
    frame = dataframe.copy(deep=True)
    schemas = detect_schema(frame)
    by_name = {item.name: item for item in schemas}
    numeric_columns = [item.name for item in schemas if item.logical_type == "numeric_measure"]
    categorical_columns = [item.name for item in schemas if item.logical_type == "categorical" and not _IDENTIFIER.search(item.name)]
    beneficiary_column = _best_column([str(c) for c in frame.columns], (r"beneficiaire", r"recipient", r"beneficiary"))
    distinct_column = beneficiary_column or (categorical_columns[0] if categorical_columns else None)
    numeric_column = _best_column(numeric_columns, (r"montant|amount|total|value|prix|cost",)) or (numeric_columns[0] if numeric_columns else None)
    category_column = _best_column(categorical_columns, (r"nature|category|categorie|type",))
    if category_column and by_name[category_column].distinct_count <= 1:
        category_column = None
    category_column = category_column or _best_column(categorical_columns, (r"condition|modalite|status",)) or next((c for c in categorical_columns if by_name[c].distinct_count > 1), None) or (categorical_columns[0] if categorical_columns else None)
    date_column, parsed_dates = _date_values(frame, schemas)

    applied: list[str] = []
    chosen_filters = dict(filters or {})
    if filter_column and selected_values:
        chosen_filters[filter_column] = selected_values
    for column, values in chosen_filters.items():
        if column in frame.columns and values:
            frame = frame.loc[frame[column].astype("string").isin(values)].copy()
            applied.append(column)

    numeric = _number(frame[numeric_column]) if numeric_column else pd.Series(index=frame.index, dtype="float64")
    if amount_min is not None:
        keep = numeric >= amount_min
        frame, numeric = frame.loc[keep].copy(), numeric.loc[keep]
        applied.append("montant minimum")
    if amount_max is not None:
        keep = numeric <= amount_max
        frame, numeric = frame.loc[keep].copy(), numeric.loc[keep]
        applied.append("montant maximum")

    dates = parsed_dates.loc[frame.index] if parsed_dates is not None else None
    if dates is not None and date_range:
        low, high = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        keep = dates.between(low, high)
        frame, numeric, dates = frame.loc[keep].copy(), numeric.loc[keep], dates.loc[keep]
        applied.append("période")

    profile = profile_dataframe(frame)
    valid_numeric = numeric.dropna()
    total = float(valid_numeric.sum()) if not valid_numeric.empty else None
    average = float(valid_numeric.mean()) if not valid_numeric.empty else None
    median = float(valid_numeric.median()) if not valid_numeric.empty else None
    distinct_count = int(frame[distinct_column].replace("", pd.NA).nunique(dropna=True)) if distinct_column in frame else None

    by_category = pd.DataFrame()
    category_counts = None
    if category_column and category_column in frame:
        source = pd.DataFrame({category_column: frame[category_column].replace("", pd.NA), "nombre": 1, "montant": numeric})
        by_category = source.dropna(subset=[category_column]).groupby(category_column, dropna=True).agg(nombre=("nombre", "sum"), montant_total=("montant", "sum"), montant_moyen=("montant", "mean")).reset_index().sort_values("montant_total", ascending=False, na_position="last")
        category_counts = by_category[[category_column, "nombre"]].sort_values("nombre", ascending=False).head(top_categories).reset_index(drop=True)

    by_beneficiary = pd.DataFrame()
    value_by_category = None
    if beneficiary_column and beneficiary_column in frame:
        source = pd.DataFrame({beneficiary_column: frame[beneficiary_column].replace("", pd.NA), "nombre": 1, "montant": numeric})
        by_beneficiary = source.dropna(subset=[beneficiary_column]).groupby(beneficiary_column, dropna=True).agg(nombre=("nombre", "sum"), montant_total=("montant", "sum"), montant_moyen=("montant", "mean")).reset_index().sort_values("montant_total", ascending=False, na_position="last")
        value_by_category = by_beneficiary[[beneficiary_column, "montant_total"]].head(top_categories).reset_index(drop=True)

    date_summary = pd.DataFrame()
    if dates is not None:
        date_summary = pd.DataFrame({"année": dates.dt.year, "montant": numeric}).dropna(subset=["année"]).groupby("année", as_index=False).agg(nombre_subventions=("montant", "size"), montant_total=("montant", "sum"))

    active_category = filter_column if filter_column in frame.columns else category_column
    active_values = tuple(selected_values) if filter_column == active_category else tuple(chosen_filters.get(active_category, ()))
    return DashboardSnapshot(
        profile, numeric_column, total, average, median, distinct_column, distinct_count,
        active_category, active_values, category_counts, value_by_category, frame, numeric,
        category_column, beneficiary_column, date_column, dates, by_category,
        by_beneficiary, date_summary, tuple(applied),
    )
