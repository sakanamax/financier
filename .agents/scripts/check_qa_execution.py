#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：QA 驗證規範 (qa-spec) 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/check_qa_execution.py
# 版本編號：1.2.5
# 最後更新：2026-11-22
# 相容規範：specs/qa-spec.md (2026-07-26+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：本腳本僅捕捉執行結果與 Exit Code，不印出任何含有機密金鑰的輸出內容
# ==============================================================================

__version__ = "1.2.5"
__last_updated__ = "2026-11-22"
__spec_ref__ = "specs/qa-spec.md"

import sys
import select
import json
import os
import subprocess

# ── 1. 排除與比對常數設定 ──
EXCLUDE_DIRS = {
    ".git", ".agents", ".agent", ".codex", "openspec", ".gemini", ".antigravitycli", ".claude", "specs", "docs", "scripts/qa",
    "node_modules", ".venv", "venv", "__pycache__"
}
PHASE_DIRS = {"01_待實作", "02_實作中", "03_須建立文件_實作完成", "04_待刪除", "idea"}
CODE_EXTS = {".py", ".sh", ".bash", ".zsh", ".yaml", ".yml"}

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
    # ── 2. 解析工作目錄 ──
    workspace_paths = context.get("workspacePaths", [])
    if workspace_paths and os.path.exists(workspace_paths[0]):
        return workspace_paths[0]
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def get_modified_files(workspace_root):
    # ── 3. 取得 git 異動與新增檔案（排除純刪除） ──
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

def has_code_changes(workspace_root, modified_files):
    # ── 4. 判斷是否有實質程式或設定變更（排除獨立子 Repo） ──
    for rel_path in modified_files:
        parts = rel_path.split(os.sep)
        if any(p in EXCLUDE_DIRS for p in parts):
            continue
        if is_in_nested_repo(workspace_root, rel_path):
            continue
        _, ext = os.path.splitext(rel_path)
        filename = os.path.basename(rel_path)
        if ext in CODE_EXTS or filename in {"Makefile", "Dockerfile"} or filename.startswith(".env"):
            return True
    return False

def find_qa_scripts(workspace_root, modified_files):
    # ── 5. 掃描根目錄與受影響子專案的 QA 入口 ──
    qa_dirs = [os.path.join(workspace_root, "scripts", "qa")]

    sub_roots = set()
    for f in modified_files:
        parts = f.split(os.sep)
        if any(p in EXCLUDE_DIRS for p in parts):
            continue
        if is_in_nested_repo(workspace_root, f):
            continue
        sub = get_subproject_root(f)
        if sub and not is_in_nested_repo(workspace_root, sub):
            sub_roots.add(sub)

    for sub in sub_roots:
        qa_dirs.append(os.path.join(workspace_root, sub, "scripts", "qa"))

    qa_scripts = []
    for d in qa_dirs:
        if not os.path.isdir(d):
            continue
        # qa_all.py 自行驗證每支 QA 已分類；外部 runtime／資料庫 QA
        # 只能在已取得授權與滿足前置條件時依 runbook 單獨執行。
        qa_all = os.path.join(d, "qa_all.py")
        if os.path.isfile(qa_all):
            if qa_all not in qa_scripts:
                qa_scripts.append(qa_all)
            continue
        for f in sorted(os.listdir(d)):
            if f.startswith("qa_") and (f.endswith(".py") or f.endswith(".sh") or f.endswith(".js")):
                full_p = os.path.join(d, f)
                if full_p not in qa_scripts:
                    qa_scripts.append(full_p)
    return qa_scripts

def run_qa_script(workspace_root, script_path):
    # ── 6. 執行單支 QA 腳本並取得結果 ──
    venv_python = os.path.join(workspace_root, ".venv", "bin", "python")
    python_bin = venv_python if os.path.isfile(venv_python) else sys.executable

    if script_path.endswith(".py"):
        cmd = [python_bin, script_path]
    elif script_path.endswith(".sh"):
        cmd = ["sh", script_path]
    else:
        cmd = ["node", script_path]

    try:
        res = subprocess.run(
            cmd,
            cwd=workspace_root,
            capture_output=True,
            text=True,
            timeout=30
        )
        return res.returncode, res.stdout, res.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "執行超時 (超過 30 秒)"
    except Exception as e:
        return 1, "", str(e)

def main():
    # ── 7. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_qa_execution.py v{__version__} ({__last_updated__})")
        return

    # ── 8. 主流程：讀取 Context 並執行 QA 門禁驗證 ──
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

    # 若無程式或設定變更，直接放行
    if not has_code_changes(workspace_root, modified_files):
        print(json.dumps({"decision": "allow"}))
        return

    qa_scripts = find_qa_scripts(workspace_root, modified_files)
    
    # 若有程式變更但 scripts/qa 下尚無任何 QA 腳本，提醒補寫
    if not qa_scripts:
        result = {
            "decision": "continue",
            "reason": (
                "【缺少 QA 驗證腳本 (Stop 門禁攔截)】\n"
                "本次任務異動了程式碼或環境配置，但 `scripts/qa/` 下尚未建立任何 `qa_*.py` 驗證腳本。\n"
                "依據 `.agents/rules/qa-spec.md` 規範，請先建立對應的 QA 驗證腳本並執行確認。"
            )
        }
        print(json.dumps(result, ensure_ascii=False))
        return

    # 依序執行所有 QA 腳本
    failed_reports = []
    for script in qa_scripts:
        rel_name = os.path.relpath(script, workspace_root)
        code, stdout, stderr = run_qa_script(workspace_root, script)
        if code != 0:
            output_msg = stdout.strip() or stderr.strip() or "未知錯誤"
            failed_reports.append(f"- `{rel_name}` (Exit Code: {code}):\n  {output_msg}")

    # ── 9. 輸出檢查結果至 Stdout ──
    if failed_reports:
        reason_msg = (
            "【QA 驗證未通過 (Stop 門禁攔截)】\n"
            + "\n".join(failed_reports) + "\n\n"
            + "依據 `.agents/rules/qa-spec.md` 規範：AI 必須在 QA 全部通過後才能聲稱完成。請修正問題後再次受檢。"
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
