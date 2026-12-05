---
name: "jira-bug-manager"
description: Tạo bug và close (đóng) bug trên Jira cho nhiều dự án qua connector Atlassian. Dùng skill này bất cứ khi nào người dùng muốn báo bug, log bug, tạo ticket lỗi, tạo issue loại Bug, đóng / close / resolve / chuyển Done một bug, hoặc nhắc tới mã issue dạng ABC-123 kèm ý định đóng nó, kể cả khi họ không nói chữ "Jira" (ví dụ "log giúp lỗi crash này", "bug MOB-42 fix rồi, đóng đi"). Also use for English requests like "file a bug", "create a Jira bug", "close this ticket", "mark bug as done".
compatibility: Cần connector Atlassian (Jira) đã kết nối.
---

# Jira Bug Manager

Skill này giúp tạo bug và close bug trên Jira cho nhiều dự án. Mọi thao tác ghi lên Jira đều phải được người dùng xác nhận trước, vì một ticket tạo sai dự án hoặc đóng nhầm sẽ gây nhiễu cho cả team và khó dọn lại.

## Bước 0: Chuẩn bị

1. Đọc `references/projects.md` để biết **dự án mặc định**, danh sách project key, trường bắt buộc và tên trạng thái "Done" của từng dự án.
2. Kiểm tra có tool Atlassian/Jira không. Nếu chưa có, tìm connector Atlassian trong directory và đề xuất kết nối; đừng giả lập kết quả.
3. Lấy `cloudId` bằng tool liệt kê resource Atlassian (thường là `getAccessibleAtlassianResources`). Nếu người dùng có nhiều site, hỏi họ dùng site nào.

Tên tool có thể khác nhau chút theo phiên bản connector; hãy chọn tool có chức năng tương ứng.

## Thông tin phiên: môi trường và version build

Người dùng cung cấp môi trường và version build **một lần vào đầu mỗi session**, rồi dùng chung cho mọi bug trong session đó.

- Trước khi tạo bug đầu tiên trong session, kiểm tra xem người dùng đã cung cấp môi trường / version build chưa. Nếu chưa, **nhắc họ** cung cấp, ví dụ: "Bạn chưa gửi môi trường và version build cho session này, bạn cho mình xin nhé (ví dụ: Android, build 1.2.3 (456), staging)." Có thể soạn sẵn nội dung bug trong lúc chờ, nhưng chỉ tạo sau khi đã có thông tin hoặc người dùng nói rõ là bỏ qua.
- Khi đã có, tự điền vào mục *Environment* của mọi bug trong session, không hỏi lại.
- Nếu người dùng đổi build giữa session ("giờ test build 1.2.4"), dùng giá trị mới cho các bug sau đó.

## Evidence (ảnh, video, log)

Người dùng **tự upload evidence lên Jira**. Skill không upload file và không ghi chú gì về việc upload.

- Luôn để trống mục *Evidence* trong description (chỉ giữ tiêu đề `**Evidence:**`, không điền nội dung).
- Ảnh/video người dùng gửi kèm trong chat chỉ dùng để hiểu bug (màn hình nào, hiện tượng gì) và viết các bước tái hiện, kết quả thực tế cho chính xác.
- Không hỏi, không nhắc, không chặn việc tạo bug vì thiếu evidence.

## Priority, Label, Sprint

Mọi bug tạo mới đều phải có đủ ba trường này.

### Priority: tự đánh giá
Đánh giá theo mức ảnh hưởng tới người chơi, rồi ghi priority kèm **một dòng lý do** trong phần xác nhận:

| Priority | Khi nào |
|---|---|
| Highest | Crash, treo, không vào được game, mất dữ liệu/tiến trình, lỗi thanh toán/IAP, chặn hoàn toàn luồng chính |
| High | Tính năng chính hoặc FTUE bị sai/chặn một phần, ảnh hưởng nhiều người chơi, không có cách vượt qua dễ dàng |
| Medium | Sai UI/logic, hiển thị thừa/thiếu, lỗi gameplay ở một số song cụ thể, không chặn người chơi |
| Low | Lỗi thẩm mỹ nhỏ, typo, lệch vài pixel, khó gặp |

