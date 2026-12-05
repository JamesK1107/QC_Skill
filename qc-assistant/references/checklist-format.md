# Format và văn phong checklist

## 1. Format cột

Dựa trên format suite hiện có của team, thêm 3 cột: PLATFORM, PRIORITY, SOURCE.

| Cột | Nội dung | Ghi chú |
|---|---|---|
| No. | Số thứ tự, tự đánh bằng công thức | |
| FEATURES | Tên tính năng, chỉ ghi ở dòng nhóm | Giống suite của team |
| SECTION | Nhóm con: Loop, Revive, HUD… | Dùng để lọc |
| #ID | `<TÍNH NĂNG>-<NHÓM>-NN`, ví dụ `END-RV-03` | Luôn 2 chữ số, không trùng |
| PLATFORM | `Android + iOS`, `Android` hoặc `iOS` | Tách khỏi mô tả để lọc khi chạy từng nền tảng |
| PRIORITY | `High`, `Medium`, `Low` | Quy tắc ở mục 4 |
| TEST DESCRIPTION | Điều kiện + hành động | Ngắn, xem mục 2 |
| EXPECTED RESULT | Kết quả quan sát được | Ngắn, xem mục 2 |
| SOURCE | Mã requirement + vị trí trong tài liệu, ví dụ `REQ-09 · DOC3 Rules #6` | Truy vết |
| RESULT | Dropdown: PASSED, FAILED, BLOCKED, IN-TEST, NOT TEST, N/A | Mặc định NOT TEST |
| NOTE | `[Suy luận]`, `[Chuẩn chung]`, `[Tài liệu không đề cập] Q-xx`, mã bug | |

Mỗi vòng test mới thêm một cặp `RESULT <build>` + `NOTE` sang phải, giống cách team đang làm.

Vì sao tách cột PLATFORM? Khi chạy riêng trên iOS, tester lọc `PLATFORM ≠ Android` là ra đúng danh sách. Với tag nằm trong câu mô tả thì không lọc được. Tag chủ đề như `[AUDIO]` vẫn có thể đặt đầu mô tả nếu team thích.

Các tab kèm theo: Summary (tự đếm), Traceability (requirement ↔ case), Open Questions, Sources. Tab Summary phải giữ ô `B5:B10` = Tổng, PASSED, FAILED, BLOCKED, IN-TEST, NOT TEST, vì file tổng release đọc các ô này.

## 2. Văn phong

Mục tiêu: tester đọc **một lần** là chạy được, không phải hỏi lại.

**TEST DESCRIPTION**
- Bắt đầu bằng động từ hành động: Chơi, Bấm, Tap, Miss, Kill app, Tắt mạng… Không mở đầu bằng "Kiểm tra", "Verify", "Người dùng có thể".
- Điều kiện đặt trước, ngắn gọn: "Bài đã có Platinum: chơi lượt mới, chỉ đạt Gold rồi thua."
- Chuỗi thao tác ngắn nối bằng `→`: "Miss → chọn revive → xem hết ad."
- Dùng giá trị cụ thể: "Chuyển 15.000.000", "Revive lần thứ 7", không viết "số lớn", "nhiều lần".
- Khoảng 25 từ trở xuống. Dài hơn thì tách case hoặc chuyển điều kiện sang SECTION.

**EXPECTED RESULT**
- Viết điều quan sát được: con số, chữ trên màn hình, màn hình kế tiếp, trạng thái dữ liệu.
- Nhiều điểm kiểm tra cho cùng một hành động thì ngăn bằng `;`.
- Nêu cả điều **không được** xảy ra khi đó là rủi ro chính: "không cộng coin lần hai", "không crash".
- Cấm các cụm mơ hồ khi đứng một mình: "hoạt động bình thường", "đúng thiết kế", "như mong đợi", "hiển thị đúng". Nếu phải dùng, ghi rõ đúng cái gì.
- Khoảng 30 từ trở xuống.

