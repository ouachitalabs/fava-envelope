# Feature Testing Checklist

This document provides a comprehensive checklist of all fava-envelope features and how to test each one.

## Feature Matrix

| Feature | Unit Test | Integration Test | Manual Test |
|---------|-----------|------------------|-------------|
| Configuration parsing | `test_config_parsing.py` | Load real ledger | Check Fava loads |
| Budget account regex | `test_config_parsing.py` | `fixtures/mapping.beancount` | Verify filtering |
| Account mappings | `test_activity_calculation.py` | `fixtures/mapping.beancount` | Check aggregation |
| Month generation | `test_budget_calculation.py` | Multi-month ledger | Check month selector |
| Activity calculation | `test_activity_calculation.py` | Known transactions | Verify totals |
| Available rollover | `test_budget_calculation.py` | `fixtures/rollover.beancount` | Month-over-month |
| Overspent tracking | `test_budget_calculation.py` | Overspend scenario | Check top table |
| Currency conversion | `test_activity_calculation.py` | `fixtures/multi_currency.beancount` | Foreign txns |
| Multiple budgets | `test_config_parsing.py` | `fixtures/multi_budget.beancount` | Budget selector |
| Allocate directive | `test_config_parsing.py` | With allocations | Budgeted column |
| Bootstrap API | `test_api_methods.py` | Web request | Page loads |
| Table generation | `test_query_tables.py` | HTML rendering | Tables display |
| CLI processing | `test_cli.py` | `example.beancount` | Run CLI |

## 1. Configuration Parsing

### 1.1 Budget Definition

**What to test**: Extension reads budget configuration from Fava config.

**Unit test**:
```python
def test_budget_config_loaded():
    config = {'budgets': [{'name': 'Test', 'currency': 'USD'}]}
    result = extension.read_extension_config()
    assert len(result.budgets) == 1
```

**Integration test**: Load a beancount file with `custom "fava-extension"` directive.

**Manual test**: Start Fava, check extension doesn't crash on startup.

### 1.2 Start Date Parsing

**What to test**: `"start date": "YYYY-MM"` parsed correctly.

| Input | Expected | Test Type |
|-------|----------|-----------|
| `"2023-01"` | `date(2023, 1, 1)` | Unit |
| `"2020-12"` | `date(2020, 12, 1)` | Unit |
| `"invalid"` | `ValueError` | Unit |
| `"2023-13"` | `ValueError` | Unit |

### 1.3 Budget Account Patterns

**What to test**: Regex patterns for budget accounts compiled and match correctly.

| Pattern | Should Match | Should Not Match |
|---------|--------------|------------------|
| `Assets:Checking` | `Assets:Checking` | `Assets:Savings` |
| `Assets:.*` | `Assets:Checking`, `Assets:Savings` | `Liabilities:Card` |
| `Liabilities:Credit.*` | `Liabilities:CreditCard` | `Liabilities:Loan` |

### 1.4 Account Mappings

**What to test**: Expense account mapping from source pattern to target.

| Source Pattern | Target | Transaction Account | Maps To |
|----------------|--------|---------------------|---------|
| `Expenses:Food:.*` | `Expenses:Food` | `Expenses:Food:Groceries` | `Expenses:Food` |
| `Expenses:Transport:.*` | `Expenses:Transport` | `Expenses:Transport:Gas` | `Expenses:Transport` |

## 2. Budget Calculation

### 2.1 Month Generation

**What to test**: Months list generated from start to current date.

| Start | End | Expected Months |
|-------|-----|-----------------|
| 2023-01 | 2023-03 | `['2023-01', '2023-02', '2023-03']` |
| 2023-11 | 2024-02 | `['2023-11', '2023-12', '2024-01', '2024-02']` |
| 2023-06 | 2023-06 | `['2023-06']` |

### 2.2 Activity Calculation

**What to test**: Transaction amounts summed by account per month.

**Scenario**:
- January has $50 groceries, $30 transport
- February has $75 groceries

**Expected**:
```python
activity = {
    'Expenses:Food': {(2023, 1): 50, (2023, 2): 75},
    'Expenses:Transport': {(2023, 1): 30}
}
```

### 2.3 Available Balance Rollover

**What to test**: Positive available carries forward, negative resets.

| Month | Budgeted | Activity | Previous Available | Expected Available |
|-------|----------|----------|--------------------|--------------------|
| Jan | 200 | -150 | N/A | 50 |
| Feb | 200 | -100 | 50 (positive) | 150 |
| Mar | 200 | -250 | 150 (positive) | 100 |
| Apr | 200 | -300 | 100 (positive) | 0 |
| May | 200 | -220 | 0 (zero) | -20 |
| Jun | 200 | -150 | -20 (negative, resets) | 50 |

### 2.4 Overspent Tracking

**What to test**: Previous month's negative available appears in "Overspent" row.

