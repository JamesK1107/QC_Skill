#!/usr/bin/env python3
"""
Build a QC tracker workbook for one release or one sprint (.xlsx, uploaded to Drive
and converted to Google Sheets in one create_file call).

Usage:
    python build_release_tracker.py tracker.json out.xlsx

tracker.json:
{
  "product": "<Tên sản phẩm>", "name": "Release 1.0.1",
  "release_date": "2026-12-07", "snapshot": "2026-11-26 14:00",
  "jira_base": "https://<your-site>.atlassian.net/browse/",
  "scope": [ {"group","item","level": "Nhóm"|"Hạng mục","status","in_scope": "Có"|"Không"|"Cần xác nhận",
              "jira","checklist","note"} ],
  "bugs":  [ {"key","summary","area","kind": "Bug"|"Improvement","jira_status","jira_priority",
              "severity": "Critical"|"Major"|"Minor"|"Trivial"|"","blocker": "Có"|"Không"|"Cần xác nhận"|"",
              "labels","assignee","note"} ],
  "plan":  [ {"date","focus","build","deliverable"} ],
  "gonogo": [ {"criterion","formula","target"} ]   # optional, defaults below
}
Tabs: Overview (countdown, scope progress, open bugs by severity, Go/No-go, RAG),
Scope, Bugs (Jira snapshot + QC triage), Plan, Daily Log.
Statuses follow the team: NOT TEST, IN-TEST, PASSED, FAILED, BLOCKED, WARNING, N/A.
"""
import json
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

FONT = "Arial"
HDR = PatternFill("solid", fgColor="1F4E78")
GRP = PatternFill("solid", fgColor="DDEBF7")
STATUSES = ["NOT TEST", "IN-TEST", "PASSED", "FAILED", "BLOCKED", "WARNING", "N/A"]
COLORS = {"PASSED": "D9EAD3", "FAILED": "F4CCCC", "BLOCKED": "FCE5CD", "IN-TEST": "FFF2CC",
          "WARNING": "FFE599", "NOT TEST": "EFEFEF", "N/A": "EFEFEF",
          "Critical": "E06666", "Major": "F6B26B", "Minor": "FFE599", "Trivial": "EFEFEF"}
SEVERITIES = ["Critical", "Major", "Minor", "Trivial"]
MAXR = 1000


