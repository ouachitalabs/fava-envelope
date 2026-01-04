# Unit Testing Guide

This guide documents unit test strategies for fava-envelope. Tests should be placed in a `tests/` directory at the project root.

## Test Framework Setup

```bash
# Install test dependencies
uv sync --group test

# Run tests
pytest

# Run with coverage
pytest --cov=fava_envelope --cov-report=html
```

## Test File Organization

```
tests/
├── conftest.py                    # Shared fixtures
├── test_config_parsing.py         # read_extension_config() tests
├── test_budget_calculation.py     # process_budget() tests
├── test_activity_calculation.py   # calc_budget_accconut_activity() tests
├── test_dataframe_building.py     # DataFrame construction tests
├── test_query_tables.py           # Table generation tests
├── test_api_methods.py            # bootstrap(), get_budget_months() tests
├── test_cli.py                    # CLI tests
└── fixtures/
    ├── minimal.beancount          # Minimal test ledger
    └── complex.beancount          # Complex test scenarios
```

## Configuration Parsing Tests

### `read_extension_config()`

```python
# tests/test_config_parsing.py
import pytest
from datetime import date
from fava_envelope import EnvelopeBudget

class TestReadExtensionConfig:

    def test_empty_config(self, mock_extension):
        """Empty config returns empty budgets list."""
        mock_extension.config = {}
        result = mock_extension.read_extension_config()
        assert result.budgets == []

    def test_non_dict_config(self, mock_extension):
        """Non-dict config treated as empty."""
        mock_extension.config = None
        result = mock_extension.read_extension_config()
        assert result.budgets == []

    def test_single_budget_minimal(self, mock_extension):
        """Budget with minimal config uses defaults."""
        mock_extension.config = {
            'budgets': [{'name': 'Test'}]
        }
        result = mock_extension.read_extension_config()
        assert len(result.budgets) == 1
        assert result.budgets[0].name == 'Test'
        assert result.budgets[0].currency == 'USD'

    def test_start_date_parsing(self, mock_extension):
        """Start date parsed from YYYY-MM format."""
        mock_extension.config = {
            'budgets': [{'start date': '2023-06'}]
        }
        result = mock_extension.read_extension_config()
        assert result.budgets[0].start_date == date(2023, 6, 1)

    def test_invalid_date_format(self, mock_extension):
        """Invalid date format raises ValueError."""
        mock_extension.config = {
            'budgets': [{'start date': 'invalid'}]
        }
        with pytest.raises(ValueError):
            mock_extension.read_extension_config()

    def test_budget_accounts_regex(self, mock_extension):
        """Budget accounts compiled as regex patterns."""
        mock_extension.config = {
            'budgets': [{
                'budget accounts': ['Assets:.*', 'Liabilities:Credit.*']
            }]
        }
        result = mock_extension.read_extension_config()
        patterns = result.budgets[0].budget_accounts
        assert len(patterns) == 2
        assert patterns[0].match('Assets:Checking')
        assert patterns[1].match('Liabilities:CreditCard')

    def test_invalid_regex(self, mock_extension):
        """Invalid regex pattern raises re.error."""
        import re
        mock_extension.config = {
            'budgets': [{
                'budget accounts': ['[invalid(']
            }]
        }
        with pytest.raises(re.error):
            mock_extension.read_extension_config()

    def test_mappings_processing(self, mock_extension):
        """Mappings converted to (regex, target) tuples."""
        mock_extension.config = {
            'budgets': [{
                'mappings': [
                    {'from': 'Expenses:Food:.*', 'to': 'Expenses:Food'}
                ]
            }]
        }
        result = mock_extension.read_extension_config()
        mappings = result.budgets[0].mappings
        assert len(mappings) == 1
        pattern, target = mappings[0]
        assert pattern.match('Expenses:Food:Groceries')
        assert target == 'Expenses:Food'

    def test_multiple_budgets(self, mock_extension):
        """Multiple budgets processed independently."""
        mock_extension.config = {
            'budgets': [
                {'name': 'USD', 'currency': 'USD'},
                {'name': 'EUR', 'currency': 'EUR'}
            ]
        }
        result = mock_extension.read_extension_config()
        assert len(result.budgets) == 2
        assert result.budgets[0].currency == 'USD'
        assert result.budgets[1].currency == 'EUR'
```

## Budget Calculation Tests

### `process_budget()`

