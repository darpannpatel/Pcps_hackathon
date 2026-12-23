"""BudgetBuddy CLI - connects a.py, b.py, c.py, and d.py."""

from datetime import date, datetime

import a, b, c, d

DATA_DIR, REPORTS_DIR = d.DATA_DIR, d.REPORTS_DIR
manager, active_uid = b.ExpenseManager(), None


def ask_month(allow_blank=False):
    default = date.today().strftime("%m/%Y")
    while True:
        raw = input(f"Month MM/YYYY [{'Enter for all' if allow_blank else default}]: ").strip()
        if not raw:
            return None if allow_blank else default
        try:
            datetime.strptime(raw, "%m/%Y")
            return raw
        except ValueError:
            print("  Use MM/YYYY (e.g., 12/2026).")


def need_user():
    if active_uid not in a.users:
        print("  Register/select a user first (A -> 1 or 7).")
        return False
    return True


def my_expenses():
    return [e for e in manager.expenses if not e.user_id or e.user_id == active_uid]


def save(part="all"):
    s = d.store(a.incomes, manager, users=a.users, data_dir=DATA_DIR)
    if part in ("all", "users"): s.store_users()
    if part in ("all", "income"): return s.store_income()
    if part in ("all", "expense"): return s.store_expense()
    if part in ("all", "budget"): s.store_budget_limits()


def load_all():
    global active_uid
    ldr = d.load(data_dir=DATA_DIR)
    a.users.clear()
    a.users.update({u["user_id"]: a.User(u["user_id"], u["name"], u["contact"]) for u in ldr.load_users() if u["user_id"]})
    a.incomes.clear()
    a.incomes.update({r["income_id"]: a.Income(r["income_id"], r["user_id"], r["source"], r["date"], r["amount"]) for r in ldr.load_income()})
    ldr.load_expense(manager=manager)
    ldr.load_budget_limits(manager=manager)
    if a.users and active_uid not in a.users:
        active_uid = next(iter(a.users))


def menu_a():
    global active_uid
    while True:
        print("\nA: 1.Register 2.Add Income 3.History 4.Update 5.Total 6.Source-wise 7.Switch User 0.Back")
        ch = input("Choice: ").strip()
        if ch == "0": return
        try:
            if ch == "1":
                uid = input("New User ID: ").strip()
                a.register(uid); active_uid = uid; save("users")
            elif ch == "7":
                for uid, u in a.users.items():
                    print(f"  [{'*' if uid == active_uid else ' '}] {uid} - {u.name} ({u.contact})")
                t = input("Switch to (Enter to cancel): ").strip()
                if t:
                    if t not in a.users: raise KeyError("User ID not found.")
                    active_uid = t
            elif not need_user():
                continue
            elif ch == "2":
                a.add_income(active_uid, input("Income ID: "), input("Source: "), input("Date (DD/MM/YYYY): "), input("Amount: "))
                save("income"); print("  Income recorded.")
            elif ch == "3":
                for i in a.mine(active_uid): print(f"  {i}")
            elif ch == "4":
                a.update_income(input("Income ID: ").strip(), uid=active_uid); save("income"); print("  Updated.")
            elif ch == "5":
                print(f"  Total: Rs {sum(i.amount for i in a.mine(active_uid)):,.2f}")
            elif ch == "6":
                for src, amt in a.source_totals(active_uid).items(): print(f"  {src}: Rs {amt:,.2f}")
        except (ValueError, KeyError) as exc:
            print(f"  Error: {exc}")


