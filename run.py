"""Run the whole project: data, indicators, charts, workbook and README figures."""
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from src import evm, generate_data, workbook
from src.common import BAD, BLUE, DATA, GOOD, GREY, INK, ORANGE, REPORTS, WARN, save, update_readme

AS_OF = "2026-11-30"
generate_data.main()
projects, monthly, risks = (pd.read_csv(DATA / f"{f}.csv") for f in ("projects", "monthly_progress", "risks"))
port = evm.portfolio(projects, monthly)
risk = evm.open_risks(risks, AS_OF)
port.round(3).to_csv(REPORTS / "portfolio_status.csv", index=False)

# Status map
fig, ax = plt.subplots(figsize=(8, 5.4))
style = {"Green": (GOOD, "o"), "Amber": (WARN, "s"), "Red": (BAD, "^")}
for k, (c, mk) in style.items():
    d = port[port.status == k]
    ax.scatter(d.spi_t, d.cpi, s=75, c=c, marker=mk, edgecolor="white", linewidth=1.2, zorder=3)
ax.axhline(1, color=GREY, lw=1); ax.axvline(1, color=GREY, lw=1)
worst = port.assign(w=port[["cpi", "spi_t"]].min(axis=1)).nsmallest(4, "w")
for x in worst.itertuples():
    ax.annotate(x.project_id, (x.spi_t, x.cpi), (8, 5), textcoords="offset points", fontsize=9, color=INK)
ax.set_xlabel("Schedule index SPI(t): below 1 is late"); ax.set_ylabel("Cost index CPI: below 1 is over cost")
ax.legend(handles=[Line2D([], [], marker=m, ls="", color=c, ms=8, label=f"{k} ({(port.status == k).sum()})")
                   for k, (c, m) in style.items()], loc="lower right")
ax.set_title("Cost and schedule status by project (synthetic data)")
save(fig, "status_map.png")

# Forecast overruns
fig, ax = plt.subplots(figsize=(8, 4.4))
o = port[port.variance_at_completion < 0].nsmallest(8, "variance_at_completion").iloc[::-1]
ax.barh(o.project_id + "  " + o["name"].str[:-3], -o.variance_at_completion / 1e3, .62, color=BLUE)
for i, v in enumerate(-o.variance_at_completion / 1e3):
    ax.text(v, i, f"  {v:,.0f}", va="center")
ax.margins(x=.12); ax.grid(axis="y", visible=False); ax.set_xlabel("Forecast overrun (USD thousand)")
ax.set_title("Eight largest forecast overruns (synthetic data)")
save(fig, "forecast_overruns.png")

# S-curve for the project with the largest overrun
pid = port.nsmallest(1, "variance_at_completion").project_id.iloc[0]
g = monthly[monthly.project_id == pid]
fig, ax = plt.subplots(figsize=(8, 4.2))
for col, lab, c in (("pv", "Planned value", GREY), ("ev", "Earned value", BLUE), ("ac", "Actual cost", ORANGE)):
    ax.plot(g.month_no, g[col] / 1e6, color=c, lw=2, label=lab)
ax.set_xlabel("Project month"); ax.set_ylabel("USD million, cumulative"); ax.legend()
ax.set_title(f"{pid}: planned value, earned value and actual cost (synthetic data)")
save(fig, "s_curve_worst_project.png")

workbook.build(port, risk, AS_OF)
c = port.status.value_counts()
top3 = -port.variance_at_completion.nsmallest(3).sum()
gross = -port.variance_at_completion.clip(upper=0).sum()
update_readme(f"""
| Question | Result on the synthetic data |
|---|---|
| How is the portfolio doing? | {len(port)} projects: {c.get('Red', 0)} red, {c.get('Amber', 0)} amber, {c.get('Green', 0)} green |
| What will it cost? | Forecast ${port.eac.sum()/1e6:.1f}M against a budget of ${port.bac.sum()/1e6:.1f}M ({port.eac.sum()/port.bac.sum()-1:+.1%}) |
| Where is the overrun? | Three projects account for {top3/gross:.0%} of all forecast overruns |
| What is getting worse but is not red yet? | {port.early_warning.sum()} project(s) with a three-month cost index below {evm.RED:.2f} |
| Which risks need action? | {risk.escalate.sum()} open risks score {evm.ESCALATE_SCORE} or more; {risk.overdue.sum()} open risks are past their due date |
""")
print("Done")
