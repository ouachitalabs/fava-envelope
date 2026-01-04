# Mock Data and Test Fixtures Guide

This guide provides templates and examples for creating test data for fava-envelope testing.

## Minimal Beancount Files

### Bare Minimum (Single Transaction)

```beancount
; tests/fixtures/minimal.beancount
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

2023-01-15 * "Test Transaction"
    Expenses:Food       50.00 USD
    Assets:Checking    -50.00 USD
```

### Multiple Categories

```beancount
; tests/fixtures/multi_category.beancount
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food
2023-01-01 open Expenses:Transport
2023-01-01 open Expenses:Entertainment
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

2023-01-01 custom "envelope" "allocate" "Expenses:Food" 200.00
2023-01-01 custom "envelope" "allocate" "Expenses:Transport" 100.00
2023-01-01 custom "envelope" "allocate" "Expenses:Entertainment" 50.00

2023-01-05 * "Salary"
    Assets:Checking    3000.00 USD
    Income:Salary     -3000.00 USD

2023-01-10 * "Groceries"
    Expenses:Food       75.00 USD
    Assets:Checking    -75.00 USD

2023-01-12 * "Bus Pass"
    Expenses:Transport  50.00 USD
    Assets:Checking    -50.00 USD

2023-01-15 * "Movie"
    Expenses:Entertainment  25.00 USD
    Assets:Checking        -25.00 USD
```

### Multi-Month with Rollover

```beancount
; tests/fixtures/rollover.beancount
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

2023-01-01 custom "envelope" "allocate" "Expenses:Food" 200.00

; January - Under budget (50 leftover)
2023-01-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD

2023-01-15 * "Groceries"
    Expenses:Food       150.00 USD
    Assets:Checking    -150.00 USD

; February - Over budget
2023-02-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD

2023-02-15 * "Fancy Dinner"
    Expenses:Food       300.00 USD
    Assets:Checking    -300.00 USD

; March - Normal spending
2023-03-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD

2023-03-15 * "Groceries"
    Expenses:Food       180.00 USD
    Assets:Checking    -180.00 USD
```

### Account Mapping

```beancount
; tests/fixtures/mapping.beancount
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food:Groceries
2023-01-01 open Expenses:Food:Restaurant
2023-01-01 open Expenses:Food:Coffee
2023-01-01 open Expenses:Transport:Gas
2023-01-01 open Expenses:Transport:Parking
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': [
            {'from': 'Expenses:Food:.*', 'to': 'Expenses:Food'},
            {'from': 'Expenses:Transport:.*', 'to': 'Expenses:Transport'}
        ]
    }]
}"

2023-01-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD

2023-01-10 * "Groceries"
    Expenses:Food:Groceries  50.00 USD
    Assets:Checking         -50.00 USD

2023-01-12 * "Lunch"
    Expenses:Food:Restaurant  20.00 USD
    Assets:Checking          -20.00 USD

2023-01-14 * "Coffee"
    Expenses:Food:Coffee   5.00 USD
    Assets:Checking       -5.00 USD

2023-01-16 * "Gas"
    Expenses:Transport:Gas  40.00 USD
    Assets:Checking        -40.00 USD

2023-01-18 * "Parking"
    Expenses:Transport:Parking  10.00 USD
    Assets:Checking            -10.00 USD
```

### Multi-Currency

```beancount
; tests/fixtures/multi_currency.beancount
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Travel
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

2023-01-01 price EUR 1.10 USD
2023-01-01 price GBP 1.25 USD

2023-01-05 * "Salary"
    Assets:Checking    3000.00 USD
    Income:Salary     -3000.00 USD

2023-01-15 * "Hotel in Paris"
    Expenses:Travel     200.00 EUR @ 1.10 USD
    Assets:Checking    -220.00 USD

2023-01-20 * "Dinner in London"
    Expenses:Travel     50.00 GBP @ 1.25 USD
    Assets:Checking    -62.50 USD
```

### Multiple Budgets