def menu_b():
    while True:
        print("\nB: 1.Add 2.Display 3.Search 4.Update/Delete 5.Set Limit 6.Exceeding 0.Back")
        ch = input("Choice: ").strip()
        if ch == "0": return
        if not need_user(): continue
        try:
            if ch == "1":
                print(" ", manager.add_expense(input("Expense ID: "), input("Category: "), input("Description: "), input("Date (DD/MM/YYYY): "), input("Amount: "), user_id=active_uid))
                save("expense")
            elif ch == "2":
                manager.display_all_expenses(my_expenses())
            elif ch == "3":
                mode = input("By (1) ID (2) Category: ").strip()
                if mode == "1":
                    e = manager.search_by_id(input("Expense ID: "))
                    print(f"  {e}" if e and (not e.user_id or e.user_id == active_uid) else "  Not found.")
                elif mode == "2":
                    manager.display_all_expenses([e for e in manager.search_by_category(input("Category: ")) if not e.user_id or e.user_id == active_uid])
            elif ch == "4":
                eid = input("Expense ID: ").strip()
                e = manager.search_by_id(eid)
                if not e or (e.user_id and e.user_id != active_uid): raise KeyError("Expense ID not found.")
                act = input("(1) Update (2) Delete: ").strip()
                if act == "1":
                    manager.update_expense(eid, input("Category: ").strip() or None, input("Description: ").strip() or None, input("Date (DD/MM/YYYY): ").strip() or None, input("Amount: ").strip() or None)
                elif act == "2":
                    manager.delete_expense(eid)
                save("expense")
            elif ch == "5":
                m = ask_month()
                print(f"  Limit for {m}: Rs {manager.set_monthly_limit(m, input('Limit: ')):,.2f}")
                save("budget")
            elif ch == "6":
                r = manager.find_exceeding_expenses(ask_month(), user_id=active_uid)
                print(f"  {r['month']}: Rs {r['total_spent']:,.2f} / Rs {r['limit']:,.2f} ({'EXCEEDED' if r['is_exceeded'] else 'Within Budget'})")
                if r["exceeding_expenses"]: manager.display_all_expenses(r["exceeding_expenses"])
        except (ValueError, KeyError) as exc:
            print(f"  Error: {exc}")


def menu_c():
    while True:
        print("\nC: 1.Top 3 2.Monthly 3.Savings 4.Highest 5.Avg Daily 6.Compare 7.Full Summary 0.Back")
        ch = input("Choice: ").strip()
        if ch == "0": return
        if not need_user(): continue
        inc, exp = [i.to_dict() for i in a.mine(active_uid)], [e.to_dict() for e in my_expenses()]
        if ch == "1":
            for i, (k, v) in enumerate(c.top_categories(exp), 1): print(f"  {i}. {k}: Rs {v:,.2f}")
        elif ch == "2":
            for m, v in c.monthly_totals(exp).items(): print(f"  {m}: Rs {v:,.2f}")
        elif ch == "3":
            print(f"  Savings: Rs {c.savings(inc, exp):,.2f}")
        elif ch == "4":
            for t in c.highest_expenses(exp): print(f"  [{t['expense_id']}] {t['date']} | {t['description']} | Rs {t['amount']:,.2f}")
        elif ch == "5":
            m = ask_month(); print(f"  Avg Daily ({m}): Rs {c.average_daily(exp, m):,.2f}")
        elif ch == "6":
            r = c.compare(inc, exp); print(f"  Income Rs {r['income']:,.2f} vs Expense Rs {r['expense']:,.2f} -> {r['status']}")
        elif ch == "7":
            c.show_analytics(inc, exp, ask_month())


def menu_d():
    while True:
        print("\nD: 1.Save CSV 2.Save JSON 3.Load 4.Budget Report 5.Text Report 0.Back")
        ch = input("Choice: ").strip()
        if ch == "0": return
        try:
            if ch == "1": print(f"  Saved to {save('income')}")
            elif ch == "2": print(f"  Saved to {save('expense')}")
            elif ch == "3":
                load_all()
                print(f"  Loaded {len(a.users)} user(s), {len(a.incomes)} income(s), {len(manager.expenses)} expense(s).")
            elif ch in ("4", "5") and need_user():
                exp = [e.to_dict() for e in my_expenses()]
                if ch == "4":
                    p, txt = d.generate_monthly_budget_report(exp, manager.monthly_limits, ask_month(), reports_dir=REPORTS_DIR)
                else:
                    p, txt = d.generate_text_report([i.to_dict() for i in a.mine(active_uid)], exp, manager.monthly_limits, ask_month(True), reports_dir=REPORTS_DIR)
                print(f"{txt}  Saved to {p}")
        except (ValueError, KeyError, OSError) as exc:
            print(f"  Error: {exc}")


def main():
    load_all()
    menus = {"A": menu_a, "B": menu_b, "C": menu_c, "D": menu_d}
    while True:
        try:
            label = f"{active_uid} - {a.users[active_uid].name}" if active_uid in a.users else "No active user"
            ch = input(f"\n=== BudgetBuddy ({label}) | A.Income/pick user B.Expenses C.Analytics D.Reports Q.Quit: ").strip().upper()
            if ch in menus: menus[ch]()
            elif ch == "Q": save(); print("Saved. Goodbye!"); return
        except (KeyboardInterrupt, EOFError):
            print("\nExiting."); return


if __name__ == "__main__":
    main()
 