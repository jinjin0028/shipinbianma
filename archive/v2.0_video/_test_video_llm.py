import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
import httpx

ROOT = Path(r'd:\004视频中儿童行为研究\视频识别v3')
URL_MD = ROOT / 'url.md'
PROMPT_PATH = ROOT / '任务完成质量编码提示词v2.0_2026.5.17.md'

load_dotenv(ROOT / '.env')
api_key = os.getenv('DASHSCOPE_API_KEY', '').strip()
if not api_key:
    raise ValueError('缺少 DASHSCOPE_API_KEY')

text = URL_MD.read_text(encoding='utf-8')
match = re.search(r'https?://[^\s|]+', text)
if not match:
    raise ValueError('url.md 中未找到 URL')
video_url = match.group(0).replace('http://', 'https://', 1)
prompt = PROMPT_PATH.read_text(encoding='utf-8').strip()

client = OpenAI(
    api_key=api_key,
    base_url='https://dashscope.aliyuncs.com/compatible-mode/v1',
    timeout=httpx.Timeout(1800.0, connect=60.0),
    max_retries=2,
)

resp = client.chat.completions.create(
    model='qwen3-vl-32b-thinking',
    stream=False,
    messages=[{
        'role': 'user',
        'content': [
            {'type': 'video_url', 'video_url': {'url': video_url}},
            {'type': 'text', 'text': prompt},
        ],
    }],
    extra_body={'enable_thinking': True},
)

msg = resp.choices[0].message
reasoning = getattr(msg, 'reasoning_content', '') or ''
answer = msg.content or ''
print('video_url=', video_url)
print('reasoning_len=', len(reasoning))
print('answer_len=', len(answer))
print(answer[:1000])