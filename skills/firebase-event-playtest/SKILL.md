---
name: "firebase-event-playtest"
description: "Playtest và kiểm tra Firebase Analytics event tracking của game Android trên máy thật bằng Claude Code: điều khiển game qua MCP/GM tool, review spec event, kiểm chứng 3 lớp (game, logcat, Firebase DebugView; hoặc chế độ chỉ logcat khi QC chọn), chấm và điền kết quả cho từng event, từng param và từng giá trị enum vào file checklist event. Dùng khi nói \"test tracking\", \"check event firebase\", \"verify event\", \"playtest tracking\"."
---

# Firebase Event Playtest (Claude Code)

Chạy trong Claude Code trên máy có adb. Người dùng (QC) chuẩn bị môi trường và cung cấp: MCP URL của game/GM tool, file spec + checklist event (Google Sheet hoặc xlsx, nhiều sheet, mỗi sheet một loại event), trang Firebase của game. Claude review spec, chạy test và **tự điền kết quả vào file checklist**. **Không log bug, không soạn bug draft**: kết quả trên Google Sheet checklist (Result + Ghi chú + Evidence của từng event/param) là sản phẩm giao trực tiếp cho dev, nên ghi chú phải tự đủ nghĩa để dev đọc và sửa mà không cần ticket (expected theo spec, actual đã thấy, số lần, giờ, flow/thao tác tái hiện).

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
| Chưa check được do giới hạn thao tác (bot không chơi/trigger được, chưa đọc hết param trên DebugView, hết thời gian round) | `IN-TEST`, note `ROUND SAU: <lý do>` (QC tự test hoặc Claude chạy lại); vẫn lưu evidence đã có |
| Không chạy (cần làm tay, spec chưa rõ) | `NOT TEST` + `MANUAL:` / `NEED-SPEC:` |
| Event không có trong build này theo xác nhận của QC | `N/A` |
| Có bắn, đủ param nhưng giá trị đáng ngờ chưa có trong spec (luôn cố định, nghĩa không rõ, giá trị mặc định do môi trường lỗi, thiếu ở 1 lần lẻ) | `WARNING` + lý do (`NEED-SPEC:` nếu cần GD trả lời) |

### Chế độ evidence: DebugView (mặc định) hoặc chỉ logcat

Hỏi QC ở Bước 0 và lưu `run.json` → `"evidence_mode": "debugview" | "logcat"`.

- **debugview**: theo đúng bảng trên, PASS cần thấy event trên DebugView.
- **logcat** (QC quyết định không dùng DebugView): logcat là evidence chính. Event có trong logcat, đúng tên, đủ param, đúng giá trị và đúng trigger → `PASSED`, note ghi `logcat <giờ> xN`. Bỏ qua bước DebugView, không dùng `CHỜ DEBUGVIEW`. Ảnh/video theo lựa chọn của QC; mặc định round TRK-26120501: **chỉ chụp ảnh cho case FAILED**, ô Evidence của dòng event gắn link file log/ảnh, ô Evidence của dòng param để trống.

## Phạm vi kiểm tra

Mỗi event chỉ cần chứng minh 3 điều: **(1) event có bắn** (đúng số lần), **(2) đủ param, đúng giá trị theo spec**, **(3) trigger đúng điều kiện** (bắn đúng lúc, không bắn sai lúc). Không đánh giá hiệu năng (FPS, độ trễ, bộ nhớ); quay màn hình hay bật log làm game chậm đi không ảnh hưởng kết quả.

## Nguyên tắc

