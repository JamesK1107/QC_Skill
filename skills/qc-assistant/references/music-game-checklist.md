# Thư viện kiểm thử game âm nhạc (Android + iOS)

Đây là những gì một senior QC game nhịp điệu kiểm theo phản xạ, kể cả khi tài liệu không nhắc. Dùng ở bước 3 của quy trình: với mỗi tính năng, đi qua các nhóm dưới đây và **chỉ giữ những dòng liên quan**. Case lấy từ đây mà tài liệu không nói thì ghi `[Chuẩn chung]` ở NOTE.

## Mục lục
1. Người chơi phàn nàn vì điều gì (dùng để xếp priority)
2. Timing, judgement, input
3. Audio và đồng bộ nhạc
4. Nội dung bài hát
5. Tiến trình, điểm, phần thưởng, lưu dữ liệu
6. Quảng cáo, IAP, VIP
7. Gián đoạn và vòng đời app
8. Riêng Android
9. Riêng iOS
10. Hiệu năng và thiết bị
11. UI, text, đa ngôn ngữ
12. Tracking (khi có trong scope)

---

## 1. Người chơi phàn nàn vì điều gì

Review 1 sao của game nhạc gần như luôn rơi vào một trong các nhóm sau. Case chạm vào các nhóm này là **High**.

- Tap đúng mà bị tính Miss, hoặc nhạc lệch với tile.
- Mất tiến trình: sao, điểm, bài đã mở khóa, tiền ảo.
- Trả tiền hoặc xem ad mà không nhận được thưởng.
- Crash, treo, đơ khung hình giữa bài.
- Quảng cáo chen vào lúc đang chơi hoặc quá dày.
- Bài bị lỗi nội dung: note đè nhau, không chơi hết được.

## 2. Timing, judgement, input

- Mỗi cửa sổ judgement (Perfect / Great / Cool / Miss): tap giữa cửa sổ, tap sát mép sớm, tap sát mép muộn.
- Tap trước khi tile tới (early) và sau khi tile qua (late).
- Combo / streak: tăng đúng, reset khi Miss, multiplier lên đúng mốc.
- Tile đặc biệt: double/chord (2 ngón cùng lúc), long/hold (thả sớm, thả muộn, trượt ngón ra khỏi lane), spam (đếm số lần tap), zigzag/lane động.
- Multi-touch: 2–3 ngón cùng lúc; ngón thứ ba chạm vào lane trống.
- Tap ở ranh giới hai lane, tap ngoài vùng chơi, vuốt nhanh qua nhiều lane.
- Input trong lúc đếm 3-2-1, banner, popup, hoặc khi game đang tạm dừng: không được tính.
- Khóa input ngắn sau khi Miss hoặc khi hiện popup (nếu spec có), chống tap xuyên popup.
- Màn hình tần số quét cao (90/120 Hz) và thấp (60 Hz): judgement nhất quán.

## 3. Audio và đồng bộ nhạc

- Bắt đầu bài: tile đầu khớp nhịp đầu, không trễ hay hụt đoạn đầu.
- Bài dài (trên 3 phút): không trôi lệch dần về cuối bài.
- Sau pause/resume, revive, quay lại từ background: nhạc và tile khớp lại.
- Thay đổi tốc độ hoặc pitch (theo loop, theo độ khó): vẫn khớp nhịp, không méo tiếng.
- Tai nghe có dây và Bluetooth (AirPods, tai nghe Android): độ trễ, cắm/rút giữa bài.
- Âm lượng hệ thống 0 / thấp / tối đa; tắt hoặc bật Music và SFX trong Settings.
- App nghe nhạc khác (Spotify, YouTube Music) đang phát khi mở game và khi vào bài.
- SFX và haptic: đúng sự kiện, không chồng tiếng, tắt được.
- Preview bài ở Home/Songlist: dừng khi vào bài, không phát chồng với nhạc game.

## 4. Nội dung bài hát

- Mỗi bài trong songlist release: tải được, chơi được tới hết, không note đè nhau hoặc quá sát so với độ khó.
- Bài cần tải: tải lần đầu, tải lại sau khi mất mạng giữa chừng, dùng bản cache khi offline.
- Trạng thái bài: khóa, mở, đang tải, lỗi tải; cách mở khóa (gem, ad, VIP, sự kiện).
- Ảnh cover, tên bài, tên ca sĩ, độ khó hiển thị đúng; bài ngoài danh sách bản quyền không được xuất hiện.
- Intro / màn bắt đầu bài: không có note rơi trước khi bài bắt đầu.

## 5. Tiến trình, điểm, phần thưởng, lưu dữ liệu

- Điểm cộng đúng theo bảng điểm (Perfect / Great / Cool) và multiplier.
- Kết quả tốt nhất (sao, medal, highscore) chỉ được ghi đè bằng kết quả tốt hơn.
- Phần thưởng chỉ nhận **một lần**: bấm nhận liên tục, kill app ngay sau khi bấm, mở lại app.
- Tắt app ở từng bước quan trọng (giữa bài, ở Result, khi đang cộng thưởng): dữ liệu không mất, không cộng hai lần.
- Cài lại app, cập nhật từ bản cũ, đăng nhập trên máy khác (nếu có cloud save).
- Tính năng theo ngày (daily bonus, deal, streak): qua 0h, đổi múi giờ, chỉnh giờ máy về trước hoặc sau.

## 6. Quảng cáo, IAP, VIP

**Rewarded ad**: xem hết thì nhận thưởng; đóng sớm thì không; ad không tải được (no-fill), hết thời gian chờ, mất mạng; bấm nút xem ad liên tục.

**Interstitial (FS)**: đúng vị trí và tần suất theo config; **không bao giờ hiện giữa bài**; không hiện với user đã mua Remove Ads hoặc VIP.

**IAP**:
- Mua thành công, hủy, thanh toán bị từ chối.
- Giao dịch pending (Android: thanh toán chậm; iOS: Ask to Buy).
- Kill app giữa lúc mua rồi mở lại: hàng được trao đúng một lần.
- Restore Purchases (bắt buộc trên iOS với non-consumable và subscription).
- Giá hiển thị theo tiền tệ của store.
- Subscription: gia hạn, hết hạn, hủy.

**VIP / Remove Ads**: quyền lợi áp dụng ngay sau khi mua và vẫn còn sau khi mở lại app.

## 7. Gián đoạn và vòng đời app

Ít nhất cho **màn chơi** và các màn có giao dịch (mua, nhận thưởng):

- Cuộc gọi đến, chuông báo thức, banner thông báo (và bấm vào banner).
- Nút Home, app switcher, khóa màn hình rồi mở lại.
- Mất mạng, đổi Wi-Fi sang 4G/5G, chế độ máy bay.
- Pin yếu, hộp thoại hệ thống bật lên.
- OS tự đóng app khi chạy nền lâu (process death): mở lại vào đúng trạng thái.

## 8. Riêng Android

- Nút Back và cử chỉ Back ở **mọi màn hình và popup**: không thoát nhầm khỏi bài, không đóng nhầm popup giao dịch.
- Tai thỏ / punch-hole, tỉ lệ màn hình 18:9 đến 21:9, thanh điều hướng 3 nút và cử chỉ.
- Máy cấu hình thấp (RAM 2–3 GB) và phiên bản Android thấp nhất mà game hỗ trợ.
- Chế độ chia đôi màn hình, cỡ chữ hệ thống lớn, Dark mode.
- Quyền thông báo (Android 13 trở lên): cho phép hoặc từ chối.
- Google Play Billing: tài khoản test, giao dịch pending, refund.

## 9. Riêng iOS

- Gạt **Silent** (nút gạt bên hông): game có phát nhạc trong bài theo đúng chính sách của game.
- Kéo Control Center hoặc Notification Center xuống giữa bài.
- Dynamic Island và tai thỏ: HUD, nút, thanh tiến trình không bị che.
- iPad (nếu game hỗ trợ): layout, xoay màn hình.
- Low Power Mode, ProMotion 120 Hz.
- ATT prompt: thứ tự hiện và chọn Allow/Deny.
- StoreKit: Ask to Buy, Restore Purchases, tài khoản sandbox.
- Cập nhật từ TestFlight hoặc App Store lên bản mới: dữ liệu còn nguyên.

## 10. Hiệu năng và thiết bị

- FPS ổn định ở đoạn mật độ note cao nhất, ở tốc độ cao nhất, và khi có VFX hoặc mood change.
- Thời gian load vào bài, load Home sau cold start.
- Chơi liên tục 10–15 phút: không nóng máy bất thường, RAM không tăng mãi, không crash.
- Ma trận thiết bị tối thiểu: 1 Android yếu, 1 Android tầm trung, 1 Android mạnh, 1 iPhone cũ còn hỗ trợ, 1 iPhone mới (kèm iPad nếu hỗ trợ).

## 11. UI, text, đa ngôn ngữ

- Text dài nhất (tên bài, tên ca sĩ, số tiền lớn, nhiều ngôn ngữ): không tràn, không bị cắt.
- Trạng thái rỗng, đang tải, lỗi của mọi danh sách.
- Số lớn (điểm, tiền) hiển thị đúng định dạng; số 0 và số âm không xuất hiện sai chỗ.
- Popup chồng popup: thứ tự ưu tiên đúng, không kẹt.

## 12. Tracking (khi có trong scope)

- Mỗi event bắn **đúng một lần** với đúng tham số, kể cả khi revive, kill app hoặc mất mạng (gửi bù khi có mạng lại).
- Không bắn event cho hành động không xảy ra (ví dụ ad_rewarded khi đóng ad sớm).
