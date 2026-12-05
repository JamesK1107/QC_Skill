---
name: "firebase-event-playtest"
description: "Playtest và kiểm tra Firebase Analytics event tracking của game Android trên máy thật bằng Claude Code: điều khiển game qua MCP/GM tool, review spec event, kiểm chứng 3 lớp (game, logcat, Firebase DebugView) và điền kết quả vào file checklist event. Dùng khi nói \"test tracking\", \"check event firebase\", \"verify event\", \"playtest tracking\"."
---

# Firebase Event Playtest (Claude Code)

Chạy trong Claude Code trên máy có adb. Người dùng (QC) chuẩn bị môi trường và cung cấp: MCP URL của game/GM tool, file spec + checklist event (Google Sheet hoặc xlsx, nhiều sheet, mỗi sheet một loại event), trang Firebase của game. Claude review spec, chạy test và **tự điền kết quả vào file checklist**. Skill này không tạo bug Jira; nó soạn sẵn nội dung bug để QC log (hoặc dùng skill `jira-bug-manager`).

## Kiểm chứng 3 lớp và quy tắc PASS

| Lớp | Nguồn | Chứng minh |
|---|---|---|
| 1. Game | MCP / GM tool (tool đọc trạng thái) | Giá trị thật trong game, dùng làm expected cho param |
| 2. SDK | `adb logcat` tag `FA`, `FA-SVC` | Game đã gọi Firebase với đúng tên/param |
| 3. Server | Firebase console > Analytics > **DebugView** | Event đã lên Firebase |

**PASS chỉ khi event thấy trên DebugView** với đúng tên, đúng số lần và đúng param/value theo spec và theo trạng thái game. Logcat đúng mà chưa thấy trên DebugView thì chưa được PASS.

| Tình huống | Kết quả |
|---|---|
| DebugView đúng đủ (logcat khớp) | `PASSED` |
| Sai ở bất kỳ lớp nào: thiếu event, bắn trùng, sai/thiếu param, sai value so với game, bắn khi không được bắn | `FAILED` |
| Logcat có event, DebugView không có sau 3 phút dù các event khác vẫn lên | `FAILED` (event bị Firebase bỏ hoặc sai project), ghi rõ |
| Logcat đúng nhưng DebugView không dùng được (mất đăng nhập, không thấy thiết bị, không có event nào lên) | `IN-TEST`, note `CHỜ DEBUGVIEW: <lý do>` |
| Không dựng được điều kiện trigger do lỗi khác chặn | `BLOCKED` |
| Không chạy (cần làm tay, spec chưa rõ) | `NOT TEST` + `MANUAL:` / `NEED-SPEC:` |
| Event không có trong build này theo xác nhận của QC | `N/A` |

## Nguyên tắc

1. **Expected từ spec, không đoán.** Spec mơ hồ → `NEED-SPEC`. Không lấy log đang test hay code làm chuẩn.
2. **Trigger bằng đường của người chơi.** GM tool chỉ dùng để *dựng trạng thái* (cho tiền, mở level, bỏ tutorial). Hành động bắn event thực hiện qua UI thật bằng tool thao tác của MCP (tap/click theo UI) hoặc mobile MCP/adb, vì gọi thẳng hàm game (ví dụ `win_level`) có thể đi vòng qua đoạn code gọi tracking. Bắt buộc trigger bằng lệnh GM (bot không chơi nổi) thì ghi `TRIGGER: GM <tool>` vào note.
3. **Mỗi case một lần capture riêng**, cách case trước ít nhất 10 giây để tách được trên DebugView.
4. **Chỉ ghi vào cột kết quả đã được QC xác nhận.** Không sửa nội dung spec, không thêm/xoá dòng trong file của QC nếu chưa được đồng ý.
5. Không dùng tool GM có tính phá huỷ (reset save, xoá account), không `pm clear`/cài lại, không mua IAP thật nếu QC chưa cho phép trong phiên.
6. Không tự thay đổi môi trường QC đã chuẩn bị (debug mode, tài khoản, build). Thiếu gì thì báo.

## Bước 0: Preflight (QC đã chuẩn bị, Claude chỉ kiểm tra)

