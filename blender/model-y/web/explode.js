// 「拆解零件」分頁：Blender 預先算好的拆解動畫（每個角度 13 格）＋零件標籤
const STEPS = 12;
const $ = id => document.getElementById(id);
const img = $('eximg'), lab = $('labels'), sl = $('exs'), views = $('exviews'), stage = $('stage'), cap = $('excap');
let angle = 'f', labels = {}, timer = null, showLab = true;
const src = (a, i) => `img/ex_${a}_${String(i).padStart(2, '0')}.webp`;
const cache = new Set();
function preload(a) {
  if (cache.has(a)) return; cache.add(a);
  for (let i = 0; i <= STEPS; i++) { const im = new Image(); im.src = src(a, i); }
}
function drawLabels() {
  const d = labels[angle]; if (!d) return;
  stage.style.aspectRatio = `${d.w}/${d.h}`;
  stage.style.width = `min(100cqw, ${(d.w / d.h * 100).toFixed(2)}cqh)`;
  lab.replaceChildren(); cap.textContent = '';
  const W = stage.clientWidth, H = stage.clientHeight; if (!W) return;
  const placed = [];
  // 由上而下放置；文字框若與已放的重疊，就把引線拉長往上移，放不下則只留圓點（點一下可看名稱）
  [...d.labels].sort((a, b) => a[2] - b[2]).forEach(([t, x, y]) => {
    const px = x * W, py = y * H;
    const el = document.createElement('div'); el.className = 'lb';
    const b = document.createElement('b'); b.textContent = t;
    const ln = document.createElement('i');
    el.append(b, ln); lab.append(el);
    const bw = b.offsetWidth + 4, bh = b.offsetHeight + 4;
    let ok = false;
    for (const dx of [0, -0.6, 0.6]) {
      for (let lift = 8; lift <= 80 && !ok; lift += 12) {
        const r = { l: px + dx * bw - bw / 2, t: py - lift - bh, w: bw, h: bh };
        if (r.l < 0 || r.l + r.w > W || r.t < 0) continue;
        if (placed.some(q => r.l < q.l + q.w && q.l < r.l + r.w && r.t < q.t + q.h && q.t < r.t + r.h)) continue;
        placed.push(r); ok = true;
        el.style.left = px + 'px'; el.style.top = py + 'px';
        b.style.transform = `translate(calc(-50% + ${dx * bw}px), ${-lift - bh}px)`;
        ln.style.height = lift + 'px';
      }
      if (ok) break;
    }
    if (!ok) {                                            // 擠不下：只顯示圓點
      el.style.left = px + 'px'; el.style.top = py + 'px'; b.hidden = true; ln.hidden = true;
    }
    el.title = t;
    el.addEventListener('click', () => { cap.textContent = t; });
  });
}
function show() {
  const i = +sl.value; img.src = src(angle, i);
  lab.style.opacity = showLab && i === STEPS ? 1 : 0;
  lab.style.pointerEvents = showLab && i === STEPS ? 'auto' : 'none';
  if (i !== STEPS) cap.textContent = '';
}
fetch('labels.json').then(r => r.json()).then(j => { labels = j; drawLabels(); }).catch(() => {});
new ResizeObserver(() => drawLabels()).observe(document.querySelector('.exwrap'));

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
