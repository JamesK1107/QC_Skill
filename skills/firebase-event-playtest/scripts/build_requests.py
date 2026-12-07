#!/usr/bin/env python3
"""Tạo request Google Sheets (batchUpdate) từ final_params.json + checklist_map.json.

    python3 -I build_requests.py final_params.json checklist_map.json [-d outdir] [--max-bytes 18000]

Sinh ra:
  req_move.json        copyPaste PASTE_NORMAL (giữ link evidence) từ dòng lệch về dòng event,
                       rồi xoá ô nguồn (updateCells fields=userEnteredValue,textFormatRuns).
                       Chạy file này TRƯỚC.
  paste_<tab>_<k>.json pasteData (tab-delimited, PASTE_VALUES) ghi 2 cột Result | Note cho mọi
                       dòng param, gom các dòng liên tiếp; tách file khi vượt --max-bytes để mỗi
                       lần gọi update_spreadsheet không quá lớn.
Ô Evidence của dòng param không đụng tới.
"""
import argparse, json, os


def colidx(col):
    n = 0
    for ch in col:
        n = n * 26 + ord(ch.upper()) - 64
    return n - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("final"); ap.add_argument("map")
    ap.add_argument("-d", "--dir", default=".")
    ap.add_argument("--max-bytes", type=int, default=18000)
    a = ap.parse_args()
    cfg = json.load(open(a.map)); final = json.load(open(a.final))
    span = 3  # Result, Note, Evidence

    mv = []
    for tab, m in cfg.get("moves", {}).items():
        s, c = cfg["tabs"][tab]["sheetId"], colidx(cfg["tabs"][tab]["result"])
        for src, dst in m.items():
            src, dst = int(src), int(dst)
            rng = lambda r: {"sheetId": s, "startRowIndex": r - 1, "endRowIndex": r,
                             "startColumnIndex": c, "endColumnIndex": c + span}
            mv.append({"copyPaste": {"source": rng(src), "destination": rng(dst), "pasteType": "PASTE_NORMAL"}})
            mv.append({"updateCells": {"range": rng(src), "rows": [{"values": [{}] * span}],
                                       "fields": "userEnteredValue,textFormatRuns"}})
    json.dump(mv, open(os.path.join(a.dir, "req_move.json"), "w"), ensure_ascii=False)
    print("req_move.json", len(mv), "requests")

    for tab, rows in final.items():
        s, c = cfg["tabs"][tab]["sheetId"], colidx(cfg["tabs"][tab]["result"])
        blocks, cur = [], None
        for r, _ev, _p, res, note in rows:
            note = note.replace("\t", " ").replace("\n", " ")
            if note.startswith(("=", "+", "-", "@")):
                note = "'" + note
            line = f"{res}\t{note}"
            if cur and r == cur[0] + len(cur[1]):
                cur[1].append(line)
            else:
                cur = [r, [line]]; blocks.append(cur)
        reqs = [{"pasteData": {"coordinate": {"sheetId": s, "rowIndex": r - 1, "columnIndex": c},
                               "data": "\n".join(L), "delimiter": "\t", "type": "PASTE_VALUES"}} for r, L in blocks]
        parts, part, size = [], [], 0
        for q in reqs:
            b = len(json.dumps(q, ensure_ascii=False).encode())
            if part and size + b > a.max_bytes:
                parts.append(part); part, size = [], 0
            part.append(q); size += b
        if part:
            parts.append(part)
        slug = tab.split()[0]
        for k, p in enumerate(parts, 1):
            fn = os.path.join(a.dir, f"paste_{slug}_{k}.json")
            json.dump(p, open(fn, "w"), ensure_ascii=False, separators=(",", ":"))
            print(os.path.basename(fn), len(p), "requests", os.path.getsize(fn), "bytes")


if __name__ == "__main__":
    main()
