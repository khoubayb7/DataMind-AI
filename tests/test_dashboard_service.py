from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.dashboard.dashboard_service import build_dashboard_snapshot
from src.ingestion.file_loader import load_dataset


@pytest.fixture
def real_dataset() -> pd.DataFrame:
    path = Path(__file__).resolve().parents[1] / "fichier-subvdeg-2025-au-format-data-gouv.csv"
    dataframe, _ = load_dataset(path)
    return dataframe


def test_dashboard_metrics_and_charts_are_dynamic_for_real_csv(real_dataset) -> None:
    before = real_dataset.copy(deep=True)
    snapshot = build_dashboard_snapshot(real_dataset)
    amounts = pd.to_numeric(real_dataset["montant"], errors="coerce")
    assert snapshot.profile.row_count == len(real_dataset)
    assert snapshot.numeric_column == "montant"
    assert snapshot.total == pytest.approx(float(amounts.sum()))
    assert snapshot.average == pytest.approx(float(amounts.mean()))
    assert snapshot.median == pytest.approx(float(amounts.median()))
    assert snapshot.distinct_column == "nomBeneficiaire"
    assert snapshot.distinct_count == real_dataset["nomBeneficiaire"].nunique()
    assert snapshot.category_counts is not None
    assert snapshot.value_by_category is not None
    assert "idBeneficiaire" not in (snapshot.numeric_column,)
    pd.testing.assert_frame_equal(real_dataset, before)


def test_category_filter_recalculates_metrics_without_mutating_input(real_dataset) -> None:
    before = real_dataset.copy(deep=True)
    snapshot = build_dashboard_snapshot(
        real_dataset,
        filter_column="conditionsVersement",
        selected_values=("UNIQUE",),
    )
    filtered = real_dataset.loc[real_dataset["conditionsVersement"].eq("UNIQUE")]
    expected = pd.to_numeric(filtered["montant"], errors="coerce").sum()
    assert snapshot.profile.row_count == len(filtered)
    assert snapshot.filter_values == ("UNIQUE",)
    assert snapshot.total == pytest.approx(float(expected))
    pd.testing.assert_frame_equal(real_dataset, before)


def test_unsupported_filter_is_ignored_safely(real_dataset) -> None:
    snapshot = build_dashboard_snapshot(
        real_dataset,
        filter_column="unknown_column",
        selected_values=("anything",),
    )
    assert snapshot.profile.row_count == len(real_dataset)
    assert snapshot.filter_values == ()


def test_filter_with_no_matching_rows_does_not_crash(real_dataset) -> None:
    snapshot = build_dashboard_snapshot(
        real_dataset,
        filter_column="conditionsVersement",
        selected_values=("value absent",),
    )
    assert snapshot.profile.row_count == 0
    assert snapshot.total is None


def test_dashboard_exposes_dynamic_recipient_category_and_time_aggregates(real_dataset) -> None:
    snapshot = build_dashboard_snapshot(real_dataset)
    assert snapshot.beneficiary_column == "nomBeneficiaire"
    assert snapshot.by_beneficiary["nombre"].sum() == len(real_dataset)
    assert snapshot.by_beneficiary["montant_total"].sum() == pytest.approx(snapshot.total)
    assert snapshot.category_column == "conditionsVersement"
    assert snapshot.by_category["nombre"].sum() == len(real_dataset)
    # dateConvention is a semantic date candidate; referenceDecision is deliberately excluded.
    assert snapshot.date_column == "dateConvention"
    assert not snapshot.date_summary.empty
    assert "referenceDecision" != snapshot.date_column


def test_multiple_filters_and_amount_bounds_apply_to_every_metric(real_dataset) -> None:
    selected = real_dataset.loc[
        real_dataset["conditionsVersement"].eq("UNIQUE")
        & real_dataset["nomBeneficiaire"].isin(["ADSEA 04", "ASPTT"])
    ].copy()
    amount = pd.to_numeric(selected["montant"], errors="coerce")
    lower, upper = float(amount.min()), float(amount.max())
    expected = selected.loc[amount.between(lower, upper)]
    snapshot = build_dashboard_snapshot(
        real_dataset,
        filters={"conditionsVersement": ("UNIQUE",), "nomBeneficiaire": ("ADSEA 04", "ASPTT")},
        amount_min=lower,
        amount_max=upper,
    )
    assert snapshot.profile.row_count == len(expected)
    assert snapshot.total == pytest.approx(float(pd.to_numeric(expected["montant"]).sum()))
    assert len(snapshot.filters_applied) == 4


def test_dashboard_supports_a_different_dataset_without_business_columns() -> None:
    frame = pd.DataFrame({"region": ["nord", "sud", "nord"], "value": [1, "2,5", None], "label": ["x", "y", "x"]})
    snapshot = build_dashboard_snapshot(frame, filters={"region": ("nord",)})
    assert snapshot.profile.row_count == 2
    assert snapshot.numeric_column == "value"
    assert snapshot.total == pytest.approx(1)
    assert snapshot.beneficiary_column is None
    assert snapshot.date_column is None
    pd.testing.assert_frame_equal(frame, pd.DataFrame({"region": ["nord", "sud", "nord"], "value": [1, "2,5", None], "label": ["x", "y", "x"]}))