Kiểm tra đủ mục dưới, báo bảng ✅/❌. Có ❌ thì dừng, nói rõ cần QC làm gì.

```bash
adb devices -l                                        # đúng 1 device (nhiều thì hỏi serial, dùng adb -s)
PKG=<package game>                                    # adb shell dumpsys window | grep mCurrentFocus
adb shell dumpsys package $PKG | grep -E "versionName|versionCode"
adb shell getprop debug.firebase.analytics.app        # phải = $PKG, nếu không DebugView sẽ trống
adb shell getprop log.tag.FA                          # nên = VERBOSE
adb logcat -d -s FA FA-SVC | tail -20                 # có log FA
```

| Mục | Kiểm tra |
|---|---|
| Thiết bị + build | adb thấy máy, đúng package, ghi version |
| Debug mode | `debug.firebase.analytics.app` = package; logcat có dòng FA. Nếu `log.tag.FA` chưa VERBOSE, đề nghị QC chạy `adb shell setprop log.tag.FA VERBOSE` và `adb shell setprop log.tag.FA-SVC VERBOSE` |
| Game MCP | Tool của MCP URL QC cung cấp có trong phiên (`claude mcp add --transport http game <URL>`, hoặc `--transport sse`; URL trên điện thoại qua cáp thì `adb forward tcp:<PORT> tcp:<PORT>` trước, rồi khởi động lại Claude Code). Gọi thử 1 tool đọc trạng thái |
| Trình duyệt | Có tool trình duyệt trong phiên (Claude in Chrome qua `claude --chrome`, hoặc Playwright / Chrome DevTools MCP). Mở được trang Firebase QC đưa, đã đăng nhập, vào được DebugView và **thấy thiết bị test** trong ô chọn device |
| Project khớp | Trang Firebase đúng project của build: mở/đóng app 1 lần, DebugView phải hiện `session_start`/`screen_view` trong ~1 phút |
| File checklist | Đọc được; ghi được (Google Sheet: có tool Google Sheets trong phiên; xlsx: file không đang mở trong Excel) |

**Lập bản đồ tool game MCP** vào `run.json` mục `game_mcp`:

```json
"game_mcp": {
  "server": "game",
  "state":   ["get_game_state", "get_current_screen"],
  "setup":   ["set_currency", "unlock_level", "skip_tutorial"],
  "action":  ["tap_button", "start_level"],
  "events":  ["get_analytics_log"]
}
```

Gọi thử mỗi tool nhóm `state` và `events` một lần (chỉ tool đọc) để biết dữ liệu trả về. Cho QC xem danh sách `setup` để duyệt tool nào được dùng. Tool không rõ có ghi dữ liệu hay không → hỏi trước khi gọi.

## Bước 1: Mở run, đọc file spec/checklist

Thư mục `~/QA/runs/<RUN_ID>/` (chạy thử trên game khác: `TRIAL-<yymmddnn>`), gồm `evidence/`, `run.json` (device, app, `"type": "tracking"`, firebase_url, checklist, game_mcp, started_at), `results.jsonl`, `STATUS = IN-PROGRESS`. Resume: bỏ qua case đã có kết quả cuối trong `results.jsonl`.

Đọc **tất cả sheet** của file QC đưa. Với mỗi sheet, xác định cột: tên event, param, value type, param value, logic trigger, và cột kết quả (Result/Status, Actual, Note – theo đúng tên trong file). Ghi nhận cách file tổ chức (mỗi dòng = 1 event hay 1 param; ô event gộp nhiều dòng) và bộ giá trị kết quả file đang dùng (dropdown/data validation, ví dụ `Pass/Fail` hay `PASSED/FAILED`).

Chưa có cột kết quả → đề xuất thêm bên phải: `RESULT <RUN_ID>`, `ACTUAL <RUN_ID>`, `NOTE <RUN_ID>`.

**Hiển thị bảng mapping (sheet → cột) cho QC xác nhận một lần trước khi ghi bất cứ gì.** Lưu vào `run.json` mục `checklist_map`.

## Bước 2: Review spec (trước khi chơi)

Chuẩn hoá spec vào `events_spec.csv` (mỗi dòng một param; event không param: một dòng với `param` trống):

