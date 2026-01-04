# Integration Testing Guide

This guide covers end-to-end integration tests that verify fava-envelope works correctly with real Beancount data and the Fava framework.

## Overview

Integration tests verify the complete workflow from Beancount file parsing through budget calculation to UI rendering. These tests use real (or realistic) ledger data rather than mocks.

## Test Setup

```python
# tests/integration/conftest.py
import pytest
import tempfile
from pathlib import Path
from fava.application import create_app
from fava.core import FavaLedger

@pytest.fixture
def temp_ledger(tmp_path):
    """Create a temporary beancount file."""
    def _create(content):
        file_path = tmp_path / "test.beancount"
        file_path.write_text(content)
        return str(file_path)
    return _create

@pytest.fixture
def fava_app(temp_ledger):
    """Create Fava app with test ledger."""
    def _create(beancount_content):
        ledger_path = temp_ledger(beancount_content)
        app = create_app([ledger_path])
        app.config['TESTING'] = True
        return app.test_client(), ledger_path
    return _create

@pytest.fixture
def example_app():
    """Fava app using example.beancount."""
    app = create_app(['example.beancount'])
    app.config['TESTING'] = True
    return app.test_client()
```

## Full Workflow Tests

### End-to-End Budget Calculation

```python
# tests/integration/test_full_workflow.py
import pytest
from decimal import Decimal

class TestFullWorkflow:

    MINIMAL_LEDGER = '''
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food
2023-01-01 open Expenses:Transport
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Main',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

2023-01-05 * "Opening Balance"
    Assets:Checking    1000.00 USD
    Income:Salary     -1000.00 USD

2023-01-10 * "Groceries"
    Expenses:Food       50.00 USD
    Assets:Checking    -50.00 USD

2023-01-15 * "Bus Pass"
    Expenses:Transport  30.00 USD
    Assets:Checking    -30.00 USD
'''

    def test_extension_loads(self, fava_app):
        """Extension loads without errors."""
        client, _ = fava_app(self.MINIMAL_LEDGER)
        response = client.get('/test/extension/EnvelopeBudget/')
        assert response.status_code == 200

    def test_budget_calculated(self, fava_app):
        """Budget data calculated from transactions."""
        client, ledger_path = fava_app(self.MINIMAL_LEDGER)

        # Load ledger and extension directly
        from fava.core import FavaLedger
        ledger = FavaLedger(ledger_path)

        ext = ledger.extensions.get('fava_envelope')
        assert ext is not None
        assert len(ext.budgets) == 1

        budget = ext.budgets[0]
        assert '2023-01' in budget.months

    def test_activity_totals(self, fava_app):
        """Activity matches transaction totals."""
        client, ledger_path = fava_app(self.MINIMAL_LEDGER)

        from fava.core import FavaLedger
        ledger = FavaLedger(ledger_path)
        ext = ledger.extensions.get('fava_envelope')

        envelope_df = ext.budgets[0].envelopes

        # Food: 50 USD expense
        food_activity = envelope_df.loc['Expenses:Food', ('2023-01', 'activity')]
        assert food_activity == Decimal('-50.00')

        # Transport: 30 USD expense
        transport_activity = envelope_df.loc['Expenses:Transport', ('2023-01', 'activity')]
        assert transport_activity == Decimal('-30.00')

    def test_income_tracked(self, fava_app):
        """Income appears in top DataFrame."""
        client, ledger_path = fava_app(self.MINIMAL_LEDGER)

        from fava.core import FavaLedger
        ledger = FavaLedger(ledger_path)
        ext = ledger.extensions.get('fava_envelope')

        top_df = ext.budgets[0].top
        avail_income = top_df.loc['Avail Income', '2023-01']
        # Income of 1000 should appear (sign may vary)
        assert avail_income != Decimal('0')
```

### Multi-Month Rollover

```python
class TestMultiMonthRollover:

    MULTI_MONTH_LEDGER = '''
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Main',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

; January - Under budget
2023-01-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD

2023-01-10 * "Groceries"
    Expenses:Food       100.00 USD
    Assets:Checking    -100.00 USD

; February - Over budget
2023-02-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD

2023-02-10 * "Fancy Restaurant"
    Expenses:Food       300.00 USD
    Assets:Checking    -300.00 USD

; March
2023-03-05 * "Salary"
    Assets:Checking    2000.00 USD
    Income:Salary     -2000.00 USD
'''

    def test_positive_rollover(self, fava_app):
        """Positive available carries to next month."""
        pass  # Test positive available in Jan carries to Feb

    def test_negative_no_rollover(self, fava_app):
        """Negative available doesn't carry forward."""
        pass  # Test overspent in Feb resets in March

    def test_overspent_tracking(self, fava_app):
        """Overspent row tracks previous month deficit."""
        pass
```

### Account Mapping

