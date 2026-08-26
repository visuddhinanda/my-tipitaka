#!/usr/bin/env bash
# 全书对齐：4 个 worker 并行（cs_para 分片），共享 out/rows/failures（单行追加，原子）。
# 用法：tmux new-window -d -t my -n align 'bash tools/launch_workers.sh'
set -u
cd "$(dirname "$0")/.."
mkdir -p data/logs
TOTAL=662
N=4
for i in $(seq 1 $N); do
  lo=$(( (i - 1) * (TOTAL / N) + 1 ))
  hi=$(( i * (TOTAL / N) ))
  [ "$i" -eq "$N" ] && hi=$TOTAL
  python3 tools/make_tasks.py --md md/01_vinaya_01.md \
    --paras data/wikipali/213-paras.json --cst data/wikipali/213.jsonl \
    --out /tmp/tasks_w$i.jsonl --lo $lo --hi $hi
  setsid nohup python3 tools/align_daemon.py --tasks /tmp/tasks_w$i.jsonl \
    --out data/align-llm/01_vinaya_01-align.jsonl \
    --rows data/aligned/01_vinaya_01.jsonl \
    --failures data/align-llm/failures.jsonl \
    --llm "bash tools/llm_dsh.sh" >> data/logs/w$i.log 2>&1 &
  echo "worker $i: cs_para $lo-$hi"
done
sleep 8
echo "运行中的 worker 进程数: $(pgrep -f 'tools/align_daemon.py' | wc -l)"
echo "===== 合并日志（Ctrl-C 退出查看，worker 不受影响）====="
tail -n +1 -f data/logs/w1.log data/logs/w2.log data/logs/w3.log data/logs/w4.log