1. **Expected từ spec, không đoán.** Spec mơ hồ → `NEED-SPEC`. Không lấy log đang test hay code làm chuẩn.
2. **Trigger bằng đường của người chơi.** GM tool chỉ dùng để *dựng trạng thái* (cho tiền, mở level, bỏ tutorial). Hành động bắn event thực hiện qua UI thật bằng tool thao tác của MCP (tap/click theo UI) hoặc mobile MCP/adb, vì gọi thẳng hàm game (ví dụ `win_level`) có thể đi vòng qua đoạn code gọi tracking. Bắt buộc trigger bằng lệnh GM (bot không chơi nổi) thì ghi `TRIGGER: GM <tool>` vào note.
3. **Mỗi case một lần capture riêng**, cách case trước ít nhất 10 giây để tách được trên DebugView. Ở chế độ logcat có thể capture **theo flow** (một log dài cho cả boot/FTUE, một log cho chuỗi gameplay...) rồi gộp bằng `scripts/parse_fa.py`; ghi mốc giờ từng hành động để tách case khi đọc log.
4. **Chỉ ghi vào cột kết quả đã được QC xác nhận.** Không sửa nội dung spec, không thêm/xoá dòng trong file của QC nếu chưa được đồng ý.
5. Không dùng tool GM có tính phá huỷ (reset save, xoá account), không `pm clear`/cài lại, không mua IAP thật nếu QC chưa cho phép trong phiên.
6. Không tự thay đổi môi trường QC đã chuẩn bị (debug mode, tài khoản, build). Thiếu gì thì báo.
7. **Chỉ chạm vào game qua tool MCP của game (GM tool) và mobile MCP/adb** để tap, chụp màn hình, đọc logcat. Không gọi game bằng curl, Python hay script khác, kể cả khi biết URL/port của MCP.
8. **Mọi dòng param và dòng giá trị enum đều phải có kết quả + ghi chú**, không chỉ dòng event (xem Bước 5 → "Kết quả theo param").
9. Được phép mở popup IAP để bắn event rồi huỷ; không bấm mua.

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
| Trình duyệt (chỉ chế độ `debugview`) | Có tool trình duyệt trong phiên (Claude in Chrome qua `claude --chrome`, hoặc Playwright / Chrome DevTools MCP). Mở được trang Firebase QC đưa, đã đăng nhập, vào được DebugView và **thấy thiết bị test** trong ô chọn device |
| Project khớp (chỉ chế độ `debugview`) | Trang Firebase đúng project của build: mở/đóng app 1 lần, DebugView phải hiện `session_start`/`screen_view` trong ~1 phút |
| File checklist | Đọc được; ghi được (Google Sheet: có tool Google Sheets trong phiên; xlsx: file không đang mở trong Excel) |
| Drive evidence | QC đưa link thư mục Google Drive chứa evidence. Có tool Google Drive trong phiên (`create_file`, `search_files`, `get_file_metadata`). Lấy folder ID từ link (`.../folders/<ID>`), gọi `get_file_metadata` để chắc thư mục tồn tại và `canAddChildren`/`canEdit` = true. QC chưa đưa link → hỏi ở bước này; không tự tạo thư mục ở chỗ khác |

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

Thư mục `~/QA/runs/<RUN_ID>/` (chạy thử trên game khác: `TRIAL-<yymmddnn>`), gồm `evidence/`, `run.json` (device, app, `"type": "tracking"`, firebase_url, checklist, game_mcp, `drive_root_id`, `drive_folders` {sheet/case → folder ID}, `drive_files` {tên file → file ID}, started_at), `results.jsonl`, `STATUS = IN-PROGRESS`. Resume: bỏ qua case đã có kết quả cuối trong `results.jsonl`.

Đọc **tất cả sheet** của file QC đưa. Với mỗi sheet, xác định cột: tên event, param, value type, param value, logic trigger, và cột kết quả (Result/Status, Actual, Note – theo đúng tên trong file). Ghi nhận cách file tổ chức (mỗi dòng = 1 event hay 1 param; ô event gộp nhiều dòng) và bộ giá trị kết quả file đang dùng (dropdown/data validation, ví dụ `Pass/Fail` hay `PASSED/FAILED`).

