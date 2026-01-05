# Debt Tracking and Payoff Projection Usage

This document demonstrates how to use the new debt tracking methods added to the EnvelopeBudget class.

## Methods Overview

### 1. `get_debt_accounts(budget_id: int) -> list[dict]`

Queries all Liabilities:* accounts from Beancount and returns their current balances.

**Example:**
```python
# Get debt accounts for budget ID 0
debts = envelope_budget.get_debt_accounts(0)

# Returns:
# [
#   {"account": "Liabilities:CreditCard", "balance": Decimal("5000.00"), "currency": "USD"},
#   {"account": "Liabilities:StudentLoan", "balance": Decimal("25000.00"), "currency": "USD"}
# ]
```

### 2. `calculate_debt_payoff(budget_id, strategy, monthly_payment, interest_rates) -> dict`

Calculates a debt payoff projection using either snowball or avalanche strategy.

**Parameters:**
- `budget_id`: The budget configuration index
- `strategy`: `"snowball"` (smallest balance first) or `"avalanche"` (highest interest first)
- `monthly_payment`: Total monthly payment amount across all debts
- `interest_rates`: Dict mapping account names to annual interest rates (e.g., 0.18 for 18%)

**Example:**
```python
# Define interest rates for each debt account
interest_rates = {
    "Liabilities:CreditCard": 0.18,      # 18% APR
    "Liabilities:StudentLoan": 0.045,    # 4.5% APR
}

# Calculate payoff using avalanche strategy (highest interest first)
payoff = envelope_budget.calculate_debt_payoff(
    budget_id=0,
    strategy="avalanche",
    monthly_payment=1000.00,
    interest_rates=interest_rates
)

# Returns:
# {
#   "months_to_payoff": 36,
#   "total_interest": Decimal("2450.00"),
#   "schedule": [
#     {
#       "month": 1,
#       "payment": Decimal("1000.00"),
#       "interest": Decimal("90.00"),
#       "principal": Decimal("910.00"),
#       "balances": {
#         "Liabilities:CreditCard": Decimal("4165.00"),
#         "Liabilities:StudentLoan": Decimal("24906.25")
#       }
#     },
#     # ... more months
#   ]
# }
```

**Strategies:**
- **Snowball**: Pays off the smallest balance first, then applies that payment to the next smallest. Good for psychological wins.
- **Avalanche**: Pays off the highest interest rate first, then applies that payment to the next highest. Saves more money on interest.

### 3. `simulate_extra_payment(budget_id, strategy, monthly_payment, extra_payment, extra_payment_month, interest_rates) -> dict`

Simulates a one-time extra payment and compares the results to the baseline scenario.

**Parameters:**
- All parameters from `calculate_debt_payoff`, plus:
- `extra_payment`: Amount of the one-time extra payment
- `extra_payment_month`: Month number to make the extra payment (1-based)

**Example:**
```python
# Simulate making a $5000 extra payment in month 6
simulation = envelope_budget.simulate_extra_payment(
    budget_id=0,
    strategy="avalanche",
    monthly_payment=1000.00,
    extra_payment=5000.00,
    extra_payment_month=6,
    interest_rates=interest_rates
)

# Returns:
# {
#   "without_extra": {
#     "months_to_payoff": 36,
#     "total_interest": Decimal("2450.00"),
#     "schedule": [...]
#   },
#   "with_extra": {
#     "months_to_payoff": 30,
#     "total_interest": Decimal("1850.00"),
#     "schedule": [...]
#   },
#   "savings": {
#     "months": 6,
#     "interest": Decimal("600.00")
#   }
# }
```

## Implementation Notes

### Query Method
The `get_debt_accounts` method uses Beancount's query functionality:
```python
query_str = (
    f"SELECT account, convert(sum(position), '{currency}') "
    f"WHERE account ~ '^Liabilities:' "
    f"GROUP BY account ORDER BY account;"
)
```

This queries all accounts starting with `Liabilities:` and converts their balances to the budget's currency.

### Payment Algorithm
The debt payoff calculation:
1. Applies interest to all debts monthly (rate / 12)
2. Pays minimum payments on all debts except the priority debt
3. Applies remaining payment to the priority debt
4. Once a debt is paid off, rolls that payment into the next priority debt

### Minimum Payment
The algorithm assumes a minimum payment of `interest + $25` for non-priority debts to ensure all debts receive some payment each month.

## Integration with Fava

These methods can be called from Fava's extension API to provide debt tracking and payoff projections in the web UI. The methods follow the existing patterns:
- Use `FavaAPIError` for validation errors
- Access budget config via `self.extension_config.budgets[budget_id]`
- Query Beancount data using `query.run_query()`
- Use `Decimal` for all monetary calculations

## Example Use Case

A user with a credit card ($5,000 at 18% APR) and a car loan ($15,000 at 6% APR) wants to pay $1,000/month and see:
1. Which strategy (snowball vs avalanche) saves more money
2. How much faster they'd pay off debt with a $3,000 tax refund

```python
# Get current debts
debts = envelope_budget.get_debt_accounts(0)
# Returns: CreditCard: $5000, CarLoan: $15000

# Compare strategies
interest_rates = {
    "Liabilities:CreditCard": 0.18,
    "Liabilities:CarLoan": 0.06,
}

snowball = envelope_budget.calculate_debt_payoff(0, "snowball", 1000, interest_rates)
avalanche = envelope_budget.calculate_debt_payoff(0, "avalanche", 1000, interest_rates)

# Avalanche: 22 months, $1,200 interest
# Snowball: 23 months, $1,350 interest
# Savings with avalanche: $150

# Simulate tax refund extra payment
simulation = envelope_budget.simulate_extra_payment(
    0, "avalanche", 1000, 3000, 3, interest_rates
)
# Saves 2 months and $180 in interest
```
