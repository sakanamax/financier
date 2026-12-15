#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：Git 指令與 Commit 格式規範 (git-commit-spec) PreToolUse 門禁檢查腳本
# 檔案路徑：.agents/scripts/check_git_command.py
# 版本編號：1.2.0
# 最後更新：2026-12-15
# 相容規範：specs/git-commit-spec.md (2026-12-15+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# 注意：僅檢查命令列參數，不輸出任何機密內容
# ==============================================================================

__version__ = "1.2.0"
__last_updated__ = "2026-12-15"
__spec_ref__ = "specs/git-commit-spec.md"

import json
import os
import re
import select
import shlex
import sys

# ── 1. 合法 Type 清單與常數設定 ──
VALID_TYPES = {"feat", "fix", "docs", "test", "refactor", "chore", "style", "perf", "build", "ci"}
COMMIT_INTENT_KEYWORDS = ("commit", "提交", "存檔")
GOAL_START_KEYWORDS = ("/goal", "goal-spec")
GOAL_STOP_KEYWORDS = (
    "stop goal",
    "cancel goal",
    "stop the current goal",
    "停止 goal",
    "取消 goal",
    "停止目前 goal",
    "取消目前 goal",
)
FORCE_PUSH_KEYWORDS = ("--force", "force push", "強制推送", "強制 push")

GIT_GLOBAL_OPTS_WITH_ARG = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--config-env",
}
BRANCH_NON_CREATE_FLAGS = {
    "-d",
    "-D",
    "--delete",
    "-m",
    "-M",
    "--move",
    "-l",
    "--list",
    "-a",
    "--all",
    "-r",
    "--remotes",
    "--show-current",
    "-v",
    "-vv",
    "--verbose",
    "--merged",
    "--no-merged",
    "--contains",
    "--no-contains",
    "--points-at",
    "-u",
    "--set-upstream-to",
    "--unset-upstream",
    "--edit-description",
    "-h",
    "--help",
}
SENSITIVE_FILE_RE = re.compile(
    r"(^|/)"
    r"(\.env(?!\.(example|sample|template)$)"
    r"|[a-zA-Z0-9._-]*(key|credential)[a-zA-Z0-9._-]*\.json"
    r"|[a-zA-Z0-9._-]*\.(pem|p12|pfx|keystore)"
    r"|id_rsa|id_ed25519)$",
    re.IGNORECASE,
)


def split_shell_clauses(cmd):
    # ── 2. 以 shlex 拆解複合 Shell 子句（保留引號內文字與換行） ──
    lexer = shlex.shlex(cmd, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = False
    lexer.whitespace = " \t\r"
    clauses = []
    current = []
    for tok in lexer:
        if tok in {";", "&&", "||", "|", "&", "\n"} or set(tok) <= {";", "&", "|"}:
            if current:
                clauses.append(current)
                current = []
        else:
            current.append(tok)
    if current:
        clauses.append(current)
    return clauses


def extract_git_invocations(cmd):
    # ── 3. 從各子句抽取實際執行的 (git_subcommand, sub_args) 清單 ──
    clauses = split_shell_clauses(cmd)
    invocations = []
    for tokens in clauses:
        idx = 0
        while idx < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[idx]):
            idx += 1
        if idx < len(tokens) and os.path.basename(tokens[idx]) == "env":
            idx += 1
            while idx < len(tokens) and (
                tokens[idx].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[idx])
            ):
                idx += 1
        if idx >= len(tokens) or os.path.basename(tokens[idx]) != "git":
            continue

        idx += 1
        while idx < len(tokens):
            tok = tokens[idx]
            if tok in GIT_GLOBAL_OPTS_WITH_ARG:
                idx += 2
            elif tok.startswith("-"):
                idx += 1
            else:
                invocations.append((tok, tokens[idx + 1 :]))
                break
    return invocations


def is_branch_creation(subcmd, sub_args):
    # ── 4. 判定是否為建立新分支操作 ──
    args_before_sep = []
    for arg in sub_args:
        if arg == "--":
            break
        args_before_sep.append(arg)

    if subcmd in {"checkout", "switch"}:
        return any(a in {"-b", "-B", "-c", "-C", "--create", "--force-create"} for a in args_before_sep)
    if subcmd == "worktree":
        return bool(args_before_sep and args_before_sep[0] == "add" and any(a in {"-b", "-B"} for a in args_before_sep))
    if subcmd == "branch":
        if any(a in BRANCH_NON_CREATE_FLAGS for a in args_before_sep):
            return False
        if any(a.startswith(("--list=", "--merged=", "--no-merged=", "--contains=", "--points-at=", "-u=")) for a in args_before_sep):
            return False
        positional = [a for a in args_before_sep if not a.startswith("-")]
        return len(positional) >= 1
    return False


