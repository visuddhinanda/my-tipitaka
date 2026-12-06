#!/usr/bin/env python3
"""把 data/aligned/<book>.jsonl 的对齐产物上传到 WikiPali（流式分批）。

用法：
    python3 tools/upload_wikipali.py 01_vinaya_01 --channel <channel_uid>
    python3 tools/upload_wikipali.py 01_vinaya_01 --channel <channel_uid> --dry-run
    python3 tools/upload_wikipali.py 01_vinaya_01 --channel <channel_uid> --limit 100
    python3 tools/upload_wikipali.py 01_vinaya_01 --prepare-only      # 只生成输入 JSON
    python3 tools/upload_wikipali.py path/to/aligned.jsonl --channel <channel_uid>

前置（首次准备，见 wikipali-plugins 的 write skill）：
    wikipali-login                           # 用户本人在终端里跑
    wikipali ensure-model --name <模型名>     # 句子署名 = 模型身份
    wikipali channels                        # 查可写 channel 的 uid

执行方式（流式）：
    不整体读入文件。每次读 50 行 → 立即调用一次 wikipali write 上传 → 上传完
    立即打印本批结果（提交数 / 服务端确认数 / 署名），然后读下一批。
    任一批失败立即中止；已上传的批次是覆盖式幂等，重跑整本即可续传。

职责边界：本脚本只对输入的 jsonl 文件负责——文件有多少行就上传多少行，
照单全收；不校验巴利坐标、不核对服务端上这本书「应该」有多少句，那是
对齐侧（check_align.py 等）的职责。token 的签发、缓存与分批提交
全部交给插件 CLI，本脚本不接触任何 token。
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALIGNED_DIR = ROOT / "data" / "aligned"

REQUIRED = ("book", "para", "word_start", "word_end", "text")

# 批结果里值得回显的行（批次统计 / 合计 / 署名 / 警告）
RESULT_RE = re.compile(r"批次 \d|合计提交|署名核对|⚠|错误：|已取消|未发送任何请求")


def find_wikipali_bin():
    """按 PATH → CLAUDE_PLUGIN_ROOT → 同级 wikipali-plugins 工作区 → 插件缓存 的顺序找 CLI。"""
    exe = shutil.which("wikipali")
    if exe:
        return exe
    plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if plugin_root:
        p = Path(plugin_root) / "bin" / "wikipali"
        if p.is_file():
            return str(p)
    p = ROOT.parent / "wikipali-plugins" / "plugins" / "wikipali" / "bin" / "wikipali"
    if p.is_file():
        return str(p)
    for cache in Path.home().glob(".claude/plugins/cache/wikipali/*/bin/wikipali"):
        return str(cache)
    return None


def resolve_input(stem):
    """参数可以是 book 名（01_vinaya_01）或显式文件路径。"""
    cand = Path(stem)
    if cand.is_file():
        return cand
    p = ALIGNED_DIR / f"{cand.name}.jsonl"
    if p.is_file():
        return p
    return None


def convert_line(lineno, line):
    """一行 aligned → 一个 write 句子对象；返回 (sent, err)。"""
    try:
        obj = json.loads(line)
    except ValueError as exc:
        return None, f"JSON 解析失败：{exc}"
    missing = [f for f in REQUIRED if obj.get(f) is None]
    if missing:
        return None, f"缺字段：{', '.join(missing)}"
    try:
        sent = {
            "book_id": int(obj["book"]),
            "paragraph": int(obj["para"]),
            "word_start": int(obj["word_start"]),
            "word_end": int(obj["word_end"]),
            "content": str(obj["text"]),
        }
    except (TypeError, ValueError) as exc:
        return None, f"字段类型不对：{exc}"
    return sent, None


def iter_batches(path, batch_size, limit):
    """流式生成器：逐行读文件，凑满 batch_size 个有效句子就产出一批。

    坏行即时打印并跳过；limit > 0 时只取前 limit 个有效句子。
    """
    buf = []
    total = 0
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line:
                continue
            sent, err = convert_line(lineno, line)
            if err:
                print(f"⚠ 第 {lineno} 行跳过：{err}", file=sys.stderr)
                continue
            buf.append(sent)
            total += 1
            if limit and total >= limit:
                yield buf
                return
            if len(buf) >= batch_size:
                yield buf
                buf = []
        if buf:
            yield buf


def build_cmd(bin_path, json_path, args):
    cmd = [bin_path]
    if args.api:  # --api 是全局选项，必须在子命令之前
        cmd += ["--api", args.api]
    cmd += ["write", str(json_path)]
    if args.channel:
        cmd += ["--channel", args.channel]
    if args.book is not None:
        cmd += ["--book", str(args.book)]
    if args.content_type:
        cmd += ["--content-type", args.content_type]
    if args.batch:
        cmd += ["--batch", str(args.batch)]
    if args.preview is not None:
        cmd += ["--preview", str(args.preview)]
    if args.dry_run:
        cmd.append("--dry-run")
    cmd.append("-y")  # 批量模式不交互：确认已由用户启动本脚本时给出
    return cmd


def run_batch(bin_path, sentences, args, batch_no):
    """把一批句子写进临时 JSON，调用 wikipali write，返回 (exit_code, 输出文本)。"""
    payload = {"sentences": sentences}
    if args.channel:
        payload["channel_uid"] = args.channel

    fd, tmp_path = tempfile.mkstemp(prefix=f"upload-{args.stem_name}-b{batch_no:03d}-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    try:
        proc = subprocess.run(build_cmd(bin_path, tmp_path, args), capture_output=True, text=True)
    finally:
        if args.keep_json:
            print(f"（本批输入 JSON 保留：{tmp_path}）", flush=True)
        else:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def print_batch_result(batch_no, text, full=False):
    """打印一批的结果：第 1 批打印完整回显（确认目标身份），其余只打结果行。"""
    if full:
        print(text, end="" if text.endswith("\n") else "\n", flush=True)
        return
    for line in text.splitlines():
        if RESULT_RE.search(line):
            print(f"  {line}", flush=True)


def main():
    ap = argparse.ArgumentParser(
        description="流式上传 data/aligned/<book>.jsonl 到 WikiPali（每批 50 行，即读即传）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "前置：wikipali-login；wikipali ensure-model --name <模型名>；wikipali channels。\n"
            "写入是覆盖式的：同 (book, paragraph, word_start, word_end, channel) 的已有句子会被替换。"
        ),
    )
    ap.add_argument("stem", help="book 名（如 01_vinaya_01），或对齐 jsonl 的路径")
    ap.add_argument("--channel", help="目标 channel uid（wikipali channels 可查）")
    ap.add_argument("--book", type=int, help="access token 的 book 范围，缺省按句子推断")
    ap.add_argument("--content-type", default="markdown", help="内容类型，默认 markdown")
    ap.add_argument("--batch", type=int, default=50, help="每批读入并上传的行数，默认 50")
    ap.add_argument("--preview", type=int, default=0, help="每批回显预览几句，默认 0（第 1 批总是完整回显）")
    ap.add_argument("--api", help="API 地址（www/next/staging/local 或完整 url）")
    ap.add_argument("--wikipali", dest="wikipali_bin", help="wikipali CLI 路径，默认自动查找")
    ap.add_argument("--limit", type=int, default=0, help="只取前 N 个有效句子（试跑用，0 = 全部）")
    ap.add_argument("--prepare-only", action="store_true", help="只生成输入 JSON 文件，不调用 write")
    ap.add_argument("--keep-json", action="store_true", help="保留每批生成的输入 JSON 并打印路径")
    ap.add_argument("--dry-run", action="store_true", help="透传给 wikipali write：只校验与回显，不发请求")
    args = ap.parse_args()

    path = resolve_input(args.stem)
    if path is None:
        print(f"找不到对齐文件：{args.stem}（也试过 {ALIGNED_DIR}/{Path(args.stem).name}.jsonl）", file=sys.stderr)
        return 2

    bin_path = None
    if not args.prepare_only:
        bin_path = args.wikipali_bin or find_wikipali_bin()
        if not bin_path:
            print("找不到 wikipali CLI。", file=sys.stderr)
            print("安装：/plugin marketplace add iapt-platform/wikipali-plugins && "
                  "/plugin install wikipali@wikipali（装完重启会话）", file=sys.stderr)
            print("或用 --wikipali <路径> 指定。", file=sys.stderr)
            return 2

    args.stem_name = path.stem

    print(f"对齐文件：{path}")
    print(f"channel ：{args.channel or '（未指定）'}")
    print(f"批大小  ：{args.batch} 行/批" + (f"，上限 {args.limit} 句" if args.limit else ""))
    print(f"类型    ：{args.content_type}")
    print(f"CLI     ：{bin_path or '（prepare-only，不调用）'}")
    print("⚠ 相同位置（book/paragraph/word_start/word_end/channel）的已有句子将被覆盖。")

    # -- prepare-only：流式写一个完整输入 JSON，不调用 write --------------------
    if args.prepare_only:
        fd, tmp_path = tempfile.mkstemp(prefix=f"upload-{args.stem_name}-", suffix=".json")
        n = 0
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write('{\n  "channel_uid": ')
            out.write(json.dumps(args.channel, ensure_ascii=False))
            out.write(',\n  "sentences": [')
            first = True
            for batch in iter_batches(path, args.batch, args.limit):
                for sent in batch:
                    out.write(("" if first else ",") + "\n    " + json.dumps(sent, ensure_ascii=False))
                    first = False
                    n += 1
            out.write("\n  ]\n}\n")
        print(f"已生成输入 JSON：{tmp_path}（{n} 条）")
        print("正式上传：wikipali write " + tmp_path + " --channel <channel_uid>")
        return 0

    # -- 流式上传：每批 50 行，即读即传即报 ------------------------------------
    batch_no = 0
    submitted = 0
    failed = False
    try:
        for batch in iter_batches(path, args.batch, args.limit):
            batch_no += 1
            n = len(batch)
            submitted += n
            print(f"\n>>> 批次 {batch_no}：{n} 句（累计提交 {submitted}）", flush=True)
            code, out = run_batch(bin_path, batch, args, batch_no)
            print_batch_result(batch_no, out, full=(batch_no == 1))
            if code != 0:
                print(f"\n批次 {batch_no} 失败（exit {code}），已中止。完整输出如下：", file=sys.stderr)
                print(out, file=sys.stderr)
                failed = True
                break
    except KeyboardInterrupt:
        print("\n已中止。", file=sys.stderr)
        return 130

    print("\n" + "=" * 60)
    print(f"共 {batch_no} 批，提交 {submitted} 句。")
    if failed:
        return 1
    return 0 if batch_no > 0 else 2


if __name__ == "__main__":
    sys.exit(main())
