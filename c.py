"""BudgetBuddy - Section C: Financial Analytics (DD/MM/YYYY dates, MM/YYYY months)."""

import calendar
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
import re

from tabulate import tabulate

TABLE_FMT = "grid"
CURRENCY = "Rs "
GRAPHS_DIR = Path(__file__).parent / "reports" / "graphs"
_COLORS = {
    "canvas": "#f8fafc",
    "card": "#ffffff",
    "card_edge": "#e2e8f0",
    "track": "#f1f5f9",
    "spine": "#cbd5e1",
    "blue": "#3b82f6",
    "deep_blue": "#1d4ed8",
    "navy": "#0f172a",
    "green": "#10b981",
    "red": "#ef4444",
    "rose": "#f43f5e",
    "amber": "#f59e0b",
    "dark_red": "#be123c",
    "violet": "#8b5cf6",
    "teal": "#06b6d4",
    "grid": "#e2e8f0",
    "text": "#0f172a",
    "muted": "#64748b",
    "cats": ["#2563eb", "#06b6d4", "#8b5cf6", "#10b981", "#f59e0b"],
}
_NON_INTERACTIVE_BACKENDS = {"agg", "cairo", "pdf", "pgf", "ps", "svg", "template"}

INVESTMENT_OPTIONS = (
    ("Savings Account", "Savings", "Very Low", 0.035, "#64748b"),
    ("Fixed Deposit (FD)", "FD", "Low", 0.07, "#06b6d4"),
    ("Govt. Bonds / PPF", "Bonds/PPF", "Low-Mod", 0.075, "#f59e0b"),
    ("Mutual Fund SIP", "MF SIP", "Moderate", 0.12, "#2563eb"),
    ("Stocks (Equity)", "Stocks", "High", 0.15, "#8b5cf6"),
)
_ALLOCATION_PROFILES = {
    "Conservative": (30, 35, 15, 15, 5),
    "Balanced": (15, 25, 15, 30, 15),
    "Growth": (10, 15, 10, 35, 30),
}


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


def _load_mpl():
    import matplotlib
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    return matplotlib, plt, FuncFormatter, MaxNLocator


def _safe_name(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(text).strip()).strip("_")


def _graph_path(output_dir, filename, prefix=""):
    stem = f"{_safe_name(prefix)}_{filename}" if prefix else filename
    path = Path(output_dir) / stem
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _new_figure(figsize, nrows=1, ncols=1, **subplot_kw):
    _, plt, FuncFormatter, MaxNLocator = _load_mpl()
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, **subplot_kw)
    fig.patch.set_facecolor(_COLORS["canvas"])
    return fig, axes, plt, FuncFormatter, MaxNLocator


def _style_axis(ax, title, FuncFormatter, axis="y", max_locator=None):
    ax.set_facecolor(_COLORS["card"])
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=_COLORS["navy"], pad=12, loc="left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(_COLORS["spine"])
    ax.spines["bottom"].set_color(_COLORS["spine"])
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.grid(axis=axis, color=_COLORS["grid"], linestyle="--", linewidth=0.75, alpha=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(colors=_COLORS["muted"], labelsize=8.8, pad=5, length=3)
    fmt = FuncFormatter(lambda val, _: f"{CURRENCY}{val:,.0f}")
    if axis == "y":
        ax.yaxis.set_major_formatter(fmt)
    else:
        ax.xaxis.set_major_formatter(fmt)
        if max_locator is not None:
            ax.xaxis.set_major_locator(max_locator(nbins=4))


def _empty_panel(ax, title, message="No expenses recorded."):
    ax.set_facecolor(_COLORS["card"])
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=_COLORS["navy"], pad=12, loc="left")
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=10, color=_COLORS["muted"], transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color(_COLORS["card_edge"])
        spine.set_linewidth(0.9)