```beancount
; tests/fixtures/multi_budget.beancount
option "operating_currency" "USD"

2023-01-01 open Assets:US:Checking
2023-01-01 open Assets:EU:Checking
2023-01-01 open Expenses:US:Food
2023-01-01 open Expenses:EU:Food
2023-01-01 open Income:US:Salary
2023-01-01 open Income:EU:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [
        {
            'name': 'US Budget',
            'currency': 'USD',
            'start date': '2023-01',
            'budget accounts': ['Assets:US:Checking'],
            'mappings': []
        },
        {
            'name': 'EU Budget',
            'currency': 'EUR',
            'start date': '2023-01',
            'budget accounts': ['Assets:EU:Checking'],
            'mappings': []
        }
    ]
}"

2023-01-05 * "US Salary"
    Assets:US:Checking    3000.00 USD
    Income:US:Salary     -3000.00 USD

2023-01-10 * "US Groceries"
    Expenses:US:Food       100.00 USD
    Assets:US:Checking    -100.00 USD

2023-01-05 * "EU Salary"
    Assets:EU:Checking    2500.00 EUR
    Income:EU:Salary     -2500.00 EUR

2023-01-10 * "EU Groceries"
    Expenses:EU:Food       80.00 EUR
    Assets:EU:Checking    -80.00 EUR
```

## Python Mock Objects

### Mock Ledger

```python
# tests/fixtures/mock_ledger.py
from unittest.mock import MagicMock
from datetime import date
from decimal import Decimal
from beancount.core import data, amount

def create_mock_ledger(entries=None, options=None):
    """Create a mock Fava ledger."""
    ledger = MagicMock()
    ledger.all_entries = entries or []
    ledger.options = options or {'operating_currency': ['USD']}
    ledger.prices = MagicMock()
    return ledger

def create_transaction(
    date_str: str,
    payee: str,
    narration: str,
    postings: list[tuple[str, str, str]]  # [(account, amount, currency), ...]
) -> data.Transaction:
    """Create a beancount Transaction."""
    tx_date = date.fromisoformat(date_str)
    tx_postings = []

    for account, amt, currency in postings:
        units = amount.Amount(Decimal(amt), currency)
        posting = data.Posting(account, units, None, None, None, None)
        tx_postings.append(posting)

    return data.Transaction(
        meta={'filename': 'test.beancount', 'lineno': 1},
        date=tx_date,
        flag='*',
        payee=payee,
        narration=narration,
        tags=frozenset(),
        links=frozenset(),
        postings=tx_postings
    )

def create_sample_entries():
    """Create sample transaction entries."""
    return [
        create_transaction(
            '2023-01-05',
            'Employer',
            'Salary',
            [
                ('Assets:Checking', '2000.00', 'USD'),
                ('Income:Salary', '-2000.00', 'USD')
            ]
        ),
        create_transaction(
            '2023-01-10',
            'Grocery Store',
            'Weekly groceries',
            [
                ('Expenses:Food', '75.00', 'USD'),
                ('Assets:Checking', '-75.00', 'USD')
            ]
        ),
        create_transaction(
            '2023-01-15',
            'Transit',
            'Bus pass',
            [
                ('Expenses:Transport', '50.00', 'USD'),
                ('Assets:Checking', '-50.00', 'USD')
            ]
        ),
    ]
```

### Mock Configuration

```python
# tests/fixtures/mock_config.py
from datetime import date
import re
from fava_envelope import BudgetConfig, ExtensionConfig

def create_budget_config(
    name='Test',
    start_date=None,
    end_date=None,
    budget_accounts=None,
    mappings=None,
    currency='USD'
):
    """Create a BudgetConfig for testing."""
    return BudgetConfig(
        name=name,
        start_date=start_date or date(2023, 1, 1),
        end_date=end_date or date(2023, 12, 31),
        budget_accounts=budget_accounts or [re.compile('Assets:Checking')],
        mappings=mappings or [],
        income_accounts='',
        currency=currency
    )

def create_extension_config(budgets=None):
    """Create an ExtensionConfig for testing."""
    return ExtensionConfig(
        budgets=budgets or [create_budget_config()]
    )

# Predefined configurations
MINIMAL_CONFIG = {
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}

MULTI_BUDGET_CONFIG = {
    'budgets': [
        {
            'name': 'Personal',
            'currency': 'USD',
            'start date': '2023-01',
            'budget accounts': ['Assets:Checking'],
            'mappings': []
        },
        {
            'name': 'Business',
            'currency': 'USD',
            'start date': '2023-01',
            'budget accounts': ['Assets:Business:Checking'],
            'mappings': []
        }
    ]
}

MAPPING_CONFIG = {
    'budgets': [{
        'name': 'Test',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': [
            {'from': 'Expenses:Food:.*', 'to': 'Expenses:Food'},
            {'from': 'Expenses:Transport:.*', 'to': 'Expenses:Transport'}
        ]
    }]
}
```

