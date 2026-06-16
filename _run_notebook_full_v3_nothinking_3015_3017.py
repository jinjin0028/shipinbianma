import json
import os
import traceback
from pathlib import Path

ROOT = Path(r'd:\004视频中儿童行为研究\视频识别v3')
NB_PATH = ROOT / '视频URL模型解析.ipynb'
TARGET_ROWS = [2, 3, 4]
RUN_MODE = 'full'
PROMPT_OVERRIDE = ROOT / '任务完成质量编码提示词_简洁版_v3.md'

os.chdir(ROOT)
nb = json.loads(NB_PATH.read_text(encoding='utf-8'))
code_cells = [cell['source'] for cell in nb['cells'] if cell.get('cell_type') == 'code']
if len(code_cells) < 3:
    raise RuntimeError('notebook 代码单元数量不足，无法执行')

config_code = ''.join(code_cells[0])
func_code = ''.join(code_cells[1])
main_code = ''.join(code_cells[2])

for row_index in TARGET_ROWS:
    print(f'\n===== NOTEBOOK RUN START row={row_index} mode={RUN_MODE} prompt={PROMPT_OVERRIDE.name} thinking=False =====', flush=True)
    ns = {'__name__': '__main__'}
    try:
        exec(config_code, ns)
        exec(func_code, ns)
        ns['RUN_MODE'] = RUN_MODE
        ns['VIDEO_ROW_INDEX'] = row_index
        ns['SAVE_RESULT'] = True
        ns['PROMPT_PATH'] = PROMPT_OVERRIDE
        ns['ENABLE_THINKING_FULL'] = False
        exec(main_code, ns)
        print(f'===== NOTEBOOK RUN DONE row={row_index} =====', flush=True)
    except Exception:
        print(f'===== NOTEBOOK RUN FAIL row={row_index} =====', flush=True)
        traceback.print_exc()
        break