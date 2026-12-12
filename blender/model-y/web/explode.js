// 「拆解零件」分頁：Blender 預先算好的拆解動畫（每個角度 13 格）＋零件標籤
const STEPS = 12;
const $ = id => document.getElementById(id);
const img = $('eximg'), lab = $('labels'), sl = $('exs'), views = $('exviews');
let angle = 'f', labels = {}, timer = null, showLab = true;
const src = (a, i) => `img/ex_${a}_${String(i).padStart(2, '0')}.webp`;
const cache = new Set();
function preload(a) {
  if (cache.has(a)) return; cache.add(a);
  for (let i = 0; i <= STEPS; i++) { const im = new Image(); im.src = src(a, i); }
}
function drawLabels() {
  lab.replaceChildren(...(labels[angle] || []).map(([t, x, y]) => {
    const d = document.createElement('div'); d.className = 'lb';
    d.style.left = (x * 100) + '%'; d.style.top = (y * 100) + '%';
    const b = document.createElement('b'); b.textContent = t;
    d.append(b, document.createElement('i')); return d;
  }));
}
function show() {
  const i = +sl.value; img.src = src(angle, i);
  lab.style.opacity = showLab && i === STEPS ? 1 : 0;
}
fetch('labels.json').then(r => r.json()).then(j => { labels = j; drawLabels(); }).catch(() => {});

// 分頁切換
const tabs = [['tab-look', 'look'], ['tab-exp', 'exp']];
const hint = $('hint'), hints = { look: hint.textContent, exp: '拖動下方滑桿，看零件從組裝到完全拆開' };
for (const [tid, pid] of tabs) {
  $(tid).addEventListener('click', () => {
    for (const [t2, p2] of tabs) {
      $(t2).setAttribute('aria-selected', t2 === tid); $(p2).hidden = p2 !== pid;
    }
    if (pid === 'look') hint.textContent = hints.look;
    else { hints.look = hint.dataset.look || hints.look; hint.textContent = hints.exp; preload(angle); show(); }
    window.dispatchEvent(new Event('resize'));
  });
}
// 外觀分頁的提示文字可能被轉台模式改寫：切換時記住
new MutationObserver(() => { if (!$('exp').hidden) return; hints.look = hint.textContent; })
  .observe(hint, { childList: true, characterData: true, subtree: true });

sl.addEventListener('input', () => { stop(); show(); });
views.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.id === 'exlab') { showLab = !showLab; b.setAttribute('aria-pressed', showLab); show(); return; }
  if (b.id === 'explay') { timer ? stop() : play(); return; }
  angle = b.dataset.a; preload(angle); drawLabels(); show();
  views.querySelectorAll('[data-a]').forEach(x => x.setAttribute('aria-pressed', x === b));
});
function stop() { clearInterval(timer); timer = null; $('explay').setAttribute('aria-pressed', false); $('explay').textContent = '播放'; }
function play() {
  let dir = +sl.value >= STEPS ? -1 : 1;
  $('explay').setAttribute('aria-pressed', true); $('explay').textContent = '暫停';
  timer = setInterval(() => {
    let v = +sl.value + dir;
    if (v > STEPS || v < 0) { dir = -dir; v = +sl.value + dir; }
    sl.value = v; show();
  }, 140);
}
// 左右滑動圖片也能調整拆解程度
let sx = null;
img.addEventListener('pointerdown', e => { sx = e.clientX; img.setPointerCapture(e.pointerId); stop(); });
img.addEventListener('pointermove', e => {
  if (sx === null) return;
  const step = Math.max(12, img.clientWidth / 30), d = Math.trunc((e.clientX - sx) / step);
  if (d) { sl.value = Math.min(STEPS, Math.max(0, +sl.value + d)); sx = e.clientX; show(); }
});
img.addEventListener('pointerup', () => { sx = null; });
img.style.touchAction = 'pan-y';
