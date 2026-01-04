"""Tests for fava-envelope configuration parsing."""

import datetime
import re
from unittest.mock import MagicMock

import pytest

from fava_envelope import EnvelopeBudget, ExtensionConfig


@pytest.fixture
def mock_extension():
    """Create a mock EnvelopeBudget instance for testing config parsing."""
    ext = MagicMock(spec=EnvelopeBudget)
    ext.read_extension_config = EnvelopeBudget.read_extension_config.__get__(
        ext, EnvelopeBudget
    )
    return ext


class TestEmptyConfig:
    """Tests for empty or missing configuration."""

    def test_empty_config_returns_empty_budgets_list(self, mock_extension):
        """Given an empty config dict, expect an empty budgets list."""
        mock_extension.config = {}

        result = mock_extension.read_extension_config()

        assert isinstance(result, ExtensionConfig)
        assert result.budgets == []

    def test_none_config_treated_as_empty(self, mock_extension):
        """Given None config, expect an empty budgets list."""
        mock_extension.config = None

        result = mock_extension.read_extension_config()

        assert result.budgets == []

    def test_string_config_treated_as_empty(self, mock_extension):
        """Given a non-dict config (string), expect an empty budgets list."""
        mock_extension.config = "invalid config"

        result = mock_extension.read_extension_config()

        assert result.budgets == []

    def test_list_config_treated_as_empty(self, mock_extension):
        """Given a non-dict config (list), expect an empty budgets list."""
        mock_extension.config = ["item1", "item2"]

        result = mock_extension.read_extension_config()

        assert result.budgets == []


class TestSingleBudgetMinimalConfig:
    """Tests for single budget with minimal configuration."""

    def test_minimal_budget_uses_default_currency(self, mock_extension):
        """Given a budget without currency, expect USD as default."""
        mock_extension.config = {"budgets": [{"name": "Test Budget"}]}

        result = mock_extension.read_extension_config()

        assert len(result.budgets) == 1
        assert result.budgets[0].currency == "USD"

    def test_minimal_budget_uses_default_budget_accounts(self, mock_extension):
        """Given a budget without budget accounts, expect Assets:* pattern."""
        mock_extension.config = {"budgets": [{"name": "Test Budget"}]}

        result = mock_extension.read_extension_config()

        assert len(result.budgets[0].budget_accounts) == 1
        # Verify the default pattern matches expected accounts
        pattern = result.budgets[0].budget_accounts[0]
        assert pattern.match("Assets:Checking")
        assert pattern.match("Assets:Savings")

    def test_minimal_budget_uses_default_start_date(self, mock_extension):
        """Given a budget without start date, expect 2000-01 as default."""
        mock_extension.config = {"budgets": [{"name": "Test Budget"}]}

        result = mock_extension.read_extension_config()

        assert result.budgets[0].start_date == datetime.date(2000, 1, 1)

    def test_minimal_budget_has_empty_name_when_not_specified(
        self, mock_extension
    ):
        """Given a budget without name, expect empty string."""
        mock_extension.config = {"budgets": [{}]}

        result = mock_extension.read_extension_config()

        assert result.budgets[0].name == ""

    def test_minimal_budget_has_empty_income_accounts(self, mock_extension):
        """Given a budget without inc account, expect empty string."""
        mock_extension.config = {"budgets": [{"name": "Test"}]}

        result = mock_extension.read_extension_config()

        assert result.budgets[0].income_accounts == ""

    def test_minimal_budget_has_empty_mappings(self, mock_extension):
        """Given a budget without mappings, expect empty list."""
        mock_extension.config = {"budgets": [{"name": "Test"}]}

        result = mock_extension.read_extension_config()

        assert result.budgets[0].mappings == []