def is_force_push(subcmd, sub_args):
    # ── 5. 判定是否為 Force Push 操作 ──
    if subcmd != "push":
        return False
    for arg in sub_args:
        if arg == "--":
            break
        if arg in {"-f", "--force"} or arg.startswith(("--force-with-lease", "--force-if-includes")):
            return True
        if arg.startswith("+") and len(arg) > 1:
            return True
    return False


def find_sensitive_add_target(sub_args):
    # ── 6. 檢查 git add 參數是否包含敏感檔案 ──
    for arg in sub_args:
        if arg.startswith("-") and arg != "--":
            continue
        if arg == "--":
            continue
        cleaned = arg.strip().rstrip("/")
        if SENSITIVE_FILE_RE.search(cleaned):
            return cleaned
    return None


def extract_commit_message_from_args(sub_args):
    # ── 7. 從 git commit 子命令參數擷取 -m / --message 內容 ──
    messages = []
    idx = 0
    while idx < len(sub_args):
        arg = sub_args[idx]
        if arg in {"-m", "--message"} and idx + 1 < len(sub_args):
            messages.append(sub_args[idx + 1])
            idx += 2
        elif arg.startswith("--message="):
            messages.append(arg.split("=", 1)[1])
            idx += 1
        elif arg.startswith("-m") and len(arg) > 2:
            messages.append(arg[2:])
            idx += 1
        else:
            idx += 1
    return "\n\n".join(messages)


def validate_commit_message_format(raw_msg):
    # ── 8. 驗證 Commit Message 是否符合 50/72 與規範 ──
    if not raw_msg.strip():
        return False, ["未找到 commit message（請使用 `-m` 提供訊息）或訊息內容為空"]

    lines = raw_msg.splitlines()
    subject = lines[0].strip()
    errors = []

    match = re.match(r"^([a-z]+):\s*(.+)$", subject)
    if not match:
        errors.append("主旨 (Subject) 格式錯誤，必須為 `<type>: <中文主旨>`（例如：`feat: 新增...`）")
    else:
        commit_type = match.group(1)
        if commit_type not in VALID_TYPES:
            errors.append(f"不支援的 type: `{commit_type}`，僅支援：{', '.join(sorted(VALID_TYPES))}")
        if len(subject) > 50:
            errors.append(f"主旨過長（{len(subject)} 字），規範上限為 50 個字")
        if subject.endswith((".", "。")):
            errors.append("主旨結尾不得加上句號")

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


