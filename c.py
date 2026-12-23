"""BudgetBuddy - Section C: Financial Analytics (DD/MM/YYYY dates, MM/YYYY months)."""

import calendar
from collections import defaultdict
from datetime import date, datetime

from tabulate import tabulate

TABLE_FMT = "grid"
CURRENCY = "Rs "


def in_month(records, month):
    return [r for r in records if month is None or r["date"][3:] == month]


def total(records):
    return sum(float(r["amount"]) for r in records)


def top_categories(expenses, n=3):
    sums = defaultdict(float)
    for e in expenses:
        sums[e["category"].strip().title()] += float(e["amount"])
    return sorted(sums.items(), key=lambda item: item[1], reverse=True)[:n]


def monthly_totals(expenses):
    sums = defaultdict(float)
    for e in expenses:
        sums[e["date"][3:]] += float(e["amount"])
    return dict(sorted(sums.items(), key=lambda item: datetime.strptime(item[0], "%m/%Y")))


def savings(income, expenses):
    return total(income) - total(expenses)


def highest_expenses(expenses):
    if not expenses:
        return []
    peak = max(float(e["amount"]) for e in expenses)
    return [e for e in expenses if float(e["amount"]) == peak]


def _month_days(month):
    mon, year = map(int, month.split("/"))
    today = date.today()
    return today.day if (year, mon) == (today.year, today.month) else calendar.monthrange(year, mon)[1]


def _fmt_money(amount):
    return f"{CURRENCY}{float(amount):,.2f}"


def average_daily(expenses, month):
    return total(in_month(expenses, month)) / _month_days(month)


def compare(income, expenses):
    earned, spent = total(income), total(expenses)
    status = "Overspending" if spent > earned else ("Break-even" if spent == earned else "Saving")
    return {
        "income": earned, "expense": spent, "difference": earned - spent,
        "percent_spent": spent / earned * 100 if earned else None, "status": status,
    }


def format_top_categories(expenses, n=3):
    rows = []
    spent = total(expenses)
    for rank, (name, amt) in enumerate(top_categories(expenses, n), 1):
        share = f"{amt / spent * 100:.1f}%" if spent else "0.0%"
        rows.append([rank, name, _fmt_money(amt), share])
    if not rows:
        return "No expenses recorded."
    return tabulate(
        rows,
        headers=["Rank", "Category", "Amount", "Share"],
        tablefmt=TABLE_FMT,
        colalign=("right", "left", "right", "right"),
    )


def format_monthly_totals(expenses):
    totals = monthly_totals(expenses)
    if not totals:
        return "No expenses recorded."
    rows = [[m, _fmt_money(amt)] for m, amt in totals.items()]
    return tabulate(
        rows,
        headers=["Month", "Total Expenses"],
        tablefmt=TABLE_FMT,
        colalign=("left", "right"),
    )


def format_savings(income, expenses):
    rows = [
        ["Total Income", _fmt_money(total(income))],
        ["Total Expenses", _fmt_money(total(expenses))],
        ["Savings", _fmt_money(savings(income, expenses))],
    ]
    return tabulate(
        rows,
        headers=["Metric", "Amount"],
        tablefmt=TABLE_FMT,
        colalign=("left", "right"),
    )


def format_highest_expenses(expenses):
    ties = highest_expenses(expenses)
    if not ties:
        return "No expenses recorded."
    rows = [
        [t.get("expense_id", "-"), t.get("date", "-"), t.get("category", "-"), t.get("description", "-"), _fmt_money(t["amount"])]
        for t in ties
    ]
    return tabulate(
        rows,
        headers=["ID", "Date", "Category", "Description", "Amount"],
        tablefmt=TABLE_FMT,
        colalign=("left", "left", "left", "left", "right"),
    )


def format_average_daily(expenses, month):
    spent = total(in_month(expenses, month))
    days = _month_days(month)
    avg = spent / days
    return tabulate(
        [[month, _fmt_money(spent), days, _fmt_money(avg)]],
        headers=["Month", "Total Expenses", "Days", "Avg Daily"],
        tablefmt=TABLE_FMT,
        colalign=("left", "right", "right", "right"),
    )


def format_comparison(income, expenses):
    res = compare(income, expenses)
    pct = f"{res['percent_spent']:.1f}%" if res["percent_spent"] is not None else "N/A"
    return tabulate(
        [[_fmt_money(res["income"]), _fmt_money(res["expense"]), _fmt_money(res["difference"]), pct, res["status"]]],
        headers=["Income", "Expense", "Difference", "Spent %", "Status"],
        tablefmt=TABLE_FMT,
        colalign=("right", "right", "right", "right", "left"),
    )


def show_analytics(income, expenses, month=None):
    month = month or date.today().strftime("%m/%Y")
    inc, exp = in_month(income, month), in_month(expenses, month)
    res = compare(inc, exp)
    pct = f"{res['percent_spent']:.1f}%" if res["percent_spent"] is not None else "N/A"
    summary_rows = [
        ["Total Income", _fmt_money(res["income"])],
        ["Total Monthly Expenses", _fmt_money(res["expense"])],
        ["Savings This Month", _fmt_money(savings(inc, exp))],
        ["Savings Overall", _fmt_money(savings(income, expenses))],
        ["Average Daily Expense", _fmt_money(average_daily(expenses, month))],
        ["Income Spent %", pct],
        ["Status", res["status"]],
    ]
    print(f"\n===== Analytics for {month} =====")
    print(tabulate(summary_rows, headers=["Metric", "Value"], tablefmt=TABLE_FMT, colalign=("left", "right")))

    print("\nTop 3 Categories:")
    print(format_top_categories(exp))

    if monthly_totals(expenses):
        print("\nAll Monthly Totals:")
        print(format_monthly_totals(expenses))

    if highest_expenses(exp):
        print("\nHighest Expense(s):")
        print(format_highest_expenses(exp))


if __name__ == "__main__":
    demo_income = [
        {"user_id": "U1", "income_id": "I1", "source": "Salary", "date": "01/11/2026", "amount": 50000},
        {"user_id": "U1", "income_id": "I2", "source": "Salary", "date": "01/12/2026", "amount": 50000},
        {"user_id": "U1", "income_id": "I3", "source": "Freelance", "date": "10/12/2026", "amount": 10000},
    ]
    demo_expenses = [
        {"user_id": "U1", "expense_id": "E1", "category": "Rent", "description": "Apartment", "date": "02/11/2026", "amount": 18000},
        {"user_id": "U1", "expense_id": "E2", "category": "Food", "description": "Groceries", "date": "08/11/2026", "amount": 5500},
        {"user_id": "U1", "expense_id": "E3", "category": "Rent", "description": "Apartment", "date": "02/12/2026", "amount": 18000},
        {"user_id": "U1", "expense_id": "E4", "category": "Food", "description": "Groceries", "date": "05/12/2026", "amount": 4000},
        {"user_id": "U1", "expense_id": "E5", "category": "Utilities", "description": "Internet & Power", "date": "12/12/2026", "amount": 2500},
    ]
    show_analytics(demo_income, demo_expenses, "12/2026")
