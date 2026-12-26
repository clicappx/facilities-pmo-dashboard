import pandas as pd
import pytest

from src import evm, generate_data


def test_earned_schedule_interpolates_between_months():
    # 150 earned sits halfway between month 1 (100) and month 2 (200).
    assert evm.earned_schedule([100, 200, 300], 150) == pytest.approx(1.5)


def test_earned_schedule_when_ahead_of_plan():
    assert evm.earned_schedule([100, 200], 250, [300]) == pytest.approx(2.5)


@pytest.mark.parametrize("cpi,spi,expected", [(.89, 1, "Red"), (1, .95, "Amber"), (1, 1, "Green")])
def test_status_uses_the_worst_index(cpi, spi, expected):
    assert evm.status(cpi, spi) == expected


def test_forecast_reconciles():
    p, m, _ = generate_data.generate()
    out = evm.portfolio(p, m)
    assert len(out) == len(p)
    assert (out.bac / out.cpi).sum() == pytest.approx(out.eac.sum())
    assert (out.ev <= out.bac + 1).all()


def test_only_open_risks_are_reported():
    r = pd.DataFrame({"risk_id": ["a", "b"], "probability": [5, 5], "impact": [3, 5], "status": ["Open", "Closed"],
                      "due_date": ["2026-01-01", "2026-01-01"]})
    out = evm.open_risks(r, "2026-11-30")
    assert list(out.risk_id) == ["a"] and out.escalate.all() and out.overdue.all()
