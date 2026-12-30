"""比較核心：分別執行兩支 .py，再比對畫面輸出和寫入的檔案。"""
import os
import subprocess
import sys
import tempfile
from itertools import zip_longest
from pathlib import Path

TIMEOUT = 5            # 每支程式最多執行幾秒
MAX_BYTES = 200_000    # 每份輸出最多讀取的位元組數


def _read(path):
    """讀取文字檔，並把 Windows 換行統一成 \\n。"""
    with open(path, 'rb') as f:
        data = f.read(MAX_BYTES + 1)
    text = data[:MAX_BYTES].decode('utf-8', errors='replace').replace('\r\n', '\n')
    return text, len(data) > MAX_BYTES


def run_program(source, stdin_text, data_files):
    """在獨立的暫存資料夾執行程式，兩支程式寫出的檔案才不會互相覆蓋。"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        work = tmp / 'work'
        work.mkdir()
        for name, content in data_files.items():
            (work / name).write_bytes(content.encode('utf-8'))
        script = tmp / 'main.py'
        script.write_text(source, encoding='utf-8')
        # 結尾補上換行，避免最後一個 input() 讀不到資料
        (tmp / 'in').write_bytes((stdin_text.replace('\r\n', '\n').rstrip('\n') + '\n').encode('utf-8'))

        env = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}
        status = 'ok'
        with open(tmp / 'in', 'rb') as fin, open(tmp / 'out', 'wb') as fout, open(tmp / 'err', 'wb') as ferr:
            try:
                done = subprocess.run([sys.executable, str(script)], cwd=work, env=env,
                                      stdin=fin, stdout=fout, stderr=ferr, timeout=TIMEOUT)
                if done.returncode != 0:
                    status = 'error'
            except subprocess.TimeoutExpired:
                status = 'timeout'

        stdout, too_long = _read(tmp / 'out')
        stderr, _ = _read(tmp / 'err')
        files = {}
        for path in sorted(work.rglob('*')):
            if path.is_file():
                files[path.relative_to(work).as_posix()], cut = _read(path)
                too_long = too_long or cut
        if too_long and status == 'ok':
            status = 'too_long'
        return {'status': status, 'stdout': stdout,
                'stderr': stderr.replace(str(script), 'main.py'), 'files': files}


def compare_text(expected, actual):
    """逐行比較，空白也算；只忽略最結尾的換行。None 代表檔案不存在。"""
    a = [] if expected is None else expected.rstrip('\n').split('\n')
    b = [] if actual is None else actual.rstrip('\n').split('\n')
    rows = [{'a': x, 'b': y, 'same': x == y} for x, y in zip_longest(a, b)]
    return {'same': (expected is None) == (actual is None) and all(r['same'] for r in rows),
            'missing_a': expected is None, 'missing_b': actual is None,
            'rows': rows[:300]}


def judge(source_a, source_b, stdin_text, data_files=None, screen_only=False):
    a = run_program(source_a, stdin_text, data_files or {})
    b = run_program(source_b, stdin_text, data_files or {})
    sections = [{'name': '畫面輸出', **compare_text(a['stdout'], b['stdout'])}]
    names = [] if screen_only else sorted(set(a['files']) | set(b['files']))
    for name in names:
        sections.append({'name': f'寫入檔案 {name}',
                         **compare_text(a['files'].get(name), b['files'].get(name))})

    messages = {'error': '執行時發生錯誤', 'timeout': f'執行超過 {TIMEOUT} 秒，已強制停止',
                'too_long': '輸出內容過長'}
    if a['status'] != 'ok':
        reason = f"標準答案{messages[a['status']]}，無法比較"
    elif b['status'] != 'ok':
        reason = f"你的程式{messages[b['status']]}"
    else:
        bad = [s['name'] for s in sections if not s['same']]
        reason = '、'.join(bad) + ' 和標準答案不同' if bad else '畫面輸出和寫入的檔案都和標準答案相同'
    correct = a['status'] == b['status'] == 'ok' and all(s['same'] for s in sections)
    return {'correct': correct, 'reason': reason, 'sections': sections,
            'stderr_a': a['stderr'], 'stderr_b': b['stderr']}
