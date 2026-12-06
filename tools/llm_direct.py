#!/usr/bin/env python3
"""align_daemon 的轻量 LLM 适配器：直连 OpenAI 兼容 chat completions API。

取代 `bash tools/llm_dsh.sh`（dsh headless 是完整 agent：每个任务跑 4–6 个
agent 步骤、带工具与推理链，一次 cs_para 对齐要 ~4 次 API 请求、几万 token）。
本适配器每个任务只发 **1 次请求**：无 agent、无工具、无 system 提示词。

环境变量（优先级高于 llm.yaml，llm.yaml 高于缺省）：
    LLM_API_URL      API 地址，缺省 https://api.deepseek.com/v1/chat/completions
    LLM_API_KEY      最高优先级；其次 DEEPSEEK_API_KEY / GLM_API_KEY 环境变量，
                     再其次 llm.yaml 的 api_key，再其次 $DSH_HOME/.credentials.yaml
    DSH_MODEL        模型 id，缺省 deepseek-v4-flash
    LLM_THINKING     off=关推理（缺省）| on=开 | omit=不带该参数
    LLM_JSON_MODE    off=不带 response_format（供应商不支持时用）
    LLM_USAGE_FILE   token 用量落盘路径（缺省 data/logs/llm_usage.jsonl）

配置文件 llm.yaml（仓库根目录，gitignore）：
    api_url:   https://open.bigmodel.cn/api/paas/v4/chat/completions
    api_key:   你的 key
    model:     glm-5.2
    thinking:  off          # off | on | omit
    json_mode: on           # on | off
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG_PATH = Path(os.environ.get("LLM_CONFIG", REPO / "llm.yaml"))


def load_config():
    """读 llm.yaml（存在才读），返回 dict。

    api_key 为空/未填（占位符）时整个配置视为未激活，回退环境变量与缺省值——
    这样模板文件放着不填也不影响 DeepSeek 缺省路径。
    """
    if not CONFIG_PATH.is_file():
        return {}
    try:
        import yaml
        d = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        print(f"警告：llm.yaml 读取失败（{exc}），忽略", file=sys.stderr)
        return {}
    if not isinstance(d, dict):
        return {}
    key = str(d.get("api_key") or "").strip()
    if not key or "在这里" in key or "粘贴" in key or "your" in key:
        return {}
    return d


CFG = load_config()

API_URL = (os.environ.get("LLM_API_URL")
           or os.environ.get("DEEPSEEK_API_URL")
           or CFG.get("api_url")
           or "https://api.deepseek.com/v1/chat/completions")
MODEL = (os.environ.get("DSH_MODEL")
         or os.environ.get("LLM_MODEL")
         or os.environ.get("WIKIPALI_LLM_MODEL")
         or CFG.get("model")
         or "deepseek-v4-flash")


def load_key():
    for var in ("LLM_API_KEY", "DEEPSEEK_API_KEY", "GLM_API_KEY"):
        key = os.environ.get(var)
        if key:
            return key
    key = CFG.get("api_key")
    if key:
        return key
    cred = Path(os.environ.get("DSH_HOME", REPO / ".dsh-home")) / ".credentials.yaml"
    if cred.is_file():
        try:
            import yaml
            refs = (yaml.safe_load(cred.read_text(encoding="utf-8")) or {}).get("refs") or {}
            for name in ("LLM_API_KEY", "DEEPSEEK_API_KEY", "GLM_API_KEY"):
                if refs.get(name):
                    return refs[name]
        except Exception:
            pass
    return None


def main():
    prompt = sys.stdin.read()
    key = load_key()
    if not key:
        print("错误：找不到 API key（环境变量 LLM_API_KEY / DEEPSEEK_API_KEY / "
              "GLM_API_KEY，或 DSH_HOME/.credentials.yaml 的 refs）", file=sys.stderr)
        return 2

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "max_tokens": 65536,
    }
    if os.environ.get("LLM_JSON_MODE", str(CFG.get("json_mode", "on"))).lower() not in ("off", "0"):
        payload["response_format"] = {"type": "json_object"}
    thinking = os.environ.get("LLM_THINKING", str(CFG.get("thinking", "off"))).lower()
    if thinking in ("on", "1", "true"):
        payload["thinking"] = {"type": "enabled"}
    elif thinking not in ("omit", "unset"):
        payload["thinking"] = {"type": "disabled"}

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=body,
        headers={"Authorization": f"Bearer {key}",
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=900) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        print(f"HTTP {exc.code}: {detail}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        print(f"TRANSPORT: {exc}", file=sys.stderr)
        return 1

    usage = data.get("usage") or {}
    if usage:
        print(f"usage: prompt={usage.get('prompt_tokens')} "
              f"completion={usage.get('completion_tokens')} "
              f"total={usage.get('total_tokens')}", file=sys.stderr)
        try:
            usage_file = os.environ.get(
                "LLM_USAGE_FILE",
                str(REPO / "data" / "logs" / "llm_usage.jsonl"))
            os.makedirs(os.path.dirname(usage_file), exist_ok=True)
            with open(usage_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "t": time.strftime("%m-%d %H:%M:%S"),
                    "model": MODEL,
                    "prompt": usage.get("prompt_tokens"),
                    "completion": usage.get("completion_tokens"),
                    "reasoning": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                }, ensure_ascii=False) + "\n")
        except OSError:
            pass

    choices = data.get("choices") or []
    if not choices:
        print(f"错误：响应无 choices：{json.dumps(data, ensure_ascii=False)[:300]}",
              file=sys.stderr)
        return 1
    content = (choices[0].get("message") or {}).get("content") or ""
    if not content.strip():
        rc = (choices[0].get("message") or {}).get("reasoning_content") or ""
        if rc.strip().startswith("{"):
            content = rc
        else:
            print(f"错误：content 为空（finish_reason="
                  f"{choices[0].get('finish_reason')}）", file=sys.stderr)
            return 1
    print(content, end="" if content.endswith("\n") else "\n")
    return 0 if content.strip() else 1


if __name__ == "__main__":
    sys.exit(main())