```python
# tests/test_budget_calculation.py
import pytest
from datetime import date
from decimal import Decimal
from fava_envelope import BudgetConfig

class TestProcessBudget:

    def test_month_generation(self, mock_extension, sample_config):
        """Months generated from start to end date."""
        sample_config = sample_config._replace(
            start_date=date(2023, 1, 1),
            end_date=date(2023, 3, 15)
        )
        result = mock_extension.process_budget(sample_config)
        assert result.months == ['2023-01', '2023-02', '2023-03']

    def test_single_month(self, mock_extension, sample_config):
        """Single month when start and end in same month."""
        sample_config = sample_config._replace(
            start_date=date(2023, 1, 1),
            end_date=date(2023, 1, 15)
        )
        result = mock_extension.process_budget(sample_config)
        assert result.months == ['2023-01']

    def test_year_boundary(self, mock_extension, sample_config):
        """Months correctly span year boundaries."""
        sample_config = sample_config._replace(
            start_date=date(2023, 11, 1),
            end_date=date(2024, 2, 15)
        )
        result = mock_extension.process_budget(sample_config)
        assert '2023-12' in result.months
        assert '2024-01' in result.months

    def test_available_first_month(self, mock_extension_with_data):
        """First month: available = budgeted + activity."""
        result = mock_extension_with_data.budgets[0]
        first_month = result.months[0]
        for _, row in result.envelopes.iterrows():
            expected = row[first_month, 'budgeted'] + row[first_month, 'activity']
            assert row[first_month, 'available'] == expected

    def test_available_rollover_positive(self, mock_extension_with_data):
        """Positive available carries forward to next month."""
        result = mock_extension_with_data.budgets[0]
        # Test requires at least 2 months with positive balance
        pass  # Implementation depends on test data

    def test_available_rollover_negative(self, mock_extension_with_data):
        """Negative available resets (doesn't carry forward)."""
        pass  # Implementation depends on test data

    def test_overspent_first_month(self, mock_extension_with_data):
        """Overspent is 0 for first month."""
        result = mock_extension_with_data.budgets[0]
        first_month = result.months[0]
        assert result.top.loc['Overspent', first_month] == Decimal('0.00')

    def test_budgeted_sum(self, mock_extension_with_data):
        """Budgeted row equals negative sum of envelope budgeted."""
        result = mock_extension_with_data.budgets[0]
        for month in result.months:
            envelope_sum = result.envelopes[month, 'budgeted'].sum()
            assert result.top.loc['Budgeted', month] == Decimal(-1) * envelope_sum
```

## Activity Calculation Tests

### `calc_budget_accconut_activity()`

```python
# tests/test_activity_calculation.py
import pytest
from datetime import date
from decimal import Decimal

class TestCalcBudgetAccountActivity:

    def test_date_filtering_before(self, mock_extension, sample_config, sample_entries):
        """Transactions before start_date excluded."""
        pass

    def test_date_filtering_after(self, mock_extension, sample_config, sample_entries):
        """Transactions after end_date excluded."""
        pass

    def test_budget_account_matching(self, mock_extension, sample_config):
        """Only transactions with budget account postings included."""
        pass

    def test_mapping_application(self, mock_extension, sample_config):
        """Account mappings applied correctly."""
        pass

    def test_income_aggregation(self, mock_extension, sample_config):
        """Income accounts aggregated under 'Income' key."""
        pass

    def test_currency_conversion(self, mock_extension, sample_config):
        """Non-native currency converted using price."""
        pass

    def test_missing_price_skipped(self, mock_extension, sample_config):
        """Postings without price in foreign currency skipped."""
        pass

    def test_budget_account_posting_excluded(self, mock_extension, sample_config):
        """Postings to budget accounts themselves excluded from balances."""
        pass
```

## DataFrame Building Tests

### `build_envelope_df()` and `build_top_df()`

