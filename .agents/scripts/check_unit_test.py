#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：單元測試規範 (unit-test-spec) 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/check_unit_test.py
# 版本編號：1.2.4
# 最後更新：2026-11-22
# 相容規範：specs/unit-test-spec.md (2026-07-26+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：僅捕捉測試結果與 Exit Code，不印出任何機密資訊
# ==============================================================================

__version__ = "1.2.4"
__last_updated__ = "2026-11-22"
__spec_ref__ = "specs/unit-test-spec.md"

import sys
import select
import json
import os
import subprocess

# ── 1. 排除目錄與支援副檔名 ──
EXCLUDE_DIRS = {
    ".git", ".agents", ".agent", ".codex", "openspec", ".gemini", ".antigravitycli", ".claude", "specs", "docs", "scripts/qa", "scripts/test", "tests",
    "node_modules", ".venv", "venv", "__pycache__"
}
PHASE_DIRS = {"01_待實作", "02_實作中", "03_須建立文件_實作完成", "04_待刪除", "idea"}
CODE_EXTENSIONS = {".py", ".ts", ".js", ".go", ".sh"}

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
    # ── 3. 取得本次 git 異動檔案 ──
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

def has_logic_changes(workspace_root, modified_files):
    # ── 4. 判斷是否有實質邏輯程式碼異動（排除獨立子 Repo） ──
    for rel_path in modified_files:
        parts = rel_path.split(os.sep)
        if any(p in EXCLUDE_DIRS for p in parts):
            continue
        if is_in_nested_repo(workspace_root, rel_path):
            continue
        _, ext = os.path.splitext(rel_path)
        if ext in CODE_EXTENSIONS:
            return True
    return False

def run_python_unit_tests(workspace_root, modified_files):
    # ── 5. 自動探索並執行 Python 單元測試 ──
    # 檢查是否有 Python 邏輯異動（語言對齊：非 Python 異動不觸發 Python 單元測試）
    has_root_py_change = False
    sub_roots = set()

    for f in modified_files:
        parts = f.split(os.sep)
        if any(p in EXCLUDE_DIRS for p in parts):
            continue
        if is_in_nested_repo(workspace_root, f):
            continue
        _, ext = os.path.splitext(f)
        if ext == ".py":
            sub = get_subproject_root(f)
            if sub:
                if not is_in_nested_repo(workspace_root, sub):
                    sub_roots.add(sub)
            else:
                has_root_py_change = True

    test_targets = []
    # 根目錄測試目錄（僅在根目錄有 Python 異動時執行）
    if has_root_py_change:
        for candidate in [os.path.join("scripts", "test"), "tests"]:
            full_candidate = os.path.join(workspace_root, candidate)
            if os.path.isdir(full_candidate):
                test_targets.append((candidate, workspace_root))

    # 子專案測試目錄（僅在該子專案有 Python 異動時執行）
    for sub in sorted(sub_roots):
        sub_full_path = os.path.join(workspace_root, sub)
        for rel_test in [os.path.join("scripts", "test"), "tests"]:
            full_candidate = os.path.join(sub_full_path, rel_test)
            if os.path.isdir(full_candidate):
                test_targets.append((rel_test, sub_full_path))

    if not test_targets:
        return 0, "", ""

    venv_python = os.path.join(workspace_root, ".venv", "bin", "python")
    python_bin = venv_python if os.path.isfile(venv_python) else sys.executable

    combined_out = []
    combined_err = []
    for rel_t_dir, run_cwd in test_targets:
        sub_venv_python = os.path.join(run_cwd, ".venv", "bin", "python")
        target_python = sub_venv_python if os.path.isfile(sub_venv_python) else python_bin

        # 自適應偵測專案是否安裝 pytest
        has_pytest = False
        try:
            pytest_check = subprocess.run(
                [target_python, "-m", "pytest", "--version"],
                capture_output=True,
                cwd=run_cwd,
                timeout=5
            )
            if pytest_check.returncode == 0:
                has_pytest = True
        except Exception:
            has_pytest = False

        if has_pytest:
            cmd = [target_python, "-m", "pytest", rel_t_dir]
        else:
            cmd = [target_python, "-m", "unittest", "discover", "-s", rel_t_dir, "-p", "test_*.py"]

        test_env = os.environ.copy()
        current_pythonpath = test_env.get("PYTHONPATH", "")
        test_env["PYTHONPATH"] = f"{run_cwd}:{current_pythonpath}" if current_pythonpath else run_cwd

        try:
            res = subprocess.run(
                cmd,
                cwd=run_cwd,
                env=test_env,
                capture_output=True,
                text=True,
                timeout=30
            )
            if res.returncode != 0:
                return res.returncode, res.stdout, res.stderr
            if res.stdout:
                combined_out.append(res.stdout)
            if res.stderr:
                combined_err.append(res.stderr)
        except subprocess.TimeoutExpired:
            return 124, "", f"測試目錄 `{os.path.join(run_cwd, rel_t_dir)}` 執行超時 (超過 30 秒)"
        except Exception as e:
            return 1, "", str(e)

    return 0, "\n".join(combined_out), "\n".join(combined_err)

def main():
    # ── 6. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_unit_test.py v{__version__} ({__last_updated__})")
        return

    # ── 7. 主流程：讀取 Context 並執行單元測試驗收 ──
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

    # 若無實質邏輯異動，直接放行
    if not has_logic_changes(workspace_root, modified_files):
        print(json.dumps({"decision": "allow"}))
        return

    # 執行 Python 單元測試
    code, stdout, stderr = run_python_unit_tests(workspace_root, modified_files)

    # ── 8. 輸出檢查結果至 Stdout ──
    if code != 0:
        error_msg = stdout.strip() or stderr.strip() or "單元測試未通過"
        reason_msg = (
            "【Unit Test 驗證未通過 (Stop 門禁攔截)】\n"
            f"單元測試執行失敗 (Exit Code: {code})：\n\n"
            f"```text\n{error_msg}\n```\n\n"
            "依據 `.agents/rules/unit-test-spec.md` 規範：AI 必須在單元測試全部通過後才能聲稱完成。請修正問題後再次受檢。"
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