```csv
sheet,row,event,param,type,required,allowed,trigger,state_source
Gameplay,5,level_start,level_id,int,Y,>=1,Bấm Play ở màn chọn level,state.level_id
Gameplay,9,level_end,result,string,Y,win|lose|quit,Kết thúc level,
Gameplay,10,level_end,score,int,Y,>=0,,state.score
```

- `type`: `string|int|double|bool`. `allowed`: `a|b|c`, `0-3`, `>=0`, hoặc trống.
- `sheet,row`: ô gốc để ghi kết quả và truy lại khi có tranh cãi.
- `state_source`: field của tool `state` cho giá trị đúng của param; trống nếu không có (khi đó đối chiếu bằng screenshot).

Viết `spec_review.md` gồm:

- **Đủ thông tin**: event thiếu trigger rõ (khi nào bắn, khi nào không, mấy lần); param thiếu type hoặc value/range.
- **Nhất quán giữa các sheet**: cùng tên param phải cùng type/format; event trùng tên ở hai sheet với định nghĩa khác nhau.
- **Giới hạn Firebase**: tên event/param ≤ 40 ký tự, bắt đầu bằng chữ, chỉ chữ-số-`_`; ≤ 25 param/event; value string ≤ 100 ký tự; không dùng tên reserved hoặc tiền tố `firebase_`, `google_`, `ga_`.
- **Danh sách câu hỏi mở** cho GD/dev, kèm `sheet!row`. Không tự điền chỗ thiếu.

Gửi QC bản tóm tắt review. Case dính câu hỏi mở → `NOT TEST` + `NEED-SPEC` cho tới khi có trả lời.

## Bước 3: Ma trận test

Với mỗi event, xây các case áp dụng được:

| Loại | Nội dung |
|---|---|
| Positive | Trigger đúng → bắn đúng 1 lần, đủ param |
| Value | Mỗi giá trị enum, biên range (0, max, rỗng) đều xuất hiện ít nhất 1 lần |
| Khớp game | Value = trạng thái thật đọc từ tool `state` |
| Negative | Màn/hành động tương tự nhưng không phải trigger → không bắn |
| Duplicate | Bấm nhanh 2 lần, Back, background → resume, kill → mở lại → không bắn thừa |
| Sequence | Thứ tự đúng (`*_start` trước `*_end`), funnel không đứt |
| Edge | Tắt mạng khi trigger → bật lại thì event vẫn lên DebugView; kill app giữa flow; qua ngày mới (nếu trigger theo ngày) |

Nếu file QC đã có sẵn case thì dùng case đó làm chính, phần ma trận còn thiếu đề xuất thêm (chỉ đưa vào file khi QC đồng ý). Lưu ma trận vào `cases.csv` (`id,sheet,row,event,type,description,expected`).

Phân loại **AUTO** (MCP/adb làm được), **ASSIST** (cần QC thao tác: chơi thật, xem hết quảng cáo, thiết bị khác — Claude dừng đúng bước, in hướng dẫn, chờ "ok"), **SKIP** (cài mới không được phép, mua thật, event server-side). Gửi QC ma trận + số lượng từng nhóm, chờ duyệt rồi chạy.

## Bước 4: Chạy từng case

1. **Dựng trạng thái** bằng tool `setup` đã được duyệt; đưa game về màn bắt đầu.
2. **Trạng thái trước**: tool `state` → `evidence/<ID>_state_before.json`.
3. **Capture logcat**, ghi mốc giờ thiết bị:

```bash
cd ~/QA/runs/<RUN_ID>; ID=<CASE_ID>
adb logcat -c
adb shell date +%H:%M:%S > evidence/${ID}_t0.txt
adb logcat -v threadtime -s FA FA-SVC > evidence/${ID}_fa.log &
LOGPID=$!
```

   Nếu có tool `events`: gọi một lần để lấy mốc (số event/timestamp hiện có).
4. **Trigger qua UI**. Screenshot các điểm quyết định `evidence/<ID>_<nn>_<mô-tả>.png`.
5. **Trạng thái sau**: `state` → `evidence/<ID>_state_after.json`; nếu có tool `events` → các event mới sau mốc vào `evidence/<ID>_game_events.json`.
6. `sleep 3; kill $LOGPID`; tách event:

