"""BudgetBuddy - Section D: Reports and Data Management."""

import csv
import json
from datetime import datetime
from pathlib import Path

try:
    import c as analytics
except ImportError:
    from my import c as analytics

DATA_DIR = Path(__file__).parent / "data"
REPORTS_DIR = Path(__file__).parent / "reports"
INCOME_FIELDS = ["user_id", "income_id", "source", "date", "amount"]


def _as_dicts(items):
    if items is None:
        return []
    if hasattr(items, "export_to_list"):
        return items.export_to_list()
    raw = items.values() if isinstance(items, dict) else items
    return [x.to_dict() if hasattr(x, "to_dict") else dict(x) for x in raw]


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def _read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _budget_info(expenses, limits, month):
    ordered = sorted(
        analytics.in_month(expenses, month),
        key=lambda e: (datetime.strptime(e["date"], "%d/%m/%Y"), e["expense_id"]),
    )
    spent = round(analytics.total(ordered), 2)
    limit = limits.get(month)
    if limit is None:
        return None, spent, None, "No Limit Set", []
    running, exceeding = 0.0, []
    for e in ordered:
        running = round(running + float(e["amount"]), 2)
        if running > limit:
            exceeding.append((e, running, round(running - limit, 2)))
    return limit, spent, round(limit - spent, 2), ("EXCEEDED" if spent > limit else "Within Budget"), exceeding


class store:
    def __init__(self, income=None, expense=None, monthly_limits=None, users=None, data_dir=DATA_DIR):
        self.income = _as_dicts(income)
        self.expense = _as_dicts(expense)
        self.monthly_limits = dict(monthly_limits if monthly_limits is not None else getattr(expense, "monthly_limits", {}))
        self.users = _as_dicts(users)
        self.data_dir = Path(data_dir)

    def store_users(self, filename="users.json"):
        return _write_json(self.data_dir / filename, self.users)

    def store_income(self, filename="incomes.csv"):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_dir / filename
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=INCOME_FIELDS)
            writer.writeheader()
            for r in self.income:
                writer.writerow({**r, "amount": f"{float(r['amount']):.2f}"})
        return path

    def store_expense(self, filename="expenses.json"):
        return _write_json(self.data_dir / filename, self.expense)

    def store_budget_limits(self, filename="monthly_limits.json"):
        return _write_json(self.data_dir / filename, self.monthly_limits)


class load:
    def __init__(self, data_dir=DATA_DIR):
        self.data_dir = Path(data_dir)

    def load_users(self, filename="users.json"):
        return _read_json(self.data_dir / filename, [])

    def load_income(self, filename="incomes.csv"):
        path = self.data_dir / filename
        if not path.exists():
            return []
        with open(path, encoding="utf-8", newline="") as f:
            return [{**r, "amount": round(float(r["amount"]), 2)} for r in csv.DictReader(f)]

    def load_expense(self, filename="expenses.json", manager=None):
        expenses = _read_json(self.data_dir / filename, [])
        if manager is not None:
            manager.load_from_list(expenses)
        return expenses

    def load_budget_limits(self, filename="monthly_limits.json", manager=None):
        limits = {k: round(float(v), 2) for k, v in _read_json(self.data_dir / filename, {}).items()}
        if manager is not None:
            manager.monthly_limits = dict(limits)
        return limits

    def load_all(self, manager=None):
        return self.load_income(), self.load_expense(manager=manager), self.load_budget_limits(manager=manager)


def _save_report(reports_dir, filename, lines):
    text = "\n".join(lines) + "\n"
    out = Path(reports_dir) / filename
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out, text


def generate_monthly_budget_report(expenses, monthly_limits, month, reports_dir=REPORTS_DIR):
    exp_list = _as_dicts(expenses)
    limit, spent, rem, status, exceeding = _budget_info(exp_list, monthly_limits, month)
    lines = [
        f"===== Monthly Budget Report ({month}) =====",
        f"Budget Limit : {'Not Set' if limit is None else f'Rs {limit:,.2f}'}",
        f"Total Spent  : Rs {spent:,.2f}",
        f"Remaining    : {'-' if rem is None else f'Rs {rem:,.2f}'}",
        f"Status       : {status}",
    ]
    if exceeding:
        lines += ["\nExpenses Exceeding Budget:"] + [
            f"  - [{e['expense_id']}] {e['date']} | {e['category']} | Rs {e['amount']:,.2f} (Running: Rs {r:,.2f}, Over: Rs {o:,.2f})"
            for e, r, o in exceeding
        ]
    elif limit is not None:
        lines.append("\nAll expenses are within the monthly budget.")
    return _save_report(reports_dir, f"budget_report_{month.replace('/', '-')}.txt", lines)


