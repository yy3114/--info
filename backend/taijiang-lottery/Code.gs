/**
 * 台江藏寶圖抽獎後台（Google Apps Script）。部署步驟見同資料夾 README.md
 * 分頁：獎項、設定、場次、中獎紀錄、入場碼
 *   ?action=start&device=ID[&ticket=碼]   開一局，回傳種子與獎項
 *   ?action=spin&sid=場次&log=紀錄        後台重算整局，合格才抽獎；同一場重送只會得到同一結果
 */
var CODE_CHARS = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';

// 第一次手動執行一次。已有分頁就不動，避免清掉紀錄
function setup() {
  var ss = SpreadsheetApp.getActive();
  function make(name, rows) {
    if (ss.getSheetByName(name)) return;
    var s = ss.insertSheet(name); rows.forEach(function (r) { s.appendRow(r); });
  }
  make('獎項', [['代號', '獎項', '總數', '已發出', '機率%', '每日上限（空白為不限）'],
    ['red', '百元紅包', 5, 0, 1, 1], ['coffee', '咖啡', 20, 0, 5, ''], ['choco', '巧克力', 30, 0, 8, ''],
    ['drink', '飲料', 30, 0, 8, ''], ['tissue', '衛生紙', 30, 0, 10, ''], ['noodle', '科學麵', 100, 0, 18, '']]);
  make('設定', [['項目', '值'], ['活動開放', false], ['主辦單位', ''], ['開始時間', ''], ['結束時間', ''],
    ['沒中獎的祝福語', '銘謝惠顧、新年快樂、平安喜樂、再接再厲、心想事成、身體健康、大吉大利、萬事如意'], ['保底獎代號', ''], ['每人抽獎次數', 1], ['最短遊戲秒數', 60], ['需要入場碼', false]]);
  make('場次', [['場次', '玩家', '種子', '開始', '結果', '兌獎碼', '完成']]);
  make('中獎紀錄', [['時間', '玩家', '代號', '獎項', '兌獎碼', '已領取']]);
  make('入場碼', [['入場碼', '使用裝置', '使用時間']]);
}

function doGet(e) {
  var p = (e && e.parameter) || {}, res;
  try { res = route(p); } catch (err) { res = { ok: false, reason: 'error' }; console.error(err); }
  var body = JSON.stringify(res);
  if (/^\w{1,40}$/.test(p.callback || '')) return ContentService.createTextOutput(p.callback + '(' + body + ');').setMimeType(ContentService.MimeType.JAVASCRIPT);
  return ContentService.createTextOutput(body).setMimeType(ContentService.MimeType.JSON);
}

function route(p) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return { ok: false, reason: 'busy' };
  try {
    if (p.action === 'start') return start(p);
    if (p.action === 'spin') return spin(p);
    return { ok: false, reason: 'unknown' };
  } finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}

function rows(name) { return SpreadsheetApp.getActive().getSheetByName(name).getDataRange().getValues(); }
function sheet(name) { return SpreadsheetApp.getActive().getSheetByName(name); }
function clean(s) { return String(s || '').replace(/[^\w-]/g, '').slice(0, 64); }
function settings() { var o = {}; rows('設定').forEach(function (r) { o[r[0]] = r[1]; }); return o; }
function yes(v) { return v === true || /^(true|是|1)$/i.test(String(v)); }
function closed(s) {
  var now = new Date();
  if (!yes(s['活動開放']) || !String(s['主辦單位']).trim()) return true;
  return !!((s['開始時間'] && now < new Date(s['開始時間'])) || (s['結束時間'] && now > new Date(s['結束時間'])));
}
function prizes() {
  return rows('獎項').slice(1).map(function (r, i) {
    return { row: i + 2, key: String(r[0]), name: String(r[1]), total: Number(r[2]) || 0, issued: Number(r[3]) || 0, p: Math.max(0, Number(r[4]) || 0), day: r[5] === '' ? Infinity : Number(r[5]) || 0 };
  }).filter(function (x) { return x.key && x.key !== '-'; });
}
// 今天各獎已送出的數量
function today() {
  var tz = Session.getScriptTimeZone(), f = function (d) { return Utilities.formatDate(new Date(d), tz, 'yyyy-MM-dd'); }, t = f(new Date()), c = {};
  rows('中獎紀錄').slice(1).forEach(function (r) { if (r[0] && f(r[0]) === t) c[r[2]] = (c[r[2]] || 0) + 1; });
  return c;
}
// 沒中獎時的祝福語：依場次種子挑一句，重送或重新整理都是同一句
function wishes(s) { var l = String(s['沒中獎的祝福語'] || '').split(/[、,，\n]/).map(function (x) { return x.trim(); }).filter(String); return l.length ? l : ['銘謝惠顧']; }
function wish(s, seed) { var l = wishes(s); return l[Number(seed) % l.length]; }
function baseOf(s, list) { var k = String(s['保底獎代號'] || '').trim(); return list.filter(function (x) { return x.key === k; })[0] || null; }
function pub(s) {
  var list = prizes(), base = baseOf(s, list), cnt = today(), sum = 0;
  var out = list.map(function (x) {
    var gone = x.issued >= x.total || (cnt[x.key] || 0) >= x.day, p = gone || x === base ? 0 : x.p; sum += p;
    return { key: x.key, name: x.name, p: p, out: gone };
  });
  out.forEach(function (x) { if (base && x.key === base.key) x.p = Math.max(0, 100 - sum); });
  return { host: String(s['主辦單位']), base: base ? base.key : '', wishes: wishes(s), prizes: out };
}
function drawn(who) { return rows('場次').slice(1).filter(function (r) { return r[1] === who && r[4]; }); }
function result(r) { // 場次列 → 玩家看到的結果
  var s = settings(), k = String(r[4]), n = ''; prizes().forEach(function (x) { if (x.key === k) n = x.name; });
  return { key: k, name: k === '-' ? wish(s, r[2]) : n, code: String(r[5]), base: k === String(s['保底獎代號'] || '').trim() };
}

