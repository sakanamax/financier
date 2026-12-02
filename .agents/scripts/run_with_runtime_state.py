#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：Antigravity Hook 實機驗證透明執行器
# 檔案路徑：.agents/scripts/run_with_runtime_state.py
# 版本編號：1.0.0
# 最後更新：2026-09-25
# 相容規範：specs/antigravity-hook-spec.md (1.1.0+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新版本、日期與 CHANGELOG。
# 2. 必須完整轉送原門禁的 stdin、stdout、stderr 與結束碼。
# ==============================================================================

__version__ = "1.0.0"
__last_updated__ = "2026-09-25"
__spec_ref__ = "specs/antigravity-hook-spec.md"

import subprocess
import sys
from pathlib import Path

from runtime_state import record_runtime_event


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
        print(f"run_with_runtime_state.py v{__version__} ({__last_updated__})")
        return 0

    if len(sys.argv) != 3:
        print("用法：run_with_runtime_state.py <事件> <門禁腳本>", file=sys.stderr)
        return 2

    event_name, script_name = sys.argv[1:]
    script_dir = Path(__file__).resolve().parent
    target = (script_dir / script_name).resolve()
    if target.parent != script_dir or not target.is_file():
        print("拒絕執行不在 .agents/scripts/ 內的門禁腳本", file=sys.stderr)
        return 2

    raw_input = sys.stdin.buffer.read()
    record_runtime_event(event_name)
    result = subprocess.run(
        [sys.executable, str(target)],
        input=raw_input,
        stdout=sys.stdout.buffer,
        stderr=sys.stderr.buffer,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