```python
# tests/test_dataframe_building.py
import pytest
import pandas as pd
from decimal import Decimal

class TestBuildEnvelopeDF:

    def test_multiindex_structure(self, mock_extension):
        """DataFrame has MultiIndex columns (Month, col_type)."""
        months = ['2023-01', '2023-02']
        balances = {'Expenses:Food': {(2023, 1): Decimal('100')}}
        df = mock_extension.build_envelope_df(months, balances)
        assert isinstance(df.columns, pd.MultiIndex)
        assert df.columns.names == ['Month', 'col']

    def test_column_types(self, mock_extension):
        """Each month has budgeted, activity, available columns."""
        months = ['2023-01']
        balances = {}
        df = mock_extension.build_envelope_df(months, balances)
        assert ('2023-01', 'budgeted') in df.columns
        assert ('2023-01', 'activity') in df.columns
        assert ('2023-01', 'available') in df.columns

    def test_income_excluded(self, mock_extension):
        """'Income' key not included in envelope DataFrame."""
        months = ['2023-01']
        balances = {
            'Income': {(2023, 1): Decimal('1000')},
            'Expenses:Food': {(2023, 1): Decimal('100')}
        }
        df = mock_extension.build_envelope_df(months, balances)
        assert 'Income' not in df.index
        assert 'Expenses:Food' in df.index

    def test_activity_sign_flip(self, mock_extension):
        """Activity values negated (expenses positive)."""
        months = ['2023-01']
        balances = {'Expenses:Food': {(2023, 1): Decimal('100')}}
        df = mock_extension.build_envelope_df(months, balances)
        assert df.loc['Expenses:Food', ('2023-01', 'activity')] == Decimal('-100')

    def test_fillna_decimal(self, mock_extension):
        """Missing values filled with Decimal(0.00)."""
        months = ['2023-01', '2023-02']
        balances = {'Expenses:Food': {(2023, 1): Decimal('100')}}
        df = mock_extension.build_envelope_df(months, balances)
        assert df.loc['Expenses:Food', ('2023-02', 'activity')] == Decimal('0.00')


class TestBuildTopDF:

    def test_required_rows(self, mock_extension):
        """DataFrame contains required summary rows."""
        # After process_budget, check top df has expected rows
        pass

    def test_starting_balance_query(self, mock_extension_with_ledger):
        """Starting balance calculated from CLOSE query."""
        pass
```

## Query Table Generation Tests

```python
# tests/test_query_tables.py
import pytest
from decimal import Decimal
import pandas as pd

class TestGenerateIncomeQueryTables:

    def test_none_month(self, mock_extension, sample_top_df):
        """None month returns empty rows."""
        types, rows = mock_extension.generate_income_query_tables(sample_top_df, None)
        assert rows == []

    def test_row_count(self, mock_extension, sample_top_df):
        """Returns 5 rows for valid month."""
        types, rows = mock_extension.generate_income_query_tables(sample_top_df, '2023-01')
        assert len(rows) == 5

    def test_row_names(self, mock_extension, sample_top_df):
        """Rows have correct names."""
        types, rows = mock_extension.generate_income_query_tables(sample_top_df, '2023-01')
        names = [r['Name'] for r in rows]
        assert 'Funds for month' in names
        assert 'Overspent in prev month' in names
        assert 'Budgeted for month' in names
        assert 'To be budgeted for month' in names
        assert 'Budgeted in the future' in names


class TestGenerateEnvelopeQueryTables:

    def test_none_month(self, mock_extension, sample_envelope_df):
        """None month returns empty rows."""
        types, rows = mock_extension.generate_envelope_query_tables(sample_envelope_df, None)
        assert rows == []

    def test_column_schema(self, mock_extension, sample_envelope_df):
        """Table types match expected schema."""
        types, rows = mock_extension.generate_envelope_query_tables(sample_envelope_df, '2023-01')
        type_names = [t[0] for t in types]
        assert type_names == ['Account', 'Budgeted', 'Activity', 'Available']

    def test_row_per_envelope(self, mock_extension, sample_envelope_df):
        """One row per envelope in DataFrame."""
        types, rows = mock_extension.generate_envelope_query_tables(sample_envelope_df, '2023-01')
        assert len(rows) == len(sample_envelope_df)
```

## API Method Tests

```python
# tests/test_api_methods.py
import pytest
from fava.helpers import FavaAPIError

class TestBootstrap:

    def test_valid_id(self, mock_extension_with_data):
        """Valid budget ID returns data dict."""
        result = mock_extension_with_data.bootstrap(0, '2023-01')
        assert 'budgets' in result
        assert 'months' in result
        assert 'top' in result
        assert 'envelopes' in result

    def test_invalid_id_negative(self, mock_extension_with_data):
        """Negative ID raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            mock_extension_with_data.bootstrap(-1, '2023-01')

    def test_invalid_id_too_large(self, mock_extension_with_data):
        """ID >= budget count raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            mock_extension_with_data.bootstrap(999, '2023-01')


class TestGetBudgetMonths:

    def test_valid_id(self, mock_extension_with_data):
        """Valid ID returns months list."""
        months = mock_extension_with_data.get_budget_months(0)
        assert isinstance(months, list)
        assert all(isinstance(m, str) for m in months)

    def test_invalid_id(self, mock_extension_with_data):
        """Invalid ID raises FavaAPIError."""
        with pytest.raises(FavaAPIError):
            mock_extension_with_data.get_budget_months(999)
```

