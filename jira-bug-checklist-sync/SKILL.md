---
name: "jira-bug-checklist-sync"
description: "Đối chiếu list bug Jira với checklist Google Sheet: điền kết quả + bug key lên case tương ứng và bổ sung case mới cho bug chưa có case. Dùng khi người dùng nói \"update checklist theo bug jira\", \"điền bug key lên checklist\", \"sync bug vào checklist\"."
---

# Sync bug Jira lên checklist Google Sheet

Mục tiêu: mỗi bug Jira đang mở đều được phản ánh trên checklist (case FAILED + bug key trong cột NOTE). Bug nào chưa có case tương ứng thì thêm case mới vào đúng section.

## Đầu vào

- Link 1 hoặc nhiều Google Sheet checklist (lấy spreadsheetId và gid từ URL; gid = sheetId của tab cần sửa).
- Project Jira. Mặc định: `<PROJ>` trên site `<your-site>.atlassian.net` (cloudId `<CLOUD_ID>`). Nếu người dùng chỉ định project/khoảng thời gian/build khác thì dùng theo đó.
- Thiếu link checklist thì hỏi. Các thông tin khác dùng mặc định và nêu rõ trong kết quả.

## Chuẩn bị

1. Đọc skill `anthropic-skills:google-workspace` và `references/sheets.md` trước khi ghi Sheet.
2. Load tool bằng ToolSearch trong 1 lần: Google Sheets (`get_spreadsheet`, `get_values`, `update_values`, `insert_dimension`), Atlassian (`searchJiraIssuesUsingJql`, `getAccessibleAtlassianResources` nếu chưa biết cloudId).
3. Nếu project có doc quy ước QA (ví dụ `qa-automation-workflow.md`), đọc để theo quy ước kết quả/note.

## Bước 1. Lấy dữ liệu

- `get_spreadsheet` với fields `sheets.properties.sheetId`, `sheets.properties.title`, `sheets.properties.gridProperties` để biết tab và số cột.
- `get_values` cả tab. Nếu kết quả bị lưu ra file, xử lý bằng python/jq, không đọc toàn bộ vào context.
- Xác định cấu trúc cột từ hàng header. Ví dụ đã gặp:
  - Checklist chính: `No. | FEATURES | SECTION | #ID | TAG | TEST DESCRIPTION | EXPECTED RESULT | RESULT <RUN_ID> | NOTE`
  - Checklist theo tính năng: `No. | FEATURES | SECTION | #ID | TEST DESCRIPTION | EXPECTED RESULT | PRIORITY | SOURCE REF | RESULT | RESULT dd/mm/yyyy | NOTE`
  - Ghi vào cột RESULT mới nhất (cột run gần nhất) và cột NOTE.
- Jira: `project = <PROJ> AND issuetype = Bug ORDER BY created DESC`, maxResults 100, fields `summary,status,priority,created,labels`. Sau đó lấy `description` cho các bug chưa Done (chia 2 query theo ngày nếu output lớn). Bỏ link ảnh khi in mô tả.
- Grep `<PROJ>-\d+` trong toàn bộ sheet để biết bug nào đã được gắn sẵn, tránh làm trùng.

## Bước 2. Map bug → case

Với mỗi bug, tìm case khớp theo tính năng + hành vi (search keyword trong ID, description, expected). Bug note thường ghi sẵn "Checklist case XX-01", ưu tiên dùng.

Quy tắc theo status Jira:

| Status | Kết quả | Note |
|---|---|---|
| To Do / In Progress / Reopened | `FAILED` | `[dd/mm] <actual ngắn gọn>. Bug: <PROJ>-xx` (In Progress thì ghi kèm) |
| Ready for QC | giữ nguyên | `[dd/mm] <PROJ>-xx đang Ready for QC, cần retest.` |
| Done | giữ nguyên | chỉ ghi khi case đang FAILED/WARNING: `<PROJ>-xx đã Done, cần retest.` |
| Skipped / Won't fix | giữ nguyên | không gắn, liệt kê trong báo cáo (có thể nhắc trong note case liên quan) |
| Improvement chưa có spec | không gắn | liệt kê trong báo cáo |

Nguyên tắc:

- Luôn **nối** note mới sau note cũ bằng xuống dòng, không xoá nội dung cũ. Prefix `[dd/mm]` theo ngày hiện tại.
- Case đang PASSED mà bug mở chứng minh hành vi đã sai trên build mới → đổi FAILED và nêu rõ trong báo cáo.
- Expected chưa rõ / chờ GD → kết quả `NOT TEST`, note `NEED-SPEC: ... Bug: <PROJ>-xx`.
- Không tự đặt PASSED cho case chưa được test.
- Một bug có thể gắn nhiều case; nhiều bug cùng loại (vd. note overlap ở nhiều bài) có thể gom vào 1 case.

## Bước 3. Bổ sung case cho bug chưa có case

- Viết case tiếng Việt cùng văn phong sheet: description bắt đầu `[Android + iOS]` (hoặc `[Android]`), expected rõ ràng, TAG thuộc nhóm có sẵn (Happy Case, Player Behavior, Boundary & Limits, Network & Interruption, Audio & Timing Sync, Exploit & Cheat).
- ID nối tiếp prefix của section (vd. sau CRL-20 là CRL-21); kiểm tra không trùng ID trong section.
- Đặt ngay sau case cuối của section liên quan. Section chưa có thì thêm hàng header section + case ở cuối sheet.
- Sheet có cột No. đánh số liên tục thì dùng số dạng `36.1`, `36.2` để không làm lệch số; cột SOURCE REF ghi `Jira <PROJ>-xx`.

## Bước 4. Ghi lên Sheet

Thứ tự bắt buộc để không lệch hàng:

1. **Cập nhật case có sẵn trước** (theo số hàng vừa đọc). Gom các hàng gần nhau vào một range, dùng `null` cho ô không đổi (`update_values` bỏ qua null).
2. **Chèn hàng mới từ dưới lên**, gọi `insert_dimension` **tuần tự** (không song song), `inheritFromBefore: true`. startIndex (0-based) = số hàng (1-based) của case anchor.
3. Tính vị trí cuối của từng nhóm hàng mới = anchor + tổng số hàng chèn ở phía trên + 1, rồi mới `update_values` nội dung.
4. Không ghi note và chèn hàng trong cùng một lượt song song trên cùng tab.

## Bước 5. Verify

- Đọc lại cột ID + RESULT quanh mỗi vị trí chèn và vài hàng đã cập nhật; kiểm tra case mới nằm đúng sau anchor, note không bị mất.

## Báo cáo cho người dùng (ngắn gọn)

- Số case cập nhật (kèm ví dụ ID → bug key), số case chỉ thêm ghi chú retest, số case mới (ID → bug key), theo từng file.
- Case PASSED bị đổi sang FAILED và lý do.
- Bug không gắn được (Skipped, improvement) và bug nên close (đã hết tái hiện theo kết quả test gần nhất).
- Case đang FAILED nhưng chưa có bug Jira → gợi ý log bug (có thể dùng skill `jira-bug-manager`).
- Nhắc: kết quả lấy từ mô tả Jira, nên retest ở round sau.
- Cuối câu trả lời có mục Sources với link các Sheet và link JQL Jira.