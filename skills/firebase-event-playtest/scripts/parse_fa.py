#!/usr/bin/env python3
"""Gộp nhiều file logcat FA thành events.json: {event_name: [{"t": time, "p": {param: value}}]}.

Dùng cho chế độ capture theo flow (một log dài cho cả FTUE/Gameplay...), khi
đánh giá param dựa trên toàn bộ lần bắn trong round thay vì từng case.

    python3 -I parse_fa.py -o events.json evidence/FTUE-boot_fa.log evidence/GP-flow_fa.log

Dòng trùng (cùng giờ, tên, bundle) giữa các file chỉ tính một lần.
"""
import argparse, json, re, sys

EV = re.compile(r'^(\d\d-\d\d) ([0-9:.]+).*Logging event: origin=(\w+),name=([^,]+),params=Bundle\[\{(.*)\}\]')
NOISE = {"ama_device_id", "ga_event_origin", "ga_screen_class", "ga_screen_id"}


def strip(s):
    return re.sub(r'\(.*\)', '', s.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("-o", "--out", default="events.json")
    ap.add_argument("--origin", default="app", help="chỉ lấy origin này (app); 'all' để lấy hết")
    ap.add_argument("--keep", action="store_true", help="giữ các param kỹ thuật (ga_*, ama_device_id)")
    a = ap.parse_args()
    seen, out = set(), {}
    for f in a.logs:
        for line in open(f, errors="replace"):
            m = EV.search(line)
            if not m:
                continue
            d, t, origin, name, bundle = m.groups()
            if a.origin != "all" and origin != a.origin:
                continue
            key = (d, t, name, bundle)
            if key in seen:
                continue
            seen.add(key)
            ps = {}
            for kv in re.split(r',\s*(?=[\w()]+=)', bundle):
                if '=' in kv:
                    k, v = kv.split('=', 1)
                    ps[strip(k)] = v.strip()
            if not a.keep:
                for k in NOISE:
                    ps.pop(k, None)
            out.setdefault(strip(name), []).append({"t": f"{d} {t}", "p": ps})
    json.dump(out, open(a.out, "w"), ensure_ascii=False)
    print(len(out), "event names,", sum(len(v) for v in out.values()), "instances ->", a.out, file=sys.stderr)


if __name__ == "__main__":
    main()
