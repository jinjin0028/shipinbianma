# 儿童行为视频编码研究

基于千问视觉模型的亲子积木搭建 **0.3 秒时序编码** 项目。

## 小白 3 步上手

详见 **[docs/小白怎么用.md](docs/小白怎么用.md)**，或双击 **`运行三步.bat`** 试跑。

```text
① python scripts/01_extract_frames.py   # 抽帧
② python scripts/02_observation_v3.py # 观察层（LLM）
   python scripts/03_rule_encode.py    # 规则编码（C/P 分数）
③ python scripts/04_compare_gold.py    # 对比人工 gold
```

## 项目结构

| 目录 | 用途 |
|------|------|
| `scripts/` | 主流程脚本 01～04 |
| `prompts/` | 提示词（含观察层 v3） |
| `results/` | 输出 CSV、gold 标注 |
| `docs/` | 小白说明、实验日志、研究方案 |
| `archive/` | 已归档旧代码（v2.0 等） |
| `视频转url/` | 视频与切片图（本地，不进 GitHub） |

## 两阶段流水线

```text
阶段1 观察层 (LLM)  →  observation_v3.csv
阶段2 规则编码 (Python) →  final_codes.csv
阶段3 gold 对比     →  一致率报告
```

## 版本管理

推送到 `main` 后 GitHub Actions 自动打标签 `vYYYY.MM.DD-001`。

详见 [docs/小白怎么用.md](docs/小白怎么用.md) 中的回滚说明。

## 本地环境

1. 复制 `.env.example` → `.env`，填入 `DASHSCOPE_API_KEY`
2. OSS 配置见 `oss-config.md`

## 不会上传到 GitHub

见 `.gitignore`：密钥、视频、切片图、大部分 CSV（`results/` 内模板除外）。
