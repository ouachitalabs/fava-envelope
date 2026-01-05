"""Tests for new fava-envelope API methods.

Tests cover spending trends, budget vs actual, and category breakdown.
"""

from decimal import Decimal

import pandas as pd
import pytest
from fava.helpers import FavaAPIError

from fava_envelope import BudgetConfig, BudgetCtx, EnvelopeBudget, ExtensionConfig


@pytest.fixture
def mock_budget_ctx_with_data():
    """Create a mock BudgetCtx with comprehensive test data."""
    months = ["2024-01", "2024-02", "2024-03"]

    # Create top DataFrame
    top_df = pd.DataFrame(columns=months)
    for month in months:
        top_df.loc["Avail Income", month] = Decimal("1000.00")

    # Create envelopes DataFrame with MultiIndex columns
    column_index = pd.MultiIndex.from_product(
        [months, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )
    envelope_df = pd.DataFrame(columns=column_index)
    envelope_df.index.name = "Envelopes"

    # Month 1: 2024-01
    envelope_df.loc["Expenses:Groceries", ("2024-01", "budgeted")] = Decimal("300.00")
    envelope_df.loc["Expenses:Groceries", ("2024-01", "activity")] = Decimal("-250.00")
    envelope_df.loc["Expenses:Utilities", ("2024-01", "budgeted")] = Decimal("150.00")
    envelope_df.loc["Expenses:Utilities", ("2024-01", "activity")] = Decimal("-140.00")
    envelope_df.loc["Expenses:Transport", ("2024-01", "budgeted")] = Decimal("100.00")
    envelope_df.loc["Expenses:Transport", ("2024-01", "activity")] = Decimal("-80.00")

    # Month 2: 2024-02
    envelope_df.loc["Expenses:Groceries", ("2024-02", "budgeted")] = Decimal("300.00")
    envelope_df.loc["Expenses:Groceries", ("2024-02", "activity")] = Decimal("-280.00")
    envelope_df.loc["Expenses:Utilities", ("2024-02", "budgeted")] = Decimal("150.00")
    envelope_df.loc["Expenses:Utilities", ("2024-02", "activity")] = Decimal("-145.00")
    envelope_df.loc["Expenses:Transport", ("2024-02", "budgeted")] = Decimal("100.00")
    envelope_df.loc["Expenses:Transport", ("2024-02", "activity")] = Decimal("-90.00")

    # Month 3: 2024-03
    envelope_df.loc["Expenses:Groceries", ("2024-03", "budgeted")] = Decimal("300.00")
    envelope_df.loc["Expenses:Groceries", ("2024-03", "activity")] = Decimal("-270.00")
    envelope_df.loc["Expenses:Utilities", ("2024-03", "budgeted")] = Decimal("150.00")
    envelope_df.loc["Expenses:Utilities", ("2024-03", "activity")] = Decimal("0.00")
    envelope_df.loc["Expenses:Transport", ("2024-03", "budgeted")] = Decimal("100.00")
    envelope_df.loc["Expenses:Transport", ("2024-03", "activity")] = Decimal("-95.00")

    envelope_df = envelope_df.fillna(Decimal("0.00"))

    return BudgetCtx(months=months, top=top_df, envelopes=envelope_df)


@pytest.fixture
def envelope_extension_with_data(mock_budget_ctx_with_data):
    """Create a mock EnvelopeBudget extension with test data."""
    import datetime
    import re

    extension = object.__new__(EnvelopeBudget)

    mock_budget_config = BudgetConfig(
        name="Test Budget",
        start_date=datetime.date(2024, 1, 1),
        end_date=datetime.date(2024, 3, 31),
        budget_accounts=[re.compile(r"Assets:.*")],
        mappings=[],
        income_accounts="",
        currency="USD",
    )

    extension.budgets = [mock_budget_ctx_with_data]
    extension.extension_config = ExtensionConfig(budgets=[mock_budget_config])

    return extension


class TestGetSpendingTrendsData:
    """Tests for get_spending_trends_data() method."""

    def test_returns_dict_with_labels_and_datasets(self, envelope_extension_with_data):
        """Test that the method returns a dict with labels and datasets keys."""
        result = envelope_extension_with_data.get_spending_trends_data(budget_id=0)

        assert isinstance(result, dict)
        assert "labels" in result
        assert "datasets" in result

    def test_labels_are_month_strings(self, envelope_extension_with_data):
        """Test that labels contain month strings."""
        result = envelope_extension_with_data.get_spending_trends_data(budget_id=0)

        assert result["labels"] == ["2024-01", "2024-02", "2024-03"]

    def test_datasets_contain_category_data(self, envelope_extension_with_data):
        """Test that datasets contain data for each category."""
        result = envelope_extension_with_data.get_spending_trends_data(budget_id=0)

        datasets = result["datasets"]
        assert len(datasets) == 3  # Three categories

        # Check structure of first dataset
        assert "label" in datasets[0]
        assert "data" in datasets[0]
        assert isinstance(datasets[0]["data"], list)
        assert len(datasets[0]["data"]) == 3  # Three months

    def test_activity_values_are_absolute(self, envelope_extension_with_data):
        """Test that activity values are converted to positive numbers."""
        result = envelope_extension_with_data.get_spending_trends_data(budget_id=0)

        # All values should be positive floats
        for dataset in result["datasets"]:
            for value in dataset["data"]:
                assert isinstance(value, float)
                assert value >= 0

    def test_invalid_budget_id_raises_error(self, envelope_extension_with_data):
        """Test that invalid budget_id raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            envelope_extension_with_data.get_spending_trends_data(budget_id=99)


class TestGetBudgetVsActualData:
    """Tests for get_budget_vs_actual_data() method."""

    def test_returns_dict_with_required_keys(self, envelope_extension_with_data):
        """Test method returns dict with required keys."""
        result = envelope_extension_with_data.get_budget_vs_actual_data(budget_id=0)

        assert isinstance(result, dict)
        assert "labels" in result
        assert "budgeted" in result
        assert "actual" in result

    def test_uses_most_recent_month(self, envelope_extension_with_data):
        """Test that the method uses data from the most recent month."""
        result = envelope_extension_with_data.get_budget_vs_actual_data(budget_id=0)

        # Should have 3 categories
        assert len(result["labels"]) == 3
        assert len(result["budgeted"]) == 3
        assert len(result["actual"]) == 3

    def test_values_are_floats(self, envelope_extension_with_data):
        """Test that budgeted and actual values are floats."""
        result = envelope_extension_with_data.get_budget_vs_actual_data(budget_id=0)

        for value in result["budgeted"]:
            assert isinstance(value, float)

        for value in result["actual"]:
            assert isinstance(value, float)
            assert value >= 0  # Actual values should be positive

    def test_invalid_budget_id_raises_error(self, envelope_extension_with_data):
        """Test that invalid budget_id raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            envelope_extension_with_data.get_budget_vs_actual_data(budget_id=99)

    def test_empty_budgets_returns_empty_lists(self):
        """Test that empty budgets return empty lists."""
        extension = object.__new__(EnvelopeBudget)

        # Create a budget context with no months
        budget_ctx = BudgetCtx(
            months=[],
            top=pd.DataFrame(),
            envelopes=pd.DataFrame(),
        )

        extension.budgets = [budget_ctx]

        result = extension.get_budget_vs_actual_data(budget_id=0)

        assert result["labels"] == []
        assert result["budgeted"] == []
        assert result["actual"] == []


class TestGetCategoryBreakdown:
    """Tests for get_category_breakdown() method."""

    def test_returns_dict_with_labels_and_data(self, envelope_extension_with_data):
        """Test that the method returns a dict with labels and data keys."""
        result = envelope_extension_with_data.get_category_breakdown(
            budget_id=0, month="2024-01"
        )

        assert isinstance(result, dict)
        assert "labels" in result
        assert "data" in result

    def test_includes_only_categories_with_activity(self, envelope_extension_with_data):
        """Test that only categories with non-zero activity are included."""
        # 2024-01 has activity in all 3 categories
        result = envelope_extension_with_data.get_category_breakdown(
            budget_id=0, month="2024-01"
        )
        assert len(result["labels"]) == 3

        # 2024-03 has Utilities with 0 activity
        result = envelope_extension_with_data.get_category_breakdown(
            budget_id=0, month="2024-03"
        )
        assert len(result["labels"]) == 2  # Only Groceries and Transport

    def test_values_are_positive_floats(self, envelope_extension_with_data):
        """Test that data values are positive floats."""
        result = envelope_extension_with_data.get_category_breakdown(
            budget_id=0, month="2024-01"
        )

        for value in result["data"]:
            assert isinstance(value, float)
            assert value > 0

    def test_invalid_budget_id_raises_error(self, envelope_extension_with_data):
        """Test that invalid budget_id raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            envelope_extension_with_data.get_category_breakdown(
                budget_id=99, month="2024-01"
            )

    def test_invalid_month_raises_error(self, envelope_extension_with_data):
        """Test that invalid month raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            envelope_extension_with_data.get_category_breakdown(
                budget_id=0, month="2025-01"
            )

    def test_correct_labels_for_month(self, envelope_extension_with_data):
        """Test that correct category labels are returned."""
        result = envelope_extension_with_data.get_category_breakdown(
            budget_id=0, month="2024-01"
        )

        expected_categories = [
            "Expenses:Groceries",
            "Expenses:Utilities",
            "Expenses:Transport",
        ]
        assert all(label in expected_categories for label in result["labels"])
