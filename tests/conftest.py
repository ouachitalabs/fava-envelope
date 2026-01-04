"""Pytest fixtures for testing fava-envelope."""

from __future__ import annotations

import re
import tempfile
from collections.abc import Generator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pandas as pd
import pytest

from fava_envelope import BudgetConfig, BudgetCtx, EnvelopeBudget, ExtensionConfig

if TYPE_CHECKING:
    from flask.testing import FlaskClient


# Path to fixture files
FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    """Return the path to the fixtures directory."""
    return FIXTURES_DIR


@pytest.fixture
def fixture_file():
    """Factory fixture to get a fixture file path by name."""

    def _get_fixture(name: str) -> Path:
        path = FIXTURES_DIR / name
        if not path.exists():
            raise FileNotFoundError(f"Fixture file not found: {path}")
        return path

    return _get_fixture


@pytest.fixture
def temp_copy_fixture():
    """Factory fixture to create a temporary copy of a fixture file.

    Useful when tests need to modify the file.
    """

    def _copy_fixture(name: str) -> Generator[Path, None, None]:
        source = FIXTURES_DIR / name
        if not source.exists():
            raise FileNotFoundError(f"Fixture file not found: {source}")

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".beancount",
            delete=False,
        ) as f:
            f.write(source.read_text())
            temp_path = Path(f.name)

        yield temp_path
        temp_path.unlink(missing_ok=True)

    return _copy_fixture


@pytest.fixture
def basic_beancount_file() -> Path:
    """Return path to basic.beancount fixture."""
    return FIXTURES_DIR / "basic.beancount"


@pytest.fixture
def valid_beancount_file() -> Path:
    """Return path to valid.beancount fixture."""
    return FIXTURES_DIR / "valid.beancount"


@pytest.fixture
def minimal_beancount_file() -> Path:
    """Return path to minimal.beancount fixture."""
    return FIXTURES_DIR / "minimal.beancount"


@pytest.fixture
def empty_beancount_file() -> Path:
    """Return path to empty.beancount fixture."""
    return FIXTURES_DIR / "empty.beancount"


@pytest.fixture
def multi_month_beancount_file() -> Path:
    """Return path to multi_month.beancount fixture."""
    return FIXTURES_DIR / "multi_month.beancount"


@pytest.fixture
def with_mappings_beancount_file() -> Path:
    """Return path to with_mappings.beancount fixture."""
    return FIXTURES_DIR / "with_mappings.beancount"


@pytest.fixture
def multi_currency_beancount_file() -> Path:
    """Return path to multi_currency.beancount fixture."""
    return FIXTURES_DIR / "multi_currency.beancount"


@pytest.fixture
def multi_budget_beancount_file() -> Path:
    """Return path to multi_budget.beancount fixture."""
    return FIXTURES_DIR / "multi_budget.beancount"


@pytest.fixture
def mock_extension() -> EnvelopeBudget:
    """Create an EnvelopeBudget instance with a mocked ledger.

    Returns:
        EnvelopeBudget: An extension instance with mocked ledger for testing.
    """
    extension = EnvelopeBudget.__new__(EnvelopeBudget)

    # Mock the ledger
    mock_ledger = MagicMock()
    mock_ledger.all_entries = []
    mock_ledger.options = {
        "operating_currency": ["USD"],
        "name_assets": "Assets",
        "name_liabilities": "Liabilities",
        "name_equity": "Equity",
        "name_income": "Income",
        "name_expenses": "Expenses",
    }
    mock_ledger.prices = MagicMock()
    mock_ledger.prices.return_value = {}

    extension.ledger = mock_ledger
    extension.config = {}
    extension.name = "envelope_budget"

    # Initialize budgets list
    extension.budgets = []
    extension.extension_config = ExtensionConfig(budgets=[])

    return extension


@pytest.fixture
def sample_config() -> BudgetConfig:
    """Create a sample BudgetConfig namedtuple with default values.

    Returns:
        BudgetConfig: A configuration for envelope budget testing.
    """
    return BudgetConfig(
        name="Test Budget",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 12, 31),
        budget_accounts=[re.compile(r"Assets:Checking.*")],
        mappings=[
            (re.compile(r"Expenses:Food:.*"), "Expenses:Food"),
            (re.compile(r"Expenses:Transport:.*"), "Expenses:Transport"),
        ],
        income_accounts=[re.compile(r"Income:.*")],
        currency="USD",
    )


