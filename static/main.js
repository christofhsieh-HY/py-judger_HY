const $ = id => document.getElementById(id);
const drafts = {}; // 切換題目時，保留各題寫到一半的程式碼
const IDS = Object.keys(PROBLEMS);
let current = '';
let version = 0; // 換題或改程式碼後，舊的結果就不再顯示

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// 計時：每題各自累計，點作答區或開始輸入就計時，送出或換題就停止
const timers = {};
let judging = false;

function timerOf(id) {
  return timers[id] ??= { elapsed: 0, startedAt: null, solved: false };
}

function elapsed(id) {
  const t = timerOf(id);
  return t.elapsed + (t.startedAt === null ? 0 : Date.now() - t.startedAt);
}

function formatTime(ms) {
  const total = Math.floor(ms / 1000);
  const two = n => String(n).padStart(2, '0');
  const hours = Math.floor(total / 3600);
  return (hours ? hours + ':' : '') + two(Math.floor(total / 60) % 60) + ':' + two(total % 60);
}

function showTimer() {
  $('timer').textContent = formatTime(elapsed(current));
  $('timer').classList.toggle('running', timerOf(current).startedAt !== null);
}

function startTimer() {
  const t = timerOf(current);
  if (t.startedAt === null) t.startedAt = Date.now();
  showTimer();
}

function stopTimer(id) {
  const t = timerOf(id);
  t.elapsed = elapsed(id);
  t.startedAt = null;
  showTimer();
}

function updateGutter() {
  const count = $('code').value.split('\n').length;
  $('gutter').textContent = Array.from({ length: count }, (_, i) => i + 1).join('\n');
  $('gutter').scrollTop = $('code').scrollTop;
}

function clearResult() {
  version++;
  $('result').replaceChildren(el('p', 'hint', '送出後，這裡會顯示批改結果'));
}

function selectProblem(id) {
  if (current) {
    drafts[current] = $('code').value;
    stopTimer(current);
  }
  current = id;
  showTimer();
  const p = PROBLEMS[id];
  const box = $('problem');
  box.replaceChildren(el('h2', '', p.title), el('p', '', p.description));
  p.sections.forEach(s => box.append(el('h3', '', s.name), el(s.code ? 'pre' : 'p', '', s.text)));
  box.scrollTop = 0;
  $('code').value = drafts[id] ?? '';
  $('code').scrollTop = 0;
  updateGutter();
  clearResult();
  document.querySelectorAll('#menu button').forEach(b => {
    if (b.dataset.id !== id) return b.removeAttribute('aria-current');
    b.setAttribute('aria-current', 'true');
    // 展開所在章節，並把選單捲到目前的題目
    b.parentElement.open = true;
    const menu = $('menu');
    const top = b.offsetTop, bottom = top + b.offsetHeight;
    if (top < menu.scrollTop || bottom > menu.scrollTop + menu.clientHeight) {
      menu.scrollTop = top - menu.clientHeight / 2;
    }
  });
  $('where').replaceChildren(`第 ${id[0]} 類 ${CHAPTERS[id[0]]}`, el('span', '', '›'), el('strong', '', p.title));
  $('next').disabled = id === IDS.at(-1);
}

function sheet(section, side) {
  const box = el('div');
  box.append(el('h4', '', side === 'a' ? '正確結果' : '你的結果'));
  if (section['missing_' + side]) {
    box.append(el('p', 'hint', '沒有產生這個檔案'));
    return box;
  }
  if (section.rows.every(r => !r[side])) {
    box.append(el('p', 'hint', '沒有內容'));
    return box;
  }
  const other = side === 'a' ? 'b' : 'a';
  section.rows.forEach(r => {
    const line = el('div', 'line');
    const theirs = [...(r[other] ?? '')];
    [...(r[side] ?? '')].forEach((ch, i) => line.append(el('span', ch === theirs[i] ? '' : 'bad', ch)));
    box.append(line);
  });
  return box;
}

