// 沒有 WebGL 時的備援：Blender 預先算好的 36 個角度 × 5 色，左右滑動旋轉、雙指縮放
export default function ({ colors, cbox, vbox, msg }) {
  const N = 36, KEYS = ['white', 'grey', 'blue', 'red', 'black'];
  const img = document.getElementById('t');
  const views = [['前斜角', 0], ['正前', 6], ['側面', 33], ['後斜角', 27], ['正後', 24]];
  let col = 0, f = 0, spin = true, zoom = 1;
  const cache = {};
  const src = (c, i) => `img/${KEYS[c]}_${String(i).padStart(2, '0')}.webp`;
  function preload(c) {
    if (cache[c]) return cache[c];
    let done = 0;
    cache[c] = Array.from({ length: N }, (_, i) => {
      const im = new Image();
      im.onload = im.onerror = () => {
        done++;
        if (c === col && done < N) msg.textContent = `載入中… ${Math.round(done / N * 100)}%`;
        if (c === col && done === N) msg.style.display = 'none';
      };
      im.src = src(c, i); return im;
    });
    return cache[c];
  }
  const show = () => { img.src = src(col, f); };
  preload(0); img.hidden = false; show();

  vbox.insertAdjacentHTML('beforeend', views.map((v, i) =>
    `<button class="v" data-i="${i}" aria-pressed="false">${v[0]}</button>`).join('') +
    `<button class="v" id="spin" aria-pressed="true">自動旋轉</button>`);
  document.querySelector('header p').textContent = '左右滑動旋轉・雙指縮放（此裝置不支援即時 3D，改用 36 張實際算圖）';

  const timer = setInterval(() => { if (spin) { f = (f + 1) % N; show(); } }, 110);
  const setSpin = on => { spin = on; document.getElementById('spin').setAttribute('aria-pressed', on); };

  cbox.addEventListener('click', e => {
    const b = e.target.closest('.sw'); if (!b) return;
    col = +b.dataset.i; preload(col); show();
    cbox.querySelectorAll('.sw').forEach(x => x.setAttribute('aria-pressed', x === b));
  });
  vbox.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.id === 'spin') return setSpin(!spin);
    setSpin(false); f = views[b.dataset.i][1]; show();
    vbox.querySelectorAll('button[data-i]').forEach(x => x.setAttribute('aria-pressed', x === b));
  });

  // 拖曳旋轉 + 雙指縮放
  const pts = new Map(); let lastX = 0, acc = 0, pinch0 = 0, zoom0 = 1;
  const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  img.addEventListener('pointerdown', e => {
    img.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    setSpin(false); lastX = e.clientX; acc = 0;
    if (pts.size === 2) { pinch0 = dist(); zoom0 = zoom; }
  });
  img.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 2) {
      zoom = Math.min(2.5, Math.max(1, zoom0 * dist() / pinch0));
      img.style.transform = `scale(${zoom})`; return;
    }
    acc += e.clientX - lastX; lastX = e.clientX;
    const step = Math.max(6, img.clientWidth / 60);
    while (Math.abs(acc) >= step) { f = (f + (acc > 0 ? -1 : 1) + N) % N; acc -= Math.sign(acc) * step; }
    show();
  });
  const up = e => { pts.delete(e.pointerId); if (pts.size === 1) lastX = [...pts.values()][0].x; };
  img.addEventListener('pointerup', up); img.addEventListener('pointercancel', up);
  img.addEventListener('wheel', e => {
    e.preventDefault(); zoom = Math.min(2.5, Math.max(1, zoom * (e.deltaY < 0 ? 1.1 : 0.9)));
    img.style.transform = `scale(${zoom})`;
  }, { passive: false });
  addEventListener('keydown', e => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { setSpin(false); f = (f + (e.key === 'ArrowLeft' ? -1 : 1) + N) % N; show(); }
  });
  return () => clearInterval(timer);
}