Chưa có cột kết quả → đề xuất thêm bên phải: `RESULT <RUN_ID>`, `ACTUAL <RUN_ID>`, `NOTE <RUN_ID>`. Ngoài cột kết quả, mỗi tab luôn có thêm `GHI CHÚ <round>` và `Evidence` (xem Bước 5).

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
4. **Trigger qua UI**. Chụp màn hình game ở các điểm quyết định (trước khi bấm trigger, ngay sau trigger, màn kết quả) theo mục **Evidence ảnh** bên dưới. Bắt buộc cả khi case PASS.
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
   - Chụp ảnh DebugView theo mục **Evidence ảnh** bên dưới (dòng thời gian + bảng param), cho cả PASS lẫn FAIL.
   - DebugView chỉ giữ khoảng 30 phút gần nhất: xác nhận ngay sau mỗi case, hoặc theo lô nhỏ trong vòng 15 phút.
   - Event có thể lên DebugView **trễ tới ~5 phút**: chưa thấy thì chờ và tải lại trang trước khi kết luận thiếu.
9. **Kết luận** theo bảng ở đầu skill. `FAILED`: chạy lại tối đa 2 lần (`_fa_2.log`, `_fa_3.log`), ghi `repro_rate`.
10. **Ghi `results.jsonl`** ngay:

```json
{"id":"GP-level_end-01","sheet":"Gameplay","rows":[9,10,11],"event":"level_end","result":"FAILED","actual":"DebugView: level_end.score=1200; state.score=1350","param_results":{"result":"PASSED","score":"FAILED","duration":"PASSED"},"steps":["set_currency gem=100 (GM)","Vào level 3 qua UI","Chơi tới khi thắng"],"note":"","evidence":["evidence/GP-level_end-01_fa.log","evidence/GP-level_end-01_debugview.png","evidence/GP-level_end-01_state_after.json"],"debugview":"15:12:07 x1","category":"AUTO","repro_rate":"3/3","executed_at":"2026-12-04T15:12:03+07:00"}
```

### Evidence ảnh (bắt buộc cho mọi case PASS, FAIL và IN-TEST có dữ liệu)

Chế độ `logcat`: làm theo lựa chọn của QC (mặc định chỉ chụp cho case FAILED); bỏ phần ảnh DebugView.

Mục đích: QC dùng ảnh/video để report và để dev đối chiếu. Mỗi case có tối thiểu **1 video game + 1 ảnh game (màn có giá trị cần đối chiếu) + 1 ảnh DebugView tổng quan + 1 ảnh mỗi param được đối chiếu**. Case FAIL thêm ảnh của param sai (giá trị thật) và ảnh game cho thấy giá trị đúng.

**Video game** (bắt đầu trước khi trigger, dừng khi tới màn kết quả của case):

```bash
adb shell date +%H:%M:%S > evidence/${ID}_video_t0.txt       # giờ bắt đầu, để khớp với giờ DebugView
adb shell screenrecord --bit-rate 4000000 /sdcard/${ID}.mp4 &  # tối đa 180 giây/file; case dài thì quay nhiều đoạn _part2, _part3
REC=$!
# ... trigger case ...
kill -INT $REC; sleep 2; adb pull /sdcard/${ID}.mp4 evidence/${ID}_game.mp4; adb shell rm /sdcard/${ID}.mp4
```

Hoặc dùng `mobile_start_screen_recording` / `mobile_stop_screen_recording` của mobile MCP. Claude không xem được nội dung video, nên kết luận PASS/FAIL vẫn dựa vào ảnh; video là evidence thao tác cho QC/dev.

**Đặt tên** (trong `evidence/`): `<ID>_<nn>_<loại>_<mô-tả>.<png|jpg>`, `nn` tăng dần theo thứ tự chụp, `loại` = `game` | `dv` (DebugView). Ví dụ: `FTUE-fn_tutorial_song_click-01_01_game_chon-bai.png`, `..._02_dv_stream.jpg`, `..._03_dv_param-song_id.jpg`.

**Ảnh game** (màn hình điện thoại):

```bash
adb exec-out screencap -p > evidence/${ID}_${NN}_game_<mô-tả>.png
```

Hoặc `mobile_take_screenshot` của mobile MCP: ảnh được lưu trong thư mục `tool-results` của phiên (đường dẫn in ở dòng `source:`), copy file đó vào `evidence/` với tên đúng quy ước.

**Ảnh DebugView** (trình duyệt):