### Mock DataFrames

```python
# tests/fixtures/mock_dataframes.py
import pandas as pd
from decimal import Decimal

def create_top_df(months=None):
    """Create a sample top DataFrame."""
    months = months or ['2023-01', '2023-02', '2023-03']
    df = pd.DataFrame(columns=months)

    df.loc['Avail Income'] = [Decimal('2000'), Decimal('2000'), Decimal('2000')]
    df.loc['Overspent'] = [Decimal('0'), Decimal('0'), Decimal('-50')]
    df.loc['Budgeted'] = [Decimal('-500'), Decimal('-500'), Decimal('-500')]
    df.loc['To Be Budgeted'] = [Decimal('1500'), Decimal('1500'), Decimal('1450')]
    df.loc['Budgeted Future'] = [Decimal('0'), Decimal('0'), Decimal('0')]

    return df

def create_envelope_df(months=None, envelopes=None):
    """Create a sample envelope DataFrame."""
    months = months or ['2023-01', '2023-02', '2023-03']
    envelopes = envelopes or ['Expenses:Food', 'Expenses:Transport']

    column_index = pd.MultiIndex.from_product(
        [months, ['budgeted', 'activity', 'available']],
        names=['Month', 'col']
    )
    df = pd.DataFrame(columns=column_index)
    df.index.name = 'Envelopes'

    # Sample data for Food
    df.loc['Expenses:Food'] = [
        Decimal('200'), Decimal('-150'), Decimal('50'),   # Jan
        Decimal('200'), Decimal('-180'), Decimal('70'),   # Feb
        Decimal('200'), Decimal('-220'), Decimal('50'),   # Mar
    ]

    # Sample data for Transport
    df.loc['Expenses:Transport'] = [
        Decimal('100'), Decimal('-80'), Decimal('20'),    # Jan
        Decimal('100'), Decimal('-90'), Decimal('30'),    # Feb
        Decimal('100'), Decimal('-70'), Decimal('60'),    # Mar
    ]

    return df

def create_activity_balances():
    """Create sample activity balances dict."""
    return {
        'Income': {
            (2023, 1): Decimal('2000'),
            (2023, 2): Decimal('2000'),
            (2023, 3): Decimal('2000'),
        },
        'Expenses:Food': {
            (2023, 1): Decimal('150'),
            (2023, 2): Decimal('180'),
            (2023, 3): Decimal('220'),
        },
        'Expenses:Transport': {
            (2023, 1): Decimal('80'),
            (2023, 2): Decimal('90'),
            (2023, 3): Decimal('70'),
        },
    }
```

## Test Data Generators

### Generate Random Transactions

