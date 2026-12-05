# Cấu hình dự án Jira

Skill đọc file này trước mỗi lần tạo hoặc close bug. **Hãy điền thông tin dự án của team bạn vào đây** trước khi dùng.

Site: https://<your-site>.atlassian.net (cloudId: <CLOUD_ID>; lấy bằng `getAccessibleAtlassianResources`)

## Dự án mặc định

DEFAULT_PROJECT: <PROJ>   (<PROJ> - <Tên dự án>, người dùng gọi là "<tên gọi tắt>")

## Danh sách dự án

| Project key | Tên dự án | Tên gọi tắt | Trường bắt buộc khi tạo bug | Trạng thái đóng | Ngôn ngữ ticket | Ghi chú |
|---|---|---|---|---|---|---|
| <PROJ> | <Tên dự án> | <tên gọi tắt> | Summary | Done (hoặc Skipped nếu người dùng quyết định) | Tiếng Việt | Ví dụ: team-managed. Summary có tiền tố theo khu vực, ví dụ `[FTUE] Tutorial: ...` |

Thêm dòng mới khi dùng dự án khác. Nếu người dùng gọi dự án bằng tên ngắn, tra bảng này hoặc tìm bằng thao tác listJiraProjects (query theo tên).

## Giá trị mặc định

- Priority: tự đánh giá theo bảng trong SKILL.md; hỏi người dùng nếu phân vân
- Label: nền tảng của session (ví dụ `Android`)
- Sprint: sprint đang active của board dự án (ví dụ board "<PROJ> board", id <BOARD_ID>)
- Assignee mặc định: không gán

## Workflow ví dụ

Trạng thái: To Do, In Progress, Resolved, Ready for QC, Ready to Release, Done, Skipped. (Sửa theo workflow thật của dự án; kiểm tra transition id bằng listJiraIssueTransitions.)
Trạng thái "chưa qua QC" cần cảnh báo khi close: To Do, In Progress.
