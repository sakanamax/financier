#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：Antigravity Hook 每個 Clone 實機驗證狀態記錄器
# 檔案路徑：.agents/scripts/runtime_state.py
# 版本編號：1.0.0
# 最後更新：2026-09-25
# 相容規範：specs/antigravity-hook-spec.md (1.1.0+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新版本、日期與 CHANGELOG。
# 2. 本機狀態不得包含 prompt、命令、工具輸入、Transcript 或敏感資料。
# ==============================================================================

__version__ = "1.0.0"
__last_updated__ = "2026-09-25"
__spec_ref__ = "specs/antigravity-hook-spec.md"

import fcntl
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

TOOL_NAME = "antigravity"
ALLOWED_EVENTS = {"PreToolUse", "Stop"}
TOOL_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = TOOL_DIR / "hooks.json"
STATE_PATH = TOOL_DIR / "runtime-state.local.json"
LOCK_PATH = TOOL_DIR / "runtime-state.local.lock"


def _config_sha256():
    return hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()


def _read_state():
    try:
        payload = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _write_state(payload):
    file_descriptor, temp_path = tempfile.mkstemp(
        prefix=".runtime-state.local.",
        suffix=".tmp",
        dir=TOOL_DIR,
    )
    try:
        os.fchmod(file_descriptor, 0o600)
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as temp_file:
            json.dump(payload, temp_file, ensure_ascii=False, indent=2)
            temp_file.write("\n")
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, STATE_PATH)
        os.chmod(STATE_PATH, 0o600)
    except Exception:
        try:
            os.close(file_descriptor)
        except OSError:
            pass
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


def record_runtime_event(event_name):
    """首次看見目前設定的事件時更新快照；失敗不得影響門禁。"""
    if event_name not in ALLOWED_EVENTS:
        return False
    if os.environ.get("AGENT_HOOK_RUNTIME_STATE_DISABLE") == "1":
        return False

    try:
        config_sha256 = _config_sha256()
        lock_descriptor = os.open(LOCK_PATH, os.O_RDWR | os.O_CREAT, 0o600)
        with os.fdopen(lock_descriptor, "r+") as lock_file:
            os.chmod(LOCK_PATH, 0o600)
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            state = _read_state()
            if state.get("config_sha256") != config_sha256:
                state = {
                    "schema_version": 1,
                    "tool": TOOL_NAME,
                    "config_sha256": config_sha256,
                    "verified_events": {},
                }

            verified_events = state.setdefault("verified_events", {})
            if event_name in verified_events:
                return False

            verified_events[event_name] = {
                "first_verified_at": datetime.now().astimezone().isoformat(timespec="seconds")
            }
            _write_state(state)
            return True
    except Exception:
        return False


def main():
    # ── CLI 僅提供版本查詢，不得由人工呼叫偽造實機狀態 ──
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"runtime_state.py v{__version__} ({__last_updated__})")
        return 0
    print("runtime_state.py 僅供 Antigravity Hook Wrapper 匯入使用", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