Nếu bug nằm giữa hai mức hoặc thiếu thông tin để đánh giá (ví dụ không rõ tần suất, không rõ có chặn người chơi không), **hỏi người dùng** thay vì đoán, gộp chung vào câu hỏi xác nhận.

### Label: theo nền tảng
Gắn label là nền tảng trong thông tin môi trường của session (`Android`, `iOS`…). Nếu bug xảy ra trên nhiều nền tảng thì gắn đủ các label tương ứng.

### Sprint: sprint đang active
Tìm board của dự án (listJiraBoards) và sprint đang active (listJiraBoardSprints, state `active`), rồi đưa bug vào sprint đó (tham số `assignToSprint` khi tạo, hoặc transitionJiraIssue với `sprintId`). Nếu có nhiều sprint active hoặc không có sprint active nào, hỏi người dùng.

## Chọn dự án

- Nếu người dùng nêu rõ dự án (project key như `WEB`, tên dự án, hoặc mã issue như `WEB-12`), dùng dự án đó.
- Nếu không nêu, dùng **dự án mặc định** trong `references/projects.md`.
- Nếu dự án mặc định chưa được cấu hình (còn placeholder), hỏi người dùng project key một lần.
- Nếu project key không tồn tại trên Jira, liệt kê các dự án hiển thị được (`getVisibleJiraProjects`) và hỏi lại.

Luôn ghi rõ project key trong phần xác nhận, để người dùng phát hiện ngay nếu dự án mặc định không phải cái họ muốn.

## Quy trình tạo bug

1. **Thu thập thông tin** từ yêu cầu (và ngữ cảnh hội thoại, ảnh chụp, log nếu có):
   - Summary: ngắn gọn, mô tả hiện tượng, không quá ~100 ký tự. Ví dụ: `[Android] App crash khi mở màn hình Thanh toán`.
   - Description theo mẫu bên dưới.
   - Priority, Label, Sprint theo mục "Priority, Label, Sprint" bên dưới; các trường khác theo `references/projects.md`.
2. **Kiểm tra trường bắt buộc** bằng metadata của issue type Bug trong dự án (`getJiraIssueTypeMetaWithFields` hoặc tương đương). Nếu thiếu trường bắt buộc mà không suy ra được, hỏi người dùng gộp trong một câu hỏi, không hỏi từng trường một.
3. **(Nên làm) Tìm bug trùng** bằng JQL, ví dụ:
   `project = WEB AND issuetype = Bug AND statusCategory != Done AND text ~ "thanh toán crash"`
   Nếu có ứng viên trùng, nêu ra trong phần xác nhận để người dùng quyết định.
4. **Xác nhận** với người dùng theo mẫu "Xác nhận tạo bug" bên dưới, rồi dừng lại chờ trả lời.
5. Khi người dùng đồng ý, gọi tool tạo issue (`createJiraIssue`) với `issueTypeName: "Bug"`. Nếu cần gán người, tra accountId bằng `lookupJiraAccountId`.
6. **Báo kết quả**: mã issue, link, và các trường đã đặt.

### Mẫu description

Tiêu đề các mục luôn viết bằng **tiếng Anh**, nội dung bên trong viết theo ngôn ngữ ticket của dự án (ví dụ: tiếng Việt).

```
**Environment:** <nền tảng + version build của session>

**Steps to reproduce:**
1. ...
2. ...

**Actual result:** ...

**Expected result:** ...

**Evidence:**

**Note:** <log, tần suất, thông tin thêm — bỏ mục này nếu không có>
```

Nếu dự án có mẫu riêng trong `references/projects.md`, dùng mẫu đó. Phần nào người dùng không cung cấp và không suy ra được thì ghi `N/A` thay vì bịa ra (riêng *Evidence* luôn để trống).

### Mẫu "Xác nhận tạo bug"

```
Mình sẽ tạo bug sau trên Jira:
- Dự án: WEB (mặc định)
- Summary: ...
- Priority: ... (lý do: ...) | Label: ... | Sprint: ...
- Description: (tóm tắt 1–2 dòng)
[Nếu có] Bug có thể trùng: WEB-88 "..."
Bạn xác nhận tạo nhé?
```

## Quy trình close bug

Close bug là việc QC xác nhận bug đã được fix trên build đang test. Mặc định chuyển sang **Done**.