**Một case, một mục tiêu.** Hai hành động khác nhau thì hai case. Một hành động nhưng nhiều điểm kiểm tra thì giữ một case.

**Thuật ngữ**: giữ tiếng Anh cho thuật ngữ game mà team dùng (tile, Perfect, Miss, revive, loop, HUD, popup, ad, IAP). Phần còn lại viết tiếng Việt.

### Ví dụ

| Viết thế này | Không viết thế này |
|---|---|
| Revive đủ 6 lần → Miss lần thứ 7. → Không còn lựa chọn revive; vào Result. | Kiểm tra tính năng revive hoạt động bình thường khi người dùng revive nhiều lần. → Hiển thị đúng như thiết kế. |
| Bấm nhận Daily Bonus 5 lần liên tục. → Chỉ cộng thưởng 1 lần; nút chuyển sang trạng thái Claimed. | Kiểm tra nhận thưởng. → Nhận thưởng thành công. |
| [iOS] Gạt Silent, vào bài. → Nhạc và SFX vẫn phát. | Kiểm tra âm thanh trên iOS ở các chế độ. → Âm thanh đúng. |
| Kill app ngay sau khi bấm mua gói 100 Gem → mở lại. → Nhận đúng 100 Gem một lần; không bị trừ tiền hai lần. | Kiểm tra mua hàng khi tắt app. → Không lỗi. |

## 3. Nhãn nguồn (NOTE)

- Không nhãn: có câu chữ trực tiếp trong tài liệu; SOURCE trỏ tới đó.
- `[Suy luận]`: suy ra từ tài liệu. Nêu ngắn suy ra từ đâu.
- `[Chuẩn chung]`: lấy từ thư viện kiểm thử game (`music-game-checklist.md`), tài liệu không nói.
- `[Tài liệu không đề cập] Q-xx`: expected chưa chắc chắn; câu hỏi nằm ở tab Open Questions.

## 4. Priority

| Priority | Khi nào |
|---|---|
| High | Vòng chơi chính (vào bài, chơi, judgement, điểm, kết thúc bài); lưu tiến trình; tiền, IAP, nhận thưởng từ ad; crash/treo; mọi nhóm ở mục 1 của `music-game-checklist.md`. |
| Medium | Luồng phụ, gián đoạn thường gặp, boundary của số liệu không liên quan tiền, nền tảng riêng. |
| Low | Giao diện chi tiết, text, tình huống hiếm, thiết bị ít người dùng. |

Tỉ lệ thường gặp: High 40–60%. Nếu hơn 70% là High thì priority đang mất ý nghĩa.

## 5. Cấu trúc JSON đầu vào cho các script

```json
{
  "project": "<Tên dự án>",
  "module": "<Tên tính năng>",
  "author": "QC Assistant",
  "sheet_title": "Checklist_<TenTinhNang>",
  "id_prefix": "END",
  "source_docs": [{"id": "DOC3", "name": "...", "type": "GDD", "version": "v6", "date": "2026-11-19", "url": "..."}],
  "requirements": [{"id": "REQ-01", "summary": "...", "source_ref": "DOC3 General"}],
  "test_cases": [{
    "id": "END-RV-03", "feature": "REVIVE", "section": "Giới hạn",
    "platform": "Android + iOS", "priority": "High", "tag": "Boundary",
    "requirement_ids": ["REQ-09"], "source_ref": "DOC3 Rules #6",
    "title": "Revive đủ 6 lần → Miss lần thứ 7.",
    "expected": "Không còn lựa chọn revive; vào Result.",
    "preconditions": "", "notes": ""
  }],
  "open_questions": [{"id": "Q-01", "question": "...", "source_ref": "...", "impact": "END-FT-01", "raised_to": "GD"}]
}
```

`tag` dùng cho script rà soát độ phủ. Giá trị: Happy Case, Negative, Boundary, State, UI, Audio & Timing Sync, Network & Interruption, Platform, Performance, Data & Persistence, Monetization, Tracking.
