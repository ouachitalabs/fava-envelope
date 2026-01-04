"""Tests for fava-envelope table generation methods.

These tests verify the contract between DataFrame inputs and table outputs
for generate_income_query_tables() and generate_envelope_query_tables().
"""

from decimal import Decimal

import pandas as pd
import pytest

# We need to test the table generation functions in isolation.
# Import them by instantiating a minimal version or extracting the logic.
# Since these are methods on EnvelopeBudget, we'll test them via a helper approach.


def generate_income_query_tables(df: pd.DataFrame, month: str | None):
    """Standalone version of income table generation for testing."""
    income_table_types = []
    income_table_types.append(("Name", str(str)))
    income_table_types.append(("Amount", str(Decimal)))

    income_table_rows = []

    if month is not None:
        income_table_rows.append(
            {
                "Name": "Funds for month",
                "Amount": df.loc["Avail Income", month],
            }
        )
        income_table_rows.append(
            {
                "Name": "Overspent in prev month",
                "Amount": df.loc["Overspent", month],
            }
        )
        income_table_rows.append(
            {
                "Name": "Budgeted for month",
                "Amount": df.loc["Budgeted", month],
            }
        )
        income_table_rows.append(
            {
                "Name": "To be budgeted for month",
                "Amount": df.loc["To Be Budgeted", month],
            }
        )
        income_table_rows.append(
            {
                "Name": "Budgeted in the future",
                "Amount": df.loc["Budgeted Future", month],
            }
        )

    return income_table_types, income_table_rows


def generate_envelope_query_tables(df: pd.DataFrame, month: str | None):
    """Standalone version of envelope table generation for testing."""
    envelope_table_types = []
    envelope_table_types.append(("Account", str(str)))
    envelope_table_types.append(("Budgeted", str(Decimal)))
    envelope_table_types.append(("Activity", str(Decimal)))
    envelope_table_types.append(("Available", str(Decimal)))

    envelope_table_rows = []

    if month is not None:
        for index, e_row in df.iterrows():
            row = {}
            row["Account"] = index
            row["Budgeted"] = e_row[month, "budgeted"]
            row["Activity"] = e_row[month, "activity"]
            row["Available"] = e_row[month, "available"]
            envelope_table_rows.append(row)

    return envelope_table_types, envelope_table_rows


# Fixtures


@pytest.fixture
def sample_income_df() -> pd.DataFrame:
    """Create a sample top-level income DataFrame for testing."""
    months = ["2024-01", "2024-02", "2024-03"]
    df = pd.DataFrame(columns=months)

    # Populate with sample data
    df.loc["Avail Income", "2024-01"] = Decimal("5000.00")
    df.loc["Avail Income", "2024-02"] = Decimal("5500.00")
    df.loc["Avail Income", "2024-03"] = Decimal("4800.00")

    df.loc["Overspent", "2024-01"] = Decimal("0.00")
    df.loc["Overspent", "2024-02"] = Decimal("-150.00")
    df.loc["Overspent", "2024-03"] = Decimal("-50.00")

    df.loc["Budgeted", "2024-01"] = Decimal("-4500.00")
    df.loc["Budgeted", "2024-02"] = Decimal("-4800.00")
    df.loc["Budgeted", "2024-03"] = Decimal("-4600.00")

    df.loc["To Be Budgeted", "2024-01"] = Decimal("500.00")
    df.loc["To Be Budgeted", "2024-02"] = Decimal("550.00")
    df.loc["To Be Budgeted", "2024-03"] = Decimal("150.00")

    df.loc["Budgeted Future", "2024-01"] = Decimal("-200.00")
    df.loc["Budgeted Future", "2024-02"] = Decimal("-100.00")
    df.loc["Budgeted Future", "2024-03"] = Decimal("0.00")

    return df