def _pad_limits(ax, values, horizontal=False, extra_top=0.22):
    vals = list(values) or [0.0]
    low, high = min(0.0, min(vals)), max(0.0, max(vals))
    span = high - low
    if span == 0:
        lo, hi = 0.0, 100.0
    else:
        lo = low - span * 0.22 if low < 0 else 0.0
        hi = high + span * extra_top if high > 0 else span * 0.14
    if horizontal:
        ax.set_xlim(lo, hi)
    else:
        ax.set_ylim(lo, hi)


def _label_bars(ax, bars, labels, horizontal=False, offset=5, bbox=None):
    for bar, text in zip(bars, labels):
        val = bar.get_width() if horizontal else bar.get_height()
        if horizontal:
            ax.annotate(
                text,
                xy=(val, bar.get_y() + bar.get_height() / 2),
                xytext=(6, 0),
                textcoords="offset points",
                ha="left",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color=_COLORS["text"],
                bbox=bbox,
            )
        else:
            dy = offset if val >= 0 else -offset
            va = "bottom" if val >= 0 else "top"
            ax.annotate(
                text,
                xy=(bar.get_x() + bar.get_width() / 2, val),
                xytext=(0, dy),
                textcoords="offset points",
                ha="center",
                va=va,
                fontsize=8.5,
                fontweight="bold",
                color=_COLORS["text"],
                bbox=bbox,
            )


def _finalize_figure(fig, path, show=False):
    matplotlib, plt, _, _ = _load_mpl()
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor=_COLORS["canvas"], pad_inches=0.25)
    if show and matplotlib.get_backend().lower() not in _NON_INTERACTIVE_BACKENDS:
        try:
            plt.show()
        except Exception:
            pass
    plt.close(fig)
    return path


def _daily_totals(expenses, month):
    days = _month_days(month)
    buckets = [0.0] * days
    for e in in_month(expenses, month):
        day = int(e["date"][:2])
        if 1 <= day <= days:
            buckets[day - 1] += float(e["amount"])
    return list(range(1, days + 1)), buckets


def _status_color(status):
    return {
        "Saving": _COLORS["green"],
        "Overspending": _COLORS["rose"],
        "Break-even": _COLORS["amber"],
    }.get(status, _COLORS["blue"])


def _spread_positions(values, min_gap):
    """Nudge vertical label positions apart so nearby end-of-line labels never overlap."""
    if not values:
        return []
    indexed = sorted(enumerate(values), key=lambda item: item[1])
    placed = [y for _, y in indexed]
    for i in range(1, len(placed)):
        if placed[i] - placed[i - 1] < min_gap:
            placed[i] = placed[i - 1] + min_gap
    result = [0.0] * len(values)
    for (orig_idx, _), new_y in zip(indexed, placed):
        result[orig_idx] = new_y
    return result


def recommend_investments(amount, years=5, savings_rate=None):
    principal = round(float(amount), 2)
    years = int(years)
    if years < 1 or years > 40:
        raise ValueError("Projection years must be between 1 and 40.")

    if principal <= 0:
        profile = "Build Emergency Fund"
        weights = (0, 0, 0, 0, 0)
    elif savings_rate is not None and savings_rate < 15:
        profile = "Conservative"
        weights = _ALLOCATION_PROFILES[profile]
    elif savings_rate is None or savings_rate < 35:
        profile = "Balanced"
        weights = _ALLOCATION_PROFILES[profile]
    else:
        profile = "Growth"
        weights = _ALLOCATION_PROFILES[profile]

    base = max(principal, 0.0)
    options = []
    for (name, short_name, risk, rate, color), pct in zip(INVESTMENT_OPTIONS, weights):
        yearly = [round(base * ((1 + rate) ** yr), 2) for yr in range(years + 1)]
        rec_amt = round(base * pct / 100, 2)
        options.append({
            "name": name,
            "short_name": short_name,
            "risk": risk,
            "rate": rate,
            "allocation_pct": pct,
            "recommended_amount": rec_amt,
            "yearly_values": yearly,
            "projected_value": yearly[-1],
            "estimated_gain": round(yearly[-1] - base, 2),
            "color": color,
        })

    blended_rate = sum(opt["rate"] * opt["allocation_pct"] / 100 for opt in options)
    blended_yearly = [
        round(sum(opt["recommended_amount"] * ((1 + opt["rate"]) ** yr) for opt in options), 2)
        for yr in range(years + 1)
    ]
    return {
        "principal": principal,
        "years": years,
        "profile": profile,
        "savings_rate": savings_rate,
        "options": options,
        "blended_rate": blended_rate,
        "blended_yearly_values": blended_yearly,
        "blended_value": blended_yearly[-1],
        "blended_gain": round(blended_yearly[-1] - base, 2),
    }


