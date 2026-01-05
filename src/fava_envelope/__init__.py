# from beancount.core.number import Decimal
# from fava import __version__ as fava_version
# from fava.context import g
from __future__ import annotations

import datetime
import re
from collections import defaultdict, namedtuple
from dataclasses import dataclass
from decimal import Decimal
from functools import cached_property

import jinja2
import pandas as pd
from beancount.core import account_types, amount, convert, data, inventory
from beancount.parser import options
from beanquery import query
from fava.ext import FavaExtensionBase
from fava.helpers import FavaAPIError
from flask import request

# from .modules.beancount_envelope import BeancountEnvelope

ExtensionConfig = namedtuple("ExtensionConfig", ["budgets"])
BudgetConfig = namedtuple(
    "BudgetConfig",
    [
        "name",
        "start_date",
        "end_date",
        "budget_accounts",
        "mappings",
        "income_accounts",
        "currency",
    ],
)
Account = str
Month = int
Year = int
MonthTuple = tuple[Year, Month]


@dataclass(frozen=True)
class BudgetCtx:
    months: list[str]
    top: pd.DataFrame
    envelopes: pd.DataFrame


class EnvelopeBudget(FavaExtensionBase):
    report_title = "Envelope Budget"

    @cached_property
    def jinja_env(self) -> jinja2.Environment:
        """Override jinja_env to support multi-page routing."""
        from flask import current_app

        if not current_app.jinja_loader:  # pragma: no cover
            raise ValueError("Expected Flask app to have jinja_loader.")

        # Create a custom loader that selects the right template based on page parameter
        class PageRoutingLoader(jinja2.BaseLoader):
            def __init__(self, extension_dir, base_loader):
                self.extension_dir = extension_dir
                self.base_loader = base_loader
                self.fs_loader = jinja2.FileSystemLoader(extension_dir / "templates")

            def get_source(self, environment, template):
                # Check if this is the main extension template request
                if template == "EnvelopeBudget.html":
                    # Get the page parameter from the request
                    page = request.args.get("page", "")

                    # Map page parameter to template file
                    template_map = {
                        "analytics": "Analytics.html",
                        "savings": "Savings.html",
                        "debt": "Debt.html",
                        "": "EnvelopeBudget.html",  # Default dashboard
                    }

                    # Select the appropriate template
                    template = template_map.get(page, "EnvelopeBudget.html")

                # Try to load from extension templates first
                try:
                    return self.fs_loader.get_source(environment, template)
                except jinja2.TemplateNotFound:
                    # Fall back to base loader (for Fava templates like _layout.html)
                    return self.base_loader.get_source(environment, template)

        routing_loader = PageRoutingLoader(self.extension_dir, current_app.jinja_loader)
        loader = jinja2.ChoiceLoader([routing_loader, current_app.jinja_loader])
        return current_app.jinja_env.overlay(loader=loader)

    # config is only loaded on fava start and will not be reloaed on file change
    def read_extension_config(self) -> ExtensionConfig:
        cfg = self.config if isinstance(self.config, dict) else {}

        procesed_config: ExtensionConfig = ExtensionConfig(budgets=[])

        for b in cfg.get("budgets", []):
            start_date_str = b.get("start date", "2000-01")  # TODO
            start_date = datetime.datetime.strptime(start_date_str, "%Y-%m").date()

            today = datetime.date.today()
            end_date = datetime.date(today.year, today.month, today.day)

            processed_budget_accounts = []
            for ba in b.get("budget accounts", ["Assets:*"]):
                processed_budget_accounts.append(re.compile(ba))

            processed_mappings = []
            for m in b.get("mappings", []):
                map_set = (re.compile(m.get("from")), m.get("to"))
                processed_mappings.append(map_set)

            processed_budget = BudgetConfig(
                name=b.get("name", ""),
                start_date=start_date,
                end_date=end_date,
                budget_accounts=processed_budget_accounts,
                mappings=processed_mappings,
                income_accounts=b.get("inc account", ""),  # TODO
                currency=b.get("currency", "USD"),  # TODO
            )
            procesed_config.budgets.append(processed_budget)

        return procesed_config

    def after_load_file(self) -> None:
        self.extension_config = self.read_extension_config()

        self.budgets = []

        for budget in self.extension_config.budgets:
            print(f"processiing budget {budget}")
            bc = self.process_budget(budget)
            self.budgets.append(bc)
        # print(self.budgets[0].top)
        # print(self.budgets[0].envelopes)

    def process_budget(self, cfg: BudgetConfig) -> BudgetCtx:
        months = []
        cur = cfg.start_date
        end = cfg.end_date
        while cur < end:
            months.append(f"{cur.year}-{str(cur.month).zfill(2)}")
            month = cur.month - 1 + 1
            year = cur.year + month // 12
            month = month % 12 + 1
            cur = datetime.date(year, month, 1)

        activity = self.calc_budget_accconut_activity(cfg)
        envelope_df = self.build_envelope_df(months, activity)
        top_df = self.build_top_df(cfg, months, activity)

        # Set available
        for index, row in envelope_df.iterrows():
            for index2, month in enumerate(months):
                if index2 == 0:
                    row[month, "available"] = (
                        row[month, "budgeted"] + row[month, "activity"]
                    )
                else:
                    prev_available = row[months[index2 - 1], "available"]
                    if prev_available > 0:
                        row[month, "available"] = (
                            prev_available
                            + row[month, "budgeted"]
                            + row[month, "activity"]
                        )
                    else:
                        row[month, "available"] = (
                            row[month, "budgeted"] + row[month, "activity"]
                        )
        # Set overspent
        for index, month in enumerate(months):
            if index == 0:
                top_df.loc["Overspent", month] = Decimal(0.00)
            else:
                overspent = Decimal(0.00)
                for index2, row in envelope_df.iterrows():
                    if row[months[index - 1], "available"] < Decimal(0.00):
                        overspent += Decimal(row[months[index - 1], "available"])
                top_df.loc["Overspent", month] = overspent

        # Set Budgeted for month
        for month in months:
            top_df.loc["Budgeted", month] = Decimal(
                -1 * envelope_df[month, "budgeted"].sum()
            )

        # Adjust Avail Income
        for index, month in enumerate(months):
            if index == 0:
                continue
            else:
                prev_month = months[index - 1]
                top_df.loc["Avail Income", month] = (
                    top_df.loc["Avail Income", month]
                    + top_df.loc["Avail Income", prev_month]
                    + top_df.loc["Overspent", prev_month]
                    + top_df.loc["Budgeted", prev_month]
                )

        # Set Budgeted in the future
        for index, month in enumerate(months):
            sum_total = top_df[month].sum()
            if (index == len(months) - 1) or sum_total < 0:
                top_df.loc["Budgeted Future", month] = Decimal(0.00)
            else:
                next_month = months[index + 1]
                opp_budgeted_next_month = top_df.loc["Budgeted", next_month] * -1
                if opp_budgeted_next_month < sum_total:
                    top_df.loc["Budgeted Future", month] = Decimal(
                        -1 * opp_budgeted_next_month
                    )
                else:
                    top_df.loc["Budgeted Future", month] = Decimal(-1 * sum_total)

        # Set to be budgeted
        for index, month in enumerate(months):
            top_df.loc["To Be Budgeted", month] = Decimal(top_df[month].sum())

        return BudgetCtx(months=months, top=top_df, envelopes=envelope_df)

    def bootstrap(self, id: int, month: Month):
        if not 0 <= id < len(self.budgets):
            raise FavaAPIError(f"invalid dashboard ID: {id}, maybe no budgets defined")
        return {
            "budgets": self.extension_config.budgets,
            "months": self.budgets[id].months,
            "top": self.generate_income_query_tables(self.budgets[id].top, month),
            "envelopes": self.generate_envelope_query_tables(
                self.budgets[id].envelopes, month
            ),
        }

    def build_top_df(self, cfg, months, balances) -> pd.DataFrame:
        df = pd.DataFrame(columns=months)

        # Calculate Starting Balance Income
        starting_balance = Decimal(0.0)
        query_str = (
            f"select account, convert(sum(position),'{cfg.currency}')"
            + f" from close on {months[0]}-01 group by 1 order by 1;"
        )
        rows = query.run_query(
            self.ledger.all_entries,
            self.ledger.options,
            query_str,
            numberify=True,
        )
        for row in rows[1]:
            if any(regexp.match(row[0]) for regexp in cfg.budget_accounts):
                if row[1] is not None:
                    starting_balance += row[1]
        print(starting_balance)

        df.loc["Avail Income", months[0]] = starting_balance

        df = df.fillna(Decimal(0.00))

        print(df)

        for account in balances.keys():
            if account != "Income":
                continue
            for month in balances[account]:
                month_str = f"{str(month[0])}-{str(month[1]).zfill(2)}"
                total = balances[account].get(month) * -1
                df.loc["Avail Income", month_str] = Decimal(total)

        print(df)

        return df

    def build_envelope_df(self, months, balances) -> pd.DataFrame:
        column_index = pd.MultiIndex.from_product(
            [months, ["budgeted", "activity", "available"]],
            names=["Month", "col"],
        )
        df = pd.DataFrame(columns=column_index)
        df.index.name = "Envelopes"

        for account in balances.keys():
            if account == "Income":
                continue
            for month in balances[account]:
                month_str = f"{str(month[0])}-{str(month[1]).zfill(2)}"
                total = balances[account].get(month) * -1
                df.loc[account, (month_str, "activity")] = amount.Decimal(total)

        df = df.fillna(Decimal(0.00))

        # Apply allocations from custom "envelope" "allocate" directives
        self._apply_allocations(df, months)

        # Set available
        for index, row in df.iterrows():
            for index2, month in enumerate(months):
                if index2 == 0:
                    row[month, "available"] = (
                        row[month, "budgeted"] + row[month, "activity"]
                    )
                else:
                    prev_available = row[months[index2 - 1], "available"]
                    if prev_available > 0:
                        row[month, "available"] = (
                            prev_available
                            + row[month, "budgeted"]
                            + row[month, "activity"]
                        )
                    else:
                        row[month, "available"] = (
                            row[month, "budgeted"] + row[month, "activity"]
                        )
        return df

    def _apply_allocations(self, df: pd.DataFrame, months: list[str]) -> None:
        """Apply budget allocations from custom "envelope" "allocate" directives."""
        for entry in self.ledger.all_entries:
            if not isinstance(entry, data.Custom):
                continue
            if entry.type != "envelope":
                continue
            if len(entry.values) < 3:
                continue
            if entry.values[0].value != "allocate":
                continue

            # Parse the allocation: account and amount
            account = entry.values[1].value
            try:
                alloc_amount = Decimal(str(entry.values[2].value))
            except (ValueError, TypeError):
                continue

            month_str = f"{entry.date.year}-{entry.date.month:02}"

            # Only apply if month is in our budget range
            if month_str not in months:
                continue

            # Ensure the account row exists
            if account not in df.index:
                for m in months:
                    df.loc[account, (m, "budgeted")] = Decimal(0)
                    df.loc[account, (m, "activity")] = Decimal(0)
                    df.loc[account, (m, "available")] = Decimal(0)

            # Add the allocation to the budgeted column
            current = df.loc[account, (month_str, "budgeted")]
            df.loc[account, (month_str, "budgeted")] = current + alloc_amount

    def calc_budget_accconut_activity(
        self, cfg
    ) -> dict[Account, dict[MonthTuple, amount.Decimal]]:
        acctypes = options.get_account_types(self.ledger.options)

        balances = defaultdict(lambda: defaultdict(inventory.Inventory))
        for entry in data.filter_txns(self.ledger.all_entries):
            # Check entry in date range
            if entry.date < cfg.start_date or entry.date > cfg.end_date:
                continue
            month = (entry.date.year, entry.date.month)

            contains_budget_accounts = False
            for posting in entry.postings:
                if any(regexp.match(posting.account) for regexp in cfg.budget_accounts):
                    contains_budget_accounts = True
                    break
            if not contains_budget_accounts:
                continue

            for posting in entry.postings:
                account = posting.account
                for regexp, target_account in cfg.mappings:
                    if regexp.match(account):
                        account = target_account
                        break
                account_type = account_types.get_account_type(account)
                if posting.units.currency != cfg.currency:
                    orig = posting.units.number
                    if posting.price is not None:
                        converted = posting.price.number * orig
                        posting = data.Posting(
                            posting.account,
                            amount.Amount(converted, cfg.currency),
                            posting.cost,
                            None,
                            posting.flag,
                            posting.meta,
                        )
                    else:
                        continue

                if account_type == acctypes.income or (
                    any(regexp.match(account) for regexp in cfg.income_accounts)
                ):
                    account = "Income"
                elif any(
                    regexp.match(posting.account) for regexp in cfg.budget_accounts
                ):
                    continue

                balances[account][month].add_position(posting)

        # Reduce the final balances to numbers
        sbalances: dict[Account, dict[MonthTuple, amount.Decimal]] = defaultdict(dict)
        for account, months in sorted(balances.items()):
            for month, balance in sorted(months.items()):
                year, mth = month
                date = datetime.date(year, mth, 1)
                balance = balance.reduce(convert.get_value, self.ledger.prices, date)
                balance = balance.reduce(
                    convert.convert_position,
                    cfg.currency,
                    self.ledger.prices,
                    date,
                )
                try:
                    pos = balance.get_only_position()
                except AssertionError:
                    raise
                total = pos.units.number if pos and pos.units else amount.Decimal(0)
                sbalances[account][month] = total

        return sbalances

    # def get_currencies(self):
    #     if "currencies" in self.config:
    #         return self.config["currencies"]
    #     else:
    #         return None

    # def check_month_in_available_months(self, month, currency):
    #     if month:
    #         if month in self.get_budgets_months_available(currency):
    #             return True
    #     return False

    # def generate_budget_df(self, currency):
    #     self.currency = currency
    #     module = BeancountEnvelope(
    #         g.ledger.all_entries, self.ledger.options, self.currency
    #     )
    #     (
    #         self.income_tables,
    #         self.envelope_tables,
    #         self.currency,
    #     ) = module.envelope_tables()

    def get_budget_months(self, id: int):
        if not 0 <= id < len(self.budgets):
            raise FavaAPIError(f"invalid dashboard ID: {id}, maybe no budgets defined")
        return self.budgets[id].months

    def generate_income_query_tables(self, df, month):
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

    def generate_envelope_query_tables(self, df, month):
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

    def get_spending_trends_data(self, budget_id: int) -> dict:
        """Return spending trends by category (envelope) over all months.

        Args:
            budget_id: The budget ID to query

        Returns:
            Dict with format: {
                "labels": ["2024-01", "2024-02", ...],
                "datasets": [
                    {"label": "Groceries", "data": [100, 120, ...]},
                    ...
                ]
            }
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        budget_ctx = self.budgets[budget_id]
        months = budget_ctx.months
        envelopes_df = budget_ctx.envelopes

        # Build datasets for each envelope account
        datasets = []
        for account in envelopes_df.index:
            data = []
            for month in months:
                activity = envelopes_df.loc[account, (month, "activity")]
                # Convert Decimal to float for JSON serialization
                # Use absolute value since activity is negative for expenses
                data.append(float(abs(activity)))

            datasets.append({"label": account, "data": data})

        return {"labels": months, "datasets": datasets}

    def get_budget_vs_actual_data(self, budget_id: int) -> dict:
        """Return budget vs actual spending comparison by category.

        Uses the most recent month with data.

        Args:
            budget_id: The budget ID to query

        Returns:
            Dict with format: {
                "labels": ["Category1", ...],
                "budgeted": [100, ...],
                "actual": [95, ...]
            }
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        budget_ctx = self.budgets[budget_id]
        envelopes_df = budget_ctx.envelopes

        # Use the most recent month
        months = budget_ctx.months
        if not months:
            return {"labels": [], "budgeted": [], "actual": []}

        recent_month = months[-1]

        labels = []
        budgeted = []
        actual = []

        for account in envelopes_df.index:
            labels.append(account)
            budgeted_val = envelopes_df.loc[account, (recent_month, "budgeted")]
            activity_val = envelopes_df.loc[account, (recent_month, "activity")]

            # Convert Decimal to float for JSON serialization
            # Note: activity is negative for expenses, so use abs to show as positive
            budgeted.append(float(budgeted_val))
            actual.append(float(abs(activity_val)))

        return {"labels": labels, "budgeted": budgeted, "actual": actual}

    def get_category_breakdown(self, budget_id: int, month: str) -> dict:
        """Return spending breakdown by category for a specific month.

        Args:
            budget_id: The budget ID to query
            month: Month string in "YYYY-MM" format

        Returns:
            Dict with format: {
                "labels": ["Cat1", ...],
                "data": [50, 30, 20, ...]
            }
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        budget_ctx = self.budgets[budget_id]
        envelopes_df = budget_ctx.envelopes

        # Validate month is in available months
        if month not in budget_ctx.months:
            raise FavaAPIError(f"invalid month: {month}, not in budget range")

        labels = []
        data = []

        for account in envelopes_df.index:
            activity_val = envelopes_df.loc[account, (month, "activity")]
            # Only include categories with non-zero activity
            if activity_val != Decimal(0):
                labels.append(account)
                # Convert to absolute value since expenses are negative
                data.append(float(abs(activity_val)))

        return {"labels": labels, "data": data}

    def get_savings_summary(self, budget_id: int) -> dict:
        """Return savings summary statistics.

        Args:
            budget_id: The budget ID to query

        Returns:
            Dict with summary statistics including total saved, average monthly,
            current rate, and best month.
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        budget_ctx = self.budgets[budget_id]
        top_df = budget_ctx.top
        months = budget_ctx.months

        if not months:
            return {
                "total_saved": 0.0,
                "avg_monthly": 0.0,
                "current_rate": 0.0,
                "best_month": {"month": "N/A", "rate": 0.0},
            }

        # Calculate savings for each month (income - budgeted)
        savings_per_month = []
        savings_rates = []

        for month in months:
            income = float(top_df.loc["Avail Income", month])
            budgeted = float(top_df.loc["Budgeted", month])
            savings = income + budgeted  # budgeted is negative

            # Calculate savings rate
            rate = (savings / income * 100) if income > 0 else 0.0

            savings_per_month.append(savings)
            savings_rates.append((month, rate))

        total_saved = sum(savings_per_month)
        avg_monthly = total_saved / len(months) if months else 0.0

        # Find best month
        best_month_data = max(savings_rates, key=lambda x: x[1])
        current_rate = savings_rates[-1][1] if savings_rates else 0.0

        return {
            "total_saved": total_saved,
            "avg_monthly": avg_monthly,
            "current_rate": current_rate,
            "best_month": {"month": best_month_data[0], "rate": best_month_data[1]},
        }

    def get_income_vs_expenses_data(self, budget_id: int) -> dict:
        """Return income vs expenses data over time.

        Args:
            budget_id: The budget ID to query

        Returns:
            Dict with labels (months), income, and expenses arrays.
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        budget_ctx = self.budgets[budget_id]
        top_df = budget_ctx.top
        months = budget_ctx.months

        income = []
        expenses = []

        for month in months:
            income_val = float(top_df.loc["Avail Income", month])
            budgeted_val = float(top_df.loc["Budgeted", month])

            income.append(income_val)
            # Budgeted is negative, so negate to get positive expenses
            expenses.append(abs(budgeted_val))

        return {"labels": months, "income": income, "expenses": expenses}

    def get_savings_rate_data(self, budget_id: int) -> dict:
        """Return savings rate trend data.

        Args:
            budget_id: The budget ID to query

        Returns:
            Dict with labels (months), rates, and average.
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        budget_ctx = self.budgets[budget_id]
        top_df = budget_ctx.top
        months = budget_ctx.months

        rates = []

        for month in months:
            income = float(top_df.loc["Avail Income", month])
            budgeted = float(top_df.loc["Budgeted", month])
            savings = income + budgeted  # budgeted is negative

            # Calculate savings rate
            rate = (savings / income * 100) if income > 0 else 0.0
            rates.append(rate)

        average_rate = sum(rates) / len(rates) if rates else 0.0

        return {"labels": months, "rates": rates, "average": average_rate}

    def get_debt_accounts(self, budget_id: int) -> list[dict]:
        """Return list of debt accounts (liabilities).

        Args:
            budget_id: The budget ID to query

        Returns:
            List of dicts with account, balance, and currency.
        """
        if not 0 <= budget_id < len(self.budgets):
            raise FavaAPIError(
                f"invalid budget ID: {budget_id}, maybe no budgets defined"
            )

        cfg = self.extension_config.budgets[budget_id]

        # Query for all liability accounts
        query_str = (
            f"select account, convert(sum(position),'{cfg.currency}') "
            f"from close on {cfg.end_date.strftime('%Y-%m-%d')} "
            "where account ~ '^Liabilities:' "
            "group by 1 order by 1;"
        )

        rows = query.run_query(
            self.ledger.all_entries,
            self.ledger.options,
            query_str,
            numberify=True,
        )

        debts = []
        for row in rows[1]:
            account = row[0]
            balance = row[1] if row[1] is not None else Decimal(0)

            # Liabilities have negative balances (credit accounts)
            # Show as positive amounts for debt
            if balance < 0:
                debts.append(
                    {
                        "account": account,
                        "balance": float(abs(balance)),
                        "currency": cfg.currency,
                    }
                )

        return debts
