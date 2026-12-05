#!/usr/bin/env python3
"""
Build the simple release master file: one row per feature in the release scope with
status, case counts (PASSED/FAILED/...), bug counts and a link to each feature checklist.

Usage:
    python build_release_master.py master.json out.xlsx live_formulas.json

master.json:
{
  "title": "Release 1.0.1 – 07/12/2026", "tab": "Release 1.0.1",
  "snapshot": "26/11/2026", "jira_search": "https://<site>/issues/?jql=",
  "suite": {"url": "...", "tab": "Update Checklist_V1.0.1 (Scope build Final)", "result_col": "O",
            "mapping": [["SUITE FEATURES name", "Feature in master"], ...],
            "section_rules": [["^REVIVE", "Fail / Revive"], ["^RESULT —", "Scoring / Result"]]},
  "files": [{"key": "endless", "url": "...", "summary_range": "Summary!B5:B10"}],
           # own-format checklists: Summary!B5:B10 = total, PASSED, FAILED, BLOCKED, IN-TEST, NOT TEST
  "features": [{"name", "source": "suite"|"file:<key>"|"none", "link", "link_label",
                "bugs_open", "bugs_total", "bug_keys": [...], "note"}]
}

Cross-file formulas (IMPORTRANGE, SCAN, REGEXMATCH) do not survive xlsx, so they are written
to live_formulas.json: after uploading the xlsx, write them with ONE Sheets update_formulas call
(range given in the json). The user then clicks "Allow access" once per source file.
"""
import json
import sys
from urllib.parse import quote

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: F401  (kept for future manual columns)

FONT = "Arial"
HDR = PatternFill("solid", fgColor="1F4E78")
TOT = PatternFill("solid", fgColor="DDEBF7")
N = 2000
STATUS_COLORS = {"PASSED": "D9EAD3", "FAILED": "F4CCCC", "BLOCKED": "FCE5CD", "IN-TEST": "FFF2CC",
                 "NOT TEST": "EFEFEF", "CHƯA CÓ CHECKLIST": "F3F3F3"}


def cell(ws, r, c, v, bold=False, fill=None, color=None, wrap=True, fmt=None):
    x = ws.cell(row=r, column=c, value=v)
    x.font = Font(name=FONT, size=10, bold=bold, color=color)
    x.alignment = Alignment(wrap_text=wrap, vertical="top")
    if fill:
        x.fill = fill
    if fmt:
        x.number_format = fmt
    return x