def format_investment_recommendations(rec):
    if rec["principal"] <= 0:
        return (
            f"Profile: {rec['profile']} — No positive savings ({_fmt_money(rec['principal'])}) available to invest yet.\n"
            "Focus on reducing discretionary expenses to build an emergency buffer first."
        )
    yrs = rec["years"]
    rows = [
        [
            opt["name"],
            opt["risk"],
            f"{opt['rate'] * 100:.1f}%",
            f"{opt['allocation_pct']}%",
            _fmt_money(opt["recommended_amount"]),
            _fmt_money(opt["projected_value"]),
            _fmt_money(opt["estimated_gain"]),
        ]
        for opt in rec["options"]
    ]
    rate_note = f" | Savings Rate: {rec['savings_rate']:.1f}%" if rec["savings_rate"] is not None else ""
    header = (
        f"Recommended Profile: {rec['profile']}{rate_note} | "
        f"Investable Savings: {_fmt_money(rec['principal'])} | Horizon: {yrs} yr(s)"
    )
    table = tabulate(
        rows,
        headers=["Method", "Risk", "Rate", "Alloc", "Suggested", f"{yrs}y Value*", f"{yrs}y Gain*"],
        tablefmt=TABLE_FMT,
        colalign=("left", "left", "right", "right", "right", "right", "right"),
    )
    blend = (
        f"Recommended Mix ({rec['blended_rate'] * 100:.1f}% avg p.a.): "
        f"{_fmt_money(rec['blended_value'])} after {yrs} yr(s) (+{_fmt_money(rec['blended_gain'])} gain)\n"
        f"* If the full {_fmt_money(rec['principal'])} is invested in that method (annual compounding; illustrative only).\n"
        "Note: Actual returns vary; Mutual Fund SIPs and Stocks carry market risk."
    )
    return f"{header}\n{table}\n{blend}"


def _draw_top_categories(ax, expenses, FuncFormatter, MaxNLocator=None, n=3, title=None):
    items = top_categories(expenses, n)
    chart_title = title or f"Top {n} Categories"
    if not items:
        _empty_panel(ax, chart_title)
        return
    spent = total(expenses)
    y_labels = [f"#{rank} {name}" for rank, (name, _) in enumerate(items, 1)]
    amounts = [amt for _, amt in items]
    text_labels = [f"{_fmt_money(amt)} ({amt / spent * 100:.1f}%)" if spent else _fmt_money(amt) for amt in amounts]
    colors = [_COLORS["cats"][i % len(_COLORS["cats"])] for i in range(len(items))]
    track_max = spent if spent > 0 else max(amounts)
    ax.barh(y_labels, [track_max] * len(items), color=_COLORS["track"], height=0.56, zorder=1)
    bars = ax.barh(y_labels, amounts, color=colors, height=0.56, edgecolor="white", linewidth=0.8, zorder=2)
    ax.invert_yaxis()
    _style_axis(ax, chart_title, FuncFormatter, axis="x", max_locator=MaxNLocator)
    _pad_limits(ax, [max(amounts), track_max * 1.05], horizontal=True, extra_top=0.42)
    _label_bars(ax, bars, text_labels, horizontal=True)


