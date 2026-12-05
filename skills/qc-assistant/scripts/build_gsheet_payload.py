#!/usr/bin/env python3
"""
Turn a checklist JSON (structure in references/checklist-format.md section 5, plus the optional
fields below) into everything needed to build a Google Sheets checklist through the
Google Sheets connector, in the team's checklist format.

Usage:
    python build_gsheet_payload.py input.json payload.json

Extra optional input fields:
  "sheet_title": "Checklist_Onboarding_V1.0.2"   # name of the checklist tab
  "build_label": "1.0.2 (01/12)"                  # shown in the RESULT header
  test_cases[].section   -> SECTION column (sub-group inside a feature)
  test_cases[].tag       -> e.g. "Happy Case", "Negative", "Network & Interruption"
  test cases are grouped by "feature"; a group header row is written whenever it changes.

Output payload.json:
{
  "setup_requests":  [...]   # 1st update_spreadsheet call (rename Sheet1, add tabs)
  "tabs": [ {"title", "range", "values"} ]   # one update_formulas call per tab
  "format_requests": [...]   # 2nd update_spreadsheet call (formatting, dropdowns, colors)
  "verify_ranges":  [...]    # ranges to read back with get_values
}

Checklist columns (team format, A-F unchanged, RESULT/NOTE pairs go on the right):
  A No. | B FEATURES | C SECTION | D #ID | E PLATFORM | F PRIORITY | G TEST DESCRIPTION |
  H EXPECTED RESULT | I SOURCE | J RESULT | K NOTE   (see references/checklist-format.md)
"""
import json
import re
import sys

RESULTS = ["PASSED", "FAILED", "BLOCKED", "IN-TEST", "NOT TEST", "N/A"]
RESULT_COLORS = {"PASSED": "#D9EAD3", "FAILED": "#F4CCCC", "BLOCKED": "#FCE5CD",
                 "IN-TEST": "#FFF2CC", "NOT TEST": "#EFEFEF", "N/A": "#EFEFEF"}
HEADER_BG, HEADER_FG, GROUP_BG = "#1F4E78", "#FFFFFF", "#DDEBF7"



def rgb(h):
    h = h.lstrip("#")
    return {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255, "blue": int(h[4:6], 16) / 255}


PLATFORMS = ["Android + iOS", "Android", "iOS"]
_TAG = re.compile(r"^\[(Android \+ iOS|Android|iOS)\]\s*")


def split_platform(title, platform=None):
    """Move a leading [Android + iOS] / [Android] / [iOS] tag out of the title into PLATFORM."""
    m = _TAG.match(title or "")
    if m:
        return title[m.end():], platform or m.group(1)
    return title, platform or "Android + iOS"


def q(title):
    return "'" + title.replace("'", "''") + "'"


def grid(sid, r0, r1=None, c0=0, c1=None):
    g = {"sheetId": sid, "startRowIndex": r0, "startColumnIndex": c0}
    if r1 is not None:
        g["endRowIndex"] = r1
    if c1 is not None:
        g["endColumnIndex"] = c1
    return g


def fmt(rng, bold=None, bg=None, fg=None, wrap=False, size=None):
    tf, f, fields = {"fontFamily": "Arial"}, {}, ["userEnteredFormat.textFormat.fontFamily"]
    if bold is not None:
        tf["bold"] = bold
        fields.append("userEnteredFormat.textFormat.bold")
    if fg:
        tf["foregroundColorStyle"] = {"rgbColor": rgb(fg)}
        fields.append("userEnteredFormat.textFormat.foregroundColorStyle")
    if size:
        tf["fontSize"] = size
        fields.append("userEnteredFormat.textFormat.fontSize")
    f["textFormat"] = tf
    if bg:
        f["backgroundColorStyle"] = {"rgbColor": rgb(bg)}
        fields.append("userEnteredFormat.backgroundColorStyle")
    if wrap:
        f["wrapStrategy"] = "WRAP"
        f["verticalAlignment"] = "TOP"
        fields += ["userEnteredFormat.wrapStrategy", "userEnteredFormat.verticalAlignment"]
    return {"repeatCell": {"range": rng, "cell": {"userEnteredFormat": f}, "fields": ",".join(fields)}}


