#!/usr/bin/env python3
"""Chấm kết quả TỪNG DÒNG PARAM (kể cả dòng giá trị enum) từ events.json.

    python3 -I eval_params.py checklist.xlsx checklist_map.json events.json \
        [--overrides overrides.json] [-o final_params.json]

Bố cục checklist giả định (khai báo cột trong checklist_map.json):
  - dòng event: cột "event" có tên event;
  - dòng param ngay dưới: cột "param" có tên param, "type", "value" (spec), "change" (Thay đổi param);
  - dòng giá trị enum: cột "param" trống, cột "value" có một giá trị -> thuộc param gần nhất phía trên.

Luật tự động (chỉ kiểm có/thiếu, kiểu, giá trị enum; KHÔNG kiểm đúng sai theo trạng thái game):
  1. Event không bắn trong round   -> param lấy kết quả của dòng event (sau khi áp "moves").
  2. Cột change có "Bỏ"             -> không gửi = PASSED; vẫn gửi = FAILED.
  3. Param thiếu ở 0/n hoặc k/n lần -> FAILED.
  4. Sai kiểu (int/float/bool)      -> FAILED. Có giá trị rỗng/null -> WARNING.
  5. Dòng enum đã gặp               -> PASSED; chưa gặp -> IN-TEST "ROUND SAU".
  6. Dòng enum của param không được gửi (0/n) -> FAILED (không có giá trị nào).
  7. overrides.json {tab: {row: [result, note]}} ghi đè cuối cùng: dùng cho kiểm tra ngữ nghĩa
     (sai giá trị so với game, mâu thuẫn giữa các event, sai hoa/thường, NEED-SPEC...).
Param dạng "<prefix>1..N" khớp mọi key <prefix><số>.
"""
import argparse, json, re
from collections import Counter

EMPTY = ("", "null", "undefined", "None")


def cell(ws, col, r):
    v = ws[f"{col}{r}"].value
    return str(v).strip() if v is not None else ""


def blocks_of(ws, c, skip_unused=True):
    """Trả về danh sách block {event, row, param_rows, skip}."""
    blocks = []
    for r in range(2, ws.max_row + 1):
        e = cell(ws, c["event"], r)
        if e:
            skip = any(m in cell(ws, col, r) for col, m in c.get("skip_if", []))
            blocks.append({"event": e, "row": r, "param_rows": [], "skip": skip})
            continue
        if blocks and (cell(ws, c["param"], r) or cell(ws, c["value"], r)):
            blocks[-1]["param_rows"].append(r)
    return [b for b in blocks if not (skip_unused and b["skip"])]


def isint(v): return re.fullmatch(r"-?\d+", v) is not None


def isnum(v):
    try:
        float(v); return True
    except ValueError:
        return False


def judge_tab(ws, c, EV, moves):
    rows = []
    src_of = {int(b): int(a) for a, b in moves.items()}  # dòng event -> dòng nguồn đang chứa kết quả
    for b in blocks_of(ws, c):
        ev = b["event"]
        evres = cell(ws, c["result"], src_of.get(b["row"], b["row"])) or "IN-TEST"
        inst = EV.get(ev, [])
        n = len(inst)
        cur = curtype = curchg = None
        parent = None
        for r in b["param_rows"]:
            p, v = cell(ws, c["param"], r), cell(ws, c["value"], r)
            if p:
                cur, curtype = p, cell(ws, c.get("type", c["param"]), r).lower()
                curchg = cell(ws, c["change"], r) if c.get("change") else ""
            if not cur:
                continue
            if cur.endswith("1..N"):
                pre = cur[:-4]
                vals = [next((x["p"][k] for k in x["p"] if re.fullmatch(re.escape(pre) + r"\d+", k)), None) for x in inst]
            else:
                vals = [x["p"].get(cur) for x in inst]
            pres = [x for x in vals if x is not None]
            dv = sorted(set(pres))
            ex = ", ".join(dv[:4]) + ("…" if len(dv) > 4 else "")
            enum_spec = v and not v.startswith("[")
            if n == 0:
                res, note = evres, f"Event chưa bắn trong round này → theo kết quả event ({evres})."
            elif p and "Bỏ" in curchg:
                res, note = (("PASSED", "Không gửi param này (spec: Bỏ).") if not pres
                             else ("FAILED", f"Spec: Bỏ nhưng vẫn gửi ({', '.join(dv[:3])})."))
            elif not p:  # dòng giá trị enum
                if parent and parent[0] == 0:
                    res, note = "FAILED", f"Param {cur} không được gửi nên không có giá trị {v}."
                elif v in dv:
                    res, note = "PASSED", f"Đã gặp {cur}={v}."
                else:
                    res, note = "IN-TEST", f"ROUND SAU: chưa gặp {cur}={v}."
            elif not pres:
                res, note = "FAILED", f"Thiếu param: không có ở 0/{n} lần bắn."
            elif len(pres) < n:
                res, note = "FAILED", f"Thiếu param ở {n - len(pres)}/{n} lần bắn."
            else:
                bad = []
                if curtype.startswith("int"):
                    bad = [x for x in dv if not isint(x)]
                elif curtype.startswith(("float", "double")):
                    bad = [x for x in dv if not isnum(x)]
                elif curtype.startswith("bool"):
                    bad = [x for x in dv if x not in ("true", "false", "0", "1")]
                empty = [x for x in pres if x in EMPTY]
                if bad:
                    res, note = "FAILED", f"Sai kiểu {curtype}: {bad[:3]}."
                elif empty:
                    res, note = "WARNING", f"Có giá trị rỗng ở {len(empty)}/{n} lần. Giá trị: {ex}"
                elif enum_spec and v not in dv:
                    res, note = "IN-TEST", f"Có ở {n}/{n} lần ({ex}); ROUND SAU: chưa gặp {cur}={v}."
                else:
                    res, note = "PASSED", f"Có ở {n}/{n} lần, đúng kiểu. Giá trị: {ex}"
            if p:
                parent = (len(pres), n)
            rows.append([r, ev, cur if p else "↳" + v, res, note])
    return rows


def main():
    import openpyxl
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx"); ap.add_argument("map"); ap.add_argument("events")
    ap.add_argument("--overrides")
    ap.add_argument("-o", "--out", default="final_params.json")
    a = ap.parse_args()
    cfg = json.load(open(a.map))
    EV = json.load(open(a.events))
    OV = json.load(open(a.overrides)) if a.overrides else {}
    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    out = {}
    for tab, c in cfg["tabs"].items():
        rows = judge_tab(wb[tab], c, EV, cfg.get("moves", {}).get(tab, {}))
        ov = OV.get(tab, {})
        for row in rows:
            if str(row[0]) in ov:
                row[3], row[4] = ov[str(row[0])]
        out[tab] = rows
        print(tab, len(rows), dict(Counter(x[3] for x in rows)))
    json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
