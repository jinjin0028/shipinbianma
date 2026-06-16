"""
文件：scripts/04_compare_gold.py
用途：阶段 3 — 对比人工 gold 标注与模型 final_codes，输出一致率
你怎么用：
  python scripts/04_compare_gold.py
  python scripts/04_compare_gold.py --gold results/3014/gold.csv --pred results/3014/final_codes.csv
输出：终端打印一致率；可选 --report 保存 JSON 报告
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import csv
import json

from _common import RESULTS_DIR

DEFAULT_GOLD = RESULTS_DIR / "3014" / "gold_template.csv"
DEFAULT_PRED = RESULTS_DIR / "3014" / "final_codes.csv"


def load_scores(path: Path) -> dict[int, tuple[str, str]]:
    """【作用】读取 time → (C, P)"""
    scores: dict[int, tuple[str, str]] = {}
    with path.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            t = int(row.get("time") or row.get("t") or 0)
            c = (row.get("C_Process") or row.get("C_Process.code01") or "NA").strip()
            p = (row.get("P_Process") or row.get("P_Process.code01") or "NA").strip()
            if t:
                scores[t] = (c, p)
    return scores


def compare(gold: dict, pred: dict) -> dict:
    """【作用】计算一致率"""
    common = sorted(set(gold) & set(pred))
    if not common:
        return {"error": "无重叠时间点，请检查 gold 与 pred 的 time 列"}

    c_ok = p_ok = both_ok = 0
    mismatches = []
    for t in common:
        gc, gp = gold[t]
        pc, pp = pred[t]
        c_match = gc == pc
        p_match = gp == pp
        c_ok += int(c_match)
        p_ok += int(p_match)
        both_ok += int(c_match and p_match)
        if not (c_match and p_match):
            mismatches.append({"time": t, "gold": [gc, gp], "pred": [pc, pp]})

    n = len(common)
    return {
        "overlap_frames": n,
        "C_agreement": round(c_ok / n, 4),
        "P_agreement": round(p_ok / n, 4),
        "both_agreement": round(both_ok / n, 4),
        "mismatch_count": len(mismatches),
        "mismatches_sample": mismatches[:20],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="对比 gold 与模型输出")
    parser.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    parser.add_argument("--pred", type=Path, default=DEFAULT_PRED)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()

    if not args.gold.exists():
        raise SystemExit(
            f"未找到 gold 文件: {args.gold}\n"
            "请复制 results/3014/gold_template.csv 为 gold.csv 并填入人工标注"
        )
    if not args.pred.exists():
        raise SystemExit(f"未找到预测文件: {args.pred}\n请先运行 02 → 03")

    report = compare(load_scores(args.gold), load_scores(args.pred))
    if "error" in report:
        raise SystemExit(report["error"])

    print("=== Gold 对比报告 ===")
    print(f"重叠帧数:     {report['overlap_frames']}")
    print(f"C 一致率:     {report['C_agreement']:.1%}")
    print(f"P 一致率:     {report['P_agreement']:.1%}")
    print(f"C&P 同时一致: {report['both_agreement']:.1%}")
    print(f"不一致帧数:   {report['mismatch_count']}")

    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"报告已保存: {args.report}")


if __name__ == "__main__":
    main()
