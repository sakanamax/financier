#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：程式語言 Linter 工具鏈規範 (language-linter-spec) 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/check_language_linter.py
# 版本編號：1.0.0
# 最後更新：2026-11-28
# 相容規範：specs/language-linter-spec.md (2026-11-28+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：僅針對本次 Git 新增或修改之檔案執行靜態語法檢查，不掃描未修改之歷史舊檔，亦不印出機密變數值。
# ==============================================================================

__version__ = "1.0.0"
__last_updated__ = "2026-11-28"
__spec_ref__ = "specs/language-linter-spec.md"

import ast
import json
import os
import re
import select
import shutil
import subprocess
import sys

# ── 1. 排除目錄與語言副檔名定義 ──
# 目的：僅排除第三方相依、版本庫與建置快取目錄，保留專案程式碼、scripts/ 與 .agents/ 自身受檢。
# 原因：確保測試腳本與門禁腳本本身修改時亦受語法與靜態品質保護，避免壞腳本進入版控。
EXCLUDE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    "chroma_db",
}
PHASE_DIRS = {"01_待實作", "02_實作中", "03_須建立文件_實作完成", "04_待刪除", "idea"}

PYTHON_EXTS = {".py"}
JS_TS_EXTS = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"}
PURE_JS_EXTS = {".js", ".mjs", ".cjs"}
SHELL_EXTS = {".sh", ".bash", ".zsh"}

DEFAULT_RUFF_ARGS = [
    "check",
    "--no-cache",
    "--select",
    "E,F,B",
    "--ignore",
    "E501,B008,E402,B905",
]
ESLINT_CONFIG_NAMES = (
    "eslint.config.js",
    "eslint.config.mjs",
    "eslint.config.cjs",
    ".eslintrc",
    ".eslintrc.js",
    ".eslintrc.cjs",
    ".eslintrc.json",
    ".eslintrc.yml",
    ".eslintrc.yaml",
)
BIOME_CONFIG_NAMES = ("biome.json", "biome.jsonc")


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
    for idx in range(1, len(parts) + 1):
        sub_dir = os.path.join(workspace_root, *parts[:idx])
        if os.path.abspath(sub_dir) != os.path.abspath(workspace_root) and os.path.isdir(
            os.path.join(sub_dir, ".git")
        ):
            return True
    return False


def get_workspace_path(context):
    # ── 2. 解析工作區目錄 ──
    workspace_paths = context.get("workspacePaths", [])
    if workspace_paths and os.path.exists(workspace_paths[0]):
        return workspace_paths[0]
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def get_modified_files(workspace_root):
    # ── 3. 取得本次 Git 新增或修改檔案（排除純刪除與獨立子 Repo） ──
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "status", "--porcelain"],
            cwd=workspace_root,
            capture_output=True,
            text=True,
            check=True,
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
            clean_parts = [p for p in filepath.rstrip("/\\").split("/") if p]
            if any(p in EXCLUDE_DIRS for p in clean_parts):
                continue
            if os.path.isdir(os.path.join(workspace_root, filepath)):
                for root, dirs, filenames in os.walk(os.path.join(workspace_root, filepath)):
                    dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
                    for fname in sorted(filenames):
                        full = os.path.join(root, fname)
                        rel = os.path.relpath(full, workspace_root)
                        files.append(rel)
            else:
                files.append(filepath)
        return files
    except Exception:
        return []


def filter_target_files(workspace_root, modified_files):
    # ── 4. 過濾受支援語言且非排除目錄之實體檔案 ──
    supported = PYTHON_EXTS | JS_TS_EXTS | SHELL_EXTS
    targets = []
    seen = set()
    for rel_path in modified_files:
        if rel_path in seen:
            continue
        seen.add(rel_path)
        parts = rel_path.split(os.sep)
        if any(part in EXCLUDE_DIRS for part in parts):
            continue
        if is_in_nested_repo(workspace_root, rel_path):
            continue
        _, ext = os.path.splitext(rel_path)
        if ext not in supported:
            continue
        full_path = os.path.join(workspace_root, rel_path)
        if os.path.isfile(full_path):
            targets.append(rel_path)
    return targets


# ==============================================================================
# 各語言檢查器實作
# ==============================================================================
def _has_ruff_config(project_dir):
    for cfg in ("ruff.toml", ".ruff.toml"):
        if os.path.isfile(os.path.join(project_dir, cfg)):
            return True
    pyproject = os.path.join(project_dir, "pyproject.toml")
    if os.path.isfile(pyproject):
        try:
            with open(pyproject, "r", encoding="utf-8") as f:
                content = f.read()
            if re.search(r"^\s*\[tool\.ruff(\.|\])", content, re.M):
                return True
        except Exception:
            return False
    return False