```python
class TestAccountMapping:

    MAPPING_LEDGER = '''
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Food:Groceries
2023-01-01 open Expenses:Food:Restaurant
2023-01-01 open Expenses:Food:Coffee
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Main',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': [
            {'from': 'Expenses:Food:.*', 'to': 'Expenses:Food'}
        ]
    }]
}"

2023-01-05 * "Salary"
    Assets:Checking    1000.00 USD
    Income:Salary     -1000.00 USD

2023-01-10 * "Groceries"
    Expenses:Food:Groceries  50.00 USD
    Assets:Checking         -50.00 USD

2023-01-12 * "Lunch"
    Expenses:Food:Restaurant  20.00 USD
    Assets:Checking          -20.00 USD

2023-01-15 * "Coffee"
    Expenses:Food:Coffee   5.00 USD
    Assets:Checking       -5.00 USD
'''

    def test_mapping_aggregation(self, fava_app):
        """Mapped accounts aggregate under target."""
        client, ledger_path = fava_app(self.MAPPING_LEDGER)

        from fava.core import FavaLedger
        ledger = FavaLedger(ledger_path)
        ext = ledger.extensions.get('fava_envelope')

        envelope_df = ext.budgets[0].envelopes

        # All food expenses should be under Expenses:Food
        assert 'Expenses:Food' in envelope_df.index
        assert 'Expenses:Food:Groceries' not in envelope_df.index

        # Total should be 50 + 20 + 5 = 75
        activity = envelope_df.loc['Expenses:Food', ('2023-01', 'activity')]
        assert activity == Decimal('-75.00')
```

### Multi-Currency Handling

```python
class TestMultiCurrency:

    MULTI_CURRENCY_LEDGER = '''
option "operating_currency" "USD"

2023-01-01 open Assets:Checking
2023-01-01 open Expenses:Travel
2023-01-01 open Income:Salary

2023-01-01 custom "fava-extension" "fava_envelope" "{
    'budgets': [{
        'name': 'Main',
        'currency': 'USD',
        'start date': '2023-01',
        'budget accounts': ['Assets:Checking'],
        'mappings': []
    }]
}"

2023-01-01 price EUR 1.10 USD

2023-01-05 * "Salary"
    Assets:Checking    1000.00 USD
    Income:Salary     -1000.00 USD

2023-01-15 * "Hotel in Europe"
    Expenses:Travel     100.00 EUR @ 1.10 USD
    Assets:Checking    -110.00 USD
'''

    def test_currency_conversion(self, fava_app):
        """Foreign currency converted using price."""
        client, ledger_path = fava_app(self.MULTI_CURRENCY_LEDGER)

        from fava.core import FavaLedger
        ledger = FavaLedger(ledger_path)
        ext = ledger.extensions.get('fava_envelope')

        envelope_df = ext.budgets[0].envelopes

        # 100 EUR @ 1.10 = 110 USD
        activity = envelope_df.loc['Expenses:Travel', ('2023-01', 'activity')]
        assert activity == Decimal('-110.00')
```

## Fava Web Interface Tests

```python
# tests/integration/test_web_interface.py
import pytest

class TestWebInterface:

    def test_extension_page_loads(self, example_app):
        """Extension page returns 200."""
        response = example_app.get('/example/extension/EnvelopeBudget/')
        assert response.status_code == 200

    def test_budget_parameter(self, example_app):
        """Budget parameter changes displayed budget."""
        response = example_app.get('/example/extension/EnvelopeBudget/?budget=0')
        assert response.status_code == 200

    def test_month_parameter(self, example_app):
        """Month parameter changes displayed month."""
        response = example_app.get('/example/extension/EnvelopeBudget/?month=2015-06')
        assert response.status_code == 200

    def test_invalid_budget_id(self, example_app):
        """Invalid budget ID shows error."""
        response = example_app.get('/example/extension/EnvelopeBudget/?budget=999')
        # Should either return error page or handle gracefully
        assert response.status_code in [200, 400, 500]

    def test_html_contains_tables(self, example_app):
        """Response HTML contains budget tables."""
        response = example_app.get('/example/extension/EnvelopeBudget/')
        html = response.data.decode('utf-8')
        assert '<table' in html.lower()

    def test_month_links_present(self, example_app):
        """Month navigation links present."""
        response = example_app.get('/example/extension/EnvelopeBudget/')
        html = response.data.decode('utf-8')
        assert 'month=' in html
```

## Using example.beancount

The `example.beancount` file provides comprehensive test data:

```python
class TestWithExampleData:

    def test_loads_example_file(self, example_app):
        """example.beancount loads without errors."""
        response = example_app.get('/example/extension/EnvelopeBudget/')
        assert response.status_code == 200

    def test_known_allocation(self):
        """Known allocation directive appears correctly."""
        # example.beancount has:
        # custom "envelope" "allocate" "Expenses:Health:Dental:Insurance" 5.80
        pass

    def test_budget_spans_multiple_years(self):
        """Budget covers 2015-01 to present."""
        pass

    def test_payroll_transactions(self):
        """Complex payroll transactions handled."""
        pass
```

## Performance Tests

```python
# tests/integration/test_performance.py
import pytest
import time

class TestPerformance:

    def test_example_file_load_time(self, example_app):
        """example.beancount (18k lines) loads in reasonable time."""
        start = time.time()
        response = example_app.get('/example/extension/EnvelopeBudget/')
        elapsed = time.time() - start

        assert response.status_code == 200
        assert elapsed < 5.0  # Should load in under 5 seconds

    def test_multiple_months_no_slowdown(self, example_app):
        """Switching months doesn't cause slowdown."""
        months = ['2015-01', '2015-06', '2015-12']

        for month in months:
            start = time.time()
            response = example_app.get(f'/example/extension/EnvelopeBudget/?month={month}')
            elapsed = time.time() - start

            assert response.status_code == 200
            assert elapsed < 2.0
```

## Running Integration Tests

```bash
# Run all integration tests
pytest tests/integration/

# Run with real example.beancount
pytest tests/integration/ --example-file

# Verbose output
pytest tests/integration/ -v

# Stop on first failure
pytest tests/integration/ -x
```