@pytest.fixture
def sample_top_df() -> pd.DataFrame:
    """Create a sample pandas DataFrame for top/income table.

    Returns:
        pd.DataFrame: A DataFrame with income-related budget data.
    """
    months = ["2024-01", "2024-02", "2024-03"]

    df = pd.DataFrame(columns=months)

    # Add income rows
    df.loc["Avail Income", :] = [
        Decimal("5000.00"),
        Decimal("5500.00"),
        Decimal("5200.00"),
    ]
    df.loc["Overspent", :] = [
        Decimal("0.00"),
        Decimal("-100.00"),
        Decimal("0.00"),
    ]
    df.loc["Budgeted", :] = [
        Decimal("-4500.00"),
        Decimal("-4800.00"),
        Decimal("-4600.00"),
    ]
    df.loc["Budgeted Future", :] = [
        Decimal("0.00"),
        Decimal("0.00"),
        Decimal("0.00"),
    ]
    df.loc["To Be Budgeted", :] = [
        Decimal("500.00"),
        Decimal("600.00"),
        Decimal("600.00"),
    ]

    return df


@pytest.fixture
def sample_envelope_df() -> pd.DataFrame:
    """Create a sample pandas DataFrame with MultiIndex for envelope data.

    Returns:
        pd.DataFrame: A DataFrame with envelope budget data using MultiIndex columns.
    """
    months = ["2024-01", "2024-02", "2024-03"]

    # Create MultiIndex columns
    column_index = pd.MultiIndex.from_product(
        [months, ["budgeted", "activity", "available"]],
        names=["Month", "col"],
    )

    df = pd.DataFrame(columns=column_index)
    df.index.name = "Envelopes"

    # Add sample expense categories
    categories = [
        "Expenses:Food",
        "Expenses:Transport",
        "Expenses:Housing",
        "Expenses:Utilities",
    ]

    for category in categories:
        for month in months:
            df.loc[category, (month, "budgeted")] = Decimal("500.00")
            df.loc[category, (month, "activity")] = Decimal("-300.00")
            df.loc[category, (month, "available")] = Decimal("200.00")

    return df


@pytest.fixture
def temp_beancount_file(basic_beancount_file: Path) -> Generator[Path, None, None]:
    """Create a temporary copy of basic.beancount for testing.

    Yields:
        Path: Path to the temporary beancount file.
    """
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".beancount",
        delete=False,
    ) as f:
        f.write(basic_beancount_file.read_text())
        temp_path = Path(f.name)

    yield temp_path

    # Cleanup
    temp_path.unlink(missing_ok=True)


@pytest.fixture
def fava_client(temp_beancount_file: Path) -> Generator[FlaskClient, None, None]:
    """Create a test client for the Fava web application.

    Args:
        temp_beancount_file: Path to a temporary beancount file.

    Yields:
        FlaskClient: A Flask test client configured with fava-envelope.
    """
    from fava.application import create_app

    # Create Fava app with the test beancount file
    app = create_app([str(temp_beancount_file)])
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture
def sample_budget_ctx(
    sample_top_df: pd.DataFrame,
    sample_envelope_df: pd.DataFrame,
) -> BudgetCtx:
    """Create a sample BudgetCtx dataclass instance.

    Args:
        sample_top_df: Sample income/top DataFrame.
        sample_envelope_df: Sample envelope DataFrame.

    Returns:
        BudgetCtx: A complete budget context for testing.
    """
    months = ["2024-01", "2024-02", "2024-03"]

    return BudgetCtx(
        months=months,
        top=sample_top_df,
        envelopes=sample_envelope_df,
    )


@pytest.fixture
def sample_extension_config() -> ExtensionConfig:
    """Create a sample ExtensionConfig namedtuple.

    Returns:
        ExtensionConfig: An extension configuration with sample budgets.
    """
    budget = BudgetConfig(
        name="Primary Budget",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 12, 31),
        budget_accounts=[re.compile(r"Assets:Checking.*")],
        mappings=[],
        income_accounts=[re.compile(r"Income:.*")],
        currency="USD",
    )

    return ExtensionConfig(budgets=[budget])