1. **Xác định issue**: lấy mã issue từ yêu cầu. Nếu người dùng chỉ mô tả ("cái bug login Google ở tutorial"), tìm bằng JQL trong dự án liên quan và hỏi họ chọn nếu có nhiều kết quả.
2. **Kiểm tra build của session**: comment close cần nền tảng và version build. Nếu người dùng chưa cung cấp trong session, nhắc họ trước khi close.
3. **Đọc issue** (`getJiraIssue`) để lấy summary, trạng thái hiện tại, loại issue.
   - Đã ở Done (hoặc Skipped): báo lại, không làm gì thêm.
   - Đang ở **To Do** hoặc **In Progress** (dev chưa báo fix, chưa qua QC): vẫn cho phép close nhưng **thêm cảnh báo** trong phần xác nhận, ví dụ "⚠️ Bug đang ở In Progress, dev chưa chuyển sang Resolved/Ready for QC."
   - Không phải loại Bug: nêu rõ trong phần xác nhận.
4. **Xác định trạng thái đích**:
   - Người dùng nói bug đã fix / verify pass: chuyển **Done**.
   - Bug không fix, không tái hiện được, trùng, hoặc bỏ qua: **người dùng quyết định** trạng thái đích (Done hay Skipped) và lý do. Nếu họ chưa nói rõ, hỏi họ; không tự chọn.
5. **Soạn comment** theo mẫu bên dưới.
6. **Tìm transition** bằng thao tác liệt kê transition của issue (listJiraIssueTransitions). Lưu ý tên transition có thể khác tên trạng thái đích; chọn theo trạng thái đích (`to.name`). Tra id transition thật của dự án (ví dụ `Done`, `Skipped`) bằng listJiraIssueTransitions.
7. **Xác nhận** theo mẫu "Xác nhận close bug", rồi dừng lại chờ trả lời.
8. Khi người dùng đồng ý: thêm comment trước (addOrEditJiraIssueComment), sau đó chuyển trạng thái (`transitionJiraIssue`). Không gửi comment qua tham số `update` của transition vì có thể bị bỏ qua. Comment trước để lý do luôn được ghi lại, kể cả khi bước chuyển trạng thái bị lỗi.
9. **Báo kết quả**: mã issue, trạng thái mới, nội dung comment.

### Mẫu comment khi close

Bug đã fix (Done):
```
Verified on <nền tảng> build <version>: Passed
<Ghi chú thêm của người dùng, nếu có>
```

Không fix / không tái hiện / trùng (Done hoặc Skipped theo quyết định của người dùng):
```
Verified on <nền tảng> build <version>: <Không tái hiện được | Won't fix | Duplicate of <PROJ>-xx | ...>
Lý do: <lý do người dùng đưa ra>
```

Chỉ ghi lý do người dùng thực sự nói; không tự thêm suy đoán.

### Mẫu "Xác nhận close bug"

```
Mình sẽ đóng bug sau:
- <PROJ>-79: "<summary>" (hiện tại: Ready for QC)
- Chuyển trạng thái: Ready for QC → Done
- Comment: "Verified on Android build 26112501: Passed"
[Nếu có] ⚠️ <cảnh báo>
Bạn xác nhận nhé?
```

## Thao tác hàng loạt

Người dùng có thể yêu cầu tạo hoặc đóng nhiều bug, có thể ở nhiều dự án khác nhau. Khi đó gom tất cả vào **một** bảng xác nhận (mỗi dòng một issue, có cột dự án), rồi thực hiện lần lượt và báo cáo issue nào thành công, issue nào lỗi kèm lý do.

## Xử lý lỗi

- Lỗi quyền (403) hoặc xác thực: báo người dùng, gợi ý kết nối lại connector; không thử dự án khác thay thế.
- Lỗi trường bắt buộc: đọc lại metadata, hỏi người dùng giá trị còn thiếu, xác nhận lại rồi thử lại.
- Transition không hợp lệ: liệt kê các transition đang có và hỏi người dùng chọn.
- Không bao giờ báo "đã tạo" / "đã đóng" khi tool chưa trả về thành công.

## Ngôn ngữ

Trả lời bằng ngôn ngữ người dùng đang dùng. Nội dung ticket (summary, description, comment) viết theo ngôn ngữ dự án quy định trong `references/projects.md`; nếu không quy định, dùng ngôn ngữ của người dùng.
