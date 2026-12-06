#!/usr/bin/env python3
"""汇总 LLM token 消耗（data/logs/llm_usage.jsonl，由 tools/llm_direct.py 追加）。

用法：
    python3 tools/usage_report.py                  # 全部
    python3 tools/usage_report.py --since 18:00    # 某时刻起
"""
import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT = REPO / "data" / "logs" / "llm_usage.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=str(DEFAULT))
    ap.add_argument("--since", help="如 18:00 或 09-14 18:00")
    args = ap.parse_args()

    rows = []
    try:
        for l in open(args.file, encoding="utf-8"):
            try:
                rows.append(json.loads(l))
            except ValueError:
                pass
    except OSError:
        print(f"没有 usage 文件：{args.file}")
        return 1

    if args.since:
        rows = [r for r in rows if r.get("t", "") >= args.since]

    if not rows:
        print("暂无记录。")
        return 0

    n = len(rows)
    p = sum(r.get("prompt") or 0 for r in rows)
    c = sum(r.get("completion") or 0 for r in rows)
    rsn = sum(r.get("reasoning") or 0 for r in rows)
    models = {}
    for r in rows:
        m = r.get("model", "?")
        models[m] = models.get(m, 0) + 1
    print(f"调用次数 : {n}")
    print(f"模型     : {models}")
    print(f"prompt   : {p:,} tokens（均 {p // n:,}）")
    print(f"completion: {c:,} tokens（均 {c // n:,}，其中推理 {rsn:,} 占 {rsn * 100 // max(c, 1)}%）")
    print(f"总计     : {p + c:,} tokens")
    return 0


if __name__ == "__main__":
    sys.exit(main())
