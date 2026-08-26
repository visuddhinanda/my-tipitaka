#!/usr/bin/env bash
# LLM adapter for align_daemon: stdin → dsh headless argv
export DSH_HOME=/mnt/visuddhinanda/workspace/my-tipitaka/.dsh-home
exec dsh --profile headless "$(cat)"
