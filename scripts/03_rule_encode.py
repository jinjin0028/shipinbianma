"""
文件：scripts/03_rule_encode.py
用途：阶段 2 — 将观察层 CSV 映射为最终 C_Process / P_Process 分数
你怎么用：
  python scripts/03_rule_encode.py
  python scripts/03_rule_encode.py --input results/3014/observation_v3.csv
输出：results/<视频ID>/final_codes.csv（列：time,C_Process,P_Process）
说明：规则基于 v2.0/v2.1 编码手册的简化映射，后续可在 ACTION_SCORE 中微调
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import csv

from _common import RESULTS_DIR

DEFAULT_INPUT = RESULTS_DIR / "3014" / "observation_v3.csv"

# 【规则】动作阶段 → 分数（单角色）
ACTION_SCORE = {
    "reach": "1",
    "grasp": "1",
    "lift": "1",
    "move_to_tower": "1",
    "adjust": "1",
    "remove": "-1",
    "return_to_table": "-1",
    "place": "2",  # 若 match_target=no 会在下方覆盖为 -2
    "idle": "NA",
}

PRIORITY = ["-3", "-2", "-1", "2", "1", "NA"]


def score_one(action: str, actor: str, match_target: str, tower_change: str) -> str:
    """【作用】单角色、单帧分数"""
    if actor.lower() != "yes":
        return "NA"
    if tower_change == "collapse":
        return "-3"
    action = (action or "idle").lower()
    score = ACTION_SCORE.get(action, "NA")
    if action == "place" and match_target == "no":
        score = "-2"
    if action == "place" and match_target == "unclear":
        score = "1"
    return score


def pick_priority(a: str, b: str) -> str:
    """【作用】同帧多事件时取优先级更高分（负分优先）"""
    def rank(s: str) -> int:
        if s.startswith("-3"):
            return 0
        for i, p in enumerate(PRIORITY):
            if s == p or s.startswith(p):
                return i
        return len(PRIORITY)

    return a if rank(a) <= rank(b) else b


def encode_row(row: dict) -> tuple[str, str]:
    c = score_one(row.get("action_C", "idle"), row.get("actor_C", "no"),
                  row.get("match_target", "unclear"), row.get("tower_change", "none"))
    p = score_one(row.get("action_P", "idle"), row.get("actor_P", "no"),
                  row.get("match_target", "unclear"), row.get("tower_change", "none"))
    return c, p


def main() -> None:
    parser = argparse.ArgumentParser(description="阶段2：规则编码")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    if not args.input.exists():
        raise SystemExit(f"未找到观察层文件: {args.input}\n请先运行 scripts/02_observation_v3.py")

    out = args.output
    if out is None:
        out = args.input.parent / "final_codes.csv"

    rows_out = []
    with args.input.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            t = int(row.get("t") or row.get("T") or 0)
            c, p = encode_row(row)
            rows_out.append({"time": t, "C_Process": c, "P_Process": p})

    rows_out.sort(key=lambda x: x["time"])
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["time", "C_Process", "P_Process"])
        writer.writeheader()
        writer.writerows(rows_out)

    print(f"输入: {args.input}")
    print(f"输出: {out} ({len(rows_out)} 行)")


if __name__ == "__main__":
    main()