def _draw_monthly_totals(ax, expenses, FuncFormatter, title="All Monthly Totals"):
    totals = monthly_totals(expenses)
    if not totals:
        _empty_panel(ax, title)
        return
    months = list(totals.keys())
    amounts = list(totals.values())
    bars = ax.bar(months, amounts, color=_COLORS["blue"], alpha=0.88, width=0.52, edgecolor="white", linewidth=0.9, zorder=2)
    if len(months) > 1:
        ax.plot(months, amounts, color=_COLORS["deep_blue"], linewidth=2.0, zorder=3)
        ax.scatter(months, amounts, s=42, facecolor="white", edgecolor=_COLORS["deep_blue"], linewidth=2.0, zorder=4)
        avg = sum(amounts) / len(amounts)
        ax.axhline(avg, color=_COLORS["amber"], linestyle="--", linewidth=1.2, alpha=0.9, zorder=1, label=f"Avg: {_fmt_money(avg)}")
        ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white", edgecolor=_COLORS["card_edge"])
    _style_axis(ax, title, FuncFormatter, axis="y")
    _pad_limits(ax, amounts, extra_top=0.28)
    _label_bars(
        ax,
        bars,
        [_fmt_money(amt) for amt in amounts],
        offset=12,
        bbox={"boxstyle": "round,pad=0.18", "facecolor": "white", "edgecolor": _COLORS["card_edge"], "linewidth": 0.6, "alpha": 0.96},
    )


def _draw_savings(ax, income, expenses, FuncFormatter, title="Income, Expenses & Savings"):
    earned, spent = total(income), total(expenses)
    saved = earned - spent
    labels = ["Total Income", "Total Expenses", "Savings"]
    values = [earned, spent, saved]
    colors = [_COLORS["green"], _COLORS["rose"], _COLORS["blue"] if saved >= 0 else _COLORS["dark_red"]]
    bars = ax.bar(labels, values, color=colors, width=0.5, edgecolor="white", linewidth=1.0, zorder=2)
    ax.axhline(0, color=_COLORS["spine"], linewidth=1.1, zorder=1)
    _style_axis(ax, title, FuncFormatter, axis="y")
    _pad_limits(ax, values, extra_top=0.28)
    _label_bars(ax, bars, [_fmt_money(v) for v in values], offset=6)
    if earned > 0:
        sr = saved / earned * 100
        badge_color = _COLORS["green"] if sr >= 0 else _COLORS["rose"]
        ax.text(
            0.98, 0.95,
            f"Savings Rate: {sr:.1f}%",
            ha="right", va="top", transform=ax.transAxes,
            fontsize=8.5, fontweight="bold", color=badge_color,
            bbox={"boxstyle": "round,pad=0.32", "facecolor": "#f8fafc", "edgecolor": badge_color, "linewidth": 0.9},
        )


def _draw_highest_expenses(ax, expenses, FuncFormatter, MaxNLocator=None, title="Highest Expense(s)"):
    ties = highest_expenses(expenses)
    if not ties:
        _empty_panel(ax, title)
        return
    y_labels = [
        f"[{t.get('expense_id', '-')}] {t.get('category', '-')}\n{t.get('description', '-')} • {t.get('date', '-')}"
        for t in ties
    ]
    amounts = [float(t["amount"]) for t in ties]
    bars = ax.barh(y_labels, amounts, color=_COLORS["rose"], alpha=0.9, height=0.44, edgecolor="white", linewidth=0.9, zorder=2)
    if len(ties) == 1:
        ax.set_ylim(0.85, -0.85)
    else:
        ax.invert_yaxis()
    _style_axis(ax, title, FuncFormatter, axis="x", max_locator=MaxNLocator)
    _pad_limits(ax, amounts, horizontal=True, extra_top=0.40)
    _label_bars(ax, bars, [_fmt_money(amt) for amt in amounts], horizontal=True)


