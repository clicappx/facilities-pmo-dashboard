"""Earned value, earned schedule, status rules and risk escalation."""
import numpy as np
import pandas as pd

# Status thresholds. Agree these with the PMO before use.
RED, AMBER = 0.90, 0.97
ESCALATE_SCORE = 15


def earned_schedule(pv, ev, planned_after=None):
    """Months of planned work actually earned. pv is cumulative, month 1 onwards."""
    pv = np.r_[0, np.asarray(pv, float)]
    full = pv if planned_after is None else np.r_[pv, planned_after]
    return float(np.interp(ev, full, np.arange(len(full))))


def status(cpi, spi_t):
    worst = min(cpi, spi_t)
    return "Red" if worst < RED else "Amber" if worst < AMBER else "Green"


def portfolio(projects, monthly):
    rows = []
    for pid, g in monthly.groupby("project_id"):
        g = g.sort_values("month_no")
        p = projects.set_index("project_id").loc[pid]
        t = np.arange(len(g) + 1, p.duration_months + 1) / p.duration_months
        future = p.bac * (3 * t**2 - 2 * t**3)
        last = g.iloc[-1]
        es = earned_schedule(g.pv, last.ev, future)
        cpi, spi, spi_t = last.ev / last.ac, last.ev / last.pv, es / last.month_no
        recent = g.iloc[-4:]
        cpi_3m = (recent.ev.iloc[-1] - recent.ev.iloc[0]) / (recent.ac.iloc[-1] - recent.ac.iloc[0])
        eac = p.bac / cpi
        rows.append(dict(project_id=pid, name=p["name"], type=p.type, manager=p.manager, bac=p.bac, pv=last.pv,
                         ev=last.ev, ac=last.ac, pct_complete=last.ev / p.bac, cpi=cpi, spi=spi, spi_t=spi_t,
                         cpi_3m=cpi_3m, eac=eac, variance_at_completion=p.bac - eac,
                         delay_months=p.duration_months / spi_t - p.duration_months, status=status(cpi, spi_t)))
    out = pd.DataFrame(rows)
    out["early_warning"] = (out.status != "Red") & (out.cpi_3m < RED)
    return out


def open_risks(risks, as_of):
    r = risks[risks.status == "Open"].copy()
    r["score"] = r.probability * r.impact
    r["overdue"] = pd.to_datetime(r.due_date) < pd.Timestamp(as_of)
    r["escalate"] = r.score >= ESCALATE_SCORE
    return r.sort_values(["score", "due_date"], ascending=[False, True])
