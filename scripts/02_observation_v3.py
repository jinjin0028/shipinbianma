"""
文件：scripts/02_observation_v3.py
用途：阶段 1 — 调用大模型输出观察层 CSV（不含最终 C/P 分数）
你怎么用：
  python scripts/02_observation_v3.py
  python scripts/02_observation_v3.py --image-dir "路径\切片文件夹" --limit 30
输出：results/<视频ID>/observation_v3.csv
依赖：.env 中 DASHSCOPE_API_KEY、prompts/观察层_v3_2026.6.16.md
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import base64
import csv
import json
import re
import time

import httpx
from openai import APIConnectionError, APITimeoutError, OpenAI

from _common import CONFIG_PATH, PROMPTS_DIR, RESULTS_DIR, load_config, load_env, resolve_model

# 【参数】准优先：每批 3 帧；失败时可在命令行改小
BATCH_SIZE = 3
MODEL_ALIAS = "qwen3_vl_32b_thinking"
ENABLE_THINKING = False
MAX_RETRIES = 3
RETRY_WAIT = 5

PROMPT_PATH = PROMPTS_DIR / "观察层_v3_2026.6.16.md"
FIELDS = [
    "image_name", "t", "actor_C", "actor_P", "action_C", "action_P",
    "block_location", "match_target", "tower_change", "confidence",
]

# 【默认】3014 已有切片文件夹；请按实际情况修改
DEFAULT_IMAGE_DIR = Path(r"d:\004视频中儿童行为研究\视频识别v3\视频转url\3014_MC_C1_20211004_v1_20260529")


def read_prompt() -> str:
    base = PROMPT_PATH.read_text(encoding="utf-8").strip()
    extra = (
        "\n\n[执行补充]\n"
        "输出纯 CSV，不要 Markdown。\n"
        "严格覆盖本批全部图片。\n"
        "字段内不要使用英文逗号。"
    )
    return base + extra


def list_images(folder: Path) -> list[dict]:
    paths = sorted(folder.glob("*.jpg")) + sorted(folder.glob("*.jpeg")) + sorted(folder.glob("*.png"))
    if not paths:
        raise FileNotFoundError(f"未找到图片: {folder}")
    items = []
    for path in paths:
        stem = path.stem.split("_", 1)
        index = int(stem[0])
        label = stem[1] if len(stem) > 1 else ""
        time_sec = float(label.replace("s", "")) if label else round((index - 1) * 0.3, 3)
        items.append({"image_name": path.name, "index": index, "time_sec": time_sec, "path": path})
    return items


def image_to_data_url(path: Path) -> str:
    mime = "png" if path.suffix.lower() == ".png" else "jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f"data:image/{mime};base64,{encoded}"


def build_messages(prompt: str, batch: list[dict]) -> list:
    manifest = "\n".join(f"{x['image_name']}, t={x['index']}" for x in batch)
    text = prompt + "\n\n[本批图片清单]\n" + manifest
    content: list[dict] = [{"type": "text", "text": text}]
    for item in batch:
        content.append({"type": "image_url", "image_url": {"url": image_to_data_url(item["path"])}})
    return [{"role": "user", "content": content}]


def call_batch(client: OpenAI, model_cfg: dict, prompt: str, batch: list[dict]) -> str:
    kwargs = {"model": model_cfg["model"], "messages": build_messages(prompt, batch), "stream": False}
    if ENABLE_THINKING and model_cfg.get("supports_thinking"):
        kwargs["extra_body"] = {"enable_thinking": True}

    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = client.chat.completions.create(**kwargs)
            content = resp.choices[0].message.content
            return content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
        except (APIConnectionError, APITimeoutError, httpx.ConnectError, httpx.ReadTimeout) as exc:
            last_err = exc
            if attempt == MAX_RETRIES:
                raise
            wait = RETRY_WAIT * attempt
            print(f"  连接异常，{wait}s 后重试 ({attempt}/{MAX_RETRIES})")
            time.sleep(wait)
    raise last_err  # type: ignore[misc]


def parse_answer(answer: str, batch: list[dict]) -> list[dict]:
    """【作用】解析模型 CSV；漏行则补 idle/NA 占位"""
    parsed: dict[int, dict] = {}
    for line in answer.splitlines():
        line = line.strip().strip("`")
        if not line or line.lower().startswith("image_name"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 10:
            continue
        try:
            t = int(parts[1])
        except ValueError:
            continue
        parsed[t] = dict(zip(FIELDS, parts[:10]))

    rows = []
    for item in batch:
        row = parsed.get(item["index"])
        if row is None:
            row = {
                "image_name": item["image_name"], "t": str(item["index"]),
                "actor_C": "no", "actor_P": "no", "action_C": "idle", "action_P": "idle",
                "block_location": "none", "match_target": "unclear", "tower_change": "none",
                "confidence": "low",
            }
        rows.append(row)
    return rows


def video_id_from_dir(image_dir: Path) -> str:
    m = re.match(r"(\d{4})", image_dir.name)
    return m.group(1) if m else image_dir.name.split("_")[0]


def load_checkpoint(path: Path) -> set[int]:
    if not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return set(data.get("done_indices", []))


def save_checkpoint(path: Path, done: set[int]) -> None:
    path.write_text(json.dumps({"done_indices": sorted(done)}, ensure_ascii=False, indent=2), encoding="utf-8")


def append_csv(path: Path, rows: list[dict], write_header: bool) -> None:
    mode = "w" if write_header else "a"
    with path.open(mode, newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="阶段1：观察层 v3")
    parser.add_argument("--image-dir", type=Path, default=DEFAULT_IMAGE_DIR)
    parser.add_argument("--limit", type=int, default=None, help="调试：只跑前 N 张")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    args = parser.parse_args()

    load_env()
    config = load_config()
    provider_cfg, model_cfg = resolve_model(config, MODEL_ALIAS)
    prompt = read_prompt()
    items = list_images(args.image_dir)
    if args.limit:
        items = items[: args.limit]

    vid = video_id_from_dir(args.image_dir)
    out_dir = RESULTS_DIR / vid
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "observation_v3.csv"
    ckpt_path = out_dir / "observation_v3_checkpoint.json"

    done = load_checkpoint(ckpt_path)
    if done and csv_path.exists():
        print(f"断点续跑：已完成 {len(done)} 帧")
    elif csv_path.exists():
        csv_path.unlink()

    client = OpenAI(
        api_key=provider_cfg["api_key"],
        base_url=provider_cfg["base_url"],
        timeout=httpx.Timeout(1800.0, connect=60.0),
        max_retries=0,
    )

    pending = [x for x in items if x["index"] not in done]
    total = len(items)
    print(f"模型: {model_cfg['model']} | 图片: {total} | 待处理: {len(pending)}")
    print(f"输出: {csv_path}")

    write_header = not csv_path.exists()
    batch_size = args.batch_size

    for start in range(0, len(pending), batch_size):
        batch = pending[start : start + batch_size]
        label = f"{batch[0]['image_name']} ~ {batch[-1]['image_name']}"
        print(f"\n批次: {label}")

        try:
            answer = call_batch(client, model_cfg, prompt, batch)
            rows = parse_answer(answer, batch)
            err = ""
        except Exception as exc:
            print(f"  失败: {exc}")
            rows = [
                {
                    "image_name": x["image_name"], "t": str(x["index"]),
                    "actor_C": "no", "actor_P": "no", "action_C": "idle", "action_P": "idle",
                    "block_location": "none", "match_target": "unclear", "tower_change": "none",
                    "confidence": "low",
                }
                for x in batch
            ]
            err = str(exc)

        append_csv(csv_path, rows, write_header)
        write_header = False
        for x in batch:
            done.add(x["index"])
        save_checkpoint(ckpt_path, done)
        print(f"  累计 {len(done)}/{total}" + (f" | 错误: {err}" if err else ""))

    print(f"\n完成 → {csv_path}")


if __name__ == "__main__":
    main()