class TestStartDateParsing:
    """Tests for start date parsing from YYYY-MM format."""

    def test_valid_start_date_parsed_correctly(self, mock_extension):
        """Given a valid YYYY-MM date, expect correct date object."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "2023-06"}]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].start_date == datetime.date(2023, 6, 1)

    def test_start_date_january(self, mock_extension):
        """Given January date, expect correct parsing."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "2024-01"}]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].start_date == datetime.date(2024, 1, 1)

    def test_start_date_december(self, mock_extension):
        """Given December date, expect correct parsing."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "2024-12"}]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].start_date == datetime.date(2024, 12, 1)

    def test_invalid_date_format_raises_value_error(self, mock_extension):
        """Given invalid date format, expect ValueError."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "06-2023"}]
        }

        with pytest.raises(ValueError):
            mock_extension.read_extension_config()

    def test_invalid_date_format_full_date_raises_error(self, mock_extension):
        """Given full date format YYYY-MM-DD, expect ValueError."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "2023-06-15"}]
        }

        with pytest.raises(ValueError):
            mock_extension.read_extension_config()

    def test_invalid_date_format_text_raises_error(self, mock_extension):
        """Given text date format, expect ValueError."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "June 2023"}]
        }

        with pytest.raises(ValueError):
            mock_extension.read_extension_config()

    def test_invalid_month_raises_error(self, mock_extension):
        """Given invalid month number, expect ValueError."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "start date": "2023-13"}]
        }

        with pytest.raises(ValueError):
            mock_extension.read_extension_config()


class TestBudgetAccountsRegex:
    """Tests for budget accounts compiled as regex patterns."""

    def test_budget_accounts_compiled_as_regex(self, mock_extension):
        """Given budget accounts, expect compiled regex patterns."""
        mock_extension.config = {
            "budgets": [
                {"name": "Test", "budget accounts": ["Assets:Checking"]}
            ]
        }

        result = mock_extension.read_extension_config()

        pattern = result.budgets[0].budget_accounts[0]
        assert isinstance(pattern, re.Pattern)

    def test_budget_accounts_regex_matches_exact(self, mock_extension):
        """Given exact account pattern, expect exact match."""
        mock_extension.config = {
            "budgets": [
                {"name": "Test", "budget accounts": ["Assets:Checking"]}
            ]
        }

        result = mock_extension.read_extension_config()

        pattern = result.budgets[0].budget_accounts[0]
        assert pattern.match("Assets:Checking")
        assert not pattern.match("Assets:Savings")

    def test_budget_accounts_wildcard_pattern(self, mock_extension):
        """Given wildcard pattern, expect matching accounts."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "budget accounts": ["Assets:.*"]}]
        }

        result = mock_extension.read_extension_config()

        pattern = result.budgets[0].budget_accounts[0]
        assert pattern.match("Assets:Checking")
        assert pattern.match("Assets:Savings")
        assert pattern.match("Assets:Cash")
        assert not pattern.match("Liabilities:CreditCard")

    def test_multiple_budget_accounts(self, mock_extension):
        """Given multiple budget account patterns, expect all compiled."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Test",
                    "budget accounts": [
                        "Assets:Checking",
                        "Assets:Savings",
                        "Liabilities:.*",
                    ],
                }
            ]
        }

        result = mock_extension.read_extension_config()

        assert len(result.budgets[0].budget_accounts) == 3
        assert all(
            isinstance(p, re.Pattern)
            for p in result.budgets[0].budget_accounts
        )

    def test_invalid_regex_raises_error(self, mock_extension):
        """Given invalid regex pattern, expect re.error."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "budget accounts": ["Assets:[invalid"]}]
        }

        with pytest.raises(re.error):
            mock_extension.read_extension_config()

    def test_invalid_regex_unclosed_group_raises_error(self, mock_extension):
        """Given unclosed regex group, expect re.error."""
        mock_extension.config = {
            "budgets": [{"name": "Test", "budget accounts": ["Assets:(test"]}]
        }

        with pytest.raises(re.error):
            mock_extension.read_extension_config()


