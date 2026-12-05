# Phân tích bug — phán quyết, severity, priority, mẫu report

## 1. Các loại phán quyết

| Phán quyết | Khi nào | Hành động đề xuất |
|---|---|---|
| **Bug** | Actual khác Expected có trong tài liệu. | Viết bug report. |
| **Không phải bug (Works as designed)** | Actual đúng như tài liệu, dù người dùng thấy lạ. | Trích dẫn đoạn tài liệu; nếu UX kém, đề xuất cải thiện riêng. |
| **Spec gap** | Tài liệu không quy định hành vi này. | Câu hỏi cho BA/PO; có thể log dạng "Question/Clarification". |
| **Change request** | Người dùng/khách muốn khác với tài liệu hiện hành. | Chuyển PO, không log là bug. |
| **Cần làm rõ** | Chưa đủ thông tin để tái hiện hoặc để so với tài liệu. | Hỏi đúng thông tin còn thiếu. |
| **Bug do môi trường/dữ liệu** | Chỉ xảy ra do cấu hình test, dữ liệu bẩn. | Báo team DevOps/QC, không tính vào bug sản phẩm. |

Ngay cả khi không có tài liệu, một số hành vi vẫn hiển nhiên là bug theo chuẩn chung (crash, mất dữ liệu, lỗi 500, lộ thông tin nhạy cảm, lỗi chính tả rõ ràng). Khi đó kết luận Bug nhưng dán nhãn `[Suy luận – chuẩn chung]`.

## 2. Severity (mức ảnh hưởng kỹ thuật)

| Severity | Định nghĩa | Ví dụ |
|---|---|---|
| Critical / Blocker | Hệ thống sập, mất/hỏng dữ liệu, lỗ hổng bảo mật, luồng chính không thể thực hiện và không có cách khác. | Không đăng nhập được; thanh toán trừ tiền 2 lần. |
| Major / High | Chức năng chính sai nhưng có cách vòng; hoặc chức năng quan trọng không dùng được. | Xuất báo cáo sai số liệu; lọc không hoạt động. |
| Minor / Medium | Chức năng phụ sai, ảnh hưởng hạn chế. | Sắp xếp sai thứ tự cột phụ; validation thiếu ở trường không quan trọng. |
| Trivial / Low | Giao diện, chính tả, căn lề, không ảnh hưởng chức năng. | Lệch 2px; sai màu so với design. |

## 3. Priority (mức khẩn cấp sửa)

Priority do bối cảnh kinh doanh quyết định, không chỉ severity. Gợi ý:

| | Ảnh hưởng nhiều người dùng / sắp release | Ảnh hưởng ít / còn thời gian |
|---|---|---|
| **Critical/Major** | P1 – sửa ngay | P2 – sửa trong sprint |
| **Minor/Trivial** | P2 (vd. lỗi chính tả ở logo trang chủ) | P3/P4 – backlog |

Luôn giải thích ngắn vì sao chọn mức đó; đây là đề xuất, PO/Lead quyết định cuối.

## 4. Mẫu bug report

```
Title: [Màn hình/Module] - [Hành vi sai] - [Điều kiện]
Environment: (Staging/UAT/Prod, build/version, OS, trình duyệt/thiết bị)
Account/Role:
Preconditions:
Steps to reproduce:
  1.
  2.
Actual result:
Expected result: (trích tài liệu) — Nguồn: DOCx §...
Severity: … — Lý do:
Priority (đề xuất): … — Lý do:
Reproducibility: Always / Intermittent (x/y lần)
Attachments: ảnh, video, log, request/response
Related: requirement ID, test case ID, issue liên quan
Suggested regression scope:
```

Title viết sao cho dev đọc là biết lỗi gì mà chưa cần mở ra. Steps chỉ giữ những bước cần thiết để tái hiện.

## 5. Khi tạo trên Jira

- Tìm trùng trước: JQL theo project + từ khóa chính, ví dụ `project = ABC AND issuetype = Bug AND statusCategory != Done AND text ~ "đăng nhập khóa"`.
- Hiển thị bản nháp đầy đủ, hỏi project, component, assignee, sprint nếu chưa rõ, và **chỉ tạo khi người dùng xác nhận**.
- Map: Severity → trường severity tùy chỉnh (nếu có) hoặc label; Priority → trường Priority của Jira. Hỏi người dùng nếu project dùng trường riêng.
