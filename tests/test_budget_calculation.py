"""Tests for fava-envelope budget calculation logic."""

from __future__ import annotations

import datetime
from decimal import Decimal

import pandas as pd

# --- Helper functions extracted from EnvelopeBudget for testing ---


def generate_months(start_date: datetime.date, end_date: datetime.date) -> list[str]:
    """Generate list of month strings from start_date to end_date.

    This replicates the month generation logic from EnvelopeBudget.process_budget().
    """
    months = []
    cur = start_date
    while cur < end_date:
        months.append(f"{cur.year}-{str(cur.month).zfill(2)}")
        month = cur.month - 1 + 1
        year = cur.year + month // 12
        month = month % 12 + 1
        cur = datetime.date(year, month, 1)
    return months


def calculate_available(
    envelope_df: pd.DataFrame,
    months: list[str],
) -> pd.DataFrame:
    """Calculate available amounts for each envelope across months.

    Replicates the available calculation logic from EnvelopeBudget.
    """
    for index, row in envelope_df.iterrows():
        for index2, month in enumerate(months):
            if index2 == 0:
                budgeted = row[month, "budgeted"]
                activity = row[month, "activity"]
                row[month, "available"] = budgeted + activity
            else:
                prev_available = row[months[index2 - 1], "available"]
                if prev_available > 0:
                    row[month, "available"] = (
                        prev_available + row[month, "budgeted"] + row[month, "activity"]
                    )
                else:
                    row[month, "available"] = (
                        row[month, "budgeted"] + row[month, "activity"]
                    )
    return envelope_df


def calculate_overspent(
    top_df: pd.DataFrame,
    envelope_df: pd.DataFrame,
    months: list[str],
) -> pd.DataFrame:
    """Calculate overspent row in top_df based on envelope availables.

    Replicates the overspent calculation logic from EnvelopeBudget.
    """
    for index, month in enumerate(months):
        if index == 0:
            top_df.loc["Overspent", month] = Decimal(0.00)
        else:
            overspent = Decimal(0.00)
            for index2, row in envelope_df.iterrows():
                if row[months[index - 1], "available"] < Decimal(0.00):
                    overspent += Decimal(row[months[index - 1], "available"])
            top_df.loc["Overspent", month] = overspent
    return top_df


def calculate_budgeted_row(
    top_df: pd.DataFrame,
    envelope_df: pd.DataFrame,
    months: list[str],
) -> pd.DataFrame:
    """Calculate Budgeted row as negative sum of envelope budgeted.

    This replicates the budgeted calculation logic from EnvelopeBudget.process_budget().
    """
    for month in months:
        budgeted_sum = envelope_df[month, "budgeted"].sum()
        top_df.loc["Budgeted", month] = Decimal(-1 * budgeted_sum)
    return top_df


# --- Test fixtures ---


