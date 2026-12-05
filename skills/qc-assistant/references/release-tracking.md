# Theo dõi release / sprint

## Mặc định: file tổng đơn giản (người dùng chọn cách này)

Người dùng muốn **một file tổng**: mỗi dòng một tính năng trong scope release, có STATUS, số case (Tổng, PASSED, FAILED, BLOCKED, IN-TEST, NOT TEST), % PASSED, Bug mở / Bug tổng, link sang checklist từng tính năng và link xem bug trên Jira. Không thêm tab kế hoạch, daily log hay Go/No-go trừ khi được yêu cầu.

Ví dụ tên file: `[<Mã dự án>] 00_RELEASE <version>_TỔNG QUAN`. Cấu trúc `master.json` xem docstring đầu `scripts/build_release_master.py`.

Cách dựng: `scripts/build_release_master.py master.json out.xlsx live.json` → upload xlsx (Drive `create_file`, file reference) → một lệnh Sheets `update_formulas` với range và formulas trong `live.json` (IMPORTRANGE, SCAN, REGEXMATCH không giữ được qua xlsx nên phải ghi sau) → nhắc người dùng mở tab `_Data`, bấm "Allow access" ở ô báo `#REF!` cho từng file nguồn.

Cách số case được đếm:
- Tính năng nằm trong suite cũ: tab `_Data` kéo cột #ID, cột RESULT mới nhất (ô `_Data!B3`, hiện là `O`; khi team thêm vòng test mới thì đổi ô này), FEATURES (điền xuống bằng SCAN vì suite chỉ ghi tên ở dòng đầu nhóm) và SECTION; bảng map FEATURES → tính năng ở `_Data!I:J`. Case cuối suite không có FEATURES được gán theo SECTION (`^REVIVE` → Fail / Revive, `^RESULT —` → Scoring / Result). Sau khi tạo, kiểm tra cột D của `_Data` không có "(chưa map)".
- Tính năng có checklist riêng theo format của skill: IMPORTRANGE `Summary!B5:B10` (Tổng, PASSED, FAILED, BLOCKED, IN-TEST, NOT TEST).
- Chưa có checklist: để 0, STATUS = "CHƯA CÓ CHECKLIST".
- Bug: số liệu snapshot từ Jira lúc dựng file, kèm link JQL `key in (...)` để xem trạng thái mới. Khi người dùng nhờ cập nhật, chạy lại JQL và sửa cột Bug mở / Bug tổng (một lệnh ghi).

Thêm tính năng mới (vd. vừa viết xong checklist Coreloop): thêm một dòng ở tab chính; nếu là checklist riêng thì thêm một cột IMPORTRANGE ở `_Data` rồi trỏ các ô đếm vào đó.

## Khi người dùng muốn chi tiết hơn

## Chọn mô hình

- **Bản đầu tiên hoặc chỉ một mốc release**: một file tracker duy nhất cho release đó. Chưa cần Dashboard nhiều sprint.
- **Từ release thứ hai, làm theo sprint**: mỗi sprint một file tracker (cùng script), và file `00_TEST DASHBOARD` có tab Sprint History (mỗi sprint một dòng: scope, % tiến độ, bug tìm được, bug mở khi release, Go/No-go). Test case vẫn nằm ở các file tính năng (thư viện); tracker chỉ tham chiếu.

## Dựng tracker

Script: `scripts/build_release_tracker.py tracker.json out.xlsx` (cấu trúc JSON ở đầu script). Tabs: Overview (countdown, scope, bug mở theo severity, Go/No-go, RAG tự tính), Scope, Bugs, Plan, Daily Log.

Nguồn dữ liệu:
1. **Scope**: tab `Scope Release` của test suite (`get_values 'Scope Release'!A1:E120`). Đánh dấu `Cấp` = Nhóm/Hạng mục; `Trong scope?` = Không khi ghi Out of scope; "Cần xác nhận" khi tài liệu mâu thuẫn hoặc tính năng có spec nhưng không có trong scope (ví dụ một mode phụ).
2. **Bugs**: JQL `project = <PROJ> AND sprint in openSprints() ORDER BY rank ASC`, fields summary, status, issuetype, priority, assignee, labels. Phân loại: tiêu đề bắt đầu `[Improvement]` hoặc là yêu cầu thiết kế → `Improvement`. Severity và Release blocker là **đề xuất của QC**, ghi lý do ở QC Note, và nói rõ với người dùng là cần PO chốt.
3. **Plan**: chia số ngày làm việc còn lại (bỏ thứ 7, CN) theo build dự kiến; để 1–2 ngày cuối cho regression và smoke trên bản release.

Upload như checklist (xlsx → Drive `create_file` bằng file reference), sau đó **đặt múi giờ**: Sheets `update_spreadsheet` với `updateSpreadsheetProperties` `{timeZone: "Asia/Ho_Chi_Minh", locale: "vi_VN"}`. Nếu không, TODAY() lệch một ngày. Kiểm tra lại `Overview!A5:B7`.

## Cập nhật hằng ngày

Khi người dùng hỏi status hoặc "cập nhật tracker":
1. Chạy lại JQL, so với tab Bugs: bug mới, bug đổi trạng thái (đặc biệt sang Ready for QC để retest), bug Done cần đưa vào regression.
2. Đọc Overview của tracker (`get_values Overview!A5:E30`) và Summary của các checklist liên quan.
3. Báo cáo hằng ngày 3–5 dòng: tiến độ scope, bug Critical/Major mới, việc cần retest, blocker, việc ngày mai.
4. Đề xuất các thay đổi cho tab Bugs/Scope; chỉ ghi vào tracker sau khi người dùng đồng ý (mỗi lệnh ghi cần phê duyệt, nên gom thành một lệnh).

## Báo cáo Go/No-go

Lấy từ Overview: RAG, các tiêu chí chưa đạt, danh sách bug blocker còn mở (key, tóm tắt, người xử lý), hạng mục scope chưa test. Khuyến nghị phải cụ thể: "Go nếu <PROJ>-81 và <PROJ>-62 được fix và retest PASSED trước <ngày>", không chung chung.
