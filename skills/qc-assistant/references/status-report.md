# Báo cáo status — chỉ số, tiêu chí RAG, mẫu

## 1. Nguồn dữ liệu và cách lấy

| Nguồn | Lấy gì | Cách lấy |
|---|---|---|
| Jira | Bug theo severity/status, bug mới/đã đóng trong kỳ, story theo trạng thái, sprint | JQL qua công cụ Atlassian, vd. `project = ABC AND issuetype = Bug AND sprint in openSprints()` |
| Checklist Google Sheets của team (thư mục `_Checklist`) | Tổng TC, PASSED/FAILED/BLOCKED/IN-TEST/NOT TEST theo từng vòng build | `get_values` tab checklist. Mỗi vòng test là một cột `RESULT\n<build>`: dùng cột phải nhất có dữ liệu làm kết quả hiện tại, các cột trước để xem xu hướng. Dòng nhóm feature (cột #ID trống) không tính là test case. Tab `Scope Release` cho biết feature nào trong/ngoài phạm vi. |
| File Excel kết quả test | Như trên | Đọc bằng pandas/openpyxl |
| Người dùng nhập | Mốc thời gian, rủi ro, thông tin ngoài hệ thống | Hỏi trực tiếp |

Ghi nguồn và thời điểm lấy cho mỗi nhóm số liệu. Nếu hai nguồn lệch nhau, nêu cả hai và lý do có thể.

## 2. Chỉ số chính

- **Tiến độ thực thi** = Đã chạy / Tổng TC (Đã chạy = PASSED + FAILED + BLOCKED; IN-TEST và NOT TEST là chưa xong; N/A loại khỏi tổng)
- **Tỉ lệ PASSED** = PASSED / Đã chạy
- **Blocked** — luôn nêu nguyên nhân chặn
- **Bug mở theo severity** (Critical / Major / Minor / Trivial)
- **Bug mới vs đã đóng trong kỳ** — xu hướng hội tụ hay không
- **Bug reopen** — chất lượng fix
- **Requirement coverage** = Requirement có ≥1 TC / Tổng requirement
- **Requirement chưa pass** — requirement có TC Fail/Blocked

Chỉ tính chỉ số có dữ liệu. Thiếu thì ghi "chưa có dữ liệu".

## 3. Tiêu chí RAG (mặc định — điều chỉnh nếu team có tiêu chí riêng)

| | Green | Amber | Red |
|---|---|---|---|
| Tiến độ thực thi so với kế hoạch | Đúng/vượt | Chậm ≤ 15% | Chậm > 15% |
| Tỉ lệ Pass | ≥ 95% | 85–95% | < 85% |
| Bug Critical mở | 0 | 0 nhưng Major ≥ 3 | ≥ 1 |
| Blocked | ≤ 5% TC | 5–10% | > 10% |

Trạng thái tổng thể = mức xấu nhất trong các tiêu chí, trừ khi có lý do giải thích (ghi rõ).

## 4. Mẫu báo cáo

```
# Báo cáo QC – [Dự án / Sprint / Release] – [Ngày]
Trạng thái tổng thể: 🟢/🟡/🔴 — [một câu lý do]

## Tóm tắt
2–4 câu: đang ở đâu, vấn đề lớn nhất, có kịp mốc không.

## Số liệu
| Chỉ số | Giá trị | Nguồn |
(bảng các chỉ số mục 2)

## Bug nổi bật
Bug Critical/Major còn mở: mã, tiêu đề, người xử lý, ETA.

## Rủi ro & vấn đề
| Rủi ro | Ảnh hưởng | Khả năng | Đề xuất xử lý | Owner |

## Khuyến nghị
Hành động cụ thể: ai, làm gì, trước khi nào. Với go/no-go: nêu điều kiện để Go.

## Kế hoạch kỳ tới
```

Báo cáo cho quản lý/khách hàng: ngắn, ưu tiên tóm tắt và rủi ro. Báo cáo nội bộ team: chi tiết bug và blocked.
