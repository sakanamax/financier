#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：TODO 管理規範 (todo-spec) 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/check_todo_format.py
# 版本編號：1.2.1
# 最後更新：2026-11-22
# 相容規範：specs/todo-spec.md (2026-07-26+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：本腳本僅讀取 TODO.md 格式，不涉及機密設定
# ==============================================================================

__version__ = "1.2.1"
__last_updated__ = "2026-11-22"
__spec_ref__ = "specs/todo-spec.md"

import sys
import select
import json
import os
import subprocess
import re
from datetime import datetime

def get_workspace_path(context):
    # ── 2. 解析工作區目錄 ──
    workspace_paths = context.get("workspacePaths", [])
    if workspace_paths and os.path.exists(workspace_paths[0]):
        return workspace_paths[0]
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def is_todo_modified(workspace_root):
    # ── 3. 檢查 TODO.md 是否在本次 git 異動中 ──
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "status", "--porcelain"],
            cwd=workspace_root,
            capture_output=True,
            text=True,
            check=True
        )
        for line in res.stdout.splitlines():
            if not line.strip():
                continue
            filepath = line[3:].strip().strip('"')
            if filepath == "TODO.md":
                return True
        return False
    except Exception:
        return False

def validate_todo_content(content, todo_modified):
    # ── 4. 驗證 TODO.md 內容結構與規範 ──
    errors = []
    lines = content.splitlines()

    # 檢查 1：頂部最後更新日期
    date_match = re.search(r"^>\s*最後更新[：:]\s*(\d{4}-\d{2}-\d{2})", content, re.M)
    if not date_match:
        errors.append("頂部缺少 `> 最後更新：YYYY-MM-DD` 日期標記")
    elif todo_modified:
        current_date = datetime.now().strftime("%Y-%m-%d")
        recorded_date = date_match.group(1)
        if recorded_date != current_date:
            errors.append(f"頂部最後更新日期為 `{recorded_date}`，與今日日期 `{current_date}` 不符，請同步更新")

    # 檢查 2：禁止已完成勾選標記 (- [x])
    completed_items = [line.strip() for line in lines if re.match(r"^(\s*)-\s*\[[xX]\]", line)]
    if completed_items:
        errors.append(f"發現 {len(completed_items)} 個已完成標記 (`- [x]`)。依規範 `TODO.md` 僅列未完成項目，已結案項目應直接刪除並在來源文件標記 `[x]`")

    # 檢查 3：「（進行中）」標記唯一性
    in_progress_matches = re.findall(r"[（\(]進行中[）\)]", content)
    if len(in_progress_matches) > 1:
        errors.append(f"發現 {len(in_progress_matches)} 個子項目同時標註 `（進行中）`。依規範同一時間只能有一個進行中子項")

    # 檢查 4：父項目格式與子項拆分
    parent_indices = []
    for idx, line in enumerate(lines):
        if re.match(r"^-\s*\[\s*\]\s*\*\*", line):
            parent_indices.append((idx, line))

    for idx, (line_no, p_line) in enumerate(parent_indices):
        # 檢查父項是否包含來源文件連結
        if "→" not in p_line and "->" not in p_line:
            errors.append(f"第 {line_no + 1} 行父項目缺少指向來源文件的連結 (`→ [來源文件](...)`)")

        # 檢查該父項底下是否有縮排子項
        next_line_no = parent_indices[idx + 1][0] if idx + 1 < len(parent_indices) else len(lines)
        section_lines = lines[line_no + 1:next_line_no]
        subtasks = [line for line in section_lines if re.match(r"^\s{2,4}-\s*\[\s*\]", line)]
        if not subtasks:
            errors.append(f"第 {line_no + 1} 行父項目未拆分子項目。依規範必須將任務細化拆解為可獨立驗證的子項 (`  - [ ]`)")

    return errors

def main():
    # ── 5. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_todo_format.py v{__version__} ({__last_updated__})")
        return

    # ── 6. 主流程：讀取 Context 並執行 TODO 門禁驗證 ──
    # ── 讀取 Stdin Context（防阻塞與環境自適應） ──
    context = {}
    if not sys.stdin.isatty():
        try:
            rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
            if rlist:
                raw_input = sys.stdin.read()
                context = json.loads(raw_input) if raw_input.strip() else {}
        except Exception:
            context = {}

    workspace_root = get_workspace_path(context)
    todo_path = os.path.join(workspace_root, "TODO.md")

    if not os.path.isfile(todo_path):
        print(json.dumps({"decision": "allow"}))
        return

    todo_modified = is_todo_modified(workspace_root)
    try:
        with open(todo_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    errors = validate_todo_content(content, todo_modified)

    # ── 7. 輸出檢查結果至 Stdout ──
    if errors:
        reason_msg = (
            "【TODO.md 待辦規範檢查未通過 (Stop 門禁攔截)】\n"
            + "\n".join(f"- {e}" for e in errors) + "\n\n"
            + "請參考 `.agents/rules/todo-spec.md` 規範修正 TODO.md 後再結束任務。"
        )
        result = {
            "decision": "continue",
            "reason": reason_msg
        }
    else:
        result = {
            "decision": "allow"
        }

    print(json.dumps(result, ensure_ascii=False))

if __name__ == "__main__":
    main()
