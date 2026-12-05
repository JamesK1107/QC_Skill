#!/usr/bin/env python3
"""
Convert payload.json (from build_gsheet_payload.py) into a formatted .xlsx that Google
Drive converts to Google Sheets on upload. One Drive create_file call = one approval,
instead of one Sheets call per tab.

Usage:
    python payload_to_xlsx.py payload.json out.xlsx

Then upload with Drive create_file:
    title=<name>, parentId=<folder>, contentMimeType=
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    base64Content="sha256:<sha256 of file>:<absolute path>"   (file reference)
Drive converts it to a native Google Sheet (dropdowns, colors, formulas kept).
"""
import json
import re
import sys

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

MAX_ROW = 2000  # open-ended Sheets ranges (D2:D) become D2:D2000 for xlsx
FONT = "Arial"
OPEN_RANGE = re.compile(r"(\$?[A-Z]{1,3}\$?\d+:\$?[A-Z]{1,3})(?![\$\d])")


def bound(formula):
    return OPEN_RANGE.sub(lambda m: m.group(1) + f"${MAX_ROW}" if "$" in m.group(1).split(":")[1]
                          else m.group(1) + str(MAX_ROW), formula)


def hexcolor(rgb):
    return "%02X%02X%02X" % tuple(round(rgb[k] * 255) for k in ("red", "green", "blue"))


def cell_value(v):
    if isinstance(v, str):
        if v.startswith("="):
            return bound(v)
        if v.startswith("'"):
            return v[1:]
    return v


def apply_requests(wb, by_id, reqs):
    for r in reqs:
        if "repeatCell" in r:
            rc = r["repeatCell"]
            g = rc["range"]
            ws = by_id[g["sheetId"]]
            fmt = rc["cell"]["userEnteredFormat"]
            r0 = g.get("startRowIndex", 0) + 1
            r1 = g.get("endRowIndex", max(ws.max_row, r0))
            c0 = g.get("startColumnIndex", 0) + 1
            c1 = g.get("endColumnIndex", ws.max_column)
            tf = fmt.get("textFormat", {})
            bg = fmt.get("backgroundColorStyle", {}).get("rgbColor")
            fg = tf.get("foregroundColorStyle", {}).get("rgbColor")
            for row in range(r0, r1 + 1):
                for col in range(c0, c1 + 1):
                    c = ws.cell(row=row, column=col)
                    if "textFormat" in fmt:
                        f = c.font
                        c.font = Font(name=FONT, size=tf.get("fontSize", f.size or 10),
                                      bold=tf.get("bold", f.bold),
                                      color=hexcolor(fg) if fg else (f.color if f.color else None))
                    if bg:
                        c.fill = PatternFill("solid", fgColor=hexcolor(bg))
                    if fmt.get("wrapStrategy") == "WRAP":
                        c.alignment = Alignment(wrap_text=True, vertical="top")
                    if "numberFormat" in fmt:
                        c.number_format = fmt["numberFormat"].get("pattern", "General")
        elif "updateDimensionProperties" in r:
            u = r["updateDimensionProperties"]
            rg = u["range"]
            ws = by_id[rg["sheetId"]]
            if rg["dimension"] == "COLUMNS":
                for i in range(rg["startIndex"], rg["endIndex"]):
                    ws.column_dimensions[get_column_letter(i + 1)].width = u["properties"]["pixelSize"] / 7
        elif "updateSheetProperties" in r:
            p = r["updateSheetProperties"]["properties"]
            gp = p.get("gridProperties")
            if gp and p["sheetId"] in by_id:
                rows, cols = gp.get("frozenRowCount", 0), gp.get("frozenColumnCount", 0)
                by_id[p["sheetId"]].freeze_panes = f"{get_column_letter(cols + 1)}{rows + 1}"
        elif "setDataValidation" in r:
            d = r["setDataValidation"]
            g = d["range"]
            ws = by_id[g["sheetId"]]
            vals = [v["userEnteredValue"] for v in d["rule"]["condition"]["values"]]
            col = get_column_letter(g["startColumnIndex"] + 1)
            dv = DataValidation(type="list", formula1='"' + ",".join(vals) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{col}{g.get('startRowIndex', 0) + 1}:{col}{MAX_ROW}")
        elif "addConditionalFormatRule" in r:
            rule = r["addConditionalFormatRule"]["rule"]
            g = rule["ranges"][0]
            ws = by_id[g["sheetId"]]
            col = get_column_letter(g["startColumnIndex"] + 1)
            r0 = g.get("startRowIndex", 0) + 1
            val = rule["booleanRule"]["condition"]["values"][0]["userEnteredValue"]
            color = hexcolor(rule["booleanRule"]["format"]["backgroundColorStyle"]["rgbColor"])
            ws.conditional_formatting.add(
                f"{col}{r0}:{col}{MAX_ROW}",
                FormulaRule(formula=[f'{col}{r0}="{val}"'], fill=PatternFill("solid", fgColor=color)))
        elif "setBasicFilter" in r:
            g = r["setBasicFilter"]["filter"]["range"]
            ws = by_id[g["sheetId"]]
            ws.auto_filter.ref = f"A1:{get_column_letter(g['endColumnIndex'])}{ws.max_row}"


def main(inp, out):
    p = json.load(open(inp, encoding="utf-8"))
    wb = Workbook()
    wb.remove(wb.active)
    # sheet ids follow the order of setup_requests
    ids = []
    for r in p["setup_requests"]:
        props = (r.get("updateSheetProperties") or r.get("addSheet"))["properties"]
        ids.append((props["sheetId"], props["title"]))
    by_id, by_title = {}, {}
    for sid, title in ids:
        ws = wb.create_sheet(title)
        by_id[sid], by_title[title] = ws, ws
    for tab in p["tabs"]:
        ws = by_title[tab["title"]]
        for r, row in enumerate(tab["values"], start=1):
            for c, v in enumerate(row, start=1):
                if v != "":
                    ws.cell(row=r, column=c, value=cell_value(v))
    apply_requests(wb, by_id, p["format_requests"])
    wb.save(out)
    print(f"saved {out} with tabs {[t for _, t in ids]}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
