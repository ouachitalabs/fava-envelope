## Project Overview

fava-envelope is a Beancount/Fava extension implementing envelope budgeting. It works as both a Fava plugin (web UI) and CLI tool. Budget configuration uses custom Beancount directives rather than modifying double-entry bookkeeping.

## Development Commands

```bash
# Install dependencies (uses uv)
uv sync
uv run ruff check .
uv run ruff format .
uv run mypy src/
uv run pytest
pre-commit run --all-files
```

The project uses Nix for reproducible development (`nix develop` with direnv).

## Architecture

### Core Classes

- **EnvelopeBudget** (`src/fava_envelope/__init__.py`): Main Fava plugin extending `FavaExtensionBase`. Handles configuration parsing, budget calculation orchestration, and UI data generation.
- **BeancountEnvelope** (`src/fava_envelope/modules/beancount_envelope.py`): Standalone calculation engine usable via CLI.
- **BudgetCtx**: Dataclass holding computed budget state (months list, top DataFrame for income/summary, envelopes DataFrame for expense categories).

### Data Flow

1. User adds custom directives to Beancount journal (e.g., `custom "envelope" "start date" "2020-01"`)
2. `read_extension_config()` parses directives into `BudgetConfig` namedtuples
3. `process_budget()` orchestrates calculation:
   - `calc_budget_accconut_activity()` extracts transaction activity by account/month
   - `build_envelope_df()` creates expense envelope DataFrame with MultiIndex (months × metrics)
   - `build_top_df()` creates income/summary DataFrame
   - Calculates available funds, overspending, future allocations
4. `bootstrap()` prepares data for Jinja2 template rendering

### Key Patterns

- **Pandas DataFrames**: Budget data uses MultiIndex DataFrames (months × [budgeted, activity, available])
- **Regex account matching**: Budget accounts and mappings use compiled `re.Pattern` objects
- **Month strings**: Stored as "YYYY-MM" format, transactions grouped by (year, month) tuples
- **Decimal precision**: Use `Decimal("0.00")` for all monetary values
- **Single currency per budget**: Uses Beancount's price_map for conversion

## Testing

```bash
pytest                    # Run all tests
pytest tests/test_cli.py  # Run specific file
pytest -x                 # Stop on first failure
pytest --cov              # With coverage
```

### Test Organization

- `tests/fixtures/*.beancount` - Beancount test data files
- `tests/conftest.py` - Shared fixtures (`mock_extension`, `*_beancount_file`, etc.)
- Tests are behavior-focused: verify "given X, expect Y" not implementation details

### Writing Tests

- Use existing fixtures from `conftest.py` for beancount files and mock objects
- Store beancount test data in `tests/fixtures/`, not inline
- Test envelope logic (rollover, overspent, mappings), not Beancount internals