function start(p) {
  var s = settings(), dev = clean(p.device);
  if (!dev) return { ok: false, reason: 'device' };
  if (closed(s)) return { ok: false, reason: 'closed' };
  var who = 'D:' + dev;
  if (yes(s['需要入場碼'])) {
    var t = clean(p.ticket).toUpperCase(), hit = 0;
    rows('入場碼').forEach(function (r, i) { if (i && t && String(r[0]).trim().toUpperCase() === t && (!r[1] || r[1] === who)) hit = i + 1; });
    if (!hit) return { ok: false, reason: 'ticket' };
    sheet('入場碼').getRange(hit, 2, 1, 2).setValues([[who, new Date()]]);
    who = 'T:' + t;
  }
  var d = drawn(who), out = pub(s);
  if (d.length >= (Number(s['每人抽獎次數']) || 1)) return { ok: false, reason: 'drawn', result: result(d[d.length - 1]) };
  // 有設保底獎時：要夠分給兩小時內正在玩的人，不夠就不開新局
  var base = baseOf(s, prizes());
  if (String(s['保底獎代號'] || '').trim()) {
    var busy = {}; rows('場次').slice(1).forEach(function (r) { if (!r[4] && r[1] !== who && new Date() - new Date(r[3]) < 72e5) busy[r[1]] = 1; });
    if (!base || base.total - base.issued <= Object.keys(busy).length) return { ok: false, reason: 'empty' };
  }
  out.ok = true; out.sid = Utilities.getUuid(); out.seed = Math.floor(Math.random() * 2147483647);
  sheet('場次').appendRow([out.sid, who, out.seed, new Date(), '', '', '']);
  return out;
}

function spin(p) {
  var s = settings(), sid = clean(p.sid), all = rows('場次'), i, r = null;
  for (i = 1; i < all.length; i++) if (sid && all[i][0] === sid) { r = all[i]; break; }
  if (!r) return { ok: false, reason: 'session' };
  if (r[4]) return { ok: true, result: result(r) };            // 重送：回傳原結果，不重抽
  if (closed(s)) return { ok: false, reason: 'closed' };
  if (drawn(r[1]).length >= (Number(s['每人抽獎次數']) || 1)) return { ok: false, reason: 'limit' };
  if (new Date() - new Date(r[3]) < (Number(s['最短遊戲秒數']) || 0) * 1000) return { ok: false, reason: 'fast' };
  if (!judge(makeGame(Number(r[2])), p.log).ok) return { ok: false, reason: 'unqualified' };
  var win = draw(s), now = new Date(), code = '';
  if (win) {
    code = newCode();
    sheet('獎項').getRange(win.row, 4).setValue(win.issued + 1);
    sheet('中獎紀錄').appendRow([now, r[1], win.key, win.name, code, false]);
  }
  sheet('場次').getRange(i + 1, 5, 1, 3).setValues([[win ? win.key : '-', code, now]]);
  return { ok: true, result: { key: win ? win.key : '-', name: win ? win.name : wish(s, r[2]), code: code, base: !!win && win.key === String(s['保底獎代號'] || '').trim() } };
}

