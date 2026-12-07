#!/usr/bin/env python3
"""Rà checklist trước khi ghi kết quả theo param.

Đọc bản xlsx export của checklist (chỉ đọc) + checklist_map.json, báo cho từng tab:
  - số dòng event / dòng param / dòng param còn trống kết quả;
  - kết quả event ghi lệch xuống một dòng param (dòng event trống, chỉ 1 dòng param
    trong block có kết quả) -> đề xuất "moves" {dòng nguồn: dòng event};
  - ô kết quả nằm ngoài mọi block (dòng trống / sau dòng cuối của bảng).

    python3 -I audit_checklist.py checklist.xlsx checklist_map.json [-o audit.json]

Không tự sửa gì. Đưa "moves" cho QC xem, đồng ý thì chép vào checklist_map.json mục "moves".
"""
import argparse, json, os, sys
import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # chạy được cả với python3 -I
from eval_params import blocks_of


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("map")
    ap.add_argument("-o", "--out", default="audit.json")
    a = ap.parse_args()
    cfg = json.load(open(a.map))
    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    report = {}
    for tab, c in cfg["tabs"].items():
        ws = wb[tab]
        blocks = blocks_of(ws, c, skip_unused=False)
        res = lambda r: ws[f"{c['result']}{r}"].value
        inblock = set()
        moves, missing, params = {}, 0, 0
        for b in blocks:
            inblock.add(b["row"])
            filled = [r for r in b["param_rows"] if res(r) not in (None, "")]
            inblock.update(b["param_rows"])
            params += len(b["param_rows"])
            missing += len(b["param_rows"]) - len(filled)
            if res(b["row"]) in (None, "") and len(filled) == 1:
                moves[str(filled[0])] = b["row"]
        last = max(inblock) if inblock else 1
        stray = [r for r in range(2, ws.max_row + 1)
                 if r not in inblock and res(r) not in (None, "") and r > 1]
        # dòng lạc ngay sau block cuối của một event: đề xuất dời về dòng event gần nhất phía trên
        for r in stray:
            above = [b["row"] for b in blocks
                     if b["row"] < r and not b["skip"] and res(b["row"]) in (None, "")
                     and b["row"] not in moves.values()]
            if above:
                moves.setdefault(str(r), above[-1])  # chỉ là đề xuất, QC xác nhận
        report[tab] = {"events": len(blocks), "param_rows": params, "param_missing": missing,
                       "moves": moves, "stray_rows": stray, "last_table_row": last}
        print(f"{tab}: events={len(blocks)} params={params} missing={missing} "
              f"moves={moves} stray={stray}")
    json.dump(report, open(a.out, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
