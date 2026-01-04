"""Tests for fava-envelope API methods: bootstrap() and get_budget_months()."""

from decimal import Decimal

import pandas as pd
import pytest
from fava.helpers import FavaAPIError

from fava_envelope import BudgetConfig, BudgetCtx, EnvelopeBudget, ExtensionConfig


@pytest.fixture
def mock_budget_ctx():
    """Create a mock BudgetCtx with sample data."""
    months = ["2023-01", "2023-02", "2023-03"]

    # Create top DataFrame with budget summary rows
    top_df = pd.DataFrame(columns=months)
    top_df.loc["Avail Income", "2023-01"] = Decimal("1000.00")
    top_df.loc["Avail Income", "2023-02"] = Decimal("1500.00")
    top_df.loc["Avail Income", "2023-03"] = Decimal("2000.00")
    top_df.loc["Overspent", "2023-01"] = Decimal("0.00")
    top_df.loc["Overspent", "2023-02"] = Decimal("-50.00")
    top_df.loc["Overspent", "2023-03"] = Decimal("0.00")
    top_df.loc["Budgeted", "2023-01"] = Decimal("-500.00")
    top_df.loc["Budgeted", "2023-02"] = Decimal("-600.00")
    top_df.loc["Budgeted", "2023-03"] = Decimal("-700.00")
    top_df.loc["To Be Budgeted", "2023-01"] = Decimal("500.00")
    top_df.loc["To Be Budgeted", "2023-02"] = Decimal("850.00")
    top_df.loc["To Be Budgeted", "2023-03"] = Decimal("1300.00")
    top_df.loc["Budgeted Future", "2023-01"] = Decimal("-600.00")
    top_df.loc["Budgeted Future", "2023-02"] = Decimal("-700.00")
    top_df.loc["Budgeted Future", "2023-03"] = Decimal("0.00")

    # Create envelopes DataFrame with MultiIndex columns
    column_index = pd.MultiIndex.from_product(
        [months, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )
    envelope_df = pd.DataFrame(columns=column_index)
    envelope_df.index.name = "Envelopes"

    # Add sample envelope data
    envelope_df.loc["Expenses:Groceries", ("2023-01", "budgeted")] = Decimal("300.00")
    envelope_df.loc["Expenses:Groceries", ("2023-01", "activity")] = Decimal("-250.00")
    envelope_df.loc["Expenses:Groceries", ("2023-01", "available")] = Decimal("50.00")
    envelope_df.loc["Expenses:Utilities", ("2023-01", "budgeted")] = Decimal("200.00")
    envelope_df.loc["Expenses:Utilities", ("2023-01", "activity")] = Decimal("-150.00")
    envelope_df.loc["Expenses:Utilities", ("2023-01", "available")] = Decimal("50.00")

    envelope_df = envelope_df.fillna(Decimal("0.00"))

    return BudgetCtx(months=months, top=top_df, envelopes=envelope_df)


@pytest.fixture
def mock_budget_config():
    """Create a mock BudgetConfig."""
    import datetime
    import re

    return BudgetConfig(
        name="Test Budget",
        start_date=datetime.date(2023, 1, 1),
        end_date=datetime.date(2023, 12, 31),
        budget_accounts=[re.compile(r"Assets:.*")],
        mappings=[],
        income_accounts="",
        currency="USD",
    )


@pytest.fixture
def envelope_extension(mock_budget_ctx, mock_budget_config):
    """Create a mock EnvelopeBudget extension with configured budgets."""
    # Create extension without calling __init__ to avoid Fava dependencies
    extension = object.__new__(EnvelopeBudget)

    # Set up required attributes
    extension.budgets = [mock_budget_ctx]
    extension.extension_config = ExtensionConfig(budgets=[mock_budget_config])

    return extension


@pytest.fixture
def envelope_extension_multiple_budgets(mock_budget_ctx, mock_budget_config):
    """Create a mock EnvelopeBudget extension with multiple budgets."""
    import datetime
    import re

    extension = object.__new__(EnvelopeBudget)

    # Create a second budget context with different months
    months2 = ["2023-06", "2023-07", "2023-08"]
    top_df2 = pd.DataFrame(columns=months2)
    for month in months2:
        top_df2.loc["Avail Income", month] = Decimal("2000.00")
        top_df2.loc["Overspent", month] = Decimal("0.00")
        top_df2.loc["Budgeted", month] = Decimal("-800.00")
        top_df2.loc["To Be Budgeted", month] = Decimal("1200.00")
        top_df2.loc["Budgeted Future", month] = Decimal("0.00")

    column_index2 = pd.MultiIndex.from_product(
        [months2, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )
    envelope_df2 = pd.DataFrame(columns=column_index2)
    envelope_df2.index.name = "Envelopes"
    envelope_df2 = envelope_df2.fillna(Decimal("0.00"))

    budget_ctx2 = BudgetCtx(months=months2, top=top_df2, envelopes=envelope_df2)

    second_budget_config = BudgetConfig(
        name="Second Budget",
        start_date=datetime.date(2023, 6, 1),
        end_date=datetime.date(2023, 12, 31),
        budget_accounts=[re.compile(r"Assets:Savings:.*")],
        mappings=[],
        income_accounts="",
        currency="USD",
    )

    extension.budgets = [mock_budget_ctx, budget_ctx2]
    extension.extension_config = ExtensionConfig(
        budgets=[mock_budget_config, second_budget_config]
    )

    return extension


class TestBootstrap:
    """Tests for the bootstrap() API method."""

    def test_bootstrap_with_valid_id_returns_dict_with_expected_keys(
        self, envelope_extension
    ):
        """bootstrap() with valid ID returns dict with expected keys."""
        result = envelope_extension.bootstrap(0, "2023-01")

        assert isinstance(result, dict)
        assert "budgets" in result
        assert "months" in result
        assert "top" in result
        assert "envelopes" in result

    def test_bootstrap_returns_budget_config_list(self, envelope_extension):
        """bootstrap() returns the extension's budget configurations."""
        result = envelope_extension.bootstrap(0, "2023-01")

        assert result["budgets"] == envelope_extension.extension_config.budgets
        assert len(result["budgets"]) == 1
        assert result["budgets"][0].name == "Test Budget"

    def test_bootstrap_returns_months_list(self, envelope_extension):
        """bootstrap() returns the list of budget months."""
        result = envelope_extension.bootstrap(0, "2023-01")

        assert result["months"] == ["2023-01", "2023-02", "2023-03"]

    def test_bootstrap_returns_top_data_as_tuple(self, envelope_extension):
        """bootstrap() returns top data as (types, rows) tuple."""
        result = envelope_extension.bootstrap(0, "2023-01")

        top_types, top_rows = result["top"]
        assert isinstance(top_types, list)
        assert isinstance(top_rows, list)

    def test_bootstrap_returns_envelopes_data_as_tuple(self, envelope_extension):
        """bootstrap() returns envelopes data as (types, rows) tuple."""
        result = envelope_extension.bootstrap(0, "2023-01")

        envelope_types, envelope_rows = result["envelopes"]
        assert isinstance(envelope_types, list)
        assert isinstance(envelope_rows, list)

    def test_bootstrap_with_negative_id_raises_fava_api_error(
        self, envelope_extension
    ):
        """bootstrap() with negative ID raises FavaAPIError."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.bootstrap(-1, "2023-01")

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_bootstrap_with_id_equal_to_budget_count_raises_fava_api_error(
        self, envelope_extension
    ):
        """bootstrap() with ID >= budget count raises FavaAPIError."""
        # extension has 1 budget (index 0), so ID 1 should fail
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.bootstrap(1, "2023-01")

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_bootstrap_with_id_greater_than_budget_count_raises_fava_api_error(
        self, envelope_extension
    ):
        """bootstrap() with ID much greater than budget count raises FavaAPIError."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.bootstrap(100, "2023-01")

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_bootstrap_with_second_budget_id(
        self, envelope_extension_multiple_budgets
    ):
        """bootstrap() with ID=1 accesses the second budget."""
        result = envelope_extension_multiple_budgets.bootstrap(1, "2023-06")

        assert result["months"] == ["2023-06", "2023-07", "2023-08"]

    def test_bootstrap_error_message_suggests_no_budgets_defined(
        self, envelope_extension
    ):
        """bootstrap() error message mentions 'maybe no budgets defined'."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.bootstrap(5, "2023-01")

        assert "maybe no budgets defined" in str(exc_info.value)


class TestGetBudgetMonths:
    """Tests for the get_budget_months() API method."""

    def test_get_budget_months_with_valid_id_returns_list(self, envelope_extension):
        """get_budget_months() with valid ID returns a list."""
        result = envelope_extension.get_budget_months(0)

        assert isinstance(result, list)

    def test_get_budget_months_returns_month_strings(self, envelope_extension):
        """get_budget_months() returns list of month strings in YYYY-MM format."""
        result = envelope_extension.get_budget_months(0)

        assert result == ["2023-01", "2023-02", "2023-03"]
        for month in result:
            assert isinstance(month, str)
            # Verify format: YYYY-MM
            assert len(month) == 7
            assert month[4] == "-"

    def test_get_budget_months_with_negative_id_raises_fava_api_error(
        self, envelope_extension
    ):
        """get_budget_months() with negative ID raises FavaAPIError."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.get_budget_months(-1)

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_get_budget_months_with_id_equal_to_budget_count_raises_fava_api_error(
        self, envelope_extension
    ):
        """get_budget_months() with ID >= budget count raises FavaAPIError."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.get_budget_months(1)

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_get_budget_months_with_id_greater_than_budget_count_raises_error(
        self, envelope_extension
    ):
        """get_budget_months() with ID > budget count raises FavaAPIError."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.get_budget_months(100)

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_get_budget_months_for_second_budget(
        self, envelope_extension_multiple_budgets
    ):
        """get_budget_months() with ID=1 returns months from the second budget."""
        result = envelope_extension_multiple_budgets.get_budget_months(1)

        assert result == ["2023-06", "2023-07", "2023-08"]

    def test_get_budget_months_error_message_suggests_no_budgets_defined(
        self, envelope_extension
    ):
        """get_budget_months() error message mentions 'maybe no budgets defined'."""
        with pytest.raises(FavaAPIError) as exc_info:
            envelope_extension.get_budget_months(5)

        assert "maybe no budgets defined" in str(exc_info.value)


class TestExtensionWithNoBudgets:
    """Tests for edge case when no budgets are configured."""

    @pytest.fixture
    def empty_extension(self):
        """Create an EnvelopeBudget extension with no budgets configured."""
        extension = object.__new__(EnvelopeBudget)
        extension.budgets = []
        extension.extension_config = ExtensionConfig(budgets=[])
        return extension

    def test_bootstrap_with_no_budgets_raises_fava_api_error(self, empty_extension):
        """bootstrap() raises FavaAPIError when no budgets are configured."""
        with pytest.raises(FavaAPIError) as exc_info:
            empty_extension.bootstrap(0, "2023-01")

        assert "invalid dashboard ID" in str(exc_info.value)

    def test_get_budget_months_with_no_budgets_raises_fava_api_error(
        self, empty_extension
    ):
        """get_budget_months() raises FavaAPIError when no budgets are configured."""
        with pytest.raises(FavaAPIError) as exc_info:
            empty_extension.get_budget_months(0)

        assert "invalid dashboard ID" in str(exc_info.value)