```bash
python3 - "evidence/${ID}_fa.log" > "evidence/${ID}_events.json" <<'EOF'
import re, sys, json
ev = re.compile(r'Logging event.*?name=([^,\s]+),\s*params=Bundle\[\{(.*)\}\]')
warn = re.compile(r'(invalid|reserved|too long|too many|discarded|not logged|exceeded)', re.I)
strip = lambda s: re.sub(r'\(.*\)', '', s.strip())
out = {"events": [], "user_properties": [], "warnings": []}
for line in open(sys.argv[1], errors="replace"):
    t = " ".join(line.split()[:2])
    m = ev.search(line)
    if m:
        params = {}
        for kv in re.split(r',\s*(?=[\w()]+=)', m.group(2)):
            if '=' in kv:
                k, v = kv.split('=', 1); params[strip(k)] = v.strip()
        out["events"].append({"time": t, "name": strip(m.group(1)), "params": params})
    elif 'user property' in line.lower():
        out["user_properties"].append({"time": t, "raw": line.strip()})
    elif warn.search(line):
        out["warnings"].append(line.strip())
print(json.dumps(out, ensure_ascii=False, indent=1))
EOF
```

   Log có `Logging event` mà không tách được → đọc log trực tiếp, sửa regex theo định dạng thật, ghi định dạng vào `run.json` (`fa_log_format`).

7. **So lớp 1–2** (logcat vs spec vs state):

| Kiểm tra | Chuẩn so |
|---|---|
| Event có bắn, đúng số lần (mặc định x1), đúng thứ tự | `expected` của case |
| Đủ param bắt buộc, không rỗng/`null`/`-1`/`undefined` | spec |
| Đúng `type`, trong `allowed` | spec |
| Value = giá trị thật của game | `state_source` trong `state_after`/`state_before`; không có thì screenshot |
| Game MCP và logcat khớp nhau | `game_events.json` vs `events.json` |
| Giới hạn Firebase | như Bước 2; không có `warnings` liên quan |

   Sai → `FAILED` (vẫn chụp DebugView làm evidence nếu event có lên). Không tính lỗi, chỉ ghi note: event tự động của SDK (`screen_view`, `user_engagement`, `session_start`, `first_open`, `app_update`, `os_update`, event bắt đầu `_`, `ad_*` của SDK quảng cáo) nếu spec không liệt kê; event custom ngoài spec → `EXTRA: <tên>`.

8. **Xác nhận lớp 3 trên DebugView** (bắt buộc để PASS):
   - Tab DebugView, đúng thiết bị test. Chờ tối đa 3 phút.
   - Tìm event trên dòng thời gian tại mốc `t0` (đối chiếu múi giờ console với giờ máy). Đếm số lần event xuất hiện trong cửa sổ của case.
   - Bấm vào event, đọc danh sách param + value, so với logcat và spec.
   - Chụp `evidence/<ID>_debugview.png` (khung có event và bảng param).
   - DebugView chỉ giữ khoảng 30 phút gần nhất: xác nhận ngay sau mỗi case, hoặc theo lô nhỏ trong vòng 15 phút.
9. **Kết luận** theo bảng ở đầu skill. `FAILED`: chạy lại tối đa 2 lần (`_fa_2.log`, `_fa_3.log`), ghi `repro_rate`.
10. **Ghi `results.jsonl`** ngay:

```json
{"id":"GP-level_end-01","sheet":"Gameplay","rows":[9,10,11],"event":"level_end","result":"FAILED","actual":"DebugView: level_end.score=1200; state.score=1350","param_results":{"result":"PASSED","score":"FAILED","duration":"PASSED"},"steps":["set_currency gem=100 (GM)","Vào level 3 qua UI","Chơi tới khi thắng"],"note":"","evidence":["evidence/GP-level_end-01_fa.log","evidence/GP-level_end-01_debugview.png","evidence/GP-level_end-01_state_after.json"],"debugview":"15:12:07 x1","category":"AUTO","repro_rate":"3/3","executed_at":"2026-12-04T15:12:03+07:00"}
```

## Bước 5: Điền kết quả vào file checklist

Ghi đúng các cột trong `checklist_map`, đúng bộ giá trị file đang dùng (map `PASSED` → `Pass`… nếu file dùng kiểu khác).

- File mỗi dòng = 1 param: ghi kết quả **từng param** (`param_results`), để dev thấy param nào sai. Dòng event (nếu có) = `FAILED` nếu bất kỳ param nào fail.
- Nhiều case cùng một dòng: dòng đó `PASSED` khi mọi case PASS; có case FAIL thì `FAILED`, ghi ID case fail vào note.
- Ô Actual/Note ngắn gọn, ví dụ `score=1200, game=1350 | DebugView 15:12:07 | evidence: GP-level_end-01_*`. Ô `IN-TEST`/`NOT TEST`/`BLOCKED`/`N/A` luôn có lý do.
- **Google Sheet**: dùng tool Google Sheets của phiên, ghi sau mỗi case, chỉ range cột kết quả. Không có tool ghi → xuất `results_<RUN_ID>.xlsx` cùng cấu trúc cột để QC dán, và báo QC.
- **xlsx**: trước lần ghi đầu, sao lưu `<tên>.bak-<RUN_ID>.xlsx`. Ghi bằng openpyxl (`load_workbook`, không `data_only`), chỉ đổi ô trong cột kết quả, ghi sau mỗi sheet và khi dừng giữa chừng; nhắc QC đóng file trong Excel. Mở lại file sau khi ghi để kiểm tra ô đã đúng và các sheet khác không đổi.

## Bước 6: Kết thúc

1. `STATUS = DONE`, `finished_at` và `summary` vào `run.json`.
2. Báo QC: thống kê theo từng sheet; bảng FAILED (event, param, expected, actual); danh sách `IN-TEST` chờ DebugView; câu hỏi `NEED-SPEC`; event `EXTRA`.
3. Soạn `bugs_draft.md`, mỗi bug: tiêu đề `[Tracking] <event>: <lỗi>`, sheet!row spec, expected, actual (logcat + DebugView), bước tái hiện, tỷ lệ tái hiện, evidence. Severity gợi ý: **High** = thiếu event funnel chính, hoặc trùng/sai value ở event doanh thu (IAP, ads); **Medium** = sai value event thường; **Low** = sai naming nhưng dữ liệu vẫn dùng được.
4. Nhắc QC: sau 24–48 giờ kiểm tra **Custom definitions** (param custom phải được đăng ký mới hiện trong report) và Events report; khi có build mới, chạy lại case FAILED bằng RUN_ID mới. Với run `TRIAL-`: đề xuất chỗ cần chỉnh trong skill (định dạng log, tool game MCP hữu ích, cách đọc DebugView).
5. Hỏi QC có muốn tắt debug mode không (`adb shell setprop debug.firebase.analytics.app .none.`); không tự tắt.

QC dừng giữa chừng: ghi phần kết quả đã có vào checklist, giữ `STATUS = IN-PROGRESS`, báo đã chạy tới đâu.

## Xử lý sự cố

| Hiện tượng | Kiểm tra |
|---|---|
| DebugView không thấy thiết bị | Debug prop sai package; app chưa force stop + mở lại sau khi set; sai Firebase project; máy không có mạng |
| Logcat không có dòng FA | `adb logcat -d \| grep -i -E "FirebaseApp\|google_app_id"`; build không có Firebase → `BLOCKED` |
| Có FA, không có event custom | Collection bị tắt (consent, `firebase_analytics_collection_enabled=false`) hoặc game bắn qua SDK khác (AppsFlyer, Adjust…) |
| Game MCP báo có event, logcat không | Wrapper tracking chưa gọi Firebase hoặc gọi sai instance → `FAILED` |
| Game MCP không trả lời | Game còn ở foreground; URL/port còn đúng; qua `adb forward` thì kiểm tra `adb forward --list` và chạy lại sau khi cắm lại cáp |
| Trang Firebase đòi đăng nhập | Dừng, nhờ QC đăng nhập lại; không tự nhập mật khẩu. Case đang chờ → `IN-TEST` |
| Log bị cắt khi chơi lâu | `adb logcat -G 16M`, chia case ngắn hơn |