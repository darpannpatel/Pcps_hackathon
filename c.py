"""BudgetBuddy - Section C: Financial Analytics (DD/MM/YYYY dates, MM/YYYY months)."""

import calendar
from collections import defaultdict
from datetime import date, datetime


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


def average_daily(expenses, month):
    mon, year = map(int, month.split("/"))
    today = date.today()
    days = today.day if (year, mon) == (today.year, today.month) else calendar.monthrange(year, mon)[1]
    return total(in_month(expenses, month)) / days


def compare(income, expenses):
    earned, spent = total(income), total(expenses)
    status = "Overspending" if spent > earned else ("Break-even" if spent == earned else "Saving")
    return {
        "income": earned, "expense": spent, "difference": earned - spent,
        "percent_spent": spent / earned * 100 if earned else None, "status": status,
    }


def show_analytics(income, expenses, month=None):
    month = month or date.today().strftime("%m/%Y")
    inc, exp = in_month(income, month), in_month(expenses, month)
    print(f"\n===== Analytics for {month} =====")
    print("Top 3 categories:")
    for rank, (name, amt) in enumerate(top_categories(exp), 1):
        print(f"  {rank}. {name}: Rs {amt:,.2f}")
    if not exp:
        print("  No expenses recorded.")
    print(f"Total monthly expenses: Rs {total(exp):,.2f}")
    print(f"Savings this month:     Rs {savings(inc, exp):,.2f}")
    print(f"Savings overall:        Rs {savings(income, expenses):,.2f}")
    all_months = monthly_totals(expenses)
    if all_months:
        print("All monthly totals:     " + ", ".join(f"{m}: Rs {a:,.2f}" for m, a in all_months.items()))
    ties = highest_expenses(exp)
    if ties:
        print("Highest expense(s):     " + "; ".join(f"{t['description']} (Rs {float(t['amount']):,.2f} on {t['date']})" for t in ties))
    print(f"Average daily expense:  Rs {average_daily(expenses, month):,.2f}")
    res = compare(inc, exp)
    print(f"Income Rs {res['income']:,.2f} vs Expense Rs {res['expense']:,.2f} -> {res['status']}")
    if res["percent_spent"] is not None:
        print(f"You spent {res['percent_spent']:.1f}% of your income.")


if __name__ == "__main__":
    demo_income = [{"user_id": "U1", "income_id": "I1", "source": "Salary", "date": "01/12/2026", "amount": 50000}]
    demo_expenses = [{"user_id": "U1", "expense_id": "E1", "category": "Food", "description": "Groceries", "date": "05/12/2026", "amount": 4000}]
    show_analytics(demo_income, demo_expenses, "12/2026")