1. Đặt viewport cao để thấy toàn bộ dòng thời gian, không cần cuộn: `resize_window` 1300x2800 (desktop app tự xoá kích thước khi hết lượt, đặt lại mỗi lượt). Trang DebugView nằm trong iframe khác origin: `find`/`read_page`/`get_page_text` không đọc được, chỉ dùng screenshot.
2. Chọn lại đúng thiết bị ở ô **Debug Device** sau mỗi lần tải trang (ô này tự quay về máy mặc định).
3. Ảnh **stream**: chụp dòng thời gian có event của case (thấy tên event + giờ + số lần).
4. Ảnh **param**: bấm vào icon event trên dòng thời gian → bảng Parameters mở bên cạnh. Bảng chỉ mở **1 param mỗi lần** (accordion): bấm từng param, chụp ảnh sau mỗi lần bấm. Luôn chụp ảnh mới trước khi bấm tiếp (toạ độ đổi khi một param mở ra).
5. Ảnh screenshot của tool trình duyệt được lưu trong `tool-results` (dòng `source:`): copy vào `evidence/` với tên đúng quy ước. Không dùng ảnh `zoom` làm evidence (độ phân giải thấp); dùng ảnh `screenshot` đầy đủ.

**Gắn evidence vào kết quả**:

- `results.jsonl`: mảng `evidence` liệt kê đủ đường dẫn ảnh của case.
- Ô Note/Actual trên checklist: thêm `evidence: <ID>_*`.
- Sau mỗi lô case, cập nhật `evidence/INDEX.md`: bảng `case | event | result | file | link Drive của file | ghi chú` (mỗi file một dòng).

### Upload evidence lên Google Drive (bắt buộc khi QC đã đưa link Drive)

QC đưa link thư mục Drive ở Bước 0 = đã đồng ý upload evidence của run vào thư mục đó. Chỉ upload vào đúng thư mục này, không đổi quyền chia sẻ (thư mục con kế thừa quyền của thư mục QC đưa), không xoá/ghi đè file có sẵn.

1. **Cấu trúc thư mục** (tạo bằng `create_file`: `title` = tên thư mục, `contentMimeType` = `application/vnd.google-apps.folder`, không kèm nội dung, `parentId` = ID thư mục cha):
   ```
   <thư mục QC đưa>/
     <RUN_ID>/                 # ví dụ TRK-26120401
       <Sheet>/                # FTUE, Gameplay, Coreloop...
         <CASE_ID>/            # ví dụ CL-song_case_open-01 — toàn bộ ảnh/video/log của case
       _run/                   # ảnh stream/Top events dùng chung, INDEX.md, gallery HTML
   ```
   Trước khi tạo, `search_files` với `parentId = '<cha>' and title = '<tên>' and mimeType = 'application/vnd.google-apps.folder'` để dùng lại thư mục đã có (resume, chạy lại case). Lưu folder ID vào `run.json` mục `drive_folders`.
2. **Upload file** (từng file một, kể cả video): `create_file` với `title` = tên file, `parentId` = thư mục case, `contentMimeType` = `image/png` | `image/jpeg` | `video/mp4` | `text/plain` | `application/json`, `disableConversionToGoogleType: true`, và `base64Content` là **file reference** `sha256:<64 hex lowercase>:<đường dẫn tuyệt đối>` (tính bằng `shasum -a 256 <file>`), không tự gõ base64. File trùng tên đã có trong thư mục → không upload lại, dùng ID của file có sẵn. Lấy `id` trả về của **từng file**, lưu vào `run.json` mục `drive_files` {tên file → file ID}.
3. **Thời điểm**: upload ngay sau khi chốt kết quả mỗi case (hoặc theo lô mỗi sheet), trước khi ghi cột Evidence. Upload lỗi → thử lại 1 lần; vẫn lỗi thì ghi vào ô Evidence đường dẫn local + `UPLOAD LỖI`, báo QC cuối round.
   - **File reference chỉ nhận file nằm trong thư mục làm việc của phiên** (cwd). Evidence ở `~/QA/runs/...` → copy sang một thư mục con trong cwd (vd `evidence_view/<RUN_ID>/`) rồi mới upload.
   - **Connector giới hạn ~10 MB/file.** Video lớn hơn → cắt bằng ffmpeg thành đoạn 60 giây, 540p, không tiếng: `ffmpeg -i in.mp4 -an -vf scale=-2:540 -c:v libx264 -b:v 850k -f segment -segment_time 60 -reset_timestamps 1 <tên>_%d.mp4` (kiểm tra mỗi đoạn ≤ 10 MB, chưa đạt thì giảm bitrate). Upload các đoạn; bản gốc giữ local. Map đoạn → event theo mốc thời gian (giờ bắt đầu quay + offset đoạn so với giờ event trên DebugView), mỗi dòng chỉ gắn đúng đoạn chứa event đó.
   - Thư mục Drive theo sheet (`<RUN_ID>/<Sheet>/`) là đủ, không bắt buộc thư mục con theo case; tên file giữ tiền tố case ID để không trùng.
