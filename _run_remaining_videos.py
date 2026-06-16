import csv
import json
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(r'd:\004视频中儿童行为研究\视频识别v3')
CONFIG_PATH = ROOT / 'llm_video_config.local.json'
PROMPT_PATH = ROOT / '任务完成质量编码提示词v2.0_2026.5.17.md'
URL_MD_PATH = ROOT / 'url.md'
OUTPUT_DIR = ROOT / 'llm_outputs'
MODEL_ALIAS = 'qwen3_vl_32b_thinking'
OUTPUT_VERSION = 'v1'
ENABLE_THINKING = True
VIDEO_ROW_INDEXES = [2, 3, 4]

load_dotenv(ROOT / '.env', override=False)


def load_config(path: Path) -> dict:
    config = json.loads(path.read_text(encoding='utf-8'))
    for provider in config.get('providers', {}).values():
        if not provider.get('api_key') and provider.get('api_key_env'):
            provider['api_key'] = os.getenv(provider['api_key_env'], '')
    return config


def resolve_model(config: dict, alias: str):
    model_cfg = config['models'][alias]
    provider_cfg = config['providers'][model_cfg['provider']]
    if not provider_cfg.get('api_key'):
        raise ValueError(f"未找到模型 API Key，请检查环境变量 {provider_cfg.get('api_key_env', '')}")
    return provider_cfg, model_cfg


def read_prompt(path: Path) -> str:
    return path.read_text(encoding='utf-8').strip() + '\n\n[正式全量模式]\n覆盖整个视频。不要复述任务，不要展示思考过程，直接输出结果序列。'


def read_video_entries(path: Path):
    entries = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.startswith('| ') or 'OSS Key' in line or '---' in line:
            continue
        parts = [p.strip() for p in line.strip().strip('|').split('|')]
        if len(parts) != 6:
            continue
        entries.append({
            'file_name': parts[0],
            'oss_key': parts[1],
            'size_mb': parts[2],
            'upload_status': parts[3],
            'verify_code': parts[4],
            'url': parts[5].replace('http://', 'https://', 1),
        })
    return entries


def verify_video_url(url: str) -> int:
    resp = requests.get(url, headers={'Range': 'bytes=0-0'}, stream=True, timeout=30)
    code = resp.status_code
    resp.close()
    if not 200 <= code < 400:
        raise ValueError(f'视频 URL 不可访问，状态码: {code}')
    return code


def build_messages(prompt: str, video_url: str):
    return [{
        'role': 'user',
        'content': [
            {'type': 'video_url', 'video_url': {'url': video_url}},
            {'type': 'text', 'text': prompt},
        ],
    }]


def build_output_stem(file_name: str, model_alias: str, version: str) -> str:
    video_label = Path(file_name).stem.split('_')[0]
    return f'{video_label}_url_video__{model_alias}_{version}'


def save_outputs(base_stem: str, file_name: str, model_alias: str, model_name: str, verify_code: int, video_url: str, answer: str, response_dump: dict):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUTPUT_DIR / f'{base_stem}.json'
    md_path = OUTPUT_DIR / f'{base_stem}.md'
    csv_path = OUTPUT_DIR / f'{base_stem}.csv'

    payload = {
        'model_alias': model_alias,
        'model_name': model_name,
        'file_name': file_name,
        'prompt_path': str(PROMPT_PATH),
        'url_path': str(URL_MD_PATH),
        'video_url': video_url,
        'verify_code': verify_code,
        'answer': answer,
        'raw_response': response_dump,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    md_lines = [
        f'# {model_alias}',
        '',
        f'- file_name: {file_name}',
        f'- model_name: {model_name}',
        f'- prompt_path: {PROMPT_PATH}',
        f'- url_path: {URL_MD_PATH}',
        f'- verify_code: {verify_code}',
        f'- video_url: {video_url}',
        '',
        '## 输出结果',
        '',
        answer,
        '',
    ]
    md_path.write_text('\n'.join(md_lines), encoding='utf-8')

    rows = []
    for line in answer.splitlines():
        parts = [p.strip() for p in line.split(',')]
        if len(parts) != 3:
            continue
        index = int(parts[0])
        rows.append({
            'video_file': file_name,
            'index': index,
            'time_sec': round((index - 1) * 0.3, 1),
            'C_Process_code01': parts[1],
            'P_Process_code01': parts[2],
            'model_alias': model_alias,
            'model_name': model_name,
        })
    with csv_path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return json_path, md_path, csv_path, len(rows)


config = load_config(CONFIG_PATH)
provider_cfg, model_cfg = resolve_model(config, MODEL_ALIAS)
prompt = read_prompt(PROMPT_PATH)
entries = read_video_entries(URL_MD_PATH)
client = OpenAI(api_key=provider_cfg['api_key'], base_url=provider_cfg['base_url'], timeout=1800, max_retries=2)

for row_index in VIDEO_ROW_INDEXES:
    entry = entries[row_index - 1]
    file_name = entry['file_name']
    video_url = entry['url']
    verify_code = verify_video_url(video_url)
    base_stem = build_output_stem(file_name, MODEL_ALIAS, OUTPUT_VERSION)
    print(f'\n===== START {file_name} =====')
    print(f'base_stem: {base_stem}')
    print(f'verify_code: {verify_code}')
    kwargs = {
        'model': model_cfg['model'],
        'messages': build_messages(prompt, video_url),
        'stream': False,
    }
    if ENABLE_THINKING and model_cfg.get('supports_thinking'):
        kwargs['extra_body'] = {'enable_thinking': True}
    response = client.chat.completions.create(**kwargs)
    message = response.choices[0].message
    answer = message.content if isinstance(message.content, str) else json.dumps(message.content, ensure_ascii=False)
    json_path, md_path, csv_path, row_count = save_outputs(
        base_stem=base_stem,
        file_name=file_name,
        model_alias=MODEL_ALIAS,
        model_name=model_cfg['model'],
        verify_code=verify_code,
        video_url=video_url,
        answer=answer,
        response_dump=response.model_dump(),
    )
    print(f'rows: {row_count}')
    print(f'saved: {json_path.name}')
    print(f'saved: {md_path.name}')
    print(f'saved: {csv_path.name}')
    print(f'===== DONE {file_name} =====')