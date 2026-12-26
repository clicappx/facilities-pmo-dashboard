# Facilities project portfolio dashboard

Which facilities projects are late or over cost, what will the portfolio cost at completion, and what needs escalation? This project turns monthly progress data into a PMO report.

> **All data here is synthetic.** The scripts generate it, so the results show the method, not facts about any company. This is an independent portfolio project with no link to any airline or service provider.

## Results

<!-- RESULTS:START -->
| Question | Result on the synthetic data |
|---|---|
| How is the portfolio doing? | 24 projects: 10 red, 9 amber, 5 green |
| What will it cost? | Forecast $75.5M against a budget of $72.7M (+3.9%) |
| Where is the overrun? | Three projects account for 42% of all forecast overruns |
| What is getting worse but is not red yet? | 2 project(s) with a three-month cost index below 0.90 |
| Which risks need action? | 12 open risks score 15 or more; 27 open risks are past their due date |
<!-- RESULTS:END -->

![Status map](reports/status_map.png)

![Forecast overruns](reports/forecast_overruns.png)

![S-curve](reports/s_curve_worst_project.png)

**Recommendation from this dataset:** start recovery reviews with the projects at the top of the overrun chart, then look at the early-warning projects before they turn red.

## Method

1. **Cost.** Earned value analysis gives the cost index (CPI) and the forecast cost, `budget / CPI`.
2. **Schedule.** Earned schedule gives SPI(t). The usual SPI drifts back to 1 as a late project finishes; SPI(t) does not.
3. **Status.** The worse of the two indices decides: red below 0.90, amber below 0.97, otherwise green.
4. **Early warning.** Flags projects that are not red but whose cost index over the last three months is below 0.90.
5. **Risks.** Score is probability times impact. Scores of 15 or more are escalated.

### Monthly reporting process

```mermaid
flowchart LR
    A[Project managers submit progress] --> B{Data complete?}
    B -- No --> A
    B -- Yes --> C[PMO calculates indicators]
    C --> D{Red, or risk score 15+?}
    D -- Yes --> E[Escalate with recovery plan]
    D -- No --> F[Monthly report]
    E --> F
```

## Run it

```bash
pip install -r requirements.txt
python run.py          # rebuilds data, charts, reports and the results table above
python -m pytest       # runs the checks
```

## Files

| Path | Content |
|---|---|
| `src/evm.py` | Indicators, status rules and risk escalation |
| `src/workbook.py` | Excel report builder |
| `reports/pmo_monthly_report.xlsx` | Summary, project register and risks, with live formulas and editable thresholds |
| `reports/portfolio_status.csv` | Full indicator table |

## Limits

- The forecast assumes each project keeps its current cost efficiency. Project managers should challenge it.
- The thresholds are examples and should be agreed with the PMO.
- SPI(t) is calculated in Python and written to the workbook as a value; the other indicators are Excel formulas.
- The planned curve is one standard S-shape. Real projects need their own approved baseline.

## Author

Luiz Cesar Costa Raymundo, economist. [LinkedIn](https://www.linkedin.com/in/luiz-cesar-399367a7)