// 機率是固定百分比：發完或達每日上限的獎項，那一段變成祝福語（有設保底獎則給保底獎），不會推高其他獎項
function draw(s) {
  var cnt = today(), x = Math.random() * 100, sum = 0, list = prizes(), base = baseOf(s, list), i;
  var left = function (z) { return z.issued < z.total; };
  for (i = 0; i < list.length; i++) {
    if (list[i] === base) continue;
    sum += list[i].p;
    if (x < sum) { if (left(list[i]) && (cnt[list[i].key] || 0) < list[i].day) return list[i]; break; }
  }
  if (!base) return null;                       // 沒設保底獎：送祝福語
  if (left(base)) return base;
  // 保底獎意外用完（例如活動中改小總數）：給剩最多的獎項，仍然有獎
  list = list.filter(left).sort(function (a, b) { return (b.total - b.issued) - (a.total - a.issued); });
  return list[0] || null;
}
function newCode() {
  var used = {}, c; rows('中獎紀錄').forEach(function (r) { used[r[4]] = 1; });
  do { c = ''; for (var i = 0; i < 8; i++) c += CODE_CHARS.charAt(Math.floor(Math.random() * CODE_CHARS.length)); } while (used[c]);
  return c;
}

/* === 共用規則開始：網頁與後台必須一字不差（tools/yidian-blender/test_lottery.js 會檢查） === */
var RULE = { clues: 8, need: 6, digs: 12, comp: 2, w: 750, br: 26, nq: 23 };
var POS = [[.405,.497,.05],[.45,.622,.05],[.79,.453,.075],[.29,.292,.08],[.77,.25,.085],[.105,.352,.085],[.62,.84,.085],[.315,.12,.09],[.85,.685,.09],[.2,.855,.08],[.72,.088,.075],
  [.2,-.13,.08],[.43,-.15,.07],[.79,-.125,.09],[1.15,-.12,.08],[.045,.11,.07],[1.17,.147,.08],[1.36,.294,.08],[1.38,-.115,.085],[1.36,.75,.08],[1.1,.74,.08],[.98,.885,.07],[.68,1.12,.085],[1.24,1.115,.09]
].map(function (a) { return [a[0] / 1.5, (a[1] + .25) / 1.5, a[2] * 500]; });
function rng(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function pickN(R, n, k) { var a = [], i, j, t; for (i = 0; i < n; i++) a.push(i); for (i = n - 1; i > 0; i--) { j = Math.floor(R() * (i + 1)); t = a[i]; a[i] = a[j]; a[j] = t; } return a.slice(0, k); }
function steps(a, b) { return Math.sqrt(Math.pow((a[0] - b[0]) * RULE.w, 2) + Math.pow((a[1] - b[1]) * RULE.w * 1.25, 2)); }
function moveTo(p, d, n) { return [p[0] + Math.sin(d * Math.PI / 4) * n / RULE.w, p[1] - Math.cos(d * Math.PI / 4) * n / RULE.w / 1.25]; }
// 同一個種子永遠產生同一局：5 題地點謎語、1 題方位、2 題歷史考題，順序打散
function makeGame(seed) {
  var R = rng(seed), out = [], i, g;
  pickN(R, POS.length, 5).forEach(function (p) { out.push({ t: 'p', i: p, v: R() < .5 ? 0 : 1, at: [POS[p][0], POS[p][1]], r: POS[p][2] }); });
  pickN(R, RULE.nq, 2).forEach(function (q) { out.push({ t: 'q', i: q, o: pickN(R, 4, 4) }); });
  for (i = 0; i < 5000; i++) {
    g = { t: 'b', s: Math.floor(R() * POS.length), d: Math.floor(R() * 8), n: (6 + Math.floor(R() * 13)) * 10, w: (4 + Math.floor(R() * 9)) * 10, r: RULE.br };
    g.e = (g.d + (R() < .5 ? 2 : 6)) % 8;
    g.at = moveTo(moveTo(POS[g.s], g.d, g.n), g.e, g.w);
    if (g.at[0] > .05 && g.at[0] < .95 && g.at[1] > .05 && g.at[1] < .95 && POS.every(function (p) { return steps(p, g.at) > 60; })) break;
  }
  out.push(g);
  return pickN(R, out.length, out.length).map(function (k) { return out[k]; });
}
// 紀錄格式：d題號.橫座標萬分比.縱座標萬分比（開挖）、q題號.選項（作答，0 為正解），以 _ 分隔
function judge(game, log) {
  var done = {}, digs = 0, n = 0, bad = false;
  String(log || '').split('_').forEach(function (e) {
    var m = /^([dq])(\d)\.(\d{1,5})(?:\.(\d{1,5}))?$/.exec(e), c = m && game[m[2]];
    if (!c || done[m[2]] || (m[1] === 'q') !== (c.t === 'q')) { bad = true; return; }
    if (c.t === 'q') { done[m[2]] = 1; if (m[3] === '0') n++; return; }
    digs++; if (digs > RULE.digs) { bad = true; return; }
    if (steps([m[3] / 1e4, (m[4] || 0) / 1e4], c.at) <= c.r) { done[m[2]] = 1; n++; }
  });
  return { solved: n, digs: digs, ok: !bad && n >= RULE.need };
}
/* === 共用規則結束 === */
