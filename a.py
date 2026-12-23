from datetime import datetime

DATE_FMT = "%d/%m/%Y"


class User:
    def __init__(self, uid, name, contact):
        self.uid, self.name, self.contact = uid, name, contact

    def to_dict(self):
        return {"user_id": self.uid, "name": self.name, "contact": self.contact}


class Income:
    def __init__(self, iid, uid, source, date, amount):
        self.iid, self.uid, self.source, self.date, self.amount = iid, uid, source, date, amount

    def to_dict(self):
        return {"user_id": self.uid, "income_id": self.iid, "source": self.source, "date": self.date, "amount": self.amount}

    def __str__(self):
        return f"[{self.iid}] {self.date} | {self.source} | Rs {self.amount:,.2f}"


users, incomes = {}, {}


def register(uid):
    uid, name, contact = uid.strip(), input("Name: ").strip().title(), input("Contact (10 digits): ").strip()
    if not uid or uid in users or not name or not (contact.isascii() and contact.isdigit() and len(contact) == 10):
        raise ValueError("Invalid user details or duplicate ID.")
    users[uid] = User(uid, name, contact)
    print(f"Registered {name} ({uid})")


def mine(uid):
    return [i for i in incomes.values() if i.uid == uid]


def add_income(uid, iid, source, date, amount):
    iid, source, date = iid.strip(), source.strip().title(), date.strip()
    datetime.strptime(date, DATE_FMT)
    amount = round(float(amount), 2)
    if not iid or not source or iid in incomes or amount <= 0:
        raise ValueError("Invalid income details or duplicate ID.")
    incomes[iid] = Income(iid, uid, source, date, amount)
    return incomes[iid]


def update_income(iid, uid=None):
    inc = incomes[iid]
    if uid is not None and inc.uid != uid:
        raise KeyError("Income ID does not belong to this user.")
    src = input("New Source (Enter to keep): ").strip().title()
    dt_str = input("New Date DD/MM/YYYY (Enter to keep): ").strip()
    amt_raw = input("New Amount (Enter to keep): ").strip()
    if dt_str:
        datetime.strptime(dt_str, DATE_FMT)
    amt = round(float(amt_raw), 2) if amt_raw else inc.amount
    if amt <= 0:
        raise ValueError("Amount must be greater than zero.")
    inc.source, inc.date, inc.amount = src or inc.source, dt_str or inc.date, amt
    return inc


def source_totals(uid):
    totals = {}
    for i in mine(uid):
        totals[i.source] = totals.get(i.source, 0.0) + i.amount
    return totals


if __name__ == "__main__":
    while True:
        print("\n1.Register 2.Add Income 3.History 4.Update 5.Total 6.Source-wise 0.Exit")
        ch = input("Choice: ").strip()
        if ch == "0":
            break
        try:
            if ch == "1":
                register(input("New User ID: "))
            elif ch == "2":
                uid = input("User ID: ").strip()
                if uid not in users:
                    register(uid)
                add_income(uid, input("Income ID: "), input("Source: "), input("Date (DD/MM/YYYY): "), input("Amount: "))
            elif ch == "3":
                for i in mine(input("User ID: ").strip()):
                    print(i)
            elif ch == "4":
                update_income(input("Income ID: ").strip(), uid=input("User ID: ").strip())
                print("Income updated.")
            elif ch == "5":
                print(f"Total: Rs {sum(i.amount for i in mine(input('User ID: ').strip())):,.2f}")
            elif ch == "6":
                for src, amt in source_totals(input("User ID: ").strip()).items():
                    print(f"{src}: Rs {amt:,.2f}")
        except (ValueError, KeyError) as exc:
            print(f"Error: {exc}")