def widths(sid, px_list):
    return [{"updateDimensionProperties": {
        "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": i, "endIndex": i + 1},
        "properties": {"pixelSize": px}, "fields": "pixelSize"}} for i, px in enumerate(px_list)]


def freeze(sid, rows, cols=0):
    return {"updateSheetProperties": {"properties": {"sheetId": sid, "gridProperties": {
        "frozenRowCount": rows, "frozenColumnCount": cols}},
        "fields": "gridProperties.frozenRowCount,gridProperties.frozenColumnCount"}}


def txt(v):
    """Keep text as text (IDs like 001, values like 1/2 or =...)."""
    if v is None or v == "":
        return ""
    v = str(v)
    return "'" + v if v[0] in "=+-0123456789" else v


def main(inp, out):
    data = json.load(open(inp, encoding="utf-8"))
    tcs = data["test_cases"]
    reqs = data.get("requirements", [])
    qs = data.get("open_questions", [])
    docs = data.get("source_docs", [])
    ck = data.get("sheet_title", "Checklist")
    build = data.get("build_label", "")
    CK = q(ck)
    # sheet_id_base = 0 for a new file (first tab is renamed). For adding tabs to an existing
    # file, pass a base such as 900000 so new tab IDs never clash with the file's own tabs.
    base = int(data.get("sheet_id_base", 0))
    SID = {"checklist": base, "summary": base + 1, "trace": base + 2, "questions": base + 3, "sources": base + 4}
    sfx = data.get("tab_suffix", "")  # e.g. " (Onboarding)" so tab names don't clash in an existing file
    SM, TRT, OQT, SRT = "Summary" + sfx, "Traceability" + sfx, "Open Questions" + sfx, "Sources" + sfx
    TR, OQ = q(TRT), q(OQT)

    # ---------------- Checklist tab ----------------
    header = ["No.", "FEATURES", "SECTION", "#ID", "PLATFORM", "PRIORITY", "TEST DESCRIPTION",
              "EXPECTED RESULT", "SOURCE", "RESULT" + (f"\n{build}" if build else ""), "NOTE"]
    rows, group_rows, last_feature = [header], [], None
    for tc in tcs:
        feat = tc.get("feature", "")
        if feat != last_feature:
            group_rows.append(len(rows))  # 0-based row index
            rows.append(["", feat.upper()] + [""] * 9)
            last_feature = feat
        r = len(rows) + 1  # 1-based sheet row
        req_ids = ", ".join(tc.get("requirement_ids", []))
        src = " · ".join(x for x in [req_ids, tc.get("source_ref", "")] if x)
        desc, platform = split_platform(tc.get("title", ""), tc.get("platform"))
        steps = tc.get("steps")
        if steps:
            steps_txt = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)) if isinstance(steps, list) else steps
            desc = f"{desc}\n{steps_txt}" if desc else steps_txt
        if tc.get("test_data"):
            desc += f"\nData: {tc['test_data']}"
        if tc.get("preconditions"):
            desc = f"Pre: {tc['preconditions']}\n{desc}"
        rows.append([f"=COUNTA($D$2:D{r})", "", tc.get("section", ""), txt(tc.get("id")), platform,
                     tc.get("priority", ""), txt(desc), txt(tc.get("expected")), txt(src),
                     tc.get("status", "NOT TEST"), txt(tc.get("notes", ""))])
    n_ck = len(rows)

    # ---------------- Summary tab ----------------
    res = f"{CK}!$J$2:$J"
    pri = f"{CK}!$F$2:$F"
    s = [[f"Checklist summary: {data.get('project', '')} {data.get('module', '')}".strip()],
         ["Tester cập nhật cột RESULT (dropdown) ở tab checklist. Các số dưới đây tự cập nhật."],
         [],
         ["Thực thi", "", "", "Theo Priority", ""],
         ["Tổng số test case", f"=COUNTA({CK}!$D$2:$D)", "", "High", f'=COUNTIF({pri},"High")']]
    pr_rows = ["Medium", "Low"]
    for i, st in enumerate(RESULTS):
        line = [st, f'=COUNTIF({res},"{st}")', ""]
        if i < len(pr_rows):
            line += [pr_rows[i], f'=COUNTIF({pri},"{pr_rows[i]}")']
        elif i == len(pr_rows):
            line += ["High chưa PASSED", f'=COUNTIFS({pri},"High",{res},"<>PASSED")']
        s.append(line)
    # rows: 5 total, 6..11 results
    s.append(["Đã chạy (PASSED + FAILED + BLOCKED)", "=B6+B7+B8"])
    s.append(["Tiến độ thực thi", "=IF(B5=0,0,B12/B5)"])
    s.append(["Tỉ lệ PASSED (trên số đã chạy)", "=IF(B12=0,0,B6/B12)"])
    s.append([])
    s.append(["Requirement", ""])
    tr_last = max(len(reqs) + 1, 2)
    s.append(["Tổng requirement", f"=COUNTA({TR}!$A$2:$A${tr_last})"])
    s.append(["Chưa có test case", f'=COUNTIF({TR}!$G$2:$G${tr_last},"Chưa có TC")'])
    s.append(["Requirement coverage", "=IF(B17=0,0,(B17-B18)/B17)"])
    s.append(["Requirement có FAILED", f'=COUNTIF({TR}!$G$2:$G${tr_last},"Có FAILED")'])
    s.append(["Câu hỏi mở", f'=COUNTIF({OQ}!$G$2:$G,"Open")'])
    s = [row + [""] * (5 - len(row)) for row in s]

    # ---------------- Traceability tab ----------------
    src_col = f"{CK}!$I$2:$I"
    t = [["Requirement ID", "Summary", "Source Ref", "# TC", "PASSED", "FAILED", "Coverage"]]
    for i, rq in enumerate(reqs, start=2):
        key = f'"*"&$A{i}&"*"'
        t.append([txt(rq["id"]), txt(rq.get("summary", "")), txt(rq.get("source_ref", "")),
                  f"=COUNTIF({src_col},{key})",
                  f'=COUNTIFS({src_col},{key},{res},"PASSED")',
                  f'=COUNTIFS({src_col},{key},{res},"FAILED")',
                  f'=IF(D{i}=0,"Chưa có TC",IF(F{i}>0,"Có FAILED",IF(E{i}=D{i},"PASSED hết",IF(E{i}+F{i}=0,"Chưa test","Đang test"))))'])

    # ---------------- Open Questions / Sources ----------------
    oq = [["Q ID", "Question", "Source Ref", "Impact (TC/REQ)", "Raised To", "Answer", "Status"]]
    for x in qs:
        oq.append([txt(x.get("id")), txt(x.get("question")), txt(x.get("source_ref")), txt(x.get("impact")),
                   x.get("raised_to", ""), txt(x.get("answer", "")), x.get("status", "Open")])
    sr = [["Doc ID", "Name", "Type", "Version", "Date", "Link"]]
    for d in docs:
        sr.append([txt(d.get("id")), d.get("name", ""), d.get("type", ""), txt(d.get("version", "")),
                   txt(d.get("date", "")), d.get("url", "")])

    tabs = [
        {"title": ck, "range": f"{CK}!A1", "values": rows},
        {"title": SM, "range": f"{q(SM)}!A1", "values": s},
        {"title": TRT, "range": f"{TR}!A1", "values": t},
        {"title": OQT, "range": f"{OQ}!A1", "values": oq},
        {"title": SRT, "range": f"{q(SRT)}!A1", "values": sr},
    ]

    if base == 0:
        setup = [{"updateSheetProperties": {"properties": {"sheetId": 0, "title": ck, "index": 0},
                                            "fields": "title,index"}}]
    else:
        setup = [{"addSheet": {"properties": {"sheetId": SID["checklist"], "title": ck}}}]
    for key, title in [("summary", "Summary"), ("trace", "Traceability"),
                       ("questions", "Open Questions"), ("sources", "Sources")]:
        setup.append({"addSheet": {"properties": {"sheetId": SID[key], "title": title + sfx}}})

    # ---------------- Formatting ----------------
    F = []
    c = SID["checklist"]
    F.append(fmt(grid(c, 0, n_ck, 0, 11), wrap=True, size=10))
    F.append(fmt(grid(c, 0, 1, 0, 11), bold=True, bg=HEADER_BG, fg=HEADER_FG))
    for gr in group_rows:
        F.append(fmt(grid(c, gr, gr + 1, 0, 11), bold=True, bg=GROUP_BG))
    F += widths(c, [45, 130, 120, 95, 100, 70, 340, 320, 150, 95, 200])
    F.append(freeze(c, 1))
    F.append({"setDataValidation": {"range": grid(c, 1, None, 9, 10), "rule": {
        "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in RESULTS]},
        "strict": False, "showCustomUi": True}}})
    F.append({"setDataValidation": {"range": grid(c, 1, None, 5, 6), "rule": {
        "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in ["High", "Medium", "Low"]]},
        "strict": False, "showCustomUi": True}}})
    for v, col in RESULT_COLORS.items():
        F.append({"addConditionalFormatRule": {"index": 0, "rule": {
            "ranges": [grid(c, 1, None, 9, 10)],
            "booleanRule": {"condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": v}]},
                            "format": {"backgroundColorStyle": {"rgbColor": rgb(col)}}}}}})
    F.append({"setDataValidation": {"range": grid(c, 1, None, 4, 5), "rule": {
        "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in PLATFORMS]},
        "strict": False, "showCustomUi": True}}})
    F.append({"setBasicFilter": {"filter": {"range": grid(c, 0, None, 0, 11)}}})

    sm = SID["summary"]
    F.append(fmt(grid(sm, 0, len(s), 0, 5), size=10))
    F.append(fmt(grid(sm, 0, 1, 0, 5), bold=True, size=14, fg=HEADER_BG))
    for r0 in (3, 15):
        F.append(fmt(grid(sm, r0, r0 + 1, 0, 5), bold=True, bg=GROUP_BG))
    F += widths(sm, [260, 90, 30, 160, 90])
    for r0 in (12, 13, 18):  # progress, pass rate, coverage
        F.append({"repeatCell": {"range": grid(sm, r0, r0 + 1, 1, 2), "cell": {"userEnteredFormat": {
            "numberFormat": {"type": "PERCENT", "pattern": "0.0%"}}}, "fields": "userEnteredFormat.numberFormat"}})

    for sid, ncol, w in [(SID["trace"], 7, [110, 360, 150, 60, 70, 70, 110]),
                         (SID["questions"], 7, [60, 380, 150, 130, 90, 300, 80]),
                         (SID["sources"], 6, [60, 300, 100, 80, 100, 300])]:
        F.append(fmt(grid(sid, 0, None, 0, ncol), wrap=True, size=10))
        F.append(fmt(grid(sid, 0, 1, 0, ncol), bold=True, bg=HEADER_BG, fg=HEADER_FG))
        F += widths(sid, w)
        F.append(freeze(sid, 1))
    F.append({"setDataValidation": {"range": grid(SID["questions"], 1, None, 6, 7), "rule": {
        "condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in ["Open", "Answered", "Closed"]]},
        "strict": False, "showCustomUi": True}}})

    payload = {"setup_requests": setup, "tabs": tabs, "format_requests": F,
               "verify_ranges": [f"{q(SM)}!A1:E21", f"{CK}!A1:K6", f"{TR}!A1:G"]}
    json.dump(payload, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"payload: {len(tcs)} TC in {len(group_rows)} feature groups, {len(reqs)} REQ, {len(qs)} questions, "
          f"{len(F)} format requests -> {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