@pytest.fixture
def sample_envelope_df() -> pd.DataFrame:
    """Create a sample envelope DataFrame with MultiIndex columns."""
    months = ["2024-01", "2024-02"]
    column_index = pd.MultiIndex.from_product(
        [months, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )
    df = pd.DataFrame(columns=column_index)
    df.index.name = "Envelopes"

    # Add envelope accounts with sample data
    df.loc["Expenses:Food", ("2024-01", "budgeted")] = Decimal("500.00")
    df.loc["Expenses:Food", ("2024-01", "activity")] = Decimal("-450.00")
    df.loc["Expenses:Food", ("2024-01", "available")] = Decimal("50.00")
    df.loc["Expenses:Food", ("2024-02", "budgeted")] = Decimal("500.00")
    df.loc["Expenses:Food", ("2024-02", "activity")] = Decimal("-520.00")
    df.loc["Expenses:Food", ("2024-02", "available")] = Decimal("30.00")

    df.loc["Expenses:Transport", ("2024-01", "budgeted")] = Decimal("200.00")
    df.loc["Expenses:Transport", ("2024-01", "activity")] = Decimal("-180.00")
    df.loc["Expenses:Transport", ("2024-01", "available")] = Decimal("20.00")
    df.loc["Expenses:Transport", ("2024-02", "budgeted")] = Decimal("200.00")
    df.loc["Expenses:Transport", ("2024-02", "activity")] = Decimal("-150.00")
    df.loc["Expenses:Transport", ("2024-02", "available")] = Decimal("70.00")

    df.loc["Expenses:Entertainment", ("2024-01", "budgeted")] = Decimal(
        "100.00"
    )
    df.loc["Expenses:Entertainment", ("2024-01", "activity")] = Decimal(
        "-120.00"
    )
    df.loc["Expenses:Entertainment", ("2024-01", "available")] = Decimal(
        "-20.00"
    )
    df.loc["Expenses:Entertainment", ("2024-02", "budgeted")] = Decimal(
        "150.00"
    )
    df.loc["Expenses:Entertainment", ("2024-02", "activity")] = Decimal(
        "-80.00"
    )
    df.loc["Expenses:Entertainment", ("2024-02", "available")] = Decimal(
        "70.00"
    )

    return df


@pytest.fixture
def single_envelope_df() -> pd.DataFrame:
    """Create a minimal envelope DataFrame with one envelope."""
    months = ["2024-06"]
    column_index = pd.MultiIndex.from_product(
        [months, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )
    df = pd.DataFrame(columns=column_index)
    df.index.name = "Envelopes"

    df.loc["Expenses:Utilities", ("2024-06", "budgeted")] = Decimal("150.00")
    df.loc["Expenses:Utilities", ("2024-06", "activity")] = Decimal("-125.50")
    df.loc["Expenses:Utilities", ("2024-06", "available")] = Decimal("24.50")

    return df


# Income Table Tests


class TestIncomeTableNoneMonth:
    """Test behavior when month is None for income table."""

    def test_none_month_returns_empty_rows(self, sample_income_df):
        """Given None month, income table should return empty rows list."""
        types, rows = generate_income_query_tables(sample_income_df, None)

        assert rows == []

    def test_none_month_preserves_column_types(self, sample_income_df):
        """Column schema should still be defined even with None month."""
        types, rows = generate_income_query_tables(sample_income_df, None)

        assert len(types) == 2
        assert types[0][0] == "Name"
        assert types[1][0] == "Amount"


class TestIncomeTableValidMonth:
    """Test behavior when a valid month is provided."""

    def test_valid_month_returns_five_rows(self, sample_income_df):
        """Given valid month, income table should return exactly 5 rows."""
        types, rows = generate_income_query_tables(sample_income_df, "2024-01")

        assert len(rows) == 5

    def test_row_names_match_expected_labels(self, sample_income_df):
        """Row names should match the expected budget categories."""
        types, rows = generate_income_query_tables(sample_income_df, "2024-02")

        expected_names = [
            "Funds for month",
            "Overspent in prev month",
            "Budgeted for month",
            "To be budgeted for month",
            "Budgeted in the future",
        ]

        actual_names = [row["Name"] for row in rows]
        assert actual_names == expected_names

    def test_values_extracted_from_correct_month(self, sample_income_df):
        """Values should be extracted from the specified month column."""
        types, rows = generate_income_query_tables(sample_income_df, "2024-02")

        # Map row names to expected values from 2024-02 column
        expected_values = {
            "Funds for month": Decimal("5500.00"),
            "Overspent in prev month": Decimal("-150.00"),
            "Budgeted for month": Decimal("-4800.00"),
            "To be budgeted for month": Decimal("550.00"),
            "Budgeted in the future": Decimal("-100.00"),
        }

        for row in rows:
            assert row["Amount"] == expected_values[row["Name"]]

    def test_different_months_return_different_values(self, sample_income_df):
        """Different months should return their respective values."""
        _, rows_jan = generate_income_query_tables(sample_income_df, "2024-01")
        _, rows_mar = generate_income_query_tables(sample_income_df, "2024-03")

        # Compare "Funds for month" values
        jan_funds = next(
            r["Amount"] for r in rows_jan if r["Name"] == "Funds for month"
        )
        mar_funds = next(
            r["Amount"] for r in rows_mar if r["Name"] == "Funds for month"
        )

        assert jan_funds == Decimal("5000.00")
        assert mar_funds == Decimal("4800.00")
        assert jan_funds != mar_funds


# Envelope Table Tests


class TestEnvelopeTableNoneMonth:
    """Test behavior when month is None for envelope table."""

    def test_none_month_returns_empty_rows(self, sample_envelope_df):
        """Given None month, envelope table should return empty rows list."""
        types, rows = generate_envelope_query_tables(sample_envelope_df, None)

        assert rows == []

    def test_none_month_preserves_column_schema(self, sample_envelope_df):
        """Column schema should be defined even with None month."""
        types, rows = generate_envelope_query_tables(sample_envelope_df, None)

        assert len(types) == 4


class TestEnvelopeTableColumnSchema:
    """Test envelope table column schema structure."""

    def test_column_names_correct(self, sample_envelope_df):
        """Column schema should have Account, Budgeted, Activity, Available."""
        types, rows = generate_envelope_query_tables(
            sample_envelope_df, "2024-01"
        )

        column_names = [t[0] for t in types]
        expected_columns = ["Account", "Budgeted", "Activity", "Available"]

        assert column_names == expected_columns

    def test_column_order_preserved(self, single_envelope_df):
        """Column order should be consistent."""
        types, _ = generate_envelope_query_tables(single_envelope_df, "2024-06")

        assert types[0][0] == "Account"
        assert types[1][0] == "Budgeted"
        assert types[2][0] == "Activity"
        assert types[3][0] == "Available"


class TestEnvelopeTableRowGeneration:
    """Test envelope table row generation from DataFrame."""

    def test_one_row_per_envelope(self, sample_envelope_df):
        """Each envelope in DataFrame should produce exactly one row."""
        types, rows = generate_envelope_query_tables(
            sample_envelope_df, "2024-01"
        )

        # sample_envelope_df has 3 envelopes
        assert len(rows) == 3

    def test_single_envelope_produces_single_row(self, single_envelope_df):
        """DataFrame with one envelope should produce one row."""
        types, rows = generate_envelope_query_tables(
            single_envelope_df, "2024-06"
        )

        assert len(rows) == 1

    def test_account_names_extracted_from_index(self, sample_envelope_df):
        """Account names should come from DataFrame index."""
        types, rows = generate_envelope_query_tables(
            sample_envelope_df, "2024-01"
        )

        account_names = {row["Account"] for row in rows}
        expected_accounts = {
            "Expenses:Food",
            "Expenses:Transport",
            "Expenses:Entertainment",
        }

        assert account_names == expected_accounts


class TestEnvelopeTableValueExtraction:
    """Test correct extraction of values from DataFrame to table rows."""

    def test_budgeted_values_extracted_correctly(self, single_envelope_df):
        """Budgeted column should extract from (month, 'budgeted')."""
        types, rows = generate_envelope_query_tables(
            single_envelope_df, "2024-06"
        )

        assert rows[0]["Budgeted"] == Decimal("150.00")

    def test_activity_values_extracted_correctly(self, single_envelope_df):
        """Activity column should extract from (month, 'activity')."""
        types, rows = generate_envelope_query_tables(
            single_envelope_df, "2024-06"
        )

        assert rows[0]["Activity"] == Decimal("-125.50")

    def test_available_values_extracted_correctly(self, single_envelope_df):
        """Available column should extract from (month, 'available')."""
        types, rows = generate_envelope_query_tables(
            single_envelope_df, "2024-06"
        )

        assert rows[0]["Available"] == Decimal("24.50")

    def test_all_values_from_correct_month(self, sample_envelope_df):
        """All values should come from the specified month."""
        types, rows = generate_envelope_query_tables(
            sample_envelope_df, "2024-02"
        )

        # Find Food envelope row
        food_row = next(r for r in rows if r["Account"] == "Expenses:Food")

        # These are the 2024-02 values
        assert food_row["Budgeted"] == Decimal("500.00")
        assert food_row["Activity"] == Decimal("-520.00")
        assert food_row["Available"] == Decimal("30.00")

    def test_negative_available_values_preserved(self, sample_envelope_df):
        """Negative available values should be preserved correctly."""
        types, rows = generate_envelope_query_tables(
            sample_envelope_df, "2024-01"
        )

        # Entertainment is overspent in January
        entertainment_row = next(
            r for r in rows if r["Account"] == "Expenses:Entertainment"
        )

        assert entertainment_row["Available"] == Decimal("-20.00")
