#!/usr/bin/env bash
# LLM adapter for align_daemon: stdin → dsh headless argv
# 模型选择：默认用 profile 的 agent-default-model（deepseek-flash）。
# 可用环境变量 DSH_MODEL 覆盖，例如：
#   DSH_MODEL=deepseek-v4-flash python3 tools/align_daemon.py --llm "bash tools/llm_dsh.sh" …
#   DSH_MODEL=deepseek-v4-flash bash tools/launch_workers.sh 01_vinaya_02
export DSH_HOME=/mnt/visuddhinanda/workspace/my-tipitaka/.dsh-home
if [ -n "${DSH_MODEL:-}" ]; then
  PATCH="${TMPDIR:-/tmp}/dsh-model-patch-$$.yml"
  printf -- '- id: agent-default-model\n  config:\n    provider: deepseek-official\n    model: %s\n' "$DSH_MODEL" > "$PATCH"
  dsh --profile headless --patch "$PATCH" "$(cat)"
  rc=$?
  rm -f "$PATCH"
  exit $rc
fi
exec dsh --profile headless "$(cat)"
