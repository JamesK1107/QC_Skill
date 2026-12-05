#!/usr/bin/env python3
"""
Review a checklist JSON (structure in references/checklist-format.md) the way a senior QC
lead would before it is handed over: coverage, case balance, platform/music-game layers,
and writing style. Fix every ERROR and reconsider every WARN before exporting.

Usage:
    python review_checklist.py checklist.json
Exit code 1 if there are ERRORs.
"""
import json
import re
import sys
from collections import Counter, defaultdict

PLATFORMS = {"Android + iOS", "Android", "iOS"}
PRIORITIES = {"High", "Medium", "Low"}
TAGS = {"Happy Case", "Negative", "Boundary", "State", "UI", "Audio & Timing Sync",
        "Network & Interruption", "Platform", "Performance", "Data & Persistence",
        "Monetization", "Tracking"}
VAGUE = ["hoạt động bình thường", "hoạt động tốt", "đúng thiết kế", "đúng như thiết kế",
         "như mong đợi", "hiển thị đúng", "thành công", "không lỗi", "chính xác", "ok"]
WEAK_START = re.compile(r"^(\[[^\]]+\]\s*)*(kiểm tra|verify|check|người dùng có thể|đảm bảo|xác nhận)\b", re.I)
PLATFORM_TAG = re.compile(r"^\[(Android \+ iOS|Android|iOS)\]\s*")
ID_RE = re.compile(r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*-\d{2,3}$")
GAMEPLAY_HINT = re.compile(r"(gameplay|chơi|bài|tile|note|loop|revive|judg|combo|nhạc|song)", re.I)
MONEY_HINT = re.compile(r"(coin|gem|iap|mua|purchase|ad\b|ads|quảng cáo|reward|thưởng|vip)", re.I)


def words(s):
    return len(re.findall(r"\S+", s or ""))


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    tcs = d.get("test_cases", [])
    reqs = d.get("requirements", [])
    errors, warns, info = [], [], []

    # ---------- coverage ----------
    req_ids = [r["id"] for r in reqs]
    covered = defaultdict(list)
    for t in tcs:
        for r in t.get("requirement_ids", []):
            for x in re.split(r"\s*,\s*", r):
                covered[x].append(t.get("id"))
    for r in req_ids:
        if not covered.get(r):
            errors.append(f"Requirement {r} chưa có test case nào.")
    for r in covered:
        if r not in req_ids:
            warns.append(f"Test case trỏ tới {r} nhưng {r} không có trong danh sách requirement.")
    by_req_tags = defaultdict(set)
    for t in tcs:
        for r in t.get("requirement_ids", []):
            for x in re.split(r"\s*,\s*", r):
                by_req_tags[x].add(t.get("tag", ""))
    thin = [r for r in req_ids if covered.get(r) and len(covered[r]) == 1
            and by_req_tags[r] <= {"Happy Case", ""}]
    if thin:
        warns.append(f"{len(thin)} requirement chỉ có 1 case happy path, thiếu negative/boundary: {', '.join(thin)}")

    # ---------- per-case checks ----------
    ids = Counter(t.get("id") for t in tcs)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"ID trùng: {i} ({n} lần).")
    titles = Counter((t.get("title") or "").strip().lower() for t in tcs)
    for ti, n in titles.items():
        if ti and n > 1:
            warns.append(f"Mô tả trùng {n} lần: \"{ti[:60]}\"")
    for t in tcs:
        tid = t.get("id", "?")
        title, exp = t.get("title", ""), t.get("expected", "")
        plat = t.get("platform") or (PLATFORM_TAG.match(title).group(1) if PLATFORM_TAG.match(title) else None)
        if not ID_RE.match(tid or ""):
            errors.append(f"{tid}: ID sai định dạng (mẫu END-RV-03).")
        if not exp:
            errors.append(f"{tid}: thiếu EXPECTED RESULT.")
        if plat not in PLATFORMS:
            errors.append(f"{tid}: thiếu hoặc sai PLATFORM.")
        if t.get("priority") not in PRIORITIES:
            errors.append(f"{tid}: thiếu hoặc sai PRIORITY.")
        if t.get("tag") and t["tag"] not in TAGS:
            warns.append(f"{tid}: tag lạ \"{t['tag']}\".")
        if not t.get("requirement_ids") and not re.search(r"\[(Suy luận|Chuẩn chung|Tài liệu không đề cập)", t.get("notes", "")):
            errors.append(f"{tid}: không trỏ tới requirement nào và NOTE không có nhãn [Suy luận]/[Chuẩn chung].")
        body = PLATFORM_TAG.sub("", title)
        if WEAK_START.match(body):
            warns.append(f"{tid}: mô tả mở đầu bằng \"Kiểm tra/Verify…\"; bắt đầu bằng hành động.")
        if words(body) > 30:
            warns.append(f"{tid}: mô tả dài {words(body)} từ (nên ≤ 25).")
        if words(exp) > 40:
            warns.append(f"{tid}: expected dài {words(exp)} từ (nên ≤ 30).")
        low = exp.lower().strip(" .")
        for v in VAGUE:
            if low == v or (v in low and words(exp) <= 6):
                warns.append(f"{tid}: expected mơ hồ (\"{exp}\"). Ghi rõ quan sát được gì.")
                break

    # ---------- balance ----------
    n = len(tcs) or 1
    tags = Counter(t.get("tag", "") for t in tcs)
    pri = Counter(t.get("priority") for t in tcs)
    plats = Counter(t.get("platform") or (PLATFORM_TAG.match(t.get("title", "")).group(1)
                                           if PLATFORM_TAG.match(t.get("title", "")) else "?") for t in tcs)
    neg = tags["Negative"] + tags["Boundary"]
    if neg / n < 0.2:
        warns.append(f"Negative + Boundary chỉ {neg}/{n} case ({neg / n:.0%}); senior QC thường ≥ 25%.")
    if pri["High"] / n > 0.7:
        warns.append(f"High chiếm {pri['High'] / n:.0%}; priority mất ý nghĩa khi > 70%.")
    text = " ".join((t.get("title", "") + " " + t.get("expected", "") + " " + t.get("feature", "")) for t in tcs)
    if GAMEPLAY_HINT.search(text):
        for need, label in [("Audio & Timing Sync", "đồng bộ nhạc"), ("Network & Interruption", "gián đoạn / mất mạng"),
                            ("Data & Persistence", "kill app / lưu dữ liệu")]:
            if tags[need] == 0:
                warns.append(f"Tính năng có gameplay nhưng chưa có case {label} (tag {need}). Xem music-game-checklist.md.")
        if plats["Android"] == 0:
            warns.append("Chưa có case riêng Android (nút Back, tai thỏ, máy yếu…). Xem mục 8 music-game-checklist.md.")
        if plats["iOS"] == 0:
            warns.append("Chưa có case riêng iOS (Silent, Control Center, Dynamic Island…). Xem mục 9 music-game-checklist.md.")
    if MONEY_HINT.search(text) and tags["Monetization"] == 0 and not any(
            MONEY_HINT.search(t.get("title", "")) and t.get("tag") in ("Negative", "Boundary", "Network & Interruption")
            for t in tcs):
        warns.append("Có thưởng/ad/IAP nhưng chưa có case nhận thưởng 2 lần, ad lỗi, kill app khi đang nhận.")
    if not d.get("open_questions"):
        warns.append("Không có câu hỏi mở nào. Tài liệu hiếm khi đầy đủ; rà lại chỗ mơ hồ.")

    info.append(f"{len(tcs)} case · {len(req_ids)} requirement · {len(d.get('open_questions', []))} câu hỏi mở")
    info.append("Priority: " + ", ".join(f"{k} {v}" for k, v in pri.most_common()))
    info.append("Platform: " + ", ".join(f"{k} {v}" for k, v in plats.most_common()))
    info.append("Tag: " + ", ".join(f"{k or '(trống)'} {v}" for k, v in tags.most_common()))

    print("== TỔNG QUAN"); [print("  " + x) for x in info]
    print(f"== ERROR ({len(errors)})"); [print("  " + x) for x in errors]
    print(f"== WARN ({len(warns)})"); [print("  " + x) for x in warns]
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