def _draw_average_daily(ax, expenses, month, FuncFormatter, title=None):
    days_x, daily_vals = _daily_totals(expenses, month)
    spent = sum(daily_vals)
    days = len(days_x)
    avg = spent / days
    chart_title = title or f"Daily Expenses vs Average ({month})"
    bar_colors = [_COLORS["rose"] if v > avg else _COLORS["blue"] for v in daily_vals]
    ax.bar(days_x, daily_vals, color=bar_colors, alpha=0.88, width=0.72, edgecolor="white", linewidth=0.4, zorder=2)
    ax.axhline(avg, color=_COLORS["navy"], linestyle="--", linewidth=1.4, zorder=3, label=f"Avg: {_fmt_money(avg)}")
    ax.set_xlabel(
        f"Day of {month}  •  Total: {_fmt_money(spent)}  •  Days: {days}  •  Avg Daily: {_fmt_money(avg)}",
        fontsize=8.3, color=_COLORS["muted"], labelpad=7,
    )
    step = 2 if days > 15 else 1
    ax.set_xticks(range(1, days + 1, step))
    _style_axis(ax, chart_title, FuncFormatter, axis="y")
    _pad_limits(ax, daily_vals + [avg], extra_top=0.28)
    from matplotlib.patches import Patch
    handles, labels = ax.get_legend_handles_labels()
    handles.append(Patch(facecolor=_COLORS["rose"], alpha=0.88, label="Above Avg"))
    handles.append(Patch(facecolor=_COLORS["blue"], alpha=0.88, label="At/Below Avg"))
    ax.legend(handles=handles, loc="upper right", fontsize=7.8, frameon=True, facecolor="white", edgecolor=_COLORS["card_edge"], ncol=1)


def _draw_comparison(ax, income, expenses, FuncFormatter, title="Income vs Expense Comparison"):
    res = compare(income, expenses)
    pct = f"{res['percent_spent']:.1f}%" if res["percent_spent"] is not None else "N/A"
    status_color = _status_color(res["status"])
    labels = ["Income", "Expense", "Difference"]
    values = [res["income"], res["expense"], res["difference"]]
    colors = [_COLORS["green"], _COLORS["rose"], status_color]
    bars = ax.bar(labels, values, color=colors, width=0.5, edgecolor="white", linewidth=1.0, zorder=2)
    ax.axhline(0, color=_COLORS["spine"], linewidth=1.1, zorder=1)
    _style_axis(ax, title, FuncFormatter, axis="y")
    _pad_limits(ax, values, extra_top=0.30)
    _label_bars(ax, bars, [_fmt_money(v) for v in values], offset=6)
    ax.text(
        0.5, 0.95,
        f"Spent: {pct}   •   Status: {res['status']}",
        ha="center", va="top", transform=ax.transAxes,
        fontsize=8.6, fontweight="bold", color=status_color,
        bbox={"boxstyle": "round,pad=0.32", "facecolor": "#f8fafc", "edgecolor": status_color, "linewidth": 0.95},
    )


def _draw_summary_card(ax, income, expenses, month):
    from matplotlib.patches import FancyBboxPatch
    inc, exp = in_month(income, month), in_month(expenses, month)
    res = compare(inc, exp)
    pct = f"{res['percent_spent']:.1f}%" if res["percent_spent"] is not None else "N/A"
    rows = [
        ("Total Income", _fmt_money(res["income"])),
        ("Total Monthly Expenses", _fmt_money(res["expense"])),
        ("Savings This Month", _fmt_money(savings(inc, exp))),
        ("Savings Overall", _fmt_money(savings(income, expenses))),
        ("Average Daily Expense", _fmt_money(average_daily(expenses, month))),
        ("Income Spent %", pct),
        ("Status", res["status"]),
    ]
    ax.set_title(f"Summary Metrics ({month})", fontsize=11.5, fontweight="bold", color=_COLORS["navy"], pad=12, loc="left")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(
        FancyBboxPatch(
            (0.01, 0.03), 0.98, 0.92, boxstyle="round,pad=0.02,rounding_size=0.035",
            facecolor=_COLORS["card"], edgecolor=_COLORS["card_edge"], linewidth=1.1, transform=ax.transAxes,
        )
    )
    status_color = _status_color(res["status"])
    y_positions = [0.85 - i * 0.118 for i in range(len(rows))]
    for (metric, value), y in zip(rows, y_positions):
        is_status = metric == "Status"
        ax.text(0.06, y, metric, ha="left", va="center", fontsize=9.2, color=_COLORS["muted"], transform=ax.transAxes)
        if is_status:
            ax.text(
                0.94, y, value, ha="right", va="center", fontsize=9.5, fontweight="bold", color=status_color,
                bbox={"boxstyle": "round,pad=0.28", "facecolor": "#f8fafc", "edgecolor": status_color, "linewidth": 0.9},
                transform=ax.transAxes,
            )
        else:
            ax.text(0.94, y, value, ha="right", va="center", fontsize=9.8, fontweight="bold", color=_COLORS["navy"], transform=ax.transAxes)
            ax.plot([0.06, 0.94], [y - 0.056, y - 0.056], color=_COLORS["grid"], linewidth=0.75, transform=ax.transAxes)


