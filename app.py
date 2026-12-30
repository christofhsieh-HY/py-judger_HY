import ast
import re
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from cases import EXTRA_CASES, SCREEN_ONLY
from judge import judge

FOLDER = Path(__file__).parent / 'problems'

CHAPTERS = {
    '1': '基本程式設計',
    '2': '選擇敘述',
    '3': '迴圈敘述',
    '4': '進階控制流程',
    '5': '函式',
    '6': '串列',
    '7': '數組、集合與詞典',
    '8': '字串',
    '9': '檔案與異常處理',
}

# 解答檔開頭說明裡的各段標題
LABEL = re.compile(r'\d\. ?.+[:：]|輸入說明|輸出說明|範例輸[入出]\d*|輸入與輸出會交雜如下.*')

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024
# 這個程式會執行使用者給的程式碼，所以只接受本機連線
app.config['TRUSTED_HOSTS'] = ['127.0.0.1', 'localhost']


def load_problem(pid):
    """讀取解答檔，拆成題目說明（開頭的註解）、測資和程式碼。"""
    source = (FOLDER / f'{pid}_answer.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    doc = ast.get_docstring(tree, clean=False).strip('\n')

    parts, label = {}, ''
    samples = 0
    for line in doc.split('\n'):
        text = line.strip()
        if LABEL.fullmatch(text):
            label = text.rstrip(':：')
            if label.startswith('輸入與輸出會交雜'):
                samples += 1
                label = f'範例 {samples}（輸入與輸出交錯）'
            parts[label] = []
        elif label:
            parts[label].append(line)
    parts = {name: '\n'.join(lines).strip('\n') for name, lines in parts.items()}

    data_files = {path.name.split('_', 1)[1]: path.read_text(encoding='utf-8')
                  for path in sorted((FOLDER / 'data').glob(f'{pid}_*'))}
    sections = [{'name': name, 'text': text, 'code': name.startswith('範例')}
                for name, text in parts.items()
                if text.strip() and (name.startswith('範例') or name in ('輸入說明', '輸出說明'))]
    sections += [{'name': f'{name} 的內容', 'text': text, 'code': True}
                 for name, text in data_files.items()]

    cases = ['' if text.strip() == '無' else text
             for name, text in parts.items() if name.startswith('範例輸入')]
    return {
        'title': doc.split('\n')[0].replace('TQC+ 程式語言Python ', '').strip(),
        'description': parts['2. 設計說明'],
        'sections': sections,
        'data_files': data_files,
        'cases': cases + EXTRA_CASES.get(pid, []),
        'source': source,
        'reference': '\n'.join(source.splitlines()[tree.body[1].lineno - 1:]),
    }


PROBLEMS = {pid: load_problem(pid)
            for pid in sorted(p.name[:3] for p in FOLDER.glob('*_answer.py'))}


@app.get('/')
def index():
    # 只把題目說明送到網頁，不送解答
    public = {pid: {key: p[key] for key in ('title', 'description', 'sections')}
              for pid, p in PROBLEMS.items()}
    return render_template('index.html', problems=public, chapters=CHAPTERS)


@app.post('/submit')
def submit():
    # 只收 JSON，其它網站就無法用表單偷偷送程式碼進來執行
    data = request.get_json()
    pid = data.get('id') if isinstance(data, dict) else None
    code = data.get('code') if isinstance(data, dict) else None
    if not isinstance(pid, str) or pid not in PROBLEMS:
        return jsonify(error='找不到這個題目'), 400
    if not isinstance(code, str) or not code.strip():
        return jsonify(error='請先輸入程式碼'), 400

    problem = PROBLEMS[pid]
    cases = problem['cases']
    for number, stdin_text in enumerate(cases):
        result = judge(problem['source'], code, stdin_text,
                       problem['data_files'], pid in SCREEN_ONLY)
        if not result['correct']:
            # 答錯才回傳參考程式碼
            return jsonify(**result, passed=number, total=len(cases),
                           stdin=stdin_text, reference=problem['reference'])
    return jsonify(correct=True, passed=len(cases), total=len(cases))


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