## CLI Tests

```python
# tests/test_cli.py
import pytest
from click.testing import CliRunner
from fava_envelope.cli.__main__ import cli

class TestCLI:

    @pytest.fixture
    def runner(self):
        return CliRunner()

    def test_valid_file(self, runner, tmp_path):
        """Valid beancount file processes successfully."""
        test_file = tmp_path / "test.beancount"
        test_file.write_text("2023-01-01 open Assets:Checking\n")
        result = runner.invoke(cli, [str(test_file)])
        assert result.exit_code == 0

    def test_file_not_found(self, runner):
        """Non-existent file shows error."""
        result = runner.invoke(cli, ['/nonexistent/file.beancount'])
        assert result.exit_code != 0

    def test_example_file(self, runner):
        """example.beancount processes without error."""
        result = runner.invoke(cli, ['example.beancount'])
        assert result.exit_code == 0
```

## Shared Fixtures

```python
# tests/conftest.py
import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
import pandas as pd
import re

from fava_envelope import EnvelopeBudget, BudgetConfig, ExtensionConfig

@pytest.fixture
def mock_extension():
    """EnvelopeBudget with mocked ledger."""
    ext = EnvelopeBudget.__new__(EnvelopeBudget)
    ext.ledger = MagicMock()
    ext.ledger.all_entries = []
    ext.ledger.options = {}
    ext.ledger.prices = MagicMock()
    ext.config = {}
    return ext

@pytest.fixture
def sample_config():
    """Basic BudgetConfig for testing."""
    return BudgetConfig(
        name='Test',
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
        budget_accounts=[re.compile('Assets:Checking')],
        mappings=[],
        income_accounts='',
        currency='USD'
    )

@pytest.fixture
def sample_top_df():
    """Sample top DataFrame for table generation tests."""
    months = ['2023-01', '2023-02']
    df = pd.DataFrame(columns=months)
    df.loc['Avail Income'] = [Decimal('1000'), Decimal('1200')]
    df.loc['Overspent'] = [Decimal('0'), Decimal('-50')]
    df.loc['Budgeted'] = [Decimal('-500'), Decimal('-600')]
    df.loc['To Be Budgeted'] = [Decimal('500'), Decimal('550')]
    df.loc['Budgeted Future'] = [Decimal('0'), Decimal('0')]
    return df

@pytest.fixture
def sample_envelope_df():
    """Sample envelope DataFrame for table generation tests."""
    months = ['2023-01', '2023-02']
    column_index = pd.MultiIndex.from_product(
        [months, ['budgeted', 'activity', 'available']],
        names=['Month', 'col']
    )
    df = pd.DataFrame(columns=column_index)
    df.loc['Expenses:Food'] = [
        Decimal('200'), Decimal('-150'), Decimal('50'),
        Decimal('200'), Decimal('-180'), Decimal('70')
    ]
    df.loc['Expenses:Transport'] = [
        Decimal('100'), Decimal('-80'), Decimal('20'),
        Decimal('100'), Decimal('-90'), Decimal('30')
    ]
    return df

@pytest.fixture
def mock_extension_with_data(mock_extension, sample_config):
    """Extension with processed budget data."""
    mock_extension.config = {
        'budgets': [{
            'name': 'Test',
            'currency': 'USD',
            'start date': '2023-01',
            'budget accounts': ['Assets:Checking']
        }]
    }
    mock_extension.extension_config = mock_extension.read_extension_config()
    # Add mock budget context
    mock_extension.budgets = []
    # Would need actual ledger data for full test
    return mock_extension
```

## Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=fava_envelope --cov-report=html

# Specific test file
pytest tests/test_config_parsing.py

# Specific test
pytest tests/test_config_parsing.py::TestReadExtensionConfig::test_empty_config

# Verbose output
pytest -v

# Stop on first failure
pytest -x
```