def main(inp, out, live_out):
    d = json.load(open(inp, encoding="utf-8"))
    wb = Workbook()
    ws = wb.active
    ws.title = d["tab"]
    data = wb.create_sheet("_Data")

    # ---------------- _Data layout ----------------
    s = d["suite"]
    files = d.get("files", [])
    file_col = {f["key"]: 6 + i for i, f in enumerate(files)}          # F, G, ...
    map_col = 6 + len(files) + 2                                          # mapping table after a gap
    mL, mR = get_column_letter(map_col), get_column_letter(map_col + 1)
    cell(data, 1, 1, "Suite URL", bold=True); cell(data, 1, 2, s["url"])
    cell(data, 2, 1, "Tab", bold=True); cell(data, 2, 2, s["tab"])
    cell(data, 3, 1, "Cột RESULT mới nhất (đổi khi thêm vòng test)", bold=True); cell(data, 3, 2, s["result_col"])
    heads = ["#ID", "RESULT", "FEATURES (suite, điền xuống)", "Feature (file tổng)", "SECTION"]
    for i, h in enumerate(heads, 1):
        cell(data, 4, i, h, bold=True, fill=TOT)
    for f in files:
        cell(data, 4, file_col[f["key"]], f"{f['key']} ({f['summary_range']})", bold=True, fill=TOT)
    cell(data, 4, map_col, "FEATURES trong suite", bold=True, fill=TOT)
    cell(data, 4, map_col + 1, "Feature trong file tổng", bold=True, fill=TOT)
    for i, (a, b) in enumerate(s["mapping"], 5):
        cell(data, i, map_col, a); cell(data, i, map_col + 1, b)
    map_last = 4 + len(s["mapping"])
    for c, w in zip("ABCDE", [14, 12, 34, 24, 34]):
        data.column_dimensions[c].width = w
    data.column_dimensions[mL].width = 40
    data.column_dimensions[mR].width = 28

    src = '$B$1,"\'"&$B$2&"\'!'
    lookup = f'IFERROR(VLOOKUP(C5:C{N},${mL}$5:${mR}${map_last},2,FALSE),"(chưa map)")'
    for pat, name in reversed(s.get("section_rules", [])):
        lookup = f'IF(REGEXMATCH(E5:E{N},"{pat}"),"{name}",{lookup})'
    live = [
        f'=IMPORTRANGE({src}D2:D{N}")',
        f'=IMPORTRANGE($B$1,"\'"&$B$2&"\'!"&$B$3&"2:"&$B$3&"{N}")',
        f'=SCAN("",IMPORTRANGE({src}B2:B{N}"),LAMBDA(acc,x,IF(x="",acc,x)))',
        f'=ARRAYFORMULA(IF(A5:A{N}="","",{lookup}))',
        f'=IMPORTRANGE({src}C2:C{N}")',
    ]
    last_col = 5 + len(files)
    row = live + [f'=IMPORTRANGE("{f["url"]}","{f["summary_range"]}")' for f in files]
    json.dump({"sheet": "_Data", "range": f"_Data!A5:{get_column_letter(last_col)}5", "formulas": [row],
               "sources": [s["url"]] + [f["url"] for f in files]},
              open(live_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---------------- Main tab ----------------
    heads = ["No.", "FEATURE", "Checklist", "Tổng case", "PASSED", "FAILED", "BLOCKED", "IN-TEST",
             "NOT TEST / trống", "% PASSED", "Bug mở", "Bug tổng", "Bug trên Jira", "STATUS", "Ghi chú"]
    widths = [5, 30, 22, 9, 9, 9, 9, 9, 10, 9, 8, 8, 13, 18, 55]
    for c, (h, w) in enumerate(zip(heads, widths), 1):
        x = cell(ws, 1, c, h, bold=True, fill=HDR, color="FFFFFF")
        x.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = "C3"
    first, last = 3, 2 + len(d["features"])
    # total row
    cell(ws, 2, 2, "TỔNG RELEASE", bold=True, fill=TOT)
    for c in range(1, 16):
        ws.cell(row=2, column=c).fill = TOT
    for c in "DEFGHIKL":
        cell(ws, 2, " ABCDEFGHIJKLMNO".index(c), f"=SUM({c}{first}:{c}{last})", bold=True, fill=TOT)
    cell(ws, 2, 10, f"=IF(D2=0,\"\",E2/D2)", bold=True, fill=TOT, fmt="0%")
    cell(ws, 2, 14, f'=COUNTIF(N{first}:N{last},"PASSED")&"/"&COUNTA(B{first}:B{last})&" feature PASSED"',
         bold=True, fill=TOT)
    cell(ws, 2, 15, f"Số case tự cập nhật từ checklist. Bug: Jira snapshot {d['snapshot']}, bấm link để xem trạng thái mới nhất.",
         fill=TOT)

    D_feat, D_res = f"_Data!$D$5:$D${N}", f"_Data!$B$5:$B${N}"
    for i, f in enumerate(d["features"]):
        r = first + i
        cell(ws, r, 1, i + 1)
        cell(ws, r, 2, f["name"], bold=True)
        if f.get("link"):
            cell(ws, r, 3, f'=HYPERLINK("{f["link"]}","{f.get("link_label", "Mở checklist")}")', color="1155CC")
        else:
            cell(ws, r, 3, "Chưa có checklist", color="999999")
        srcf = f["source"]
        if srcf == "suite":
            cell(ws, r, 4, f'=COUNTIFS({D_feat},$B{r})')
            for c, st in zip((5, 6, 7, 8), ("PASSED", "FAILED", "BLOCKED", "IN-TEST")):
                cell(ws, r, c, f'=COUNTIFS({D_feat},$B{r},{D_res},"{st}")')
            cell(ws, r, 9, f"=D{r}-E{r}-F{r}-G{r}-H{r}")
        elif srcf.startswith("file:"):
            col = get_column_letter(file_col[srcf[5:]])
            for c, off in zip((4, 5, 6, 7, 8, 9), range(6)):
                cell(ws, r, c, f"=IFERROR(_Data!{col}{5 + off}*1,0)")
        else:
            for c in range(4, 10):
                cell(ws, r, c, 0)
        cell(ws, r, 10, f'=IF(D{r}=0,"",E{r}/D{r})', fmt="0%")
        cell(ws, r, 11, f.get("bugs_open", 0))
        cell(ws, r, 12, f.get("bugs_total", 0))
        keys = f.get("bug_keys", [])
        if keys:
            url = d["jira_search"] + quote(f"key in ({','.join(keys)}) ORDER BY status", safe="")
            cell(ws, r, 13, f'=HYPERLINK("{url}","Xem {len(keys)} bug")', color="1155CC")
        cell(ws, r, 14, f'=IF(D{r}=0,"CHƯA CÓ CHECKLIST",IF(F{r}>0,"FAILED",IF(G{r}>0,"BLOCKED",'
                        f'IF(E{r}=D{r},"PASSED",IF(E{r}+F{r}+G{r}+H{r}=0,"NOT TEST","IN-TEST")))))', bold=True)
        cell(ws, r, 15, f.get("note", ""))
    for st, col in STATUS_COLORS.items():
        ws.conditional_formatting.add(f"N{first}:N{last}", FormulaRule(
            formula=[f'$N{first}="{st}"'], fill=PatternFill("solid", fgColor=col)))
    ws.conditional_formatting.add(f"K{first}:K{last}", FormulaRule(
        formula=[f"$K{first}>0"], fill=PatternFill("solid", fgColor="F4CCCC")))
    wb.save(out)
    print(f"saved {out}: {len(d['features'])} features; live formulas -> {live_out}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
