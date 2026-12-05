---
name: device-test-runner
description: Chạy checklist test (test case) của một app Android trên thiết bị thật qua mobile MCP + adb, chụp evidence và ghi kết quả vào thư mục ~/QA/runs để công cụ khác đồng bộ lên Google Sheet và log bug Jira. Dùng khi người dùng nói "chạy test", "run checklist", "chạy round", "test run <RUN_ID>", hoặc muốn test lại một số case trên điện thoại.
---

# Device Test Runner (Claude Code)

Skill này là **nửa "chạy test"** của bộ QA. Nửa còn lại (một skill/công cụ đồng bộ riêng, gọi tắt là "bên đồng bộ") chuẩn bị danh sách case, đẩy kết quả lên Google Sheet và log bug Jira.
Hai bên chỉ trao đổi qua thư mục `~/QA/runs/<RUN_ID>/`. Skill này **không** sửa Google Sheet và **không** tạo bug Jira.

## Nguyên tắc

1. **Không bịa kết quả.** Chỉ ghi `PASSED`/`FAILED` khi đã thực sự thao tác và quan sát trên thiết bị, có ít nhất một screenshot làm bằng chứng. Không chắc thì ghi `BLOCKED` hoặc `NOT TEST` kèm lý do.
2. **So với Expected Result trong checklist, không so với cảm nhận.** Expected mơ hồ ("theo design", "theo quy tắc đã chốt") mà không quan sát được chuẩn để so → ghi `NOT TEST` với note `NEED-SPEC: ...`.
3. **Ghi ngay sau mỗi case** (append vào `results.jsonl`) để run bị ngắt vẫn resume được.
4. **Không cài/gỡ app, không xoá data app** (`pm clear`, `uninstall`) nếu người dùng chưa đồng ý trong phiên này, vì làm mất trạng thái tài khoản test.
5. Không nhập mật khẩu/tài khoản thật. Không mua IAP thật.

## Bước 0: Kiểm tra môi trường

```bash
adb devices -l                       # phải có đúng 1 device ở trạng thái "device"
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell dumpsys window | grep -E "mCurrentFocus|mFocusedApp"   # lấy package đang mở
```

- Kiểm tra tool mobile MCP (list elements, tap, swipe, screenshot) đã có. Thiếu thì báo người dùng, chỉ dùng adb (`adb exec-out screencap -p > x.png`, `adb shell input tap x y`).
- Lưu package name và version: `adb shell dumpsys package <pkg> | grep -E "versionName|versionCode"`.
- Nhiều device: hỏi người dùng chọn serial, dùng `adb -s <serial>` cho mọi lệnh.

## Bước 1: Mở run

Thư mục run do bên đồng bộ tạo: `~/QA/runs/<RUN_ID>/`, gồm:

| File | Ai ghi | Nội dung |
|---|---|---|
| `run.json` | bên đồng bộ tạo, Claude Code bổ sung | Metadata run |
| `cases.csv` | bên đồng bộ | Danh sách case cần chạy (export từ Sheet) |
| `results.jsonl` | Claude Code | Mỗi dòng một kết quả case |
| `evidence/` | Claude Code | Screenshot / screenrecord / logcat |
| `STATUS` | Claude Code | `IN-PROGRESS` hoặc `DONE` |

- Người dùng không nêu RUN_ID: lấy thư mục mới nhất trong `~/QA/runs/` có `STATUS` khác `DONE`, rồi hỏi lại để xác nhận.
- Chưa có `cases.csv`: báo người dùng sang bên đồng bộ chạy bước "chuẩn bị run". Nếu người dùng muốn chạy ngay, cho phép họ chỉ định ID case trực tiếp, tạo `run.json` tối thiểu và ghi `"source": "manual"`.
- Ghi bổ sung vào `run.json` (giữ nguyên các field bên đồng bộ đã ghi):

```json
{
  "device": {"serial": "...", "model": "...", "android": "14"},
  "app": {"package": "...", "versionName": "...", "versionCode": "..."},
  "runner": "claude-code",
  "started_at": "2026-11-27T15:00:00+07:00"
}
```

- Ghi `IN-PROGRESS` vào `STATUS`.
- **Resume:** đọc `results.jsonl`, bỏ qua các ID đã có kết quả cuối (`PASSED`, `FAILED`, `N/A`), trừ khi người dùng yêu cầu chạy lại.

`cases.csv` có các cột: `row,id,feature,section,description,expected,platform`. `row` là số dòng trên Sheet; giữ nguyên, không sửa.

## Bước 2: Phân loại case trước khi chạy

Đọc toàn bộ `cases.csv`, chia ba nhóm, báo người dùng số lượng từng nhóm trước khi chạy:

- **AUTO**: làm được bằng mobile MCP + adb (UI flow, navigation, background/foreground, force close, relaunch, tắt/bật mạng, xoay màn hình, volume, Back, khoá màn hình…).
- **ASSIST**: cần người làm một thao tác vật lý, phần còn lại tự động (cắm/rút tai nghe, cuộc gọi đến, Bluetooth, máy khác…). Hỏi người dùng muốn làm cùng hay bỏ qua. Nếu làm cùng: dừng đúng bước, in hướng dẫn ngắn, chờ người dùng gõ "ok" rồi tiếp tục quan sát.
- **SKIP**: không làm được trên phiên này (iOS-only, cần build cũ để upgrade, cần memory pressure thật, cần config remote chưa có…). Ghi `NOT TEST` với note `MANUAL: <lý do>`.

