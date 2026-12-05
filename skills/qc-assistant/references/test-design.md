# Kỹ thuật thiết kế test

Văn phong và format ở `checklist-format.md`; các lớp đặc thù game ở `music-game-checklist.md`. File này chỉ nói cách **sinh ra** case từ một requirement.

## 1. Các lớp dọc cho mỗi requirement

| Lớp | Câu hỏi tự đặt |
|---|---|
| Happy path | Luồng chính với dữ liệu điển hình có chạy đúng không? |
| Boundary | Giá trị dưới, đúng, trên mỗi ngưỡng (số sao, số lần revive, số coin, thời gian)? |
| Negative | Hành động không được phép, thứ tự sai, bấm liên tục, dữ liệu thiếu? |
| State | Ở từng trạng thái (khóa/mở, lần đầu/lần sau, VIP/thường, online/offline) được làm gì? |
| UI theo design | Text, số, icon, trạng thái rỗng/đang tải/lỗi có khớp design và spec? |

## 2. Kỹ thuật

- **Phân vùng tương đương:** gom các giá trị hành xử giống nhau, mỗi nhóm một case. Ví dụ số sao cuối lượt: 0★, 1–2★ (loop 1), 3★, 4★ (loop 2), 5★.
- **Giá trị biên:** với ngưỡng N, test N-1, N, N+1. Ví dụ giới hạn 6 lần revive: lần 6 vẫn revive được, lần 7 thì hết lượt. Với tiền tệ, test thêm số dư bằng đúng giá.
- **Bảng quyết định:** khi kết quả phụ thuộc nhiều điều kiện cùng lúc. Ví dụ coin cuối lượt phụ thuộc số sao × medal × thắng/thua × kill app. Liệt kê tổ hợp, gộp cột có kết quả giống nhau.
- **Chuyển trạng thái:** khi có vòng đời. Ví dụ loop 1 → popup E1 → loop 2 → interstitial → Speed Mode → loop 3… Test mọi chuyển hợp lệ, cộng các chuyển nguy hiểm: kill app, Back, mất mạng ở giữa mỗi bước.
- **Đoán lỗi:** dựa trên lỗi thường gặp ở game nhạc (mục 1 của `music-game-checklist.md`) và bug cũ trên Jira của chính dự án. Bug cũ ở khu vực nào thì khu vực đó cần thêm case regression.

Ghi kỹ thuật chính vào trường `tag` (Boundary, Negative, State…) để script rà soát đếm được độ cân bằng.

## 3. Ví dụ: từ một rule ra các case

Rule (DOC3 Rules #6): *"Mỗi Miss được revive bằng 1 ad, tối đa 6 lần mỗi lượt, không hồi khi sang loop mới. Miss lần 7 hoặc từ chối là hết lượt."*

| Case | Lớp |
|---|---|
| Miss lần đầu → revive bằng ad → chơi tiếp đúng vị trí | Happy path |
| Revive đủ 6 lần → cả 6 lần đều được | Boundary (N) |
| Miss lần 7 → không còn revive, vào Result | Boundary (N+1) |
| Revive 3 lần ở loop 1 → sang loop 2 → còn 3 lần | State |
| Từ chối revive → hết lượt, giữ sao đã nhận | Negative |
| Đóng ad giữa chừng / ad không tải được | Negative + câu hỏi mở (spec không nói) |
| [Android] Back khi đang xem ad revive | Lớp ngang: Android |
| Sau revive, nhạc khớp tile ở đúng tốc độ loop | Lớp ngang: Audio sync |
