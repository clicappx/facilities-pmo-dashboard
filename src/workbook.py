"""Build the monthly PMO workbook. Indicators are live Excel formulas."""
import datetime as dt

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

from .common import REPORTS
from .evm import AMBER, ESCALATE_SCORE, RED

F, HEAD = "Arial", PatternFill("solid", fgColor="1B64BE")
INPUT = PatternFill("solid", fgColor="FFFF99")
COLORS = {"Red": "F8D0D0", "Amber": "FDE7B8", "Green": "CDEFD2"}


def _sheet(ws, title, note, heads, widths):
    ws["A1"], ws["A2"] = title, note
    ws["A1"].font, ws["A2"].font = Font(name=F, bold=True, size=14), Font(name=F, italic=True, color="666666")
    for i, (h, w) in enumerate(zip(heads, widths), 1):
        c = ws.cell(4, i, h)
        c.font, c.fill = Font(name=F, bold=True, color="FFFFFF"), HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[L(i)].width = w
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"


def _put(ws, ref, v, fmt="General", color="000000", fill=None, bold=False):
    c = ws[ref]
    c.value, c.number_format, c.font = v, fmt, Font(name=F, color=color, bold=bold)
    if fill:
        c.fill = fill


def build(port, risks, as_of, path=REPORTS / "pmo_monthly_report.xlsx"):
    wb = Workbook()
    s, p, r = wb.active, wb.create_sheet("Projects"), wb.create_sheet("Risks")
    s.title = "Summary"
    _sheet(p, "Project register", "Blue = reported data. Black = formulas. Synthetic data, USD.",
           ["ID", "Project", "Type", "Manager", "Budget", "Planned value", "Earned value", "Actual cost",
            "Schedule index SPI(t)", "Cost index CPI", "% complete", "Forecast cost", "Forecast variance", "Status"],
           [9, 25, 20, 9, 13, 13, 13, 13, 12, 11, 11, 13, 13, 10])
    for i, x in enumerate(port.itertuples(), 5):
        for col, v in zip("ABCD", (x.project_id, x.name, x.type, x.manager)):
            _put(p, f"{col}{i}", v)
        for col, v in zip("EFGH", (x.bac, x.pv, x.ev, x.ac)):
            _put(p, f"{col}{i}", float(v), "#,##0", "0000FF")
        _put(p, f"I{i}", round(x.spi_t, 4), "0.00", "0000FF")
        _put(p, f"J{i}", f"=IF(H{i}=0,0,G{i}/H{i})", "0.00")
        _put(p, f"K{i}", f"=G{i}/E{i}", "0%")
        _put(p, f"L{i}", f"=IF(J{i}=0,0,E{i}/J{i})", "#,##0")
        _put(p, f"M{i}", f"=E{i}-L{i}", "#,##0;(#,##0);-")
        _put(p, f"N{i}", f'=IF(MIN(I{i},J{i})<Summary!$B$15,"Red",IF(MIN(I{i},J{i})<Summary!$B$16,"Amber","Green"))')
    last = 4 + len(port)
    _sheet(r, "Open risks", "Sorted by score. Score = probability x impact, each from 1 to 5.",
           ["Risk ID", "Project", "Risk", "Probability", "Impact", "Score", "Due date", "Overdue", "Escalate"],
           [12, 10, 20, 12, 10, 10, 13, 10, 10])
    for i, x in enumerate(risks.itertuples(), 5):
        for col, v in zip("ABCDE", (x.risk_id, x.project_id, x.risk, int(x.probability), int(x.impact))):
            _put(r, f"{col}{i}", v, color="0000FF" if col in "DE" else "000000")
        _put(r, f"F{i}", f"=D{i}*E{i}")
        _put(r, f"G{i}", dt.datetime.fromisoformat(x.due_date), "yyyy-mm-dd", "0000FF")
        _put(r, f"H{i}", f'=IF(G{i}<Summary!$B$18,"Yes","No")')
        _put(r, f"I{i}", f'=IF(F{i}>=Summary!$B$17,"Yes","No")')
    rl = 4 + len(risks)
    _sheet(s, "Facilities portfolio: monthly summary", "Synthetic data. Edit only the yellow cells.",
           ["Indicator", "Value"], [38, 18])
    P = lambda c: f"Projects!{c}5:{c}{last}"
    for ref, k, f, fmt in ((5, "Projects", f"=COUNTA({P('A')})", "0"), (6, "Total budget", f"=SUM({P('E')})", "#,##0"),
                           (7, "Forecast cost at completion", f"=SUM({P('L')})", "#,##0"),
                           (8, "Forecast overrun", "=B7/B6-1", "0.0%"),
                           (9, "Red projects", f'=COUNTIF({P("N")},"Red")', "0"),
                           (10, "Amber projects", f'=COUNTIF({P("N")},"Amber")', "0"),
                           (11, "Green projects", f'=COUNTIF({P("N")},"Green")', "0"),
                           (12, "Risks to escalate", f'=COUNTIF(Risks!I5:I{rl},"Yes")', "0")):
        _put(s, f"A{ref}", k)
        _put(s, f"B{ref}", f, fmt, bold=True)
    _put(s, "A14", "Rules", bold=True)
    for ref, k, v, fmt in ((15, "Red below", RED, "0.00"), (16, "Amber below", AMBER, "0.00"),
                           (17, "Escalate risks scoring at least", ESCALATE_SCORE, "0"),
                           (18, "Status date", dt.datetime.fromisoformat(as_of), "yyyy-mm-dd")):
        _put(s, f"A{ref}", k)
        _put(s, f"B{ref}", v, fmt, "0000FF", INPUT)
    for k, c in COLORS.items():
        p.conditional_formatting.add(f"N5:N{last}", CellIsRule("equal", [f'"{k}"'], fill=PatternFill("solid", bgColor=c)))
    p.auto_filter.ref, r.auto_filter.ref = f"A4:N{last}", f"A4:I{rl}"
    wb.save(path)