def create_envelope_df(months: list[str]) -> pd.DataFrame:
    """Create an empty envelope DataFrame with proper MultiIndex columns."""
    column_index = pd.MultiIndex.from_product(
        [months, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )
    df = pd.DataFrame(columns=column_index)
    df.index.name = "Envelopes"
    return df


def create_top_df(months: list[str]) -> pd.DataFrame:
    """Create a top DataFrame for income/budget summary."""
    df = pd.DataFrame(columns=months)
    return df


# --- Tests for month list generation ---


class TestMonthGeneration:
    """Tests for month list generation from start_date to end_date."""

    def test_generates_months_from_start_to_end(self):
        """Month list includes all months from start up to (not including) end."""
        start = datetime.date(2024, 1, 1)
        end = datetime.date(2024, 4, 1)

        months = generate_months(start, end)

        assert months == ["2024-01", "2024-02", "2024-03"]

    def test_single_month_when_end_is_start_of_next_month(self):
        """When end is first day of month after start, should return single month."""
        start = datetime.date(2024, 3, 1)
        end = datetime.date(2024, 4, 1)

        months = generate_months(start, end)

        assert months == ["2024-03"]

    def test_empty_when_start_equals_end(self):
        """When start equals end, should return empty list."""
        start = datetime.date(2024, 3, 1)
        end = datetime.date(2024, 3, 1)

        months = generate_months(start, end)

        assert months == []

    def test_months_span_year_boundary(self):
        """Months should correctly span from December to January."""
        start = datetime.date(2023, 11, 1)
        end = datetime.date(2024, 3, 1)

        months = generate_months(start, end)

        assert months == ["2023-11", "2023-12", "2024-01", "2024-02"]

    def test_months_span_multiple_years(self):
        """Month generation should work across multiple year boundaries."""
        start = datetime.date(2022, 12, 1)
        end = datetime.date(2024, 2, 1)

        months = generate_months(start, end)

        assert len(months) == 14
        assert months[0] == "2022-12"
        assert months[1] == "2023-01"
        assert months[-1] == "2024-01"

    def test_month_format_zero_padded(self):
        """Month numbers should be zero-padded to two digits."""
        start = datetime.date(2024, 1, 1)
        end = datetime.date(2024, 12, 1)

        months = generate_months(start, end)

        assert months[0] == "2024-01"
        assert months[8] == "2024-09"
        assert months[9] == "2024-10"


# --- Tests for available calculation ---


class TestAvailableCalculation:
    """Tests for envelope available amount calculation."""

    def test_first_month_available_equals_budgeted_plus_activity(self):
        """First month available = budgeted + activity."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)

        # Add an envelope with budgeted=100 and activity=-30 (spent 30)
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-30")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        # Available = 100 + (-30) = 70
        assert result.loc["Groceries", ("2024-01", "available")] == Decimal("70")

    def test_positive_available_carries_to_next_month(self):
        """Positive available from previous month should roll over to next month."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)

        # Month 1: budgeted=100, activity=-30 -> available=70
        # Month 2: budgeted=50, activity=-20 -> available should be 70+50-20=100
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-30")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("50")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("-20")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        assert result.loc["Groceries", ("2024-01", "available")] == Decimal("70")
        assert result.loc["Groceries", ("2024-02", "available")] == Decimal("100")

    def test_negative_available_does_not_carry_forward(self):
        """Negative available should NOT roll over - resets each month."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)

        # Month 1: budgeted=50, activity=-100 -> available=-50 (overspent)
        # Month 2: budgeted=100, activity=-30 -> available=70 (not -50+100-30=20)
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("50")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-100")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("-30")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        assert result.loc["Groceries", ("2024-01", "available")] == Decimal("-50")
        assert result.loc["Groceries", ("2024-02", "available")] == Decimal("70")

    def test_zero_available_does_not_carry_forward(self):
        """Zero available should NOT roll over (treated same as negative)."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)

        # Month 1: budgeted=50, activity=-50 -> available=0
        # Month 2: budgeted=100, activity=-30 -> available should be 100-30=70
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("50")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-50")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("-30")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        assert result.loc["Groceries", ("2024-01", "available")] == Decimal("0")
        assert result.loc["Groceries", ("2024-02", "available")] == Decimal("70")

    def test_multiple_envelopes_calculated_independently(self):
        """Each envelope's available should be calculated independently."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)

        # Groceries: positive rollover
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-30")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("-50")

        # Rent: negative (no rollover)
        envelope_df.loc["Rent", ("2024-01", "budgeted")] = Decimal("500")
        envelope_df.loc["Rent", ("2024-01", "activity")] = Decimal("-600")
        envelope_df.loc["Rent", ("2024-02", "budgeted")] = Decimal("600")
        envelope_df.loc["Rent", ("2024-02", "activity")] = Decimal("-600")

        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        # Groceries: Jan=70, Feb=70+100-50=120
        assert result.loc["Groceries", ("2024-01", "available")] == Decimal("70")
        assert result.loc["Groceries", ("2024-02", "available")] == Decimal("120")

        # Rent: Jan=-100 (overspent), Feb=600-600=0 (no rollover of negative)
        assert result.loc["Rent", ("2024-01", "available")] == Decimal("-100")
        assert result.loc["Rent", ("2024-02", "available")] == Decimal("0")


# --- Tests for overspent calculation ---


class TestOverspentCalculation:
    """Tests for overspent row calculation in top dataframe."""

    def test_overspent_is_zero_for_first_month(self):
        """Overspent row should always be 0 for the first month."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        # Even with negative available, first month overspent is 0
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("50")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-100")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("-50")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_overspent(top_df, envelope_df, months)

        assert result.loc["Overspent", "2024-01"] == Decimal("0")

    def test_overspent_tracks_previous_month_negative_availables(self):
        """Overspent should sum all negative availables from previous month."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        # Envelope with -50 available in Jan
        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("50")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-100")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("-50")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "activity")] = Decimal("0")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_overspent(top_df, envelope_df, months)

        # Feb overspent should reflect Jan's -50
        assert result.loc["Overspent", "2024-02"] == Decimal("-50")

    def test_overspent_sums_multiple_negative_envelopes(self):
        """Overspent should sum negative availables from ALL envelopes."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        # Two envelopes both overspent
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("-50")
        envelope_df.loc["Rent", ("2024-01", "available")] = Decimal("-100")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df.loc["Rent", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_overspent(top_df, envelope_df, months)

        # Feb overspent = -50 + -100 = -150
        assert result.loc["Overspent", "2024-02"] == Decimal("-150")

    def test_overspent_ignores_positive_availables(self):
        """Overspent should only sum negative availables, ignoring positive ones."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        # One positive, one negative
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("100")
        envelope_df.loc["Rent", ("2024-01", "available")] = Decimal("-50")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df.loc["Rent", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_overspent(top_df, envelope_df, months)

        # Only the -50 should be counted
        assert result.loc["Overspent", "2024-02"] == Decimal("-50")

    def test_overspent_zero_when_no_negative_availables(self):
        """Overspent should be 0 when no envelopes are negative."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("100")
        envelope_df.loc["Rent", ("2024-01", "available")] = Decimal("50")
        envelope_df.loc["Groceries", ("2024-02", "available")] = Decimal("0")
        envelope_df.loc["Rent", ("2024-02", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_overspent(top_df, envelope_df, months)

        assert result.loc["Overspent", "2024-02"] == Decimal("0")


# --- Tests for budgeted row calculation ---


class TestBudgetedRowCalculation:
    """Tests for Budgeted row calculation in top dataframe."""

    def test_budgeted_row_equals_negative_sum_of_envelope_budgeted(self):
        """Budgeted row = -1 * sum of all envelope budgeted amounts."""
        months = ["2024-01"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("100")
        envelope_df.loc["Rent", ("2024-01", "budgeted")] = Decimal("500")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_budgeted_row(top_df, envelope_df, months)

        # Budgeted = -1 * (100 + 500) = -600
        assert result.loc["Budgeted", "2024-01"] == Decimal("-600")

    def test_budgeted_row_per_month(self):
        """Budgeted row should be calculated independently for each month."""
        months = ["2024-01", "2024-02"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("100")
        envelope_df.loc["Groceries", ("2024-02", "budgeted")] = Decimal("150")
        envelope_df.loc["Rent", ("2024-01", "budgeted")] = Decimal("500")
        envelope_df.loc["Rent", ("2024-02", "budgeted")] = Decimal("500")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_budgeted_row(top_df, envelope_df, months)

        assert result.loc["Budgeted", "2024-01"] == Decimal("-600")
        assert result.loc["Budgeted", "2024-02"] == Decimal("-650")

    def test_budgeted_row_zero_when_no_budgeted(self):
        """Budgeted row should be 0 when no envelopes have budgeted amounts."""
        months = ["2024-01"]
        envelope_df = create_envelope_df(months)
        top_df = create_top_df(months)

        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_budgeted_row(top_df, envelope_df, months)

        assert result.loc["Budgeted", "2024-01"] == Decimal("0")


# --- Integration tests for envelope budget scenarios ---


class TestEnvelopeBudgetScenarios:
    """Integration tests for complete envelope budget scenarios."""

    def test_envelope_with_budgeted_and_spent_has_correct_available(self):
        """Envelope with X budgeted and Y spent should have X-Y available."""
        months = ["2024-01"]
        envelope_df = create_envelope_df(months)

        envelope_df.loc["Groceries", ("2024-01", "budgeted")] = Decimal("200")
        envelope_df.loc["Groceries", ("2024-01", "activity")] = Decimal("-75")
        envelope_df.loc["Groceries", ("2024-01", "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        assert result.loc["Groceries", ("2024-01", "available")] == Decimal("125")

    def test_savings_accumulates_over_time(self):
        """Envelope with consistent underspending should accumulate savings."""
        months = ["2024-01", "2024-02", "2024-03"]
        envelope_df = create_envelope_df(months)

        # Save 50 each month (budget 100, spend 50)
        for month in months:
            envelope_df.loc["Savings", (month, "budgeted")] = Decimal("100")
            envelope_df.loc["Savings", (month, "activity")] = Decimal("-50")
            envelope_df.loc["Savings", (month, "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        # Jan: 100-50=50, Feb: 50+100-50=100, Mar: 100+100-50=150
        assert result.loc["Savings", ("2024-01", "available")] == Decimal("50")
        assert result.loc["Savings", ("2024-02", "available")] == Decimal("100")
        assert result.loc["Savings", ("2024-03", "available")] == Decimal("150")

    def test_overspending_resets_each_month(self):
        """Chronic overspending should not accumulate negative balance."""
        months = ["2024-01", "2024-02", "2024-03"]
        envelope_df = create_envelope_df(months)

        # Overspend 50 each month (budget 100, spend 150)
        for month in months:
            envelope_df.loc["DiningOut", (month, "budgeted")] = Decimal("100")
            envelope_df.loc["DiningOut", (month, "activity")] = Decimal("-150")
            envelope_df.loc["DiningOut", (month, "available")] = Decimal("0")
        envelope_df = envelope_df.fillna(Decimal("0"))

        result = calculate_available(envelope_df, months)

        # Each month resets to budgeted + activity = -50
        assert result.loc["DiningOut", ("2024-01", "available")] == Decimal("-50")
        assert result.loc["DiningOut", ("2024-02", "available")] == Decimal("-50")
        assert result.loc["DiningOut", ("2024-03", "available")] == Decimal("-50")
