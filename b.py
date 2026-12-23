"""BudgetBuddy - Section B: Expense Management."""

from datetime import datetime

CURRENCY = "Rs "
DATE_FMT = "%d/%m/%Y"
MONTH_FMT = "%m/%Y"


class Expense:
    def __init__(self, expense_id, category, description, date, amount, user_id=""):
        expense_id = str(expense_id).strip().upper()
        category = str(category).strip().title()
        description = str(description).strip()
        date = str(date).strip()
        if not expense_id or not category or not description:
            raise ValueError("Expense ID, category, and description cannot be empty.")
        datetime.strptime(date, DATE_FMT)
        amount = round(float(amount), 2)
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        self.expense_id, self.category, self.description = expense_id, category, description
        self.date, self.amount, self.user_id = date, amount, str(user_id).strip()

    def get_month(self):
        return self.date[3:]

    def to_dict(self):
        return {
            "user_id": self.user_id, "expense_id": self.expense_id, "category": self.category,
            "description": self.description, "date": self.date, "amount": self.amount,
        }

    def __str__(self):
        return f"[{self.expense_id}] {self.date} | {self.category:<14} | {self.description:<22} | {CURRENCY}{self.amount:,.2f}"


class ExpenseManager:
    def __init__(self):
        self.expenses = []
        self.monthly_limits = {}

    def add_expense(self, expense_id, category, description, date, amount, user_id=""):
        if self.search_by_id(expense_id):
            raise ValueError(f"Expense ID '{expense_id}' already exists.")
        exp = Expense(expense_id, category, description, date, amount, user_id=user_id)
        self.expenses.append(exp)
        return exp

    def display_all_expenses(self, expense_list=None):
        records = self.expenses if expense_list is None else expense_list
        if not records:
            print("No expense records found.")
            return
        line = "-" * 76
        print(f"{line}\n{'ID':<10} {'Date':<12} {'Category':<14} {'Description':<22} {'Amount':>14}\n{line}")
        for e in records:
            print(f"{e.expense_id:<10} {e.date:<12} {e.category[:14]:<14} {e.description[:22]:<22} {CURRENCY}{e.amount:>11,.2f}")
        total = sum(e.amount for e in records)
        print(f"{line}\n{'Total':<61} {CURRENCY}{total:>11,.2f}\n{line}")

    def search_by_id(self, expense_id):
        target = str(expense_id).strip().upper()
        return next((e for e in self.expenses if e.expense_id == target), None)

    def search_by_category(self, category):
        target = str(category).strip().lower()
        return [e for e in self.expenses if e.category.lower() == target]

    def update_expense(self, expense_id, category=None, description=None, date=None, amount=None):
        exp = self.search_by_id(expense_id)
        if not exp:
            raise KeyError(f"Expense ID '{expense_id}' not found.")
        updated = Expense(
            exp.expense_id, exp.category if category is None else category,
            exp.description if description is None else description,
            exp.date if date is None else date,
            exp.amount if amount is None else amount, user_id=exp.user_id,
        )
        self.expenses[self.expenses.index(exp)] = updated
        return updated

    def delete_expense(self, expense_id):
        exp = self.search_by_id(expense_id)
        if not exp:
            raise KeyError(f"Expense ID '{expense_id}' not found.")
        self.expenses.remove(exp)
        return exp

    def set_monthly_limit(self, month, limit):
        month = str(month).strip()
        datetime.strptime(month, MONTH_FMT)
        limit = round(float(limit), 2)
        if limit <= 0:
            raise ValueError("Monthly limit must be greater than zero.")
        self.monthly_limits[month] = limit
        return limit

    def get_expenses_by_month(self, month, user_id=None):
        month = str(month).strip()
        return [
            e for e in self.expenses
            if e.get_month() == month and (user_id is None or not e.user_id or e.user_id == user_id)
        ]

    def find_exceeding_expenses(self, month, user_id=None):
        month = str(month).strip()
        if month not in self.monthly_limits:
            raise KeyError(f"No monthly budget limit set for {month}.")
        limit = self.monthly_limits[month]
        ordered = sorted(
            self.get_expenses_by_month(month, user_id=user_id),
            key=lambda e: (datetime.strptime(e.date, DATE_FMT), e.expense_id),
        )
        running, exceeding = 0.0, []
        for exp in ordered:
            running = round(running + exp.amount, 2)
            if running > limit:
                exceeding.append(exp)
        return {
            "month": month, "limit": limit, "total_spent": running,
            "is_exceeded": running > limit,
            "excess_amount": round(running - limit, 2) if running > limit else 0.0,
            "exceeding_expenses": exceeding,
        }

    def export_to_list(self):
        return [e.to_dict() for e in self.expenses]

    def load_from_list(self, data_list):
        loaded, seen = [], set()
        for item in data_list:
            exp = Expense(
                item["expense_id"], item["category"], item["description"],
                item["date"], item["amount"], user_id=item.get("user_id", ""),
            )
            if exp.expense_id in seen:
                raise ValueError(f"Duplicate Expense ID '{exp.expense_id}' in loaded data.")
            seen.add(exp.expense_id)
            loaded.append(exp)
        self.expenses = loaded
