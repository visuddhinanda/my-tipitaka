#!/usr/bin/env bash
# 全书对齐：N 个 worker 按 cs_para 区间分片并行，共享任务列表 / 进度 / 结果文件。
# 不写死书名：书名与 cs_para 范围都是参数。
#
# 用法：
#   bash tools/launch_workers.sh <book> [cs范围 如 1-662] [worker数]
# 例：
#   bash tools/launch_workers.sh 01_vinaya_01            # 全书，4 workers
#   bash tools/launch_workers.sh 01_vinaya_02 1-300 2    # 前 300 个 cs_para，2 workers
#
# 前置：data/tasks/<book>.jsonl 已由 make_tasks.py 生成。
# 日志：data/logs/<book>_w<N>.log；进度与 resume 见 align_daemon.py --progress。
set -u
cd "$(dirname "$0")/.."

BOOK="${1:?用法: launch_workers.sh <book> [cs范围] [worker数]}"
RANGE="${2:-}"
N="${3:-4}"
TASKS="data/tasks/${BOOK}.jsonl"
[ -f "$TASKS" ] || { echo "任务文件不存在：$TASKS（先跑 make_tasks.py）" >&2; exit 1; }

MIN=$(python3 -c "import json;print(min(json.loads(l)['cs_para'] for l in open('$TASKS')))")
MAX=$(python3 -c "import json;print(max(json.loads(l)['cs_para'] for l in open('$TASKS')))")
LO="${RANGE%%-*}"
HI="${RANGE##*-}"
[ -n "$LO" ] || LO="$MIN"
[ -n "$HI" ] || HI="$MAX"
TOTAL=$((HI - LO + 1))

mkdir -p data/logs
for i in $(seq 1 "$N"); do
  lo=$((LO + (i - 1) * TOTAL / N))
  hi=$((LO + i * TOTAL / N - 1))
  [ "$i" -eq "$N" ] && hi=$HI
  setsid nohup python3 tools/align_daemon.py --tasks "$TASKS" \
    --lo "$lo" --hi "$hi" \
    --llm "python3 tools/llm_direct.py" \
    >> "data/logs/${BOOK}_w${i}.log" 2>&1 &
  echo "worker $i: cs_para $lo–$hi（日志 data/logs/${BOOK}_w${i}.log）"
done
sleep 8
echo "运行中的 worker 进程数: $(pgrep -f 'tools/align_daemon.py' | wc -l)"
echo "===== 合并日志（Ctrl-C 退出查看，worker 不受影响）====="
tail -n +1 -f "data/logs/${BOOK}_w1.log" "data/logs/${BOOK}_w2.log" \
    "data/logs/${BOOK}_w3.log" "data/logs/${BOOK}_w4.log" 2>/dev/null