function show(data) {
  const out = $('result');
  out.replaceChildren();
  const verdict = el('div', 'verdict ' + (data.correct ? 'ok' : 'ng'));
  verdict.append(el('strong', '', data.correct ? '✓ 正確' : '✗ 錯誤'),
                 el('span', '', `通過 ${data.passed} / ${data.total} 組測資`),
                 el('span', '', `作答時間 ${formatTime(elapsed(current))}`));
  out.append(verdict);
  if (data.correct) return;

  out.append(el('p', '', data.reason));
  if (data.stderr_b) out.append(el('h3', '', '錯誤訊息'), el('pre', 'stderr', data.stderr_b));
  out.append(el('h3', '', '沒通過的輸入'), el('pre', '', data.stdin || '（這題不需要輸入）'));
  data.sections.filter(s => !s.same).forEach(s => {
    const pair = el('div', 'pair');
    pair.append(sheet(s, 'a'), sheet(s, 'b'));
    out.append(el('h3', '', s.name), pair);
  });
  out.append(el('h3', 'ref', '參考程式碼'), el('pre', 'reference', data.reference));
}

async function submit() {
  const mine = ++version;
  const wasRunning = timerOf(current).startedAt !== null;
  let judged = false;
  stopTimer(current);
  judging = true;
  const button = $('submit');
  button.disabled = true;
  button.textContent = '批改中…';
  try {
    const res = await fetch('/submit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: current, code: $('code').value }),
    });
    const data = await res.json();
    if (mine !== version) return;
    judged = res.ok;
    if (res.ok) {
      timerOf(current).solved = data.correct;
      show(data);
    } else $('result').replaceChildren(el('p', 'stderr', data.error));
    $('result').scrollIntoView({ block: 'nearest' });
  } catch {
    if (mine === version) $('result').replaceChildren(el('p', 'stderr', '無法批改，請確認 app.py 還在執行'));
  } finally {
    judging = false;
    // 沒有真的批改到（例如沒寫程式碼），就繼續計時
    if (!judged && wasRunning && mine === version) startTimer();
    button.disabled = false;
    button.textContent = '送出';
  }
}

// 左側選單：九個章節，點章節名稱可以展開或收合
Object.entries(CHAPTERS).forEach(([number, name]) => {
  const chapter = el('details');
  chapter.open = number === '1';
  chapter.append(el('summary', '', `第 ${number} 類 ${name}`));
  IDS.filter(id => id[0] === number).forEach(id => {
    const b = el('button', '', PROBLEMS[id].title);
    b.type = 'button';
    b.dataset.id = id;
    b.onclick = () => selectProblem(id);
    chapter.append(b);
  });
  $('menu').append(chapter);
});
$('toggle').onclick = () => {
  $('menu').hidden = !$('menu').hidden;
  $('toggle').setAttribute('aria-expanded', !$('menu').hidden);
};
$('code').oninput = () => {
  // 已經答對的題目再修改，就從零重新計時
  if (timerOf(current).solved) timers[current] = undefined;
  startTimer();
  updateGutter();
  clearResult();
};
$('code').onclick = () => { if (!judging && !timerOf(current).solved) startTimer(); };
setInterval(showTimer, 250);
$('code').onscroll = () => { $('gutter').scrollTop = $('code').scrollTop; };
$('code').onkeydown = e => {
  const box = e.target;
  if (e.isComposing) return;
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    if (!$('submit').disabled) submit();
  } else if (e.key === 'Tab' && !e.shiftKey) {
    e.preventDefault();
    box.setRangeText('    ', box.selectionStart, box.selectionEnd, 'end');
    box.oninput();
  } else if (e.key === 'Enter') {
    // 換行時延續縮排，冒號後多縮一層
    e.preventDefault();
    const line = box.value.slice(0, box.selectionStart).split('\n').pop();
    const indent = line.match(/^\s*/)[0] + (line.trimEnd().endsWith(':') ? '    ' : '');
    box.setRangeText('\n' + indent, box.selectionStart, box.selectionEnd, 'end');
    box.oninput();
  }
};
$('submit').onclick = submit;
$('next').onclick = () => {
  selectProblem(IDS[IDS.indexOf(current) + 1]);
  window.scrollTo(0, 0);
};
selectProblem(IDS[0]);
