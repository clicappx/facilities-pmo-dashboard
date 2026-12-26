"""Create a synthetic facilities project portfolio. No real company data is used."""
import numpy as np
import pandas as pd

from .common import DATA

STATUS_MONTH = pd.Period("2026-11", "M")
TYPES = ["HVAC upgrade", "Office fit-out", "Warehouse extension", "Fire safety", "Energy retrofit", "Staff housing"]


def s_curve(t):
    """Planned share complete at time t (0 to 1)."""
    t = np.clip(t, 0, 1)
    return 3 * t**2 - 2 * t**3


def generate(n=24, seed=23):
    r = np.random.default_rng(seed)
    projects, monthly, risks = [], [], []
    for i in range(1, n + 1):
        pid = f"FP{i:03d}"
        kind = TYPES[(i - 1) % len(TYPES)]
        duration = int(r.integers(8, 21))
        elapsed = int(r.integers(4, duration + 1))
        start = STATUS_MONTH - elapsed + 1
        bac = float(np.round(r.lognormal(np.log(2.2e6), .65), -4))
        speed, cost_eff = np.clip(r.normal(.93, .10), .65, 1.08), np.clip(r.normal(.96, .09), .74, 1.10)
        projects.append((pid, f"{kind} {i:02d}", kind, f"PM {1 + i % 6}", str(start), duration, bac))
        ac = prev = 0.0
        for m in range(1, elapsed + 1):
            ev = bac * s_curve(m * speed / duration)
            ac += max(ev - prev, 0) / (cost_eff * r.normal(1, .05))
            prev = ev
            monthly.append((pid, str(start + m - 1), m, round(bac * s_curve(m / duration)), round(ev), round(ac)))
        for k in range(int(r.integers(1, 5))):
            due = STATUS_MONTH.to_timestamp("M").normalize() + pd.Timedelta(days=int(r.integers(-45, 75)))
            risks.append((f"{pid}-R{k+1}", pid, r.choice(["Supplier delay", "Permit approval", "Scope change",
                          "Site access", "Design error", "Cost inflation"]), int(r.integers(1, 6)),
                          int(r.integers(1, 6)), r.choice(["Open", "Closed"], p=[.75, .25]), due.strftime("%Y-%m-%d")))
    return (pd.DataFrame(projects, columns=["project_id", "name", "type", "manager", "start", "duration_months", "bac"]),
            pd.DataFrame(monthly, columns=["project_id", "month", "month_no", "pv", "ev", "ac"]),
            pd.DataFrame(risks, columns=["risk_id", "project_id", "risk", "probability", "impact", "status", "due_date"]))


def main():
    for name, d in zip(("projects", "monthly_progress", "risks"), generate()):
        d.to_csv(DATA / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
