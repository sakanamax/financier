#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：AI 開發規範 (dev-spec) 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/check_dev_spec.py
# 版本編號：1.2.4
# 最後更新：2026-11-22
# 相容規範：specs/dev-spec.md (2026-07-26+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：本腳本僅讀取環境變數的 Key 名稱進行比對，禁止印出或記錄變數的值 (Value)
# ==============================================================================

__version__ = "1.2.4"
__last_updated__ = "2026-11-22"
__spec_ref__ = "specs/dev-spec.md"

import sys
import select
import json
import os
import subprocess
import re

# ── 1. 成對檢查的環境變數檔案清單 ──
ENV_PAIRS = [
    (".env", ".env.example"),
    (".env.container", ".env.container.example"),
    (".env.local", ".env.local.example"),
    (".env.vm", ".env.vm.example")
]

EXCLUDE_DIRS = {
    ".git", ".agents", ".agent", ".codex", "openspec", ".gemini", ".antigravitycli", ".claude", "specs", "docs",
    "node_modules", ".venv", "venv", "__pycache__"
}
PHASE_DIRS = {"01_待實作", "02_實作中", "03_須建立文件_實作完成", "04_待刪除", "idea"}
CODE_EXTENSIONS = {".py", ".sh", ".bash", ".zsh", ".yaml", ".yml"}

def get_subproject_root(rel_path):
    """解析檔案所屬的子專案根目錄（若屬於階段目錄下的專案）"""
    parts = rel_path.split(os.sep)
    if len(parts) >= 2 and parts[0] in PHASE_DIRS:
        return os.path.join(parts[0], parts[1])
    return ""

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
    # ── 2. 解析工作區目錄 ──
    workspace_paths = context.get("workspacePaths", [])
    if workspace_paths and os.path.exists(workspace_paths[0]):
        return workspace_paths[0]
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def get_modified_files(workspace_root):
    # ── 3. 取得 git 異動與新增檔案（回傳 (status, filepath) 清單） ──
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "status", "--porcelain"],
            cwd=workspace_root,
            capture_output=True,
            text=True,
            check=True
        )
        entries = []
        for line in res.stdout.splitlines():
            if not line.strip():
                continue
            status = line[:2]
            filepath = line[3:].strip().strip('"')
            if " -> " in filepath:
                filepath = filepath.split(" -> ")[1].strip().strip('"')
            entries.append((status, filepath))
        return entries
    except Exception:
        return []

def extract_env_keys(file_path):
    # ── 4. 安全提取 Env Key（僅比對 Key，不讀取 Value） ──
    keys = set()
    if not os.path.isfile(file_path):
        return keys
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                match = re.match(r"^([A-Z0-9_]+)=", line)
                if match:
                    keys.add(match.group(1))
    except Exception:
        pass
    return keys

def check_env_alignment(workspace_root):
    # ── 5. 檢驗 Env 與 Example 檔 Key 對齊狀態 ──
    mismatches = []
    for actual_file, example_file in ENV_PAIRS:
        act_path = os.path.join(workspace_root, actual_file)
        exp_path = os.path.join(workspace_root, example_file)
        
        # 若兩者皆存在，或任一存在時進行比對
        if os.path.exists(act_path) and os.path.exists(exp_path):
            act_keys = extract_env_keys(act_path)
            exp_keys = extract_env_keys(exp_path)
            
            missing_in_example = act_keys - exp_keys
            missing_in_actual = exp_keys - act_keys
            
            if missing_in_example or missing_in_actual:
                err_parts = []
                if missing_in_example:
                    err_parts.append(f"{example_file} 缺少 key: {sorted(list(missing_in_example))}")
                if missing_in_actual:
                    err_parts.append(f"{actual_file} 缺少 key: {sorted(list(missing_in_actual))}")
                mismatches.append(f"- `{actual_file}` 與 `{example_file}` 未對齊（{'; '.join(err_parts)}）")
    return mismatches

def validate_log_content(workspace_root, rel_log_path):
    """驗證指定的 validation_log.md 檔案格式與必填欄位"""
    full_path = os.path.join(workspace_root, rel_log_path)
    if not os.path.isfile(full_path):
        return [f"- `{rel_log_path}` 檔案不存在。"]
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        required_fields = ["環境：", "目的：", "操作：", "結果：", "問題：", "處置：", "後續："]
        missing_fields = [field for field in required_fields if field not in content]
        if missing_fields:
            return [f"- `{rel_log_path}` 缺少規範必填欄位：{', '.join(missing_fields)}。"]
    except Exception as e:
        return [f"- 讀取 `{rel_log_path}` 失敗：{e}"]
    return []