def plot_investment_projection(rec, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    if rec["principal"] <= 0:
        return None
    _, plt, FuncFormatter, _ = _load_mpl()
    fig = plt.figure(figsize=(14.4, 6.5), facecolor=_COLORS["canvas"])
    gs = fig.add_gridspec(1, 2, width_ratios=[1.72, 1.0], wspace=0.22)
    ax_proj = fig.add_subplot(gs[0, 0])
    ax_alloc = fig.add_subplot(gs[0, 1])

    yrs = rec["years"]
    x = list(range(yrs + 1))
    principal = rec["principal"]

    # Left panel: multi-line projection curve (full amount in each method + blended mix)
    ax_proj.set_facecolor(_COLORS["card"])
    top_vals = max(rec["options"], key=lambda o: o["projected_value"])["yearly_values"]
    ax_proj.fill_between(x, [principal] * len(x), top_vals, color=_COLORS["violet"], alpha=0.06, zorder=1)
    ax_proj.axhline(principal, color=_COLORS["spine"], linestyle=":", linewidth=1.3, zorder=1, label=f"Invested ({_fmt_money(principal)})")

    end_items = []
    for opt in rec["options"]:
        ax_proj.plot(
            x, opt["yearly_values"], color=opt["color"], linewidth=2.2,
            marker="o", markersize=4.5, markerfacecolor="white", markeredgewidth=1.6,
            label=f"{opt['short_name']} ({opt['rate'] * 100:.1f}%)", zorder=3,
        )
        end_items.append((opt["projected_value"], opt["short_name"], opt["color"]))

    ax_proj.plot(
        x, rec["blended_yearly_values"], color=_COLORS["navy"], linewidth=2.5, linestyle="--",
        marker="s", markersize=4.2, label=f"Recommended Mix ({rec['blended_rate'] * 100:.1f}%)", zorder=4,
    )
    end_items.append((rec["blended_value"], "Rec. Mix", _COLORS["navy"]))

    max_y = max(val for val, _, _ in end_items)
    y_span = max(max_y - principal * 0.85, 1.0)
    spread_y = _spread_positions([val for val, _, _ in end_items], min_gap=y_span * 0.068)
    for (raw_val, name, color), label_y in zip(end_items, spread_y):
        ax_proj.annotate(
            f"{name}: {CURRENCY}{raw_val:,.0f}",
            xy=(yrs, raw_val),
            xytext=(yrs + max(yrs * 0.035, 0.12), label_y),
            ha="left", va="center", fontsize=8.0, fontweight="bold", color=color,
            arrowprops={"arrowstyle": "-", "color": color, "lw": 0.65, "alpha": 0.55},
        )

    _style_axis(ax_proj, f"Potential Growth Over {yrs} Year(s)", FuncFormatter, axis="y")
    ax_proj.set_xlabel("Years", fontsize=9.2, color=_COLORS["muted"], labelpad=6)
    ax_proj.set_xticks(x if yrs <= 12 else range(0, yrs + 1, max(1, yrs // 10)))
    ax_proj.set_xlim(-0.15, yrs * 1.38 + (0.25 if yrs <= 2 else 0.0))
    top_bound = max(max_y, max(spread_y))
    ax_proj.set_ylim(max(0.0, principal * 0.82), top_bound * 1.08)
    ax_proj.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white", edgecolor=_COLORS["card_edge"], ncol=2)

    # Right panel: recommended allocation donut chart
    ax_alloc.set_facecolor(_COLORS["card"])
    ax_alloc.set_title(f"Suggested Split — {rec['profile']}", fontsize=11.5, fontweight="bold", color=_COLORS["navy"], pad=12, loc="left")
    wedges, _ = ax_alloc.pie(
        [opt["allocation_pct"] for opt in rec["options"]],
        colors=[opt["color"] for opt in rec["options"]],
        startangle=90,
        counterclock=False,
        wedgeprops={"width": 0.36, "edgecolor": "white", "linewidth": 2.4},
        radius=0.80,
        center=(0, 0.18),
    )
    ax_alloc.text(0, 0.24, rec["profile"], ha="center", va="center", fontsize=11.5, fontweight="bold", color=_COLORS["navy"])
    ax_alloc.text(0, 0.11, _fmt_money(principal), ha="center", va="center", fontsize=9.2, color=_COLORS["muted"])
    legend_labels = [
        f"{opt['short_name']} ({opt['allocation_pct']}%) — {CURRENCY}{opt['recommended_amount']:,.0f}"
        for opt in rec["options"]
    ]
    ax_alloc.legend(
        wedges, legend_labels, loc="upper center", bbox_to_anchor=(0.5, 0.16),
        fontsize=8.2, frameon=True, facecolor="white", edgecolor=_COLORS["card_edge"], ncol=1,
    )
    ax_alloc.set_xlim(-1.05, 1.05)
    ax_alloc.set_ylim(-1.12, 1.06)

    title_suffix = f" — {label}" if label else ""
    rate_part = f"Savings Rate: {rec['savings_rate']:.1f}%  •  " if rec["savings_rate"] is not None else ""
    fig.suptitle(
        f"BudgetBuddy Investment Recommendations & Projection{title_suffix}",
        fontsize=14.5, fontweight="bold", color=_COLORS["navy"], y=0.985,
    )
    fig.text(
        0.5, 0.935,
        f"{rate_part}Profile: {rec['profile']}  •  Rec. Mix ({rec['blended_rate'] * 100:.1f}% avg): {_fmt_money(rec['blended_value'])} (+{_fmt_money(rec['blended_gain'])})",
        ha="center", va="center", fontsize=9.5, color=_COLORS["muted"],
    )
    fig.text(
        0.5, 0.015,
        "Illustrative annual compounding only; actual returns vary and Mutual Fund SIPs / Stocks carry market risk.",
        ha="center", va="center", fontsize=8.0, color=_COLORS["muted"], style="italic",
    )
    fig.subplots_adjust(left=0.07, right=0.97, top=0.86, bottom=0.11)
    return _finalize_figure(fig, _graph_path(output_dir, f"investment_projection_{yrs}y.png", prefix), show=show)


def plot_top_categories(expenses, n=3, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    if not expenses:
        return None
    fig, ax, _, FuncFormatter, MaxNLocator = _new_figure((8.4, 4.6))
    title = f"Top {n} Categories — {label}" if label else f"Top {n} Categories"
    _draw_top_categories(ax, expenses, FuncFormatter, MaxNLocator=MaxNLocator, n=n, title=title)
    fig.tight_layout(pad=1.6)
    return _finalize_figure(fig, _graph_path(output_dir, "top_categories.png", prefix), show=show)


def plot_monthly_totals(expenses, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    if not expenses:
        return None
    fig, ax, _, FuncFormatter, _ = _new_figure((8.4, 4.8))
    title = f"All Monthly Totals — {label}" if label else "All Monthly Totals"
    _draw_monthly_totals(ax, expenses, FuncFormatter, title=title)
    fig.tight_layout(pad=1.6)
    return _finalize_figure(fig, _graph_path(output_dir, "monthly_totals.png", prefix), show=show)


def plot_savings(income, expenses, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    fig, ax, _, FuncFormatter, _ = _new_figure((8.0, 4.8))
    title = f"Savings Overview — {label}" if label else "Income, Expenses & Savings"
    _draw_savings(ax, income, expenses, FuncFormatter, title=title)
    fig.tight_layout(pad=1.6)
    return _finalize_figure(fig, _graph_path(output_dir, "savings.png", prefix), show=show)


def plot_highest_expenses(expenses, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    if not expenses:
        return None
    ties = highest_expenses(expenses)
    fig, ax, _, FuncFormatter, MaxNLocator = _new_figure((8.8, max(3.8, 1.5 + 0.95 * len(ties))))
    title = f"Highest Expense(s) — {label}" if label else "Highest Expense(s)"
    _draw_highest_expenses(ax, expenses, FuncFormatter, MaxNLocator=MaxNLocator, title=title)
    fig.tight_layout(pad=1.6)
    return _finalize_figure(fig, _graph_path(output_dir, "highest_expenses.png", prefix), show=show)


def plot_average_daily(expenses, month, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    fig, ax, _, FuncFormatter, _ = _new_figure((9.8, 4.9))
    title = f"Daily Expenses vs Average ({month}) — {label}" if label else f"Daily Expenses vs Average ({month})"
    _draw_average_daily(ax, expenses, month, FuncFormatter, title=title)
    fig.tight_layout(pad=1.6)
    return _finalize_figure(fig, _graph_path(output_dir, f"avg_daily_{month.replace('/', '-')}.png", prefix), show=show)


def plot_comparison(income, expenses, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    fig, ax, _, FuncFormatter, _ = _new_figure((8.2, 5.0))
    title = f"Income vs Expense — {label}" if label else "Income vs Expense Comparison"
    _draw_comparison(ax, income, expenses, FuncFormatter, title=title)
    fig.tight_layout(pad=1.6)
    return _finalize_figure(fig, _graph_path(output_dir, "comparison.png", prefix), show=show)


def plot_analytics_dashboard(income, expenses, month=None, output_dir=GRAPHS_DIR, prefix="", label="", show=False):
    month = month or date.today().strftime("%m/%Y")
    inc, exp = in_month(income, month), in_month(expenses, month)
    fig, axes, _, FuncFormatter, MaxNLocator = _new_figure((17.0, 9.8), nrows=2, ncols=3)
    subtitle = f" — {label} ({month})" if label else f" — {month}"
    fig.suptitle(f"BudgetBuddy Analytics Dashboard{subtitle}", fontsize=16, fontweight="bold", color=_COLORS["navy"], y=0.98)
    fig.text(0.5, 0.942, f"Financial overview, spending breakdown, and daily trends for {month}", ha="center", va="center", fontsize=9.8, color=_COLORS["muted"])

    _draw_summary_card(axes[0, 0], income, expenses, month)
    _draw_comparison(axes[0, 1], inc, exp, FuncFormatter, title=f"Income vs Expense ({month})")
    _draw_top_categories(axes[0, 2], exp, FuncFormatter, MaxNLocator=MaxNLocator, title=f"Top 3 Categories ({month})")
    _draw_monthly_totals(axes[1, 0], expenses, FuncFormatter, title="All Monthly Totals")
    _draw_average_daily(axes[1, 1], expenses, month, FuncFormatter, title=f"Daily Expenses vs Avg ({month})")
    _draw_highest_expenses(axes[1, 2], exp, FuncFormatter, MaxNLocator=MaxNLocator, title=f"Highest Expense(s) ({month})")

    fig.text(0.5, 0.012, "Generated by BudgetBuddy", ha="center", va="center", fontsize=8.0, color=_COLORS["muted"])
    fig.tight_layout(rect=[0, 0.025, 1, 0.92], w_pad=2.8, h_pad=2.9)
    return _finalize_figure(fig, _graph_path(output_dir, f"analytics_{month.replace('/', '-')}.png", prefix), show=show)


def show_analytics(income, expenses, month=None, save_graph=True, output_dir=GRAPHS_DIR, prefix="", label="", show_plot=False):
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

    if save_graph:
        path = plot_analytics_dashboard(income, expenses, month, output_dir=output_dir, prefix=prefix, label=label, show=show_plot)
        print(f"\nGraph saved to {path}")
        return path
    return None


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