def style_header(ws, headers, widths):
    for c, (h, w) in enumerate(zip(headers, widths), 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
        cell.fill = HDR
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[cell.column_letter].width = w
    ws.freeze_panes = "A2"


def body(ws, r, c, v, bold=False, fill=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = Font(name=FONT, size=10, bold=bold)
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    if fill:
        cell.fill = fill
    return cell


def dropdown(ws, col, values, first=2):
    dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col}{first}:{col}{MAXR}")


def color_rules(ws, col, values, first=2):
    for v in values:
        if v in COLORS:
            ws.conditional_formatting.add(f"{col}{first}:{col}{MAXR}", FormulaRule(
                formula=[f'${col}{first}="{v}"'], fill=PatternFill("solid", fgColor=COLORS[v])))


def main(inp, out):
    d = json.load(open(inp, encoding="utf-8"))
    y, m, dd = map(int, d["release_date"].split("-"))
    wb = Workbook()
    ov = wb.active
    ov.title = "Overview"
    sc, bg, pl, lg = (wb.create_sheet(n) for n in ("Scope", "Bugs", "Plan", "Daily Log"))

    # ---------------- Scope ----------------
    style_header(sc, ["Nhóm", "Hạng mục", "Cấp", "Trong scope?", "Ticket Jira", "Checklist", "Status", "Note"],
                 [18, 42, 10, 13, 16, 30, 12, 50])
    for r, s in enumerate(d["scope"], 2):
        grp = s.get("level") == "Nhóm"
        vals = [s.get("group", ""), s.get("item", ""), s.get("level", "Hạng mục"), s.get("in_scope", "Có"),
                s.get("jira", ""), s.get("checklist", ""), s.get("status", "NOT TEST"), s.get("note", "")]
        for c, v in enumerate(vals, 1):
            body(sc, r, c, v, bold=grp, fill=GRP if grp else None)
        if s.get("checklist", "").startswith("http"):
            sc.cell(row=r, column=6, value=f'=HYPERLINK("{s["checklist"]}","{s.get("checklist_label", "Mở checklist")}")')
    dropdown(sc, "G", STATUSES)
    dropdown(sc, "D", ["Có", "Không", "Cần xác nhận"])
    color_rules(sc, "G", STATUSES)
    sc.auto_filter.ref = f"A1:H{len(d['scope']) + 1}"

    # ---------------- Bugs ----------------
    style_header(bg, ["Key", "Summary", "Area", "Loại", "Jira Status", "Jira Priority", "Severity (đề xuất QC)",
                      "Release blocker (đề xuất QC)", "Labels", "Assignee", "QC Note"],
                 [11, 60, 16, 12, 13, 11, 14, 14, 10, 16, 45])
    for r, b in enumerate(d["bugs"], 2):
        key = b["key"]
        body(bg, r, 1, f'=HYPERLINK("{d["jira_base"]}{key}","{key}")')
        for c, k in enumerate(["summary", "area", "kind", "jira_status", "jira_priority", "severity",
                               "blocker", "labels", "assignee", "note"], 2):
            body(bg, r, c, b.get(k, ""))
    nb = len(d["bugs"]) + 1
    dropdown(bg, "G", SEVERITIES)
    dropdown(bg, "H", ["Có", "Không", "Cần xác nhận"])
    color_rules(bg, "G", SEVERITIES)
    bg.auto_filter.ref = f"A1:K{nb}"

    # ---------------- Plan ----------------
    style_header(pl, ["Ngày", "Build", "Trọng tâm test", "Đầu ra", "Trạng thái", "Ghi chú"], [12, 18, 60, 40, 12, 35])
    for r, p in enumerate(d["plan"], 2):
        for c, k in enumerate(["date", "build", "focus", "deliverable"], 1):
            body(pl, r, c, p.get(k, ""))
        body(pl, r, 5, p.get("status", "Chưa làm"))
        body(pl, r, 6, p.get("note", ""))
    dropdown(pl, "E", ["Chưa làm", "Đang làm", "Xong", "Trễ"])

    # ---------------- Daily Log ----------------
    style_header(lg, ["Ngày", "Build", "Đã làm", "Bug mới (key)", "Blocker / rủi ro", "Kế hoạch ngày mai"],
                 [12, 14, 50, 20, 40, 40])
    for r, row in enumerate(d.get("log", []), 2):
        for c, k in enumerate(["date", "build", "done", "new_bugs", "blockers", "next"], 1):
            body(lg, r, c, row.get(k, ""))

    # ---------------- Overview ----------------
    ov.column_dimensions["A"].width = 44
    ov.column_dimensions["B"].width = 16
    ov.column_dimensions["C"].width = 4
    ov.column_dimensions["D"].width = 50
    ov.column_dimensions["E"].width = 14
    ov.column_dimensions["F"].width = 16
    body(ov, 1, 1, f"QC Tracker – {d['product']} – {d['name']}", bold=True).font = Font(name=FONT, size=14, bold=True, color="1F4E78")
    body(ov, 2, 1, f"Jira snapshot: {d['snapshot']}. Cập nhật Status ở tab Scope và cột Severity/Blocker ở tab Bugs; các số bên dưới tự tính.")
    ov.merge_cells("A2:F2")
    rows = [
        ("Ngày release", f"=DATE({y},{m},{dd})", "dd/mm/yyyy"),
        ("Hôm nay", "=TODAY()", "dd/mm/yyyy"),
        ("Ngày làm việc còn lại (sau hôm nay)", f"=MAX(0,NETWORKDAYS(TODAY()+1,DATE({y},{m},{dd})))", None),
    ]
    r = 4
    body(ov, r, 1, "Thời gian", bold=True, fill=GRP); r += 1
    for label, f, fmt in rows:
        body(ov, r, 1, label); c = body(ov, r, 2, f, bold=True)
        if fmt:
            c.number_format = fmt
        r += 1
    # scope progress
    r += 1
    body(ov, r, 1, "Scope (chỉ tính Hạng mục, trừ Trong scope = Không)", bold=True, fill=GRP); r += 1
    crit = 'Scope!$C$2:$C$1000,"Hạng mục",Scope!$D$2:$D$1000,"<>Không"'
    scope_rows = {}
    body(ov, r, 1, "Tổng hạng mục"); body(ov, r, 2, f"=COUNTIFS({crit})", bold=True); scope_rows["total"] = r; r += 1
    for st in STATUSES:
        body(ov, r, 1, st); body(ov, r, 2, f'=COUNTIFS({crit},Scope!$G$2:$G$1000,"{st}")', bold=True)
        scope_rows[st] = r; r += 1
    body(ov, r, 1, "Hạng mục cần PO xác nhận scope")
    body(ov, r, 2, '=COUNTIFS(Scope!$C$2:$C$1000,"Hạng mục",Scope!$D$2:$D$1000,"Cần xác nhận")', bold=True)
    scope_rows["confirm"] = r; r += 1
    body(ov, r, 1, "Tiến độ (PASSED + FAILED + BLOCKED + WARNING) / tổng")
    sr = scope_rows
    body(ov, r, 2, f"=IF(B{sr['total']}=0,0,(B{sr['PASSED']}+B{sr['FAILED']}+B{sr['BLOCKED']}+B{sr['WARNING']})/B{sr['total']})",
         bold=True).number_format = "0%"
    sr["progress"] = r; r += 1

    # bugs (right side)
    q = 4
    body(ov, q, 4, "Bug đang mở (Loại = Bug, Jira Status khác Done)", bold=True, fill=GRP); q += 1
    open_crit = 'Bugs!$D$2:$D$1000,"Bug",Bugs!$E$2:$E$1000,"<>Done"'
    bug_rows = {}
    body(ov, q, 4, "Tổng bug mở"); body(ov, q, 5, f"=COUNTIFS({open_crit})", bold=True); bug_rows["open"] = q; q += 1
    for sv in SEVERITIES:
        body(ov, q, 4, sv); body(ov, q, 5, f'=COUNTIFS({open_crit},Bugs!$G$2:$G$1000,"{sv}")', bold=True)
        bug_rows[sv] = q; q += 1
    body(ov, q, 4, "Chưa triage severity"); body(ov, q, 5, f'=COUNTIFS({open_crit},Bugs!$G$2:$G$1000,"")', bold=True); q += 1
    body(ov, q, 4, "Release blocker (đề xuất)"); body(ov, q, 5, f'=COUNTIFS({open_crit},Bugs!$H$2:$H$1000,"Có")', bold=True)
    bug_rows["blocker"] = q; q += 1
    body(ov, q, 4, "Chờ QC retest (Ready for QC)"); body(ov, q, 5, '=COUNTIF(Bugs!$E$2:$E$1000,"Ready for QC")', bold=True); q += 1
    body(ov, q, 4, "Improvement đang mở"); body(ov, q, 5, '=COUNTIFS(Bugs!$D$2:$D$1000,"Improvement",Bugs!$E$2:$E$1000,"<>Done")', bold=True); q += 1

    # Go / No-go
    r = max(r, q) + 1
    body(ov, r, 1, "Tiêu chí Go/No-go (mặc định, chỉnh theo thống nhất với PO)", bold=True, fill=GRP)
    body(ov, r, 4, "Hiện tại", bold=True, fill=GRP); body(ov, r, 5, "Đạt?", bold=True, fill=GRP); r += 1
    br = bug_rows
    gonogo = d.get("gonogo") or [
        ("Không còn bug Critical mở", f"=E{br['Critical']}", f"=IF(E{br['Critical']}=0,\"ĐẠT\",\"CHƯA\")"),
        ("Không còn release blocker (đề xuất) mở", f"=E{br['blocker']}", f"=IF(E{br['blocker']}=0,\"ĐẠT\",\"CHƯA\")"),
        ("Bug Major mở ≤ 3 (PO chấp nhận)", f"=E{br['Major']}", f"=IF(E{br['Major']}<=3,\"ĐẠT\",\"CHƯA\")"),
        ("Không còn hạng mục scope NOT TEST / BLOCKED", f"=B{sr['NOT TEST']}+B{sr['BLOCKED']}",
         f"=IF(B{sr['NOT TEST']}+B{sr['BLOCKED']}=0,\"ĐẠT\",\"CHƯA\")"),
        ("Không còn hạng mục chờ xác nhận scope", f"=B{sr['confirm']}", f"=IF(B{sr['confirm']}=0,\"ĐẠT\",\"CHƯA\")"),
    ]
    g0 = r
    for crit_label, cur, ok in gonogo:
        body(ov, r, 1, crit_label); body(ov, r, 4, cur); body(ov, r, 5, ok, bold=True); r += 1
    g1 = r - 1
    ov.conditional_formatting.add(f"E{g0}:E{g1}", FormulaRule(formula=[f'E{g0}="ĐẠT"'], fill=PatternFill("solid", fgColor="D9EAD3")))
    ov.conditional_formatting.add(f"E{g0}:E{g1}", FormulaRule(formula=[f'E{g0}="CHƯA"'], fill=PatternFill("solid", fgColor="F4CCCC")))
    r += 1
    body(ov, r, 1, "Trạng thái tổng thể (RAG)", bold=True, fill=GRP); r += 1
    days_row = 7
    rag = (f'=IF(OR(E{br["Critical"]}>0,E{br["blocker"]}>0,AND(B{days_row}<=3,B{sr["progress"]}<0.7)),"RED",'
           f'IF(COUNTIF(E{g0}:E{g1},"CHƯA")>0,"AMBER","GREEN"))')
    body(ov, r, 1, "RED: còn Critical/blocker, hoặc ≤ 3 ngày mà tiến độ < 70%. AMBER: còn tiêu chí chưa đạt. GREEN: đạt hết.")
    c = body(ov, r, 2, rag, bold=True)
    for v, col in (("RED", "E06666"), ("AMBER", "FFD966"), ("GREEN", "93C47D")):
        ov.conditional_formatting.add(f"B{r}", FormulaRule(formula=[f'B{r}="{v}"'], fill=PatternFill("solid", fgColor=col)))
    wb.save(out)
    print(f"saved {out}: {len(d['scope'])} scope rows, {len(d['bugs'])} bugs, {len(d['plan'])} plan days")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