4. **Link: mỗi file một link riêng**, dạng `https://drive.google.com/file/d/<fileId>/view`. **Không gắn link thư mục vào checklist.** Ghi vào `results.jsonl` trường `drive_files`: `[{"file": "<tên>", "url": "<link>"}]`.
5. Cuối round upload thêm `INDEX.md` và trang gallery HTML (nếu có) vào `_run/`, gửi QC link thư mục `<RUN_ID>`.

## Bước 5: Điền kết quả vào file checklist

### Kết quả theo param (bắt buộc, làm sau khi đã có kết quả event)

Đọc `references/per-param-results.md` và dùng các script trong `scripts/`:

1. Export checklist ra xlsx (Drive `download_file_content`, `exportMimeType` xlsx) vào scratchpad, **chỉ để đọc**.
2. `audit_checklist.py`: tìm kết quả event bị ghi lệch xuống dòng param (vd dòng `song_name` ngay dưới event) và ô nằm ngoài bảng. Cho QC xem đề xuất `moves`, ô ngoài bảng thì đọc note để xác định dòng đích.
3. `parse_fa.py`: gộp mọi file `*_fa.log` của round thành `events.json`.
4. `eval_params.py`: chấm tự động từng dòng param/enum (event chưa bắn → theo kết quả event; `Bỏ` + không gửi → PASSED; thiếu param → FAILED; enum chưa gặp → IN-TEST `ROUND SAU`; enum của param không gửi → FAILED).
5. Claude tự rà phần ngữ nghĩa (giá trị so với game, mâu thuẫn giữa các event, hoa/thường, giá trị cố định/không rõ nghĩa) và ghi vào `overrides.json`, chạy lại.
6. `build_requests.py` → ghi `req_move.json` trước (copyPaste giữ link evidence, xoá ô nguồn), rồi từng `paste_<tab>_<k>.json` (pasteData, mỗi lần < ~18 KB) bằng `update_spreadsheet`.
7. Đọc lại từng tab; dòng event phải `FAILED` nếu có param `FAILED`; báo bảng số lượng theo tab và các param FAILED/WARNING.

### Ghi cột kết quả, ghi chú, evidence

Ghi đúng các cột trong `checklist_map`, đúng bộ giá trị file đang dùng (map `PASSED` → `Pass`… nếu file dùng kiểu khác).

**Cột Ghi chú (bắt buộc)**: ngay bên phải cột kết quả của round, thêm cột `GHI CHÚ <round>` (ví dụ `GHI CHÚ 261204`) ở mọi tab có cột kết quả, nếu chưa có: tiêu đề cùng định dạng với tiêu đề cột kết quả, bật xuống dòng, rộng ~340px. Kiểm tra cột đó trống trước khi thêm. Mỗi ô kết quả có ghi chú tương ứng:

- Dòng event: `PASS:` / `FAIL:` / `ROUND SAU:` / `CHỜ DEBUGVIEW:` / `BLOCKED:` / `NEED-SPEC:` + giờ lên DebugView, số lần, trigger đã làm, `Evidence: <file>`.
- Dòng param: giá trị thật đã thấy và so với spec, ví dụ `PASS: step_order=3, đúng spec`, `FAIL: score=1200, game=1350`, `ROUND SAU: chưa đọc giá trị param`.
- Sau khi ghi, đọc lại vài dòng (đầu, giữa, cuối mỗi event) để chắc ghi chú khớp đúng event/param, vì số dòng param mỗi event khác nhau.

**Cột Evidence (bắt buộc)**: Claude tự thêm cột tiêu đề `Evidence` ngay bên phải cột `GHI CHÚ <round>` ở mọi tab có cột kết quả, nếu chưa có (cùng định dạng tiêu đề, rộng ~260px). Kiểm tra cột đó trống trước khi thêm; cột đã có dữ liệu của round khác → thêm `Evidence <round>` thay vì ghi đè. Lưu cột vào `checklist_map`.

- Sau khi upload Drive xong, mỗi dòng `PASSED`/`FAILED` gắn **link từng file ảnh/video tương ứng với chính dòng đó**, không gắn link thư mục:
  | Dòng | File gắn link |
  |---|---|
  | Dòng event | ảnh DebugView dòng thời gian/panel param (`_dv_stream`, `_dv_panel`), ảnh game lúc trigger (`_game_*`), video của case (`*.mp4`) nếu có |
  | Dòng param | ảnh giá trị của đúng param đó: `<ID>_<nn>_dv_param-<tên param>.<png/jpg>` |
  | Dòng giá trị enum (cùng param, khác value) | ảnh `dv_param-<tên param>` của lần thấy giá trị đó; giá trị chưa gặp → không gắn |
  | FAILED vì thiếu param | ảnh panel param của event (chứng minh không có param) |
- Một ô có nhiều file: mỗi file một dòng trong ô, hiển thị tên file và gắn link riêng cho từng dòng bằng rich text (`update_spreadsheet` → `updateCells` với `textFormatRuns`, mỗi run có `format.link.uri` = link file và `startIndex` = vị trí đầu dòng). Ô chỉ một file: ghi `=HYPERLINK("<link>","<tên file>")`.
- Dòng `IN-TEST` có evidence một phần (ví dụ đã chụp nhưng chưa đọc hết param) → gắn link file đã có; `IN-TEST` chưa bắn, `NOT TEST`, `N/A` → để trống.
- Upload lỗi → `UPLOAD LỖI: <đường dẫn local>`.
- Ghi xong đọc lại cột Evidence cùng cột Event/Param/Result để chắc tên file trong ô khớp đúng event/param của dòng.
- Ghi nhiều dòng một lần (`updateCells` với `start` + `rows`): số phần tử `rows` phải đúng bằng số dòng của đoạn, kể cả dòng trống. Sau khi ghi, đọc lại cả đoạn `T:V` và so: dòng `IN-TEST` chưa bắn phải trống ở cột Evidence, dòng `PASSED` phải có link. Thấy lệch 1 dòng thì ghi lại cả đoạn (và khôi phục ô của event kế tiếp nếu bị ghi đè) từ bản map dòng → file, không sửa từng ô.

- File mỗi dòng = 1 param: ghi kết quả **từng param** (`param_results`), để dev thấy param nào sai. Dòng event (nếu có) = `FAILED` nếu bất kỳ param nào fail.
- Nhiều case cùng một dòng: dòng đó `PASSED` khi mọi case PASS; có case FAIL thì `FAILED`, ghi ID case fail vào note.
- Ô Ghi chú ngắn gọn, ví dụ `FAIL: score=1200, game=1350 | DebugView 15:12:07 | Evidence: GP-level_end-01_*`. Ô `PASSED` cũng phải có lý do pass; ô `IN-TEST`/`NOT TEST`/`BLOCKED`/`N/A` luôn có lý do.
- **Google Sheet**: dùng tool Google Sheets của phiên, ghi sau mỗi case, chỉ range cột kết quả. Không có tool ghi → xuất `results_<RUN_ID>.xlsx` cùng cấu trúc cột để QC dán, và báo QC.
- **xlsx**: trước lần ghi đầu, sao lưu `<tên>.bak-<RUN_ID>.xlsx`. Ghi bằng openpyxl (`load_workbook`, không `data_only`), chỉ đổi ô trong cột kết quả, ghi sau mỗi sheet và khi dừng giữa chừng; nhắc QC đóng file trong Excel. Mở lại file sau khi ghi để kiểm tra ô đã đúng và các sheet khác không đổi.