def check_validation_log_update(workspace_root, modified_entries):
    # ── 6. 檢驗程式變更時是否有同步更新操作日誌 ──
    # 按子專案分組收集實質變更的程式碼檔案（排除純刪除、配置目錄與獨立子 repo）
    all_modified_paths = {p for _, p in modified_entries}
    code_by_project = {}

    for status, rel_path in modified_entries:
        # 純刪除/檔案搬離（狀態為 D）豁免，不視為新建或改動功能
        if status.strip() == "D":
            continue
        parts = rel_path.split(os.sep)
        if any(p in EXCLUDE_DIRS for p in parts):
            continue
        if is_in_nested_repo(workspace_root, rel_path):
            continue
        _, ext = os.path.splitext(rel_path)
        filename = os.path.basename(rel_path)
        if ext in CODE_EXTENSIONS or filename in {"Makefile", "Dockerfile"} or filename.startswith(".env"):
            sub_root = get_subproject_root(rel_path)
            code_by_project.setdefault(sub_root, []).append(rel_path)

    if not code_by_project:
        return []

    errors = []
    root_log = "docs/deployment/validation_log.md"

    for sub_root in code_by_project:
        candidates = []
        if sub_root:
            sub_log = os.path.join(sub_root, "docs", "deployment", "validation_log.md")
            candidates.append(sub_log)
        candidates.append(root_log)

        # 檢查 candidates 中是否有任一檔案被更新
        updated_log = next((c for c in candidates if c in all_modified_paths), None)
        if not updated_log:
            if sub_root:
                errors.append(
                    f"- 子專案 `{sub_root}` 有程式碼或配置異動，但未記錄於 `{candidates[0]}` 或 `{root_log}`。\n"
                    f"  請依 `dev-spec.md` 規則二更新驗證日誌（包含環境、目的、操作、結果、問題、處置、後續）。"
                )
            else:
                errors.append(
                    f"- 根目錄有程式碼或配置異動，但未記錄於 `{root_log}`。\n"
                    f"  請依 `dev-spec.md` 規則二更新驗證日誌（包含環境、目的、操作、結果、問題、處置、後續）。"
                )
        else:
            fmt_errors = validate_log_content(workspace_root, updated_log)
            if fmt_errors:
                errors.extend(fmt_errors)

    return errors

def check_hook_changelog_update(workspace_root, modified_entries):
    # ── 7. 檢驗 Hook 腳本變更時是否有同步更新 CHANGELOG.md (antigravity-hook-spec) ──
    all_paths = [p for _, p in modified_entries]
    hook_modified = any(
        (f.startswith(".agents/scripts/") or f.startswith(".agents/rules/")) and (f.endswith(".py") or f.endswith(".md"))
        for f in all_paths
    )
    if not hook_modified:
        return []

    changelog_path = ".agents/CHANGELOG.md"
    if changelog_path not in all_paths:
        return [
            f"- 本次任務修改了 `.agents/` 門禁腳本或規則，但未記錄於 `{changelog_path}`。\n"
            f"  請依 `antigravity-hook-spec.md` 規範更新 CHANGELOG.md（包含版本總表、更新日期與演進紀錄）。"
        ]
    return []

def main():
    # ── 8. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_dev_spec.py v{__version__} ({__last_updated__})")
        return

    # ── 9. 主流程：讀取 Context 並執行規範檢查 ──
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

    # 執行 Env 範例檔對齊檢查
    env_errors = check_env_alignment(workspace_root)
    if env_errors:
        violations.extend(env_errors)

    # 執行 Validation Log 記錄檢查
    log_errors = check_validation_log_update(workspace_root, modified_files)
    if log_errors:
        violations.extend(log_errors)

    # 執行 Hook CHANGELOG 記錄檢查
    hook_errors = check_hook_changelog_update(workspace_root, modified_files)
    if hook_errors:
        violations.extend(hook_errors)

    # ── 10. 輸出結果至 Stdout ──
    if violations:
        reason_msg = (
            "【AI 開發規範 (dev-spec) 檢查未通過】\n"
            + "\n".join(violations) + "\n\n"
            + "請參考 `.agents/rules/dev-spec.md` 修正以上問題後再結束任務。"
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