```python
# tests/fixtures/generators.py
import random
from datetime import date, timedelta
from decimal import Decimal

def generate_monthly_transactions(
    start_date: date,
    num_months: int,
    categories: list[str],
    budget_account: str = 'Assets:Checking'
) -> str:
    """Generate random monthly transactions as beancount text."""
    lines = []
    current_date = start_date

    for month in range(num_months):
        # Salary at start of month
        salary_date = current_date.replace(day=5)
        lines.append(f'{salary_date} * "Employer" "Salary"')
        lines.append(f'    {budget_account}    3000.00 USD')
        lines.append(f'    Income:Salary         -3000.00 USD')
        lines.append('')

        # Random expenses throughout month
        for day in range(10, 28, 3):
            category = random.choice(categories)
            amount = Decimal(random.randint(10, 100))
            expense_date = current_date.replace(day=day)

            lines.append(f'{expense_date} * "Vendor" "Purchase"')
            lines.append(f'    {category}    {amount:.2f} USD')
            lines.append(f'    {budget_account}   -{amount:.2f} USD')
            lines.append('')

        # Move to next month
        if current_date.month == 12:
            current_date = current_date.replace(year=current_date.year + 1, month=1)
        else:
            current_date = current_date.replace(month=current_date.month + 1)

    return '\n'.join(lines)

def generate_test_ledger(
    start_date: date = date(2023, 1, 1),
    num_months: int = 3,
    categories: list[str] = None,
    with_mappings: bool = False
) -> str:
    """Generate a complete test ledger."""
    categories = categories or ['Expenses:Food', 'Expenses:Transport', 'Expenses:Entertainment']

    header = '''option "operating_currency" "USD"

2023-01-01 open Assets:Checking
'''
    for cat in categories:
        header += f'2023-01-01 open {cat}\n'
    header += '2023-01-01 open Income:Salary\n\n'

    # Extension config
    mappings = '[]'
    if with_mappings:
        mappings = "[{'from': 'Expenses:.*:.*', 'to': 'Expenses:General'}]"

    config = f'''2023-01-01 custom "fava-extension" "fava_envelope" "{{
    'budgets': [{{
        'name': 'Test',
        'currency': 'USD',
        'start date': '{start_date.strftime("%Y-%m")}',
        'budget accounts': ['Assets:Checking'],
        'mappings': {mappings}
    }}]
}}"

'''

    transactions = generate_monthly_transactions(
        start_date, num_months, categories
    )

    return header + config + transactions
```

## Using Fixtures in Tests

```python
# tests/test_example.py
import pytest
from tests.fixtures.mock_config import MINIMAL_CONFIG, create_budget_config
from tests.fixtures.mock_dataframes import create_top_df, create_envelope_df
from tests.fixtures.mock_ledger import create_mock_ledger, create_sample_entries

class TestWithFixtures:

    def test_with_mock_ledger(self, mock_extension):
        """Test using mock ledger."""
        entries = create_sample_entries()
        mock_extension.ledger = create_mock_ledger(entries=entries)

        config = create_budget_config()
        activity = mock_extension.calc_budget_accconut_activity(config)

        assert 'Expenses:Food' in activity

    def test_with_mock_dataframe(self, mock_extension):
        """Test table generation with mock DataFrame."""
        top_df = create_top_df()

        types, rows = mock_extension.generate_income_query_tables(top_df, '2023-01')

        assert len(rows) == 5
        assert rows[0]['Amount'] == Decimal('2000')

    def test_with_file_fixture(self, fava_app):
        """Test with beancount file fixture."""
        from pathlib import Path

        fixture_path = Path(__file__).parent / 'fixtures' / 'minimal.beancount'
        content = fixture_path.read_text()

        client, _ = fava_app(content)
        response = client.get('/test/extension/EnvelopeBudget/')

        assert response.status_code == 200
```

## Edge Case Data

### Empty States

```beancount
; tests/fixtures/empty.beancount
; No transactions, just configuration
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Empty',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"
```

### Zero Allocations

```beancount
; tests/fixtures/zero_allocations.beancount
2023-01-01 custom "envelope" "allocate" "Expenses:Food" 0
2023-01-01 custom "envelope" "allocate" "Expenses:Transport" 0.00
```

### Extreme Values

```beancount
; tests/fixtures/extreme_values.beancount
; Very large amounts
2023-01-10 * "Large Transaction"
    Expenses:Investment    1000000.00 USD
    Assets:Checking       -1000000.00 USD

; Very small amounts
2023-01-11 * "Small Transaction"
    Expenses:Food    0.01 USD
    Assets:Checking -0.01 USD

; Many decimal places (should be truncated to 2)
2023-01-12 * "Precise Transaction"
    Expenses:Food    12.3456789 USD
    Assets:Checking -12.3456789 USD
```