def _find_python_venv(workspace_root, project_dir):
    """回傳 (venv_dir, ruff_bin)；優先就近檢查子專案，再回退根目錄。"""
    candidates = [project_dir]
    if os.path.abspath(project_dir) != os.path.abspath(workspace_root):
        candidates.append(workspace_root)

    found_venv = None
    for base in candidates:
        for venv_name in (".venv", "venv"):
            venv_dir = os.path.join(base, venv_name)
            if os.path.isdir(venv_dir):
                if found_venv is None:
                    found_venv = venv_dir
                ruff_bin = os.path.join(venv_dir, "bin", "ruff")
                if os.path.isfile(ruff_bin) and os.access(ruff_bin, os.X_OK):
                    return venv_dir, ruff_bin
    return found_venv, None


def check_python_group(workspace_root, project_dir, rel_files):
    # ── 5. Python 檢查：有 .venv 強制使用 ruff（區分有無設定檔），無 .venv 退回 ast.parse ──
    venv_dir, ruff_bin = _find_python_venv(workspace_root, project_dir)
    if venv_dir and not ruff_bin:
        rel_venv = os.path.relpath(venv_dir, workspace_root)
        pip_path = os.path.join(rel_venv, "bin", "pip")
        return [
            f"- Python 門禁前置不足：偵測到虛擬環境 `{rel_venv}` 但尚未安裝 `ruff`。\n"
            f"  請執行 `{pip_path} install ruff`（嚴禁全域 pip install）後重新受檢。"
        ]

    if ruff_bin:
        abs_files = [os.path.join(workspace_root, f) for f in rel_files]
        if _has_ruff_config(project_dir):
            cmd = [ruff_bin, "check", *abs_files]
        elif project_dir != workspace_root and _has_ruff_config(workspace_root):
            cmd = [ruff_bin, "check", *abs_files]
        else:
            cmd = [ruff_bin, *DEFAULT_RUFF_ARGS, *abs_files]

        try:
            res = subprocess.run(
                cmd,
                cwd=project_dir,
                capture_output=True,
                text=True,
                timeout=15,
            )
            if res.returncode != 0:
                detail = (res.stdout.strip() or res.stderr.strip() or "ruff check 失敗")
                trimmed = "\n".join(detail.splitlines()[:30])
                return [f"- Python (`ruff check`) 發現靜態錯誤：\n```text\n{trimmed}\n```"]
        except subprocess.TimeoutExpired:
            return ["- Python (`ruff check`) 執行超時（超過 15 秒）"]
        return []

    # 無虛擬環境之輕量單檔專案：退回內建 ast.parse 檢查基礎語法
    errors = []
    for rel_path in rel_files:
        full_path = os.path.join(workspace_root, rel_path)
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                source = f.read()
            ast.parse(source, filename=rel_path)
        except SyntaxError as exc:
            errors.append(f"- Python 語法錯誤 (`{rel_path}:{exc.lineno}`)：{exc.msg}")
    return errors


def _find_nearest_package_dir(workspace_root, full_file_path):
    curr = os.path.dirname(os.path.abspath(full_file_path))
    root_abs = os.path.abspath(workspace_root)
    while True:
        if os.path.isfile(os.path.join(curr, "package.json")):
            return curr
        if curr == root_abs or os.path.dirname(curr) == curr:
            break
        curr = os.path.dirname(curr)
    return None


def check_js_ts_files(workspace_root, rel_files):
    # ── 6. JS / TS 檢查：有本地 Biome/ESLint 優先使用，純靜態 JS 使用 node --check ──
    errors = []
    by_pkg = {}
    standalone_js = []

    for rel_path in rel_files:
        full_path = os.path.join(workspace_root, rel_path)
        pkg_dir = _find_nearest_package_dir(workspace_root, full_path)
        if pkg_dir:
            by_pkg.setdefault(pkg_dir, []).append(rel_path)
        else:
            standalone_js.append(rel_path)

    for pkg_dir, pkg_files in by_pkg.items():
        biome_bin = os.path.join(pkg_dir, "node_modules", ".bin", "biome")
        eslint_bin = os.path.join(pkg_dir, "node_modules", ".bin", "eslint")
        has_biome_cfg = any(os.path.isfile(os.path.join(pkg_dir, c)) for c in BIOME_CONFIG_NAMES)
        has_eslint_cfg = any(os.path.isfile(os.path.join(pkg_dir, c)) for c in ESLINT_CONFIG_NAMES)
        abs_files = [os.path.join(workspace_root, f) for f in pkg_files]

        if os.path.isfile(biome_bin) and has_biome_cfg:
            res = subprocess.run(
                [biome_bin, "check", *abs_files],
                cwd=pkg_dir,
                capture_output=True,
                text=True,
                timeout=15,
            )
            if res.returncode != 0:
                detail = "\n".join((res.stdout.strip() or res.stderr.strip()).splitlines()[:25])
                errors.append(f"- JS/TS (`biome check`) 檢查未通過：\n```text\n{detail}\n```")
        elif os.path.isfile(eslint_bin) and has_eslint_cfg:
            res = subprocess.run(
                [eslint_bin, *abs_files],
                cwd=pkg_dir,
                capture_output=True,
                text=True,
                timeout=15,
            )
            if res.returncode != 0:
                detail = "\n".join((res.stdout.strip() or res.stderr.strip()).splitlines()[:25])
                errors.append(f"- JS/TS (`eslint`) 檢查未通過：\n```text\n{detail}\n```")
        else:
            for rel_path in pkg_files:
                if os.path.splitext(rel_path)[1] in PURE_JS_EXTS:
                    standalone_js.append(rel_path)

    node_bin = shutil.which("node")
    if node_bin and standalone_js:
        for rel_path in standalone_js:
            if os.path.splitext(rel_path)[1] not in PURE_JS_EXTS:
                continue
            full_path = os.path.join(workspace_root, rel_path)
            res = subprocess.run(
                [node_bin, "--check", full_path],
                cwd=workspace_root,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if res.returncode != 0:
                detail = (res.stderr.strip() or res.stdout.strip() or "語法錯誤")
                errors.append(f"- JavaScript (`node --check {rel_path}`) 語法錯誤：\n```text\n{detail}\n```")
    return errors


def _detect_shell_flavor(full_path):
    _, ext = os.path.splitext(full_path)
    if ext == ".zsh":
        return "zsh"
    if ext == ".bash":
        return "bash"
    try:
        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
            first_line = f.readline().strip()
        if first_line.startswith("#!"):
            if "zsh" in first_line:
                return "zsh"
            if "bash" in first_line:
                return "bash"
            if first_line.endswith("/sh") or " sh" in first_line:
                return "sh"
    except Exception:
        pass
    return "bash"


def check_shell_files(workspace_root, rel_files):
    # ── 7. Shell 檢查：必跑 sh/bash/zsh -n；若安裝 shellcheck 則額外攔截 error 等級錯誤 ──
    errors = []
    shellcheck_bin = shutil.which("shellcheck")

    for rel_path in rel_files:
        full_path = os.path.join(workspace_root, rel_path)
        flavor = _detect_shell_flavor(full_path)
        shell_bin = shutil.which(flavor) or shutil.which("sh")
        if shell_bin:
            res = subprocess.run(
                [shell_bin, "-n", full_path],
                cwd=workspace_root,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if res.returncode != 0:
                detail = (res.stderr.strip() or res.stdout.strip() or "Shell 語法錯誤")
                errors.append(f"- Shell (`{flavor} -n {rel_path}`) 語法損壞：\n```text\n{detail}\n```")
                continue

        # shellcheck 不支援 zsh（會誤報 SC1071），僅對 sh / bash 執行 error 等級檢查
        if shellcheck_bin and flavor in ("sh", "bash"):
            sc_res = subprocess.run(
                [shellcheck_bin, "--severity=error", full_path],
                cwd=workspace_root,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if sc_res.returncode != 0:
                detail = "\n".join((sc_res.stdout.strip() or sc_res.stderr.strip()).splitlines()[:25])
                errors.append(
                    f"- Shell (`shellcheck --severity=error {rel_path}`) 發現嚴重錯誤：\n```text\n{detail}\n```"
                )
    return errors


def run_linter_checks(workspace_root, modified_files):
    # ── 8. 依語言與子專案分組調度 Linter ──
    targets = filter_target_files(workspace_root, modified_files)
    if not targets:
        return []

    py_by_proj = {}
    js_ts_files = []
    sh_files = []

    for rel_path in targets:
        _, ext = os.path.splitext(rel_path)
        if ext in PYTHON_EXTS:
            sub = get_subproject_root(rel_path)
            proj_dir = os.path.join(workspace_root, sub) if sub else workspace_root
            py_by_proj.setdefault(proj_dir, []).append(rel_path)
        elif ext in JS_TS_EXTS:
            js_ts_files.append(rel_path)
        elif ext in SHELL_EXTS:
            sh_files.append(rel_path)

    violations = []
    for proj_dir, py_files in sorted(py_by_proj.items()):
        violations.extend(check_python_group(workspace_root, proj_dir, py_files))
    if js_ts_files:
        violations.extend(check_js_ts_files(workspace_root, js_ts_files))
    if sh_files:
        violations.extend(check_shell_files(workspace_root, sh_files))
    return violations


def main():
    # ── 9. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_language_linter.py v{__version__} ({__last_updated__})")
        return

    # ── 10. 主流程：非阻塞讀取 Stdin Context 並執行增量 Linter 門禁 ──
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
    violations = run_linter_checks(workspace_root, modified_files)

    if violations:
        reason_msg = (
            "【程式語言 Linter 靜態檢查未通過 (Stop 門禁攔截)】\n"
            + "\n".join(violations)
            + "\n\n請參考 `.agents/rules/language-linter-spec.md` 修正本次修改檔案之語法或靜態錯誤"
            "（嚴禁無故格式化未修改之歷史舊檔）。"
        )
        result = {"decision": "continue", "reason": reason_msg}
    else:
        result = {"decision": "allow"}

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
