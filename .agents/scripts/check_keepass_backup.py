#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：KeePassXC 備份與敏感檔案資安檢查腳本
# 檔案路徑：.agents/scripts/check_keepass_backup.py
# 版本編號：1.2.3
# 最後更新：2026-09-24
# 相容規範：specs/keepass-spec.md (2026-09-12+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# ==============================================================================

__version__ = "1.2.3"
__last_updated__ = "2026-09-24"
__spec_ref__ = "specs/keepass-spec.md"

import sys
import select
import json
import os
import subprocess
import re

# ── 1. 敏感檔案特徵與排除目錄 ──
SENSITIVE_FILE_PATTERNS = [
    r"^\.env(\.[a-zA-Z0-9_\-]+)?$",       # .env, .env.local, .env.production (但不含 .example)
    r"^.*(key|credential).*\.json$",       # sa-key.json, credentials.json
    r"^.*\.(pem|p12|pfx|key)$",             # 憑證與私鑰
    r"^id_(rsa|ed25519|ecdsa)$"             # SSH 私鑰
]

EXCLUDE_EXTS = {".example", ".sample", ".template", ".md", ".py", ".sh", ".txt", ".ini"}
EXCLUDE_DIRS = {".git", ".agents", ".agent", ".codex", "openspec", ".gemini", ".antigravitycli", ".claude", "specs", "docs", "node_modules", ".venv", "venv", "__pycache__"}


def get_workspace_path(context):
    """取得工作區根目錄路徑"""
    workspace_paths = context.get("workspacePaths", [])
    if workspace_paths and os.path.exists(workspace_paths[0]):
        return workspace_paths[0]
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def is_sensitive_file(filename):
    """判斷檔名是否符合敏感檔案特徵"""
    for ext in EXCLUDE_EXTS:
        if filename.endswith(ext):
            return False

    for pattern in SENSITIVE_FILE_PATTERNS:
        if re.match(pattern, filename, re.IGNORECASE):
            return True
    return False


def find_sensitive_files(workspace_root):
    """掃描工作區內所有實際存在的敏感檔案"""
    sensitive_files = []
    for root, dirs, files in os.walk(workspace_root):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for f in files:
            if is_sensitive_file(f):
                rel_path = os.path.relpath(os.path.join(root, f), workspace_root)
                sensitive_files.append(rel_path)
    return sensitive_files


def check_git_ignored(workspace_root, rel_path):
    """使用 git check-ignore 驗證檔案是否被 .gitignore 排除"""
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "check-ignore", "-q", rel_path],
            cwd=workspace_root,
            capture_output=True
        )
        return res.returncode == 0
    except Exception:
        return False


def find_integration_doc(workspace_root):
    """尋找專案的主整合文件（優先 README.md，次為 runbook.md）"""
    candidates = [
        os.path.join(workspace_root, "README.md"),
        os.path.join(workspace_root, "docs", "deployment", "runbook.md"),
        os.path.join(workspace_root, "docs", "runbook.md")
    ]
    for doc in candidates:
        if os.path.isfile(doc):
            return doc
    return None


def verify_keepass_documentation(workspace_root, sensitive_files):
    """驗證整合文件中是否具備 KeePassXC 備份區塊與現存敏感檔案清單"""
    doc_path = find_integration_doc(workspace_root)
    if not doc_path:
        return ["專案根目錄缺少主說明文件（如 README.md），無法驗證 KeePassXC 備份說明區段。"]

    rel_doc = os.path.relpath(doc_path, workspace_root)
    try:
        with open(doc_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except Exception as e:
        return [f"無法讀取說明文件 {rel_doc}：{str(e)}"]

    errors = []

    # 驗證是否包含「需要備份的檔案」標題區塊
    section_pattern = r"#+\s*.*需要備份的檔案.*"
    match = re.search(section_pattern, content)
    if not match:
        errors.append(
            f"說明文件 `{rel_doc}` 缺少標準備份區塊標題（如 `## 🔐 需要備份的檔案（不進 git）`）。"
        )
        return errors

    # 擷取該區段底下的內容
    section_start = match.start()
    subsequent_section = re.search(r"\n#+\s+[^\n]+", content[section_start + 1:])
    section_end = (section_start + 1 + subsequent_section.start()) if subsequent_section else len(content)
    section_text = content[section_start:section_end]

    # 驗證每個現存實體敏感檔是否列在表格或清單中
    for s_file in sensitive_files:
        basename = os.path.basename(s_file)
        # 尋找檔案名稱是否存在於該區段（例如 `.env` 或路徑）
        file_pattern = rf"(`{re.escape(basename)}`|{re.escape(basename)}|`{re.escape(s_file)}`|{re.escape(s_file)})"
        if not re.search(file_pattern, section_text):
            errors.append(
                f"敏感檔案 `{s_file}` 實體存在，但未登錄於 `{rel_doc}` 的「需要備份的檔案」表格中。"
            )

    return errors


def main():
    # 支援 CLI --version 與 -v
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"{os.path.basename(__file__)} v{__version__} ({__last_updated__})")
        return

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
    sensitive_files = find_sensitive_files(workspace_root)

    # ── 防線 1：檢查是否被 .gitignore 排除 ──
    unignored_files = []
    for s_file in sensitive_files:
        if not check_git_ignored(workspace_root, s_file):
            unignored_files.append(s_file)

    # ── 防線 2 & 3：若存在實體敏感檔案，檢查文件備份區段與表格完整性 ──
    doc_errors = []
    if sensitive_files:
        doc_errors = verify_keepass_documentation(workspace_root, sensitive_files)

    # ── 彙整結果 ──
    if unignored_files or doc_errors:
        reasons = ["【KeePassXC 規範與資安防護門禁檢查未通過】"]
        if unignored_files:
            reasons.append("1. 敏感檔案未被 .gitignore 排除：")
            reasons.extend(f"   - `{f}`" for f in unignored_files)
        if doc_errors:
            reasons.append("2. 說明文件 KeePassXC 備份區段缺失或不完整：")
            reasons.extend(f"   - {err}" for err in doc_errors)

        reasons.append("\n依據 `specs/keepass-spec.md` 規範：")
        reasons.append("1. 含有密鑰或環境設定的檔案絕對禁止進 git，請先將其加入 `.gitignore`。")
        reasons.append("2. 專案主文件（如 `README.md`）必須包含「🔐 需要備份的檔案（不進 git）」標準表格並列出所有現存敏感檔。")
        reasons.append(f"3. 請確認已在 KeePassXC 建立備份 Entry（標題建議：`{os.path.basename(workspace_root)}/<檔名>`）。")

        result = {
            "decision": "continue",
            "reason": "\n".join(reasons)
        }
    else:
        result = {
            "decision": "allow"
        }

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