## Bước 6: Kết thúc

1. `STATUS = DONE`, `finished_at` và `summary` vào `run.json`.
2. Báo QC: thống kê theo từng sheet; bảng FAILED (event, param, expected, actual, ảnh evidence); bảng PASSED kèm ảnh evidence; danh sách `IN-TEST` (chờ DebugView / `ROUND SAU`) kèm lý do; câu hỏi `NEED-SPEC`; event `EXTRA`. Link Drive thư mục `<RUN_ID>` (chỉ để duyệt chung) và link từng file evidence của case PASSED/FAILED; danh sách file `UPLOAD LỖI` nếu có. Đường dẫn tới `evidence/INDEX.md`.
3. Không soạn `bugs_draft.md`, không log bug Jira. Rà lại các ô `FAILED`/`WARNING` trên sheet: note phải có expected, actual, số lần/giờ, cách tái hiện, để dev dùng trực tiếp. Gửi QC link checklist kèm danh sách dòng FAILED/WARNING theo tab.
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
| DebugView trống / chỉ thấy event lạ dù logcat báo `Network upload successful` | Ô chọn thiết bị đang để máy khác hoặc trống (`Debug Device 0`). Sau mỗi lần tải lại trang phải chọn lại đúng thiết bị test (ví dụ Samsung SM-G996B) trước khi đọc |
| Muốn xem chi tiết FA trong logcat | `adb shell setprop log.tag.FA VERBOSE` và `log.tag.FA-SVC VERBOSE` chỉ có hiệu lực sau khi tắt hẳn rồi mở lại app. Event có `_dbg` + `Network upload successful with code 204` = đã lên server; `gmp_app_id` phải khớp project. Cuối round hỏi QC có trả props về không |
| GM control có dấu cách không nhận | Đặt tên trong ngoặc kép: `get "Auto Play"`, `set "Auto Play" false`. Kiểm tra Auto Play đã tắt trước case cần chết/fail (Auto Play bật thì game luôn PERFECT) |
| GM giới hạn (ví dụ `Max Revives Per Song`) không tác dụng | Không cố ép bằng đường khác; ghi `IN-TEST` + `ROUND SAU:` kèm lý do, hỏi QC/GD config thật |
| Tooltip/FTUE trên màn Result không bấm được qua remote | Giới hạn của remote, không phải game treo: tắt app rồi mở lại để thoát |
| Event chỉ tính khi chơi thật (ví dụ thống kê hit/miss) toàn 0 | Có thể do Auto Play; chạy lại bằng chơi tay trước khi kết luận `FAILED` |
| Trang Firebase đòi đăng nhập | Dừng, nhờ QC đăng nhập lại; không tự nhập mật khẩu. Case đang chờ → `IN-TEST` |
| Log bị cắt khi chơi lâu | `adb logcat -G 16M`, chia case ngắn hơn |
| Kết quả event nằm ở dòng param (thường là dòng param đầu/thứ 3 dưới event) | `audit_checklist.py` → dời bằng copyPaste PASTE_NORMAL để giữ link, rồi ghi kết quả param vào dòng cũ |
| `update_spreadsheet` lỗi hoặc request quá lớn để hiển thị | Dùng `pasteData` (tab-delimited, PASTE_VALUES) thay cho `updateCells` từng ô; tách mỗi lần < ~18 KB (`build_requests.py --max-bytes`) |
| Muốn xoá ô có link rich-text | `updateCells` với `rows: [{"values": [{}, {}, {}]}]`, `fields: "userEnteredValue,textFormatRuns"` |