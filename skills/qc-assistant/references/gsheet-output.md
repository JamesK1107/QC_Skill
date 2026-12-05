# Xuất checklist ra Google Sheets (mặc định)

Team làm việc trên Google Drive và không dùng Excel cài trên máy, nên checklist mặc định được tạo thẳng thành Google Sheets. Chỉ xuất .xlsx khi người dùng yêu cầu rõ.

## Thư mục mặc định

- Tên thư mục: `_Checklist` (đổi theo team)
- ID: `<FOLDER_ID>`
- Link: https://drive.google.com/drive/folders/<FOLDER_ID>

Nếu người dùng đưa thư mục khác thì dùng thư mục đó. Trước khi tạo, kiểm tra `capabilities.canAddChildren` của thư mục bằng `get_file_metadata`. Nếu là `false`, báo người dùng là không có quyền tạo file ở đó và hỏi thư mục khác.

## Quy ước checklist của team (rút ra từ các test suite có sẵn trong thư mục)

Ví dụ file mẫu của team: `[<Mã dự án>][Android]<TÊN GAME>_TESTSUITE_<MM>_<YYYY>` (Google Sheets, nhiều tab checklist theo build).

| Quy ước | Chi tiết |
|---|---|
| Cột | Suite cũ: `No. \| FEATURES \| SECTION \| #ID \| TEST DESCRIPTION \| EXPECTED RESULT \| RESULT \| NOTE`. Checklist mới: thêm `PLATFORM`, `PRIORITY`, `SOURCE` theo `checklist-format.md`. |
| Dòng nhóm | Mỗi khi đổi feature có một dòng chỉ ghi tên FEATURES in hoa (vd. `LAUNCH, SPLASH, LOADING`), các cột khác để trống. |
| #ID | Tiền tố 3–4 chữ theo feature + số 2 chữ số: `LAU-01`, `SHOP-03`. Nhóm con thêm đoạn giữa: `LAU-AUD-01`. Luôn đánh số 2 chữ số để công thức truy vết không nhầm `-1` với `-10`. |
| Nền tảng | Suite cũ ghi tag `[Android + iOS]` đầu mô tả; checklist mới ghi ở cột PLATFORM (script tự tách nếu mô tả còn tag). |
| Văn phong | Xem `checklist-format.md` mục 2. |
| Giá trị RESULT | `PASSED`, `FAILED`, `BLOCKED`, `IN-TEST`, `NOT TEST`, `N/A`. Mặc định `NOT TEST`. |
| Nhiều vòng test | Mỗi build/ngày thêm một cặp cột `RESULT\n<build hoặc ngày>` + `NOTE` sang phải; không ghi đè vòng cũ. |
| Tên tab | `Checklist_V<version>` hoặc `Checklist_V<version> (<phạm vi>)`, vd. `Checklist_V1.0.1 (Scope build 1)`. |
| Tên file | `[<Mã dự án>][<Platform>]<TÊN GAME>_TESTSUITE_<MM>_<YYYY>` hoặc theo tên người dùng đưa. |

Các lớp kiểm thử đặc thù game nhạc nằm ở `music-game-checklist.md`.

Tab `Account` trong suite có tài khoản test kèm mật khẩu. Không chép tài khoản/mật khẩu vào checklist mới, báo cáo hay câu trả lời; chỉ nhắc "dùng tài khoản test trong tab Account" khi cần.

## Quy trình tạo (mặc định: tải lên một lần, một lần phê duyệt)

Mỗi lần gọi công cụ Google đều cần người dùng phê duyệt, nên mặc định dựng file hoàn chỉnh ở local rồi tải lên Drive một lần. Drive tự chuyển .xlsx thành Google Sheets và giữ dropdown, màu RESULT, công thức.

1. Viết JSON theo `checklist-format.md` mục 5 và chạy `scripts/review_checklist.py` cho tới khi hết ERROR.
2. `python <skill-dir>/scripts/build_gsheet_payload.py input.json payload.json`
3. `python <skill-dir>/scripts/payload_to_xlsx.py payload.json <Tên>.xlsx`
4. Kiểm tra bằng `python /mnt/skills/public/xlsx/scripts/recalc.py <Tên>.xlsx`: phải 0 lỗi, tổng test case khớp.
5. `sha256sum <Tên>.xlsx`, rồi Drive `create_file` với `title`, `parentId` = thư mục, `contentMimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"`, `base64Content: "sha256:<hash>:<đường dẫn tuyệt đối>"` (tham chiếu file, không gõ base64). Không đặt `disableConversionToGoogleType`.
6. Nếu file có công thức theo ngày (TODAY, NETWORKDAYS), đặt múi giờ `Asia/Ho_Chi_Minh` bằng `updateSpreadsheetProperties`.
7. Sheets `get_values` vùng `Summary!A5:E21` để xác nhận công thức chạy trên bản Google Sheets.

Đặt tên file theo kiểu team, ví dụ `[<Mã dự án>][Android + iOS] <TÍNH NĂNG>_CHECKLIST_<MM>_<YYYY>`. Trước khi tạo, tìm trong thư mục xem đã có file trùng tên chưa.

Nếu một lệnh ghi bị từ chối hoặc không được phê duyệt, dừng lại, báo trạng thái hiện tại và hỏi người dùng; không tự thử lại.

**Cách dự phòng (ghi từng tab qua Sheets):** chỉ dùng khi cần sửa một file đã có. Drive `create_file` (spreadsheet rỗng) → Sheets `update_spreadsheet` với `setup_requests` → `update_formulas` cho từng phần tử trong `tabs` → `update_spreadsheet` với `format_requests` → `get_values` các `verify_ranges`. Cách này cần 6–7 lần phê duyệt.

## Thêm vào file có sẵn

Khi người dùng muốn thêm tab vào một test suite có sẵn (vd. file test suite của dự án), không tạo file mới. Kiểm tra quyền sửa của file (`capabilities.canEdit`). Nếu không có quyền, tạo file mới trong thư mục và nói rõ là file gốc không sửa được. Nếu có quyền, `addSheet` một tab mới với `sheetId` tự chọn (không đụng tab cũ), rồi ghi theo quy trình trên với `sheetId` đó thay cho 0.