def generate_text_report(income, expenses, monthly_limits=None, month=None, reports_dir=REPORTS_DIR):
    inc_list, exp_list = _as_dicts(income), _as_dicts(expenses)
    limits = dict(monthly_limits if monthly_limits is not None else getattr(expenses, "monthly_limits", {}))
    sc_inc, sc_exp = analytics.in_month(inc_list, month), analytics.in_month(exp_list, month)
    comp = analytics.compare(sc_inc, sc_exp)
    lines = [
        f"===== Financial Report ({month or 'All Time'}) =====",
        f"Total Income   : Rs {comp['income']:,.2f}",
        f"Total Expenses : Rs {comp['expense']:,.2f}",
        f"Total Savings  : Rs {comp['difference']:,.2f}",
        f"Status         : {comp['status']}",
    ]
    if comp["percent_spent"] is not None:
        lines.append(f"Spent %        : {comp['percent_spent']:.1f}%")
    lines += ["\nIncome Records:"] + ([f"  [{r['income_id']}] {r['date']} | {r['source']} | Rs {float(r['amount']):,.2f}" for r in sc_inc] or ["  None"])
    lines += ["\nExpense Records:"] + ([f"  [{e['expense_id']}] {e['date']} | {e['category']} | {e['description']} | Rs {float(e['amount']):,.2f}" for e in sc_exp] or ["  None"])
    if sc_exp:
        lines += ["\nTop 3 Categories:"] + [f"  {i}. {k}: Rs {v:,.2f}" for i, (k, v) in enumerate(analytics.top_categories(sc_exp), 1)]
        lines.append("Highest Expense(s): " + "; ".join(f"{t['description']} (Rs {float(t['amount']):,.2f} on {t['date']})" for t in analytics.highest_expenses(sc_exp)))
        m_list = [month] if month else sorted({e["date"][3:] for e in sc_exp}, key=lambda m: datetime.strptime(m, "%m/%Y"))
        lines += [f"Avg Daily ({m}): Rs {analytics.average_daily(exp_list, m):,.2f}" for m in m_list]
    months = [month] if month else sorted({e["date"][3:] for e in sc_exp} | set(limits), key=lambda m: datetime.strptime(m, "%m/%Y"))
    lines.append("\nBudget Status:")
    for m in months:
        lim, sp, _, st, _ = _budget_info(exp_list, limits, m)
        lines.append(f"  {m}: Spent Rs {sp:,.2f} / Limit {'Not Set' if lim is None else f'Rs {lim:,.2f}'} -> {st}")
    if not months:
        lines.append("  No budgets or expenses recorded.")
    return _save_report(reports_dir, f"financial_report_{month.replace('/', '-') if month else 'all'}.txt", lines)


if __name__ == "__main__":
    try:
        from b import ExpenseManager
    except ImportError:
        from my.b import ExpenseManager
    demo_dir, demo_reports = Path(__file__).parent / "demo_data", Path(__file__).parent / "demo_reports"
    demo_inc = [{"user_id": "U1", "income_id": "I1", "source": "Salary", "date": "01/12/2026", "amount": 50000}]
    mgr = ExpenseManager()
    mgr.add_expense("E1", "Food", "Groceries", "05/12/2026", 4000, user_id="U1")
    mgr.add_expense("E2", "Rent", "Apartment", "01/12/2026", 18000, user_id="U1")
    mgr.set_monthly_limit("12/2026", 20000)
    s = store(demo_inc, mgr, data_dir=demo_dir)
    s.store_income(); s.store_expense(); s.store_budget_limits()
    re_mgr = ExpenseManager()
    inc, _, lim = load(data_dir=demo_dir).load_all(manager=re_mgr)
    print(generate_monthly_budget_report(re_mgr, lim, "12/2026", reports_dir=demo_reports)[1])
    print(generate_text_report(inc, re_mgr, lim, month="12/2026", reports_dir=demo_reports)[1])
