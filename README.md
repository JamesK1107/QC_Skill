# QC Skill

Bộ skill hỗ trợ QC/QA (game mobile) cho [Claude](https://claude.ai) và Claude Code: lên checklist từ tài liệu, chạy test trên thiết bị thật, kiểm tra tracking Firebase, log/close bug Jira, đồng bộ bug lên checklist và soạn report status build.

## Skill hiện có

| Skill | Mô tả |
|---|---|
| [`qc-assistant`](skills/qc-assistant/SKILL.md) | Trợ lý QC dựa trên tài liệu dự án (SRS, PRD, Jira, Confluence, Figma): lên checklist/test case, tra cứu yêu cầu, xác định bug và severity/priority, báo cáo status, dựng tracker release. Kèm script xuất checklist ra Google Sheets/xlsx. |
| [`mtd-device-test`](skills/mtd-device-test/SKILL.md) | Test game/app Android trên thiết bị thật qua mobile MCP + `adb`: chạy checklist, smoke test, exploratory test, playtest như user thật, stress test; ghi kết quả `PASSED` / `FAILED` / `BLOCKED` / `NOT TEST` / `N/A` và evidence ra file. |
| [`firebase-event-playtest`](skills/firebase-event-playtest/SKILL.md) | Playtest và kiểm tra Firebase Analytics event trên máy thật, kiểm chứng 3 lớp (game, logcat, DebugView) và điền kết quả vào checklist event. |
| [`jira-bug-manager`](skills/jira-bug-manager/SKILL.md) | Tạo bug và close bug trên Jira (nhiều dự án) qua connector Atlassian, luôn xác nhận trước khi ghi. |
| [`jira-bug-checklist-sync`](skills/jira-bug-checklist-sync/SKILL.md) | Đối chiếu bug Jira với checklist Google Sheet: điền kết quả + bug key, bổ sung case cho bug chưa có case. |
| [`build-status-report`](skills/build-status-report/SKILL.md) | Soạn report status build dạng tin nhắn Slack từ Jira + checklist Google Sheet. |

## Cấu trúc repo

```
QC_Skill/
├── README.md
└── skills/
    ├── qc-assistant/            (SKILL.md, references/, scripts/)
    ├── mtd-device-test/
    ├── firebase-event-playtest/
    ├── jira-bug-manager/        (SKILL.md, references/projects.md)
    ├── jira-bug-checklist-sync/
    └── build-status-report/
```

Mỗi skill là một thư mục có file `SKILL.md` (phần đầu gồm `name` và `description`, phần sau là hướng dẫn cho Claude).

## Cài đặt

**Cách khuyến nghị: cài như plugin (Claude Code và Cowork dùng chung một bộ skill)**

Claude Code:

```
/plugin marketplace add JamesK1107/QC_Skill
/plugin install qc-skills@qc-skill
```

Cowork: Customize > Plugins > thêm repo Git làm marketplace (`JamesK1107/QC_Skill`), rồi cài plugin `qc-skills`.

Khi có bản mới trên `main`, cập nhật plugin ở mỗi nơi. Không nên vừa cài plugin vừa copy tay vào `~/.claude/skills` hoặc upload zip, vì sẽ bị trùng tên skill.

**Claude Code (copy thủ công)**

```bash
git clone https://github.com/JamesK1107/QC_Skill.git
cp -r QC_Skill/skills/* ~/.claude/skills/
```

Khởi động lại Claude Code; skill tự kích hoạt theo mô tả (`description`) trong `SKILL.md`.

**Claude.ai**

Nén từng thư mục skill thành `.zip`, rồi vào Settings → Capabilities → Skills và upload (chỉ dùng được nếu tổ chức của bạn cho phép).

## Cần cấu hình trước khi dùng

Các skill đã được làm chung, không gắn với dự án cụ thể. Chỗ nào có placeholder dạng `<...>` thì bạn thay bằng thông tin của team:

| Placeholder | Ý nghĩa | Nằm ở |
|---|---|---|
| `<PROJ>` | Project key Jira | `jira-bug-manager`, `jira-bug-checklist-sync`, `build-status-report`, `qc-assistant` |
| `<CLOUD_ID>`, `<your-site>` | cloudId và tên site Atlassian | như trên, và `jira-bug-manager/references/projects.md` |
| `<FOLDER_ID>`, `<SHEET_ID>` | Thư mục Drive / file Google Sheet của team | `qc-assistant/references/` |
| `<PAGE_ID>` | Trang Confluence cha chứa tài liệu dự án | `qc-assistant/SKILL.md` |
| `~/QA/runs` | Thư mục trao đổi kết quả chạy test | `mtd-device-test`, `firebase-event-playtest` |

Nên bắt đầu bằng `jira-bug-manager/references/projects.md`: điền project mặc định, board, workflow.

## Yêu cầu theo skill

- **Connector Atlassian (Jira/Confluence)**: `jira-bug-manager`, `jira-bug-checklist-sync`, `build-status-report`, `qc-assistant` (tuỳ chọn).
- **Connector Google Drive / Sheets**: `qc-assistant`, `jira-bug-checklist-sync`, `build-status-report`.
- **adb + mobile MCP + thiết bị Android**: `mtd-device-test`, `firebase-event-playtest`.
- **Python 3 (+ openpyxl)**: script trong `qc-assistant/scripts/`.

## Lưu ý khi đóng góp

- Không commit token, tài khoản/mật khẩu test, ID Sheet/Drive, link nội bộ hay tên dự án thật.
- Dùng placeholder `<...>` và ghi rõ trong README nếu thêm placeholder mới.

Mở issue hoặc pull request nếu bạn có đề xuất cải thiện.