| Month | Total Negative Available (prev month) | Overspent Row |
|-------|---------------------------------------|---------------|
| Jan | N/A | 0 |
| Feb | -50 (from Jan) | -50 |
| Mar | 0 (no negatives in Feb) | 0 |

### 2.5 Budgeted Sum

**What to test**: "Budgeted" row = negative sum of all envelope budgeted amounts.

If envelopes have budgeted: Food=200, Transport=100, Entertainment=50
Then "Budgeted" row = -350

## 3. Currency Handling

### 3.1 Native Currency

**What to test**: Transactions in budget currency used directly.

**Scenario**: Budget currency USD, transaction `50.00 USD`
**Expected**: Activity = 50.00

### 3.2 Foreign Currency with Price

**What to test**: Foreign currency converted using `@ price` annotation.

**Scenario**:
- Budget currency: USD
- Transaction: `100.00 EUR @ 1.10 USD`
- Expected: Activity = 110.00 USD

### 3.3 Foreign Currency without Price

**What to test**: Transactions without price annotation skipped.

**Scenario**:
- Budget currency: USD
- Transaction: `100.00 EUR` (no price)
- Expected: Transaction ignored

## 4. Multiple Budgets

### 4.1 Budget Selection

**What to test**: Multiple budgets configured and selectable.

**Config**:
```python
'budgets': [
    {'name': 'Personal', 'currency': 'USD', ...},
    {'name': 'Business', 'currency': 'USD', ...}
]
```

**Expected**:
- Budget selector shows both budgets
- `?budget=0` shows Personal
- `?budget=1` shows Business

### 4.2 Independent Calculation

**What to test**: Each budget calculates independently.

- Personal budget tracks `Assets:Personal:Checking`
- Business budget tracks `Assets:Business:Checking`
- Transactions don't cross-contaminate

## 5. Allocate Directive

### 5.1 Budget Allocation

**What to test**: `custom "envelope" "allocate"` sets budgeted amount.

**Directive**: `2023-01-01 custom "envelope" "allocate" "Expenses:Food" 200.00`

**Expected**: Expenses:Food shows 200.00 in Budgeted column for all months from Jan onward.

### 5.2 Zero Allocation

**What to test**: Zero allocation creates envelope row with 0 budgeted.

**Directive**: `2023-01-01 custom "envelope" "allocate" "Expenses:Food" 0`

**Expected**: Envelope row exists, Budgeted = 0.00

## 6. Web Interface

### 6.1 Extension Loading

| Test | URL | Expected |
|------|-----|----------|
| Extension loads | `/extension/EnvelopeBudget/` | 200 OK |
| Default budget | No `?budget` | Uses budget 0 |
| Default month | No `?month` | Uses latest month |

### 6.2 Navigation

| Action | URL Change | Page Update |
|--------|------------|-------------|
| Click budget 1 | `?budget=1` | Shows budget 1 data |
| Click month Jun | `?budget=0&month=2023-06` | Shows June data |
| Click different budget | `?budget=1&month=...` | Preserves month if valid |

### 6.3 Error Handling

| Test | URL | Expected Response |
|------|-----|-------------------|
| Invalid budget ID | `?budget=999` | FavaAPIError or graceful error |
| Negative budget ID | `?budget=-1` | FavaAPIError |
| Invalid month | `?month=invalid` | Error or fallback to default |

## 7. Table Display

### 7.1 Income Summary Table

**Rows expected (in order)**:
1. "Funds for month" - Available income
2. "Overspent in prev month" - Deficit carried
3. "Budgeted for month" - Total allocations (negative)
4. "To be budgeted for month" - Remaining
5. "Budgeted in the future" - Pre-allocated

### 7.2 Envelope Details Table

**Columns expected**:
- Account: Envelope name
- Budgeted: Allocation amount
- Activity: Transaction total
- Available: Running balance

**Row count**: One per expense category with activity or allocation

## 8. CLI

### 8.1 Basic Usage

```bash
python -m fava_envelope.cli example.beancount
```

**Expected**: Tree output printed to stdout

### 8.2 Error Cases

| Input | Expected |
|-------|----------|
| Non-existent file | Click BadParameter error |
| Invalid beancount | Beancount parse error |
| No arguments | Click missing argument error |

## Test Execution Summary

```bash
# Run all tests
pytest

# Run specific feature tests
pytest tests/test_config_parsing.py          # Feature 1
pytest tests/test_budget_calculation.py      # Feature 2
pytest tests/test_activity_calculation.py    # Feature 3
pytest tests/integration/test_multi_currency.py  # Feature 3
pytest tests/test_api_methods.py             # Feature 6
pytest tests/test_cli.py                     # Feature 8

# Run with coverage
pytest --cov=fava_envelope --cov-report=html

# Run manual tests
fava example.beancount
# Then open browser to http://localhost:5000
```