class TestMappings:
    """Tests for mappings processed as (regex, target) pairs."""

    def test_single_mapping_processed(self, mock_extension):
        """Given a single mapping, expect (regex, target) tuple."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Test",
                    "mappings": [
                        {"from": "Expenses:Food:.*", "to": "Expenses:Food"}
                    ],
                }
            ]
        }

        result = mock_extension.read_extension_config()

        mappings = result.budgets[0].mappings
        assert len(mappings) == 1
        assert isinstance(mappings[0], tuple)
        assert len(mappings[0]) == 2

    def test_mapping_from_is_compiled_regex(self, mock_extension):
        """Given a mapping, expect 'from' compiled as regex."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Test",
                    "mappings": [
                        {"from": "Expenses:Food:.*", "to": "Expenses:Food"}
                    ],
                }
            ]
        }

        result = mock_extension.read_extension_config()

        from_pattern = result.budgets[0].mappings[0][0]
        assert isinstance(from_pattern, re.Pattern)
        assert from_pattern.match("Expenses:Food:Groceries")
        assert from_pattern.match("Expenses:Food:Restaurants")

    def test_mapping_to_is_string_target(self, mock_extension):
        """Given a mapping, expect 'to' as string target."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Test",
                    "mappings": [
                        {"from": "Expenses:Food:.*", "to": "Expenses:Food"}
                    ],
                }
            ]
        }

        result = mock_extension.read_extension_config()

        to_target = result.budgets[0].mappings[0][1]
        assert to_target == "Expenses:Food"

    def test_multiple_mappings(self, mock_extension):
        """Given multiple mappings, expect all processed."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Test",
                    "mappings": [
                        {"from": "Expenses:Food:.*", "to": "Expenses:Food"},
                        {
                            "from": "Expenses:Transport:.*",
                            "to": "Expenses:Transport",
                        },
                        {
                            "from": "Expenses:Entertainment:.*",
                            "to": "Expenses:Fun",
                        },
                    ],
                }
            ]
        }

        result = mock_extension.read_extension_config()

        mappings = result.budgets[0].mappings
        assert len(mappings) == 3
        assert mappings[0][1] == "Expenses:Food"
        assert mappings[1][1] == "Expenses:Transport"
        assert mappings[2][1] == "Expenses:Fun"

    def test_invalid_mapping_regex_raises_error(self, mock_extension):
        """Given invalid regex in mapping 'from', expect re.error."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Test",
                    "mappings": [{"from": "Expenses:[invalid", "to": "Target"}],
                }
            ]
        }

        with pytest.raises(re.error):
            mock_extension.read_extension_config()


class TestMultipleBudgets:
    """Tests for multiple budgets handled independently."""

    def test_multiple_budgets_parsed(self, mock_extension):
        """Given multiple budgets, expect all parsed."""
        mock_extension.config = {
            "budgets": [
                {"name": "Personal", "currency": "USD"},
                {"name": "Business", "currency": "EUR"},
            ]
        }

        result = mock_extension.read_extension_config()

        assert len(result.budgets) == 2

    def test_multiple_budgets_independent_names(self, mock_extension):
        """Given multiple budgets, expect independent names."""
        mock_extension.config = {
            "budgets": [
                {"name": "Personal"},
                {"name": "Business"},
                {"name": "Savings"},
            ]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].name == "Personal"
        assert result.budgets[1].name == "Business"
        assert result.budgets[2].name == "Savings"

    def test_multiple_budgets_independent_currencies(self, mock_extension):
        """Given multiple budgets with different currencies, expect each preserved."""
        mock_extension.config = {
            "budgets": [
                {"name": "US Budget", "currency": "USD"},
                {"name": "EU Budget", "currency": "EUR"},
                {"name": "UK Budget", "currency": "GBP"},
            ]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].currency == "USD"
        assert result.budgets[1].currency == "EUR"
        assert result.budgets[2].currency == "GBP"

    def test_multiple_budgets_independent_start_dates(self, mock_extension):
        """Given multiple budgets with different start dates, expect each preserved."""
        mock_extension.config = {
            "budgets": [
                {"name": "Budget 1", "start date": "2020-01"},
                {"name": "Budget 2", "start date": "2022-06"},
            ]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].start_date == datetime.date(2020, 1, 1)
        assert result.budgets[1].start_date == datetime.date(2022, 6, 1)

    def test_multiple_budgets_independent_budget_accounts(self, mock_extension):
        """Given budgets with different budget accounts, expect each preserved."""
        mock_extension.config = {
            "budgets": [
                {"name": "Budget 1", "budget accounts": ["Assets:Personal:.*"]},
                {"name": "Budget 2", "budget accounts": ["Assets:Business:.*"]},
            ]
        }

        result = mock_extension.read_extension_config()

        assert result.budgets[0].budget_accounts[0].match("Assets:Personal:Checking")
        assert not result.budgets[0].budget_accounts[0].match(
            "Assets:Business:Checking"
        )
        assert result.budgets[1].budget_accounts[0].match("Assets:Business:Checking")
        assert not result.budgets[1].budget_accounts[0].match(
            "Assets:Personal:Checking"
        )


class TestDefaultValues:
    """Tests for default values applied correctly."""

    def test_defaults_applied_for_missing_fields(self, mock_extension):
        """Given minimal budget, verify all defaults applied."""
        mock_extension.config = {"budgets": [{}]}

        result = mock_extension.read_extension_config()

        budget = result.budgets[0]
        assert budget.name == ""
        assert budget.currency == "USD"
        assert budget.start_date == datetime.date(2000, 1, 1)
        assert budget.income_accounts == ""
        assert budget.mappings == []
        assert len(budget.budget_accounts) == 1

    def test_explicit_values_override_defaults(self, mock_extension):
        """Given explicit config values, verify they override defaults."""
        mock_extension.config = {
            "budgets": [
                {
                    "name": "Custom Budget",
                    "currency": "EUR",
                    "start date": "2023-01",
                    "budget accounts": ["Assets:EUR:.*"],
                    "inc account": "Income:Salary",
                    "mappings": [
                        {"from": "Expenses:.*", "to": "Expenses:General"}
                    ],
                }
            ]
        }

        result = mock_extension.read_extension_config()

        budget = result.budgets[0]
        assert budget.name == "Custom Budget"
        assert budget.currency == "EUR"
        assert budget.start_date == datetime.date(2023, 1, 1)
        assert budget.income_accounts == "Income:Salary"
        assert len(budget.mappings) == 1
        assert budget.budget_accounts[0].match("Assets:EUR:Checking")

    def test_end_date_is_today(self, mock_extension):
        """Given any budget config, expect end_date to be today."""
        mock_extension.config = {"budgets": [{"name": "Test"}]}

        result = mock_extension.read_extension_config()

        today = datetime.date.today()
        assert result.budgets[0].end_date == today