Case cần cài mới / xoá data (ví dụ "cài mới và launch"): hỏi người dùng một lần cho cả run có cho phép `pm clear <pkg>` không. Không được phép → xếp vào ASSIST hoặc SKIP.

## Bước 3: Chạy từng case

Với mỗi case:

1. Đưa app về trạng thái đầu phù hợp (thường là Home). Ghi lại các bước đã làm thật sự, dùng để viết "Steps to reproduce" nếu fail.
2. Thực hiện test description. Chụp screenshot ở các điểm quyết định, đặt tên `evidence/<ID>_<nn>_<mô-tả-ngắn>.png`.
3. Với case có hiện tượng thoáng qua (nhấp nháy, trắng màn, giật, sync âm thanh/hình): quay `adb shell screenrecord --time-limit 20 /sdcard/<ID>.mp4` rồi `adb pull`.
4. Crash / ANR / freeze: lưu `adb logcat -d -b crash,main -t 2000 > evidence/<ID>_logcat.txt` và `adb shell dumpsys activity processes | grep <pkg>`.
5. So với Expected Result, kết luận theo bảng:

| Result | Khi nào |
|---|---|
| `PASSED` | Quan sát được đầy đủ và khớp Expected |
| `FAILED` | Quan sát được và lệch Expected (có evidence) |
| `BLOCKED` | Không thực hiện được vì lỗi khác chặn đường (ghi ID/bug chặn) |
| `NOT TEST` | Không chạy (SKIP, người dùng bỏ qua, thiếu spec) |
| `N/A` | Case không áp dụng cho build/nền tảng này (ví dụ Expected ghi "nếu ngoài scope ghi N/A" và tính năng không có trong build) |

Giới hạn nhận định bằng mắt: audio, độ trễ âm thanh và sync nhạc không nghe được qua screenshot. Các case `[AUDIO]` → ASSIST (hỏi người dùng nghe và trả lời) hoặc `NOT TEST` với note `MANUAL: cần nghe`.

6. Append một dòng vào `results.jsonl`:

```json
{"id":"CASE-05","row":7,"result":"FAILED","actual":"Sau khi quay lại từ background ở Loading, màn hình trắng ~3s rồi về Splash","steps":["Force stop app","Mở app","Khi thanh Loading ~50%, nhấn Home","Chờ 5s, mở lại app từ Recents"],"note":"Tái hiện 2/3 lần","evidence":["evidence/CASE-05_01_white.png","evidence/CASE-05_rec.mp4"],"category":"AUTO","repro_rate":"2/3","executed_at":"2026-11-27T15:12:03+07:00"}
```

Field bắt buộc: `id`, `row`, `result`, `executed_at`. `actual` + `steps` + `evidence` bắt buộc với `FAILED`. `note` bắt buộc với `BLOCKED`/`NOT TEST`/`N/A`.

7. Case `FAILED`: thử tái hiện thêm tối đa 2 lần, ghi `repro_rate`. Nếu lỗi làm hỏng trạng thái app, khôi phục (force stop + mở lại) trước case kế tiếp.

## Công thức adb hay dùng

```bash
PKG=<package>
adb shell am force-stop $PKG                              # force close
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1   # launch
adb shell input keyevent KEYCODE_HOME                     # background
adb shell input keyevent KEYCODE_APP_SWITCH               # recents
adb shell input keyevent KEYCODE_BACK                     # Back hệ thống
adb shell input keyevent KEYCODE_POWER                    # khoá/mở màn hình
adb shell input keyevent KEYCODE_VOLUME_UP / _DOWN / _MUTE
adb shell svc wifi disable|enable; adb shell svc data disable|enable   # offline/online
adb shell cmd connectivity airplane-mode enable|disable
adb shell settings put system accelerometer_rotation 0; adb shell settings put system user_rotation 1   # xoay
adb shell cmd uimode night yes|no                         # dark/light theme
adb shell am start-activity -W -n $PKG/<activity>         # đo cold start (TotalTime)
adb shell dumpsys gfxinfo $PKG                            # jank
adb shell dumpsys meminfo $PKG
```

Sau khi đổi rotation, mạng, theme: **luôn trả lại như cũ** khi xong case.

## Bước 4: Kết thúc run

1. Ghi `DONE` vào `STATUS`, thêm `finished_at` và thống kê vào `run.json`:
   `"summary": {"PASSED": n, "FAILED": n, "BLOCKED": n, "NOT TEST": n, "N/A": n}`.
2. Báo người dùng: thống kê, danh sách `FAILED` (ID + một dòng mô tả), danh sách case cần làm tay.
3. Nhắc bước tiếp theo: chạy bước đồng bộ bên phía công cụ kia (ví dụ nói "sync run <RUN_ID>") để điền Sheet và log bug.

Người dùng dừng giữa chừng: giữ `STATUS = IN-PROGRESS`, báo đã chạy đến đâu.