def read_user_inputs(context):
    # ── 9. 讀取對話紀錄與當輪最新使用者輸入（相容 /goal 跨回合判定） ──
    last_input = (context.get("lastUserInput") or "").strip()
    transcript_path = context.get("transcriptPath", "")
    history = []

    if transcript_path and os.path.isfile(transcript_path):
        try:
            with open(transcript_path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        step = json.loads(line)
                        if step.get("type") == "USER_INPUT":
                            text = (step.get("content") or "").strip()
                            if text:
                                history.append(text)
                    except Exception:
                        continue
        except Exception:
            pass

    if last_input and (not history or history[-1] != last_input):
        history.append(last_input)

    latest = last_input if last_input else (history[-1] if history else "")
    goal_active = False
    for entry in history:
        low = entry.lower()
        if any(k in low for k in GOAL_START_KEYWORDS):
            goal_active = True
        elif goal_active and any(k in low for k in GOAL_STOP_KEYWORDS):
            goal_active = False

    return latest.lower(), goal_active


def evaluate_command(cmd, context):
    # ── 10. 兩階段審查：先執行全部硬性 deny，再判定單一高風險動作授權 ──
    try:
        invocations = extract_git_invocations(cmd)
    except ValueError:
        if re.search(r"\bgit\b", cmd):
            return {
                "decision": "deny",
                "reason": "【Git 指令解析失敗 (PreToolUse 攔截)】Shell 引號結構不完整，拒絕放行含 git 之命令。",
            }
        return {"decision": "allow"}

    if not invocations:
        return {"decision": "allow"}

    # 階段 A1：敏感檔案 git add 硬性阻擋（最優先，絕不短路跳過）
    for subcmd, sub_args in invocations:
        if subcmd == "add":
            sensitive_target = find_sensitive_add_target(sub_args)
            if sensitive_target:
                return {
                    "decision": "deny",
                    "reason": (
                        "【敏感檔案資安防護 (PreToolUse 攔截)】\n"
                        f"偵測到試圖將敏感檔案 `{sensitive_target}` 加入 git 版本控制！\n"
                        "依據 `.agents/rules/keepass-spec.md` 規範：敏感檔案禁止進 git，請加入 .gitignore 並備份至 KeePassXC。"
                    ),
                }

    # 階段 A2：git commit 訊息 50/72 格式硬性阻擋
    for subcmd, sub_args in invocations:
        if subcmd == "commit" and "--help" not in sub_args and "-h" not in sub_args:
            msg = extract_commit_message_from_args(sub_args)
            valid, errors = validate_commit_message_format(msg)
            if not valid:
                reason_msg = (
                    "【Git Commit 規範檢查未通過 (PreToolUse 攔截)】\n"
                    + "\n".join(f"- {e}" for e in errors)
                    + "\n\n請參考 `.agents/rules/git-commit-spec.md` 調整 commit message 格式（50/72 原則、中文、合法 type 前綴、必填 body）後再次提交。"
                )
                return {"decision": "deny", "reason": reason_msg}

    # 階段 A3：禁止將建分支、git commit、git push 以 && / ; 串接於同一行命令
    has_branch_create = any(is_branch_creation(sub, args) for sub, args in invocations)
    commit_count = sum(1 for sub, args in invocations if sub == "commit" and "--help" not in args and "-h" not in args)
    push_count = sum(1 for sub, args in invocations if sub == "push" and "--help" not in args and "-h" not in args)
    write_kinds = int(has_branch_create) + int(commit_count > 0) + int(push_count > 0)

    if write_kinds >= 2 or commit_count > 1 or push_count > 1:
        return {
            "decision": "deny",
            "reason": (
                "【Git 指令拆分規範攔截 (PreToolUse 攔截)】\n"
                "偵測到同一行命令串接多項 Git 寫入操作（建立分支 / git commit / git push）。\n"
                "依據 `.agents/rules/git-commit-spec.md`，請拆分為獨立的單一命令分次執行，禁止使用 `&&` 或 `;` 串接。"
            ),
        }

    # 階段 A4：未獲明確指示之 Force Push 硬性阻擋
    latest_input, goal_active = read_user_inputs(context)
    if any(is_force_push(sub, args) for sub, args in invocations):
        if not any(k in latest_input for k in FORCE_PUSH_KEYWORDS):
            return {
                "decision": "deny",
                "reason": (
                    "【Force Push 安全攔截 (PreToolUse 攔截)】\n"
                    "未偵測到使用者本輪明確下令執行 Force Push。依規範嚴禁擅自執行 `git push --force` 或 `--force-with-lease`。"
                ),
            }
        return {
            "decision": "force_ask",
            "reason": "【Force Push 高風險確認】偵測到強制推送指令，請再次確認是否授權執行。",
        }

    # 階段 B：單一高風險動作人工確認分流（使用 force_ask 防止被快取或 always-proceed 靜默吞沒）
    if has_branch_create:
        return {
            "decision": "force_ask",
            "reason": "【分支安全防護】偵測到建立新分支指令。依規範 AI 不得自行建立新分支，請確認是否授權建立。",
        }

    if push_count > 0:
        return {
            "decision": "force_ask",
            "reason": "【遠端推送防護】偵測到 git push 指令。依規範需經由使用者明確授權確認後方可推送。",
        }

    if commit_count > 0:
        if goal_active or any(k in latest_input for k in COMMIT_INTENT_KEYWORDS):
            return {"decision": "allow"}
        return {
            "decision": "force_ask",
            "reason": "【提交授權防護】目前非 /goal 長任務模式且本輪訊息未包含明確 commit 指示，請確認是否同意執行 git commit。",
        }

    return {"decision": "allow"}


def main():
    # ── 11. CLI 參數支援：查詢版本資訊 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"check_git_command.py v{__version__} ({__last_updated__})")
        return

    # ── 12. 主流程：讀取 PreToolUse Context 並執行安全審查 ──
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
    cmd = args.get("CommandLine", "").strip() if isinstance(args, dict) else ""

    if tool_name != "run_command" or not cmd:
        print(json.dumps({"decision": "allow"}))
        return

    result = evaluate_command(cmd, context)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
