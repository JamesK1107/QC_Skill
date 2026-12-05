---
name: "build-status-report"
description: "Soạn report status build QC dạng tin nhắn Slack (scope release theo module, note, status từng module, AB test) từ Jira + checklist Google Sheet. Dùng khi người dùng nói \"report status build\", \"gửi status build\", \"report build lên Slack\"."
---

# Report status build QC (Slack)

Mục tiêu: một tin nhắn Slack tiếng Việt, paste được ngay, theo đúng format bên dưới. Trả text trong reply (không tạo file), trừ khi người dùng yêu cầu khác.

## 1. Thu thập dữ liệu (làm trước khi viết)

Các tên project, file và tab bên dưới là ví dụ: thay bằng nguồn thật của dự án (hoặc hỏi người dùng).

1. **Project docs** (nếu session gắn project): đọc doc ghi quyết định/scope release (ví dụ `decisions-log.md`) để lấy scope đã chốt, phần out of scope, quyết định GD/PO và câu hỏi mở.
2. **Jira** (Atlassian, cloudId `<CLOUD_ID>`):
   - `project = <PROJ> AND issuetype = Bug ORDER BY created DESC`, fields summary/status/priority, phân trang tới hết (`isLast`).
   - Đếm: tổng bug, bug mở (status khác Done/Skipped), theo priority (Highest/High) và số `Ready for QC` (chờ retest), `In Progress`.
   - Gom bug theo module dựa vào prefix trong summary (`[FTUE]`, `[Home]`, `[Gameplay]`, `[Shop]`, `[Song Case]`, `[ADS]`, `[Result]`, `[HUD] <Mode>`...).
3. **Google Sheets** (Drive search `title contains '<tiền tố file>'`, sort modifiedTime desc):
   - Testsuite `[<Mã dự án>][Android]<TÊN GAME>_TESTSUITE_...`: tab checklist mới nhất, cột `RESULT <RUN_ID>` mới nhất + cột NOTE bên phải để lấy actual/mã bug. Tab `A/B Test` (nếu có) cho phần AB test.
   - Checklist riêng của từng tính năng (ví dụ `[<Mã dự án>][Android + iOS] <TÍNH NĂNG>_CHECKLIST_...`), tab `Summary` cho số case.
   - File tracker/tổng quan release (Overview, Scope) cho ngày release, scope, tiêu chí Go/No-go. Kiểm tra ngày snapshot: nếu cũ hơn Jira thì ưu tiên số Jira.
4. Nếu checklist run còn nhiều dòng trống, không tự suy ra % PASSED; nói rõ run chưa xong.

## 2. Quy tắc nội dung

- **Scope release chia theo MODULE**, không bê nguyên khối/section của checklist. Module chuẩn: Monetization (Ads, IAP Shop, VIP/Remove Ads, tiền tệ) · Onboarding (FTUE/Tutorial, feature onboarding) · Core loop (progression, song box/case, level) · UI/UX (Home/Songlist, Intro, Result) · Gameplay (tile mechanics, scoring, revive, mode chơi, VFX) · Content (songlist, sync, chất lượng note) · Tracking · Performance · AB Test. Chỉ giữ module có trong scope; thêm dòng `Out of scope:` liệt kê phần PO đã bỏ.
- Phần **Status** đánh số theo đúng các module của Scope (thêm Performance, AB Test ở cuối).
- Mỗi module 1–3 bullet: câu đầu nói trạng thái tổng ("hoạt động đúng thiết kế", "chưa test do...", "chưa có..."), sau đó bug chính kèm mã Jira trong ngoặc; ghi "chờ retest" với bug Ready for QC; ghi Highest/High khi là blocker.
- **Note**: build đã/chưa đủ scope (nêu tính năng thiếu), tổng bug mở (Highest/High, số chờ retest), issue cần follow build sau, đánh giá RAG so với ngày release.
- **Không bịa**: thông tin không có trong nguồn (số build, người cần tag, variant AB test, fps/crash) để placeholder `<...>` và nhắc người dùng điền ở cuối.
- Tag người dùng để trong backtick (`@PO`) nếu chưa biết username thật.
- Văn phong: "Hi team, QC xin phép gửi status build ... cho tới thời điểm hiện tại ạ."

## 3. Template

```
Hi team, QC xin phép gửi status build **<GAME> <Platform> (<version> <build>)** cho tới thời điểm hiện tại ạ.
<@tag ...>

**Scope release <version>:**
* <Module>:
   * <Tính năng>
      * <chi tiết nếu cần>
* Out of scope: <...>
* AB Test:
   * Baseline:
      * <...>
   * Var A:
      * <...>

**Note:**
* Bản build <đã có đủ / chưa đủ> tính năng trong scope release <...>.
* <Bug mở, chờ retest, issue cần follow>.
* <Đánh giá RAG so với ngày release>.

**Status của các feature trong scope build <version>:**
1. <MODULE>:
   * <Tính năng>: <trạng thái> (<mã bug>).
...
N-1. PERFORMANCE:
   * <fps / load time / crash theo device>
N. AB TEST:
   * User vào được đủ variant như config?
   * Feature/songlist hoạt động đúng trong từng variant (Baseline x% / Var A y%).

**Bug detail trong file đính kèm:**
```

## 4. Kết thúc

Sau report, 1–2 câu: các placeholder cần điền, lưu ý số liệu nào có thể đổi sau retest. Đề nghị xuất danh sách bug mở (key, summary, priority, status) ra bảng làm file đính kèm nếu người dùng cần.