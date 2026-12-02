#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：中文註解風格規範 (chinese-comment-style) 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/check_comment_style.py
# 版本編號：1.2.4
# 最後更新：2026-09-24
# 相容規範：specs/chinese-comment-style.md (2026-09-12+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：僅檢查專案內實質程式碼檔案，忽略 .git, .agents, .venv 等配置、依賴與獨立子 Repo
# ==============================================================================

__version__ = "1.2.4"
__last_updated__ = "2026-09-24"
__spec_ref__ = "specs/chinese-comment-style.md"

import sys
import select
import json
import os
import subprocess
import re

# ── 1. 常數與支援副檔名設定 ──
SUPPORTED_EXTS = {".py", ".sh", ".bash", ".zsh", ".yaml", ".yml", ".gitignore"}
EXCLUDE_DIRS = {
    ".git", ".agents", ".agent", ".codex", "openspec", ".gemini", ".antigravitycli", ".claude", "specs", "docs",
    "node_modules", ".venv", "venv", "__pycache__"
}

# 模組大框標記正則：例如 # ====================
MODULE_BOX_PATTERN = re.compile(r"^#\s*={5,}", re.MULTILINE)
# 函式步驟橫線標記正則：例如 # ── 1. 步驟 ── 或 # ---
STEP_LINE_PATTERN = re.compile(r"^#\s*(──|---).+?(──|---)", re.MULTILINE)

def is_in_nested_repo(workspace_root, rel_path):
    """檢查檔案路徑是否屬於其他獨立的子 Git Repo 或自身為獨立子 Repo"""
    clean_path = rel_path.strip().rstrip(os.sep)
    if not clean_path:
        return False
    parts = clean_path.split(os.sep)
    for i in range(1, len(parts) + 1):
        sub_dir = os.path.join(workspace_root, *parts[:i])
        if os.path.abspath(sub_dir) != os.path.abspath(workspace_root) and os.path.isdir(os.path.join(sub_dir, ".git")):
            return True
    return False

def get_workspace_path(context):
    # ── 2. 解析工作目錄 ──
    workspace_paths = context.get("workspacePaths", [])
    if workspace_paths and os.path.exists(workspace_paths[0]):
        return workspace_paths[0]
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def get_modified_files(workspace_root):
    # ── 3. 取得本次異動檔案清單 ──
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "status", "--porcelain"],
            cwd=workspace_root,
            capture_output=True,
            text=True,
            check=True
        )
        files = []
        for line in res.stdout.splitlines():
            if not line.strip():
                continue
            status = line[:2]
            if status.strip() == "D":
                continue
            filepath = line[3:].strip().strip('"')
            if " -> " in filepath:
                filepath = filepath.split(" -> ")[1].strip().strip('"')
            files.append(filepath)
        return files
    except Exception:
        return []

def should_check_file(workspace_root, filepath):
    # ── 4. 過濾檢查目標 ──
    parts = filepath.split(os.sep)
    for part in parts:
        if part in EXCLUDE_DIRS:
            return False
    
    if is_in_nested_repo(workspace_root, filepath):
        return False
    
    _, ext = os.path.splitext(filepath)
    filename = os.path.basename(filepath)
    if ext in SUPPORTED_EXTS or filename in {"Makefile", "Dockerfile", ".gitignore", "requirements.txt"}:
        return True
    return False

def validate_comment_style(full_path):
    # ── 5. 檢查檔案註解風格 ──
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return True, ""

    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines:
        return True, ""

    # 檢查 1：檔案開頭（前 10 行）是否有用途或標頭說明
    first_lines = lines[:10]
    has_header = any(line.startswith("#") for line in first_lines)
    if not has_header:
        return False, "檔案開頭缺少用途標頭註解"

    # 若檔案行數較長（> 25 行），要求必須包含區段或步驟標記
    if len(lines) > 25:
        has_module_box = bool(MODULE_BOX_PATTERN.search(content))
        has_step_line = bool(STEP_LINE_PATTERN.search(content))
        if not (has_module_box or has_step_line):
            return False, "檔案超過 25 行，但缺少模組大框 (# ===...===) 或步驟標記 (# ── 步驟 ──)"

    return True, ""

def main():
    # ── 6. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_comment_style.py v{__version__} ({__last_updated__})")
        return

    # ── 7. 主流程：讀取 Stdin 並執行檢驗 ──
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
    modified_files = get_modified_files(workspace_root)

    violations = []
    for rel_path in modified_files:
        if not should_check_file(workspace_root, rel_path):
            continue
        full_path = os.path.join(workspace_root, rel_path)
        if not os.path.isfile(full_path):
            continue

        valid, reason = validate_comment_style(full_path)
        if not valid:
            violations.append(f"- `{rel_path}`：{reason}")

    # ── 8. 輸出結果至 Stdout ──
    if violations:
        reason_msg = (
            "【中文註解風格規範檢查未通過】\n"
            + "\n".join(violations) + "\n\n"
            + "請參考 `.agents/rules/chinese-comment-style.md` 規範補齊中文註解說明（模組開頭 # ===...=== 或函式步驟 # ── ... ──）後再結束任務。"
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
