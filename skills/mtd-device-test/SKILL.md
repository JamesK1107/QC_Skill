---
name: mtd-device-test
description: "Test một game/app Android trên thiết bị thật qua mobile MCP + adb: chạy checklist, smoke test, exploratory test, playtest như user thật, stress test. Dùng khi nói \"chạy test\", \"run checklist\", \"smoke test\", \"explore test\", \"playtest\", \"stress test\"."
---

# Device Test Runner (Claude Code)

Skill này là **nửa "chạy test"** của bộ QA. Nửa còn lại (Cowork hoặc công cụ đồng bộ của team) chuẩn bị danh sách case, đẩy kết quả lên Google Sheet và log bug Jira.
Hai bên chỉ trao đổi qua thư mục `~/QA/runs/<RUN_ID>/`. Skill này **không** sửa Google Sheet và **không** tạo bug Jira.

## Chọn chế độ

| Chế độ | Người dùng nói | Mục tiêu | Thời lượng mặc định |
|---|---|---|---|
| `checklist` | "chạy test run <ID>" | Chạy case trong `cases.csv` (Bước 0–4) | Hết danh sách |
| `smoke` | "smoke test build" | Build có đủ ổn để test tiếp không | ~15 phút |
| `explore` | "explore <khu vực>" | Tìm bug ngoài checklist | 30 phút mỗi charter |
| `smoke+explore` | "smoke rồi explore <khu vực>" | Smoke làm cửa kiểm tra, `BUILD OK` mới explore | 15 phút + 30 phút mỗi charter |
| `playtest` | "chơi như user thật" | Đi liền mạch theo hành vi người chơi, tìm lỗi và điểm khó chịu | 30 phút mỗi persona |
| `stress` | "stress test" | Tìm crash, ANR, treo, rò bộ nhớ | 15 phút |

Không rõ chế độ thì hỏi một câu. Mọi chế độ đều làm Bước 0 và tuân theo Nguyên tắc. Các chế độ ngoài `checklist` không cần `cases.csv`; xem mục "Chế độ playtest tự do".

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

Thư mục run do Cowork tạo: `~/QA/runs/<RUN_ID>/`, gồm:

| File | Ai ghi | Nội dung |
|---|---|---|
| `run.json` | Cowork tạo, Claude Code bổ sung | Metadata run |
| `cases.csv` | Cowork | Danh sách case cần chạy (export từ Sheet) |
| `results.jsonl` | Claude Code | Mỗi dòng một kết quả case |
| `evidence/` | Claude Code | Screenshot / screenrecord / logcat |
| `STATUS` | Claude Code | `IN-PROGRESS` hoặc `DONE` |

- Người dùng không nêu RUN_ID: lấy thư mục mới nhất trong `~/QA/runs/` có `STATUS` khác `DONE`, rồi hỏi lại để xác nhận.
- Chưa có `cases.csv`: báo người dùng sang Cowork chạy bước "chuẩn bị run". Nếu người dùng muốn chạy ngay, cho phép họ chỉ định ID case trực tiếp, tạo `run.json` tối thiểu và ghi `"source": "manual"`.
- Ghi bổ sung vào `run.json` (giữ nguyên các field Cowork đã ghi):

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

Case cần cài mới / xoá data (`LAU-01`, "cài mới và launch"…): hỏi người dùng một lần cho cả run có cho phép `pm clear <pkg>` không. Không được phép → xếp vào ASSIST hoặc SKIP.

## Bước 3: Chạy từng case

Với mỗi case:

1. Đưa app về trạng thái đầu phù hợp (thường là Home). Ghi lại các bước đã làm thật sự, dùng để viết "Steps to reproduce" nếu fail.
2. Thực hiện test description. Chụp screenshot ở các điểm quyết định, đặt tên `evidence/<ID>_<nn>_<mô-tả-ngắn>.png`.
3. Với case có hiện tượng thoáng qua (nhấp nháy, trắng màn, giật, sync tile-nhạc): quay `adb shell screenrecord --time-limit 20 /sdcard/<ID>.mp4` rồi `adb pull`.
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
{"id":"LAU-05","row":7,"result":"FAILED","actual":"Sau khi quay lại từ background ở Loading, màn hình trắng ~3s rồi về Splash","steps":["Force stop app","Mở app","Khi thanh Loading ~50%, nhấn Home","Chờ 5s, mở lại app từ Recents"],"note":"Tái hiện 2/3 lần","evidence":["evidence/LAU-05_01_white.png","evidence/LAU-05_rec.mp4"],"category":"AUTO","repro_rate":"2/3","executed_at":"2026-11-27T15:12:03+07:00"}
```

Field bắt buộc: `id`, `row`, `result`, `executed_at`. `actual` + `steps` + `evidence` bắt buộc với `FAILED`. `note` bắt buộc với `BLOCKED`/`NOT TEST`/`N/A`.

7. Case `FAILED`: thử tái hiện thêm tối đa 2 lần, ghi `repro_rate`. Nếu lỗi làm hỏng trạng thái app, khôi phục (force stop + mở lại) trước case kế tiếp.

## Chế độ playtest tự do

### Chuẩn bị

- RUN_ID: `SMK-<yymmddHHMM>`, `EXP-...`, `SMKEXP-...`, `PLAY-...`, `STR-...` trong `~/QA/runs/`.
- Liệt kê tool của game MCP (nếu đã nối): đọc state, GM tool, autoplay. Báo người dùng có và thiếu gì. Không đoán tên tool.
- Bật ghi log suốt phiên: `adb logcat -c`, rồi chạy nền `adb logcat -v time > evidence/session_logcat.txt`. Sau mỗi chặng tìm `FATAL EXCEPTION|ANR in|Fatal signal|NullReferenceException` và kiểm tra `adb shell pidof <pkg>`.
- Ghi `dumpsys meminfo <pkg>` lúc bắt đầu, giữa và cuối phiên.

### Chơi trong màn: Auto play GM

Game đã tích hợp Auto play GM. Vòng screenshot rồi tap của MCP quá chậm để bấm đúng nhịp, nên dùng Auto play khi cần chơi hết bài:

1. Tìm cách bật: trước hết trong danh sách tool của game MCP, sau đó trong menu GM trên màn hình. Không thấy thì hỏi người dùng một lần.
2. Ghi cách bật/tắt vào `session.md`; sau khi bật, xác nhận tile thật sự được bấm.
3. Cần luồng thua hoặc revive thì tắt Auto play và không chạm.
4. Tắt Auto play khi kết thúc phiên.

Khi Auto play đang bật, không kết luận về độ khó, độ nhạy cảm ứng hay cảm giác nhịp. Âm thanh và sync cần người nghe.

GM tool khác chỉ dùng để dựng trạng thái (gem, level, slot đầy); hành vi cần kiểm tra phải đi qua UI. Ghi lại mọi lần dùng GM.

### smoke

Chạy theo thứ tự, dừng và báo ngay nếu SMK-01..04 fail:

| ID | Thao tác | Expected | Auto play |
|---|---|---|---|
| SMK-01 | Mở app lạnh | Qua loading, không crash, không treo | – |
| SMK-02 | Máy mới: làm tutorial. Máy cũ: vào Home | Hoàn thành tutorial hoặc vào được Home | Bật nếu tutorial có màn chơi |
| SMK-03 | Chọn bài, chơi hết bài | Vào được màn, tile chạy, kết thúc bình thường | Bật |
| SMK-04 | Xem Result, về Home | Nhận đúng sao và AMA coin, về được Home | – |
| SMK-05 | Để thua, revive | Hiện popup revive, chơi tiếp được, có shield 5 giây | Tắt |
| SMK-06 | Mở Shop, Settings | Mở được, đóng được bằng nút và Back | – |
| SMK-07 | Background giữa bài, quay lại | Không crash/kẹt, chơi tiếp hoặc thoát được | Bật |
| SMK-08 | Force stop, mở lại | Giữ sao, medal, AMA coin | – |
| SMK-09 | Tắt mạng, mở app | Không crash, không kẹt loading | – |

Kết luận cuối: `BUILD OK` hoặc `BUILD REJECT` kèm case fail.

### explore

Mỗi phiên một charter: "Khám phá <khu vực> bằng <cách phá> để tìm <rủi ro>". Người dùng đã nêu khu vực thì chạy luôn; chưa nêu thì đề xuất 3 charter để chọn. Cách phá:

- Tap đúp, spam nút, tap hai nút cùng lúc.
- Back, Home, khoá màn hình lúc đang chuyển màn, nhận thưởng, mở quảng cáo.
- Tắt mạng giữa chừng rồi bật lại.
- Biên tài nguyên: 0 gem, vừa đủ, thiếu 1; slot case đầy; hết lượt revive.
- Mở popup này khi popup khác đang hiện.

### smoke+explore

1. Chạy trọn `smoke` trước, không trộn thao tác phá vào giữa.
2. `BUILD REJECT` thì dừng và báo.
3. `BUILD OK` thì force stop, mở lại rồi `explore`, ưu tiên chỗ smoke thấy đáng ngờ.
4. Một RUN_ID, một `session.md` gồm kết luận smoke và findings của explore.

### playtest

Đóng vai một persona, tự quyết bước tiếp theo từ những gì thấy trên màn hình:

- **Người mới:** làm theo hướng dẫn; ghi chỗ không biết bấm gì.
- **Chơi kém:** thua liên tục, revive, chơi lại.
- **Vội vàng:** skip mọi thứ, bấm trước khi animation xong.
- **Hay bị ngắt:** chuyển app, khoá máy, mất mạng giữa chừng.
- **Săn thưởng:** nhận mọi quà, tiêu gem, mở song case, xem rewarded ad.

Sau mỗi lượt chơi đối chiếu số trước và sau (gem, sao, AMA coin, medal, level).

### stress

- Lặp 30 lần: vào bài rồi thoát; background/foreground; mở/đóng Shop. Ghi meminfo mỗi 10 lần.
- `adb shell monkey -p <pkg> --throttle 300 --pct-syskeys 0 -v 3000` chỉ chạy khi người dùng đồng ý và xác nhận máy dùng tài khoản test không thể trả tiền thật, vì tap ngẫu nhiên có thể chạm nút mua. Lưu seed để chạy lại.

### Chuẩn để kết luận bug

Ưu tiên: `cases.csv`, quyết định GD mới nhất do người dùng cung cấp, rồi mới đến lỗi hiển nhiên (crash, treo, kẹt, mất tiền tệ hoặc tiến trình, UI vỡ). Quyết định GD tính đến 04/12/2026, hỏi lại nếu build mới hơn nhiều:

- Revive tối đa 6 lần (tính cả revive bằng gem); shield sau revive 5 giây.
- Thưởng cuối lượt chỉ có sao và AMA coin.
- Chỉ có 1 interstitial, ở Result.
- Slot case đầy thì chặn Play bằng popup.
- Tắt app giữa bài không mất AMA coin, sao, medal đã đạt.
- Thiếu gem thì popup dẫn vào gói gem trong Shop.

Không có chuẩn để so thì ghi là `QUESTION`, không gọi là bug.

### Ghi kết quả

- `results.jsonl`: chỉ cho case có ID (smoke dùng `SMK-xx`, `row` để `null`).
- `findings.jsonl`, mỗi dòng: `{"fid","type":"BUG|QUESTION|UX","severity","title","steps","actual","expected_source","repro_rate","evidence","found_at"}`. BUG phải thử tái hiện thêm 2 lần.
- `session.md`: charter hoặc persona, thời lượng, màn đã đi qua, chỗ chưa phủ, cách dùng Auto play, các lần dùng GM, meminfo.
- Cứ 10 phút báo một dòng tiến độ. Hết thời lượng thì dừng và tổng kết.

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
3. Nhắc bước tiếp theo: mở Cowork và nói "sync run <RUN_ID>" để điền Sheet và log bug.

Người dùng dừng giữa chừng: giữ `STATUS = IN-PROGRESS`, báo đã chạy đến đâu.