# QC Skill

Bộ skill hỗ trợ QC/QA cho [Claude](https://claude.ai) và Claude Code.

## Skill hiện có

| Skill | Mô tả |
|---|---|
| [`device-test-runner`](skills/device-test-runner/SKILL.md) | Chạy checklist test trên thiết bị Android thật qua mobile MCP + `adb`: thao tác, chụp evidence (screenshot, screenrecord, logcat), ghi kết quả `PASSED` / `FAILED` / `BLOCKED` / `NOT TEST` / `N/A` ra file để đồng bộ lên Google Sheet và log bug Jira. |

## Cấu trúc repo

```
QC_Skill/
├── README.md
└── skills/
    └── device-test-runner/
        └── SKILL.md
```

Mỗi skill là một thư mục có file `SKILL.md` (phần đầu file gồm `name` và `description`, phần sau là hướng dẫn cho Claude).

## Cài đặt

**Claude Code**

```bash
git clone https://github.com/JamesK1107/QC_Skill.git
cp -r QC_Skill/skills/device-test-runner ~/.claude/skills/
```

Khởi động lại Claude Code, skill sẽ tự kích hoạt khi bạn nói các câu như "chạy test", "run checklist", "chạy round".

**Claude.ai**

Nén thư mục skill thành `.zip`, rồi vào Settings → Capabilities → Skills và upload (chỉ dùng được nếu tổ chức của bạn cho phép).

## Yêu cầu (device-test-runner)

- Máy tính cài `adb`, điện thoại Android bật USB debugging và kết nối.
- Mobile MCP server (tuỳ chọn; nếu không có, skill chỉ dùng `adb`).
- Thư mục làm việc `~/QA/runs/<RUN_ID>/` gồm `cases.csv` (cột `row,id,feature,section,description,expected,platform`). Skill sẽ tạo `results.jsonl`, `evidence/`, `STATUS`.

## Tuỳ chỉnh cho dự án của bạn

Các skill trong repo đã được làm chung (không gắn với dự án cụ thể). Khi dùng, bạn nên:

- Đổi đường dẫn `~/QA/runs` nếu muốn lưu chỗ khác.
- Bổ sung quy ước riêng của team (package name, tài khoản test, quy tắc ghi bug) vào `SKILL.md`.
- Không commit token, ID Google Sheet hoặc link nội bộ vào repo.

## Đóng góp

Mở issue hoặc pull request nếu bạn có đề xuất cải thiện.
