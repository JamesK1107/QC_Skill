# Ghi kết quả theo từng param (quy trình đã chốt ở round TRK-26120501)

Mục tiêu: **mọi dòng param và mọi dòng giá trị enum** trên checklist đều có Result + Ghi chú riêng, không chỉ dòng event. Dev nhìn vào là biết param nào sai, giá trị nào chưa gặp.

## 1. Bố cục checklist

```
B (event)        D (param)      E (type)   F (value spec)   J (Thay đổi param)   <Result> <Ghi chú> <Evidence>
song_start                                                                      FAILED   FAIL: ...  link
                 song_id        string     [id]                                 PASSED   Có ở 24/24 ...
                 song_mode      string     normal                               PASSED   Có ở 24/24 ...
                                           tutorial                             IN-TEST  ROUND SAU: chưa gặp song_mode=tutorial.
                 old_param      int                         Bỏ                   PASSED   Không gửi param này (spec: Bỏ).
```

- Dòng có cột D trống, cột F có giá trị = **dòng giá trị enum** của param gần nhất phía trên.
- Giá trị trong ngoặc `[...]` là mô tả, không phải enum.
- Event có dấu "Không dùng" / "KHÔNG DÙNG" (cột cấu hình `skip_if`) → bỏ qua, không ghi.

Khai báo cột trong `checklist_map.json` (xem `checklist_map.example.json`). Cột Result/Note/Evidence của mỗi tab có thể khác nhau, luôn xác nhận với QC một lần.

## 2. Luật chấm

| Tình huống | Result | Note mẫu |
|---|---|---|
| Event không bắn trong round | = kết quả dòng event | `Event chưa bắn trong round này → theo kết quả event (BLOCKED).` |
| Cột "Thay đổi param" có `Bỏ`, không gửi | PASSED | `Không gửi param này (spec: Bỏ).` |
| Cột có `Bỏ` nhưng vẫn gửi | FAILED | `Spec: Bỏ nhưng vẫn gửi (...)` |
| Thiếu param ở mọi lần / một số lần bắn | FAILED | `Thiếu param: không có ở 0/9 lần bắn.` |
| Sai kiểu int/float/bool | FAILED | `Sai kiểu int: [...]` |
| Có lần rỗng/null | WARNING | `Có giá trị rỗng ở 2/3 lần. Giá trị: ...` |
| Đủ, đúng kiểu | PASSED | `Có ở 24/24 lần, đúng kiểu. Giá trị: a, b, c…` |
| Dòng enum đã gặp | PASSED | `Đã gặp song_mode=normal.` |
| Dòng enum chưa gặp | IN-TEST | `ROUND SAU: chưa gặp song_mode=tutorial.` |
| Dòng enum của param không được gửi | FAILED | `Param location không được gửi nên không có giá trị home.` |

Script chỉ kiểm có/thiếu, kiểu, enum. **Claude phải tự xem thêm phần ngữ nghĩa** và ghi bằng `overrides.json`:

- Giá trị đúng kiểu nhưng sai so với trạng thái game (bài không phải tutorial mà gửi `tutorial`; bộ đếm lặp lại sau force close).
- Mâu thuẫn giữa các event cùng lượt (`ad_source` của `*_show` khác `*_show_ready`; `loop_index` khác giữa hai event).
- Sai hoa/thường so với spec (`Pop` vs `pop`) → FAILED.
- Giá trị luôn cố định / nghĩa không rõ (luôn 350; tổng thời gian thay vì thời gian còn lại; level nhảy cóc) → WARNING + `NEED-SPEC:`.
- Giá trị mặc định do môi trường lỗi (store lỗi → 0.99 USD) → WARNING, ghi kiểm lại khi môi trường ổn.
- Event kiểu "mỗi lần chỉ gửi 1 key theo khu vực bấm" (vd `button_click`): không tính thiếu ở các lần bấm khu vực khác; PASSED nếu key có ở đúng các lần bấm khu vực đó, note ghi `có ở 10/17 lần`.
- Param bị thiếu ở 1 lần duy nhất trong rất nhiều lần (1/204, lúc boot) → WARNING, ghi giờ và flow.
- Không test được nhánh (offline bị chặn) → BLOCKED.

`overrides.json`: `{"<tab>": {"<row>": ["FAILED", "note"]}}`. Override là bước cuối, đè luật tự động.

Event row: nếu bất kỳ param nào FAILED thì dòng event phải FAILED (hoặc đã FAILED vì lý do khác); kiểm tra lại sau khi chấm param.

## 3. Quy trình

```bash
S=<scratchpad>; K=<skill>/scripts  (checklist_map.example.json nằm cùng thư mục)
# 0. Export checklist ra xlsx để đọc (chỉ đọc): Drive download_file_content
#    fileId=<sheet id>, exportMimeType=application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
#    -> lưu $S/ck.xlsx. Cần openpyxl: python3 -m venv $S/venv && $S/venv/bin/pip install openpyxl
# 1. Rà lệch dòng
$S/venv/bin/python -I $K/audit_checklist.py $S/ck.xlsx $S/checklist_map.json -o $S/audit.json
#    -> "moves" (kết quả event đang nằm ở dòng param) và "stray_rows" (ô ngoài bảng).
#    Đưa QC xem; stray_rows phải tự quyết dòng đích (đọc ô Note để biết thuộc event nào).
#    Chép moves đã xác nhận vào checklist_map.json.
# 2. Gộp log
python3 -I $K/parse_fa.py -o $S/events.json ~/QA/runs/<RUN_ID>/evidence/*_fa.log
# 3. Chấm
$S/venv/bin/python -I $K/eval_params.py $S/ck.xlsx $S/checklist_map.json $S/events.json -o $S/auto.json
#    Đọc auto.json theo từng event, viết overrides.json cho phần ngữ nghĩa, chạy lại với --overrides.
# 4. Tạo request
python3 -I $K/build_requests.py $S/final_params.json $S/checklist_map.json -d $S
```

5. Ghi lên Google Sheet bằng `update_spreadsheet` (batchUpdate):
   1. `req_move.json` **trước** (copyPaste PASTE_NORMAL giữ nguyên rich-text link evidence, rồi xoá ô nguồn).
   2. Lần lượt từng `paste_<tab>_<k>.json` (pasteData tab-delimited, PASTE_VALUES, ghi 2 cột Result|Note).
   - Mỗi lần gọi giữ dưới ~18 KB; request lớn hơn (vd 34 KB updateCells) dễ bị lỗi/không hiển thị được → tách.
   - Note không chứa tab/xuống dòng, không bắt đầu bằng `= + - @` (script tự thêm `'`).
   - Không ghi đè cột Evidence của dòng param; evidence nằm ở dòng event (chế độ logcat) hoặc theo Bước 5 của SKILL.md (chế độ DebugView).
6. Đọc lại (get_values) cột Event/Param/Result/Note của mỗi tab: đầu, giữa, cuối từng block và các dòng đã move (link evidence còn nguyên). Đếm số ô Result trống trong vùng param = 0.
7. Báo QC: bảng số lượng PASSED/FAILED/WARNING/IN-TEST/BLOCKED/NOT TEST theo tab; danh sách ô đã move; các param FAILED/WARNING đáng chú ý kèm lý do.
