#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：Git 指令與 Commit 格式規範 (git-commit-spec) PreToolUse 門禁檢查腳本
# 檔案路徑：.agents/scripts/check_git_command.py
# 版本編號：1.1.2
# 最後更新：2026-11-22
# 相容規範：specs/git-commit-spec.md (2026-07-26+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：僅檢查命令列參數，不輸出任何機密內容
# ==============================================================================

__version__ = "1.1.2"
__last_updated__ = "2026-11-22"
__spec_ref__ = "specs/git-commit-spec.md"

import sys
import select
import json
import os
import re
import shlex

# ── 1. 合法 Type 清單與常數設定 ──
VALID_TYPES = {"feat", "fix", "docs", "test", "refactor", "chore", "style", "perf", "build", "ci"}
COMMIT_INTENT_KEYWORDS = ["commit", "提交", "存檔", "/goal", "git commit"]

def is_user_initiated_commit(transcript_path):
    # ── 2. 檢查使用者最近的 Prompt 是否有指示 commit ──
    if not transcript_path or not os.path.isfile(transcript_path):
        return True

    try:
        with open(transcript_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        for line in reversed(lines):
            try:
                step = json.loads(line)
                if step.get("type") == "USER_INPUT":
                    content = step.get("content", "").lower()
                    return any(k in content for k in COMMIT_INTENT_KEYWORDS)
            except Exception:
                continue
    except Exception:
        pass
    return False

def parse_commit_message(cmd):
    # ── 3. 解析 git commit 指令中的訊息內容 ──
    messages = []
    try:
        tokens = shlex.split(cmd)
        i = 0
        while i < len(tokens):
            if tokens[i] == "-m" and i + 1 < len(tokens):
                messages.append(tokens[i + 1])
                i += 2
            else:
                i += 1
    except Exception:
        matches = re.findall(r'-m\s+["\'](.*?)["\']', cmd, re.DOTALL)
        if matches:
            messages = matches

    if not messages:
        return ""
    return "\n\n".join(messages)

def validate_commit_message_format(raw_msg):
    # ── 4. 驗證 Commit Message 是否符合 50/72 與規範 ──
    if not raw_msg.strip():
        return False, ["未找到 commit message 或訊息內容為空"]

    lines = raw_msg.splitlines()
    subject = lines[0].strip()
    errors = []

    # 檢查 Type 前綴
    match = re.match(r"^([a-z]+):\s*(.+)$", subject)
    if not match:
        errors.append("主旨 (Subject) 格式錯誤，必須為 `<type>: <中文主旨>`（例如：`feat: 新增...`）")
    else:
        commit_type = match.group(1)
        if commit_type not in VALID_TYPES:
            errors.append(f"不支援的 type: `{commit_type}`，僅支援：{', '.join(sorted(list(VALID_TYPES)))}")
        if len(subject) > 50:
            errors.append(f"主旨過長（{len(subject)} 字），規範上限為 50 個字")
        if subject.endswith((".", "。")):
            errors.append("主旨結尾不得加上句號")

    # 檢查 Body
    body_lines = lines[1:]
    while body_lines and not body_lines[0].strip():
        body_lines.pop(0)

    if not body_lines:
        errors.append("缺少 Body（依規範必須撰寫說明「做了什麼」與「為什麼」的中文 body）")
    else:
        for idx, bline in enumerate(body_lines, start=2):
            if len(bline) > 72:
                errors.append(f"Body 第 {idx} 行過長（{len(bline)} 字），規範上限每行 72 個字")

    if errors:
        return False, errors
    return True, []

def main():
    # ── 5. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_git_command.py v{__version__} ({__last_updated__})")
        return

    # ── 6. 主流程：讀取 PreToolUse Context 並執行安全審查 ──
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

    tool_call = context.get("toolCall", {})
    tool_name = tool_call.get("name", "")
    args = tool_call.get("args", {})
    cmd = args.get("CommandLine", "").strip()
    transcript_path = context.get("transcriptPath", "")

    if tool_name != "run_command" or not cmd:
        print(json.dumps({"decision": "allow"}))
        return

    # 檢查 1：攔截未經許可的分支建立
    if re.search(r"\bgit\s+(checkout\s+-b|switch\s+-c)\b", cmd) or \
       re.search(r"\bgit\s+branch\s+(?!-)([a-zA-Z0-9_][a-zA-Z0-9._/-]*)\b", cmd):
        result = {
            "decision": "ask",
            "reason": "【分支安全防護】偵測到建立新分支指令。依規範 AI 不得自行建立新分支，請確認是否授權建立。"
        }
        print(json.dumps(result, ensure_ascii=False))
        return

    # 檢查 2：攔截 git push
    if re.search(r"\bgit\s+push\b", cmd):
        result = {
            "decision": "ask",
            "reason": "【遠端推送防護】偵測到 git push 指令。依規範需經由使用者明確授權確認後方可推送。"
        }
        print(json.dumps(result, ensure_ascii=False))
        return

    # 檢查 3：攔截敏感檔案加入 git 版本控制（KeePassXC 規範防護）
    if re.search(r"\bgit\s+add\b", cmd):
        sensitive_match = re.search(r"(\.env(?!\.(example|sample|template))|[a-zA-Z0-9_\-]*(key|credential)[a-zA-Z0-9_\-]*\.json|\.pem|\.p12|\.pfx|id_rsa|id_ed25519)", cmd, re.IGNORECASE)
        if sensitive_match:
            result = {
                "decision": "deny",
                "reason": (
                    f"【敏感檔案資安防護 (PreToolUse 攔截)】\n"
                    f"偵測到試圖將敏感檔案 `{sensitive_match.group(1)}` 加入 git 版本控制！\n"
                    f"依據 `.agents/rules/keepass-spec.md` 規範：敏感檔案禁止進 git，請加入 .gitignore 並備份至 KeePassXC。"
                )
            }
            print(json.dumps(result, ensure_ascii=False))
            return

    # 檢查 4：檢驗 git commit
    if re.search(r"\bgit\s+commit\b", cmd):
        msg = parse_commit_message(cmd)
        valid, errors = validate_commit_message_format(msg)
        
        if not valid:
            reason_msg = (
                "【Git Commit 規範檢查未通過 (PreToolUse 攔截)】\n"
                + "\n".join(f"- {e}" for e in errors) + "\n\n"
                + "請參考 `.agents/rules/git-commit-spec.md` 調整 commit message 格式（50/72 原則、中文、合法 type 前綴、必填 body）後再次提交。"
            )
            result = {
                "decision": "deny",
                "reason": reason_msg
            }
            print(json.dumps(result, ensure_ascii=False))
            return

        if is_user_initiated_commit(transcript_path):
            result = {"decision": "allow"}
        else:
            result = {
                "decision": "ask",
                "reason": "Agent 準備執行 git commit，訊息格式驗證合格，請確認是否同意提交。"
            }
        print(json.dumps(result, ensure_ascii=False))
        return

    # 其餘指令放行
    print(json.dumps({"decision": "allow"}))

if __name__ == "__main__":
    main()
