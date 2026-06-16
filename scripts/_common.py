"""
文件：scripts/_common.py
用途：各脚本共用的路径与配置读取（避免每个文件重复写）
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv

# 【作用】项目根目录（scripts 的上一级）
ROOT = Path(__file__).resolve().parents[1]

PROMPTS_DIR = ROOT / "prompts"
RESULTS_DIR = ROOT / "results"
CONFIG_PATH = ROOT / "llm_video_config.local.json"
ENV_PATH = ROOT / ".env"


def load_env() -> None:
    """【作用】加载 .env 中的 API 密钥"""
    load_dotenv(ENV_PATH, override=False)


def load_config() -> dict:
    """【作用】读取模型配置；API Key 从环境变量补全"""
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    for provider in config.get("providers", {}).values():
        if not provider.get("api_key") and provider.get("api_key_env"):
            provider["api_key"] = os.getenv(provider["api_key_env"], "")
    return config


def resolve_model(config: dict, alias: str) -> tuple[dict, dict]:
    """【输入】配置 dict、模型别名  【输出】provider 配置、model 配置"""
    model_cfg = config["models"][alias]
    provider_cfg = config["providers"][model_cfg["provider"]]
    if not provider_cfg.get("api_key"):
        env_name = provider_cfg.get("api_key_env", "")
        raise ValueError(f"未找到 API Key，请检查 .env 中的 {env_name}")
    return provider_cfg, model_cfg
