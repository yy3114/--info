/**
 * 台江藏寶圖抽獎後台（Google Apps Script）。部署步驟見同資料夾 README.md
 * 分頁：獎項、每日大獎、設定、場次、中獎紀錄、入場碼
 *   ?action=info                          首頁公告：第幾天、今日限量與剩餘、每日最大獎
 *   ?action=start&device=ID[&ticket=碼]   開一局，回傳種子與獎項
 *   ?action=spin&sid=場次&log=紀錄        後台重算整局，合格才抽獎；同一場重送只會得到同一結果
 *   POST {action:'claim', sid, name, unit, phone, app}  得獎人登記。個資只走 POST，不放進網址
 */
var CODE_CHARS = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';

// 第一次手動執行一次。已有分頁就不動，避免清掉紀錄
function setup() {
  var ss = SpreadsheetApp.getActive();
  function make(name, rows) {
    if (ss.getSheetByName(name)) return;
    var s = ss.insertSheet(name); rows.forEach(function (r) { s.appendRow(r); });
  }
  make('獎項', [['代號', '獎項', '總數', '已發出', '機率%', '每日上限（空白為不限）', '兌換期限', '第幾天（空白為每天）'],
    ['red', '百元紅包一個', 9, 0, 4, 3, '', ''], ['coffee', '大杯經典拿鐵一杯', 15, 0, 7, 5, '2027/2/28', ''],
    ['drink1', '茶裏王600ml一瓶', 10, 0, 15, 10, '2027/9/30', 1], ['drink2', '原萃580ml一瓶', 10, 0, 15, 10, '2027/9/30', 2], ['drink3', '御茶園590ml一瓶', 10, 0, 15, 10, '2027/9/30', 3], ['tissue', '衛生紙一串', 3, 0, 1, 1, '2027/2/28', ''], ['egg', '茶葉蛋兩顆', 15, 0, 7, 5, '2027/2/28', ''], ['yogurt', '福樂頂級優酪一盒', 3, 0, 1, 1, '2027/9/30', ''], ['noodle', '素飄香泡麵一碗', 3, 0, 2, 1, '2027/9/30', ''],
    ['toast', '匠吐司一袋', 3, 0, 2, 1, '2027/12/25', ''], ['aq', '阿Q桶麵一桶', 6, 0, 3, 2, '2027/9/30', ''], ['chips', '樂事洋芋片一包', 6, 0, 3, 2, '2027/9/30', '']]);
  make('每日大獎', [['第幾天', '最大獎', '送出時間', '兌獎碼'], [1, '500元紅包', '', ''], [2, '500元紅包', '', ''], [3, '500元紅包', '', '']]);
  make('設定', [['項目', '值'], ['活動開放', false], ['主辦單位', '尿路順流股份有限公司'], ['開始日期', ''], ['活動天數', 3], ['每日開始（時）', 9], ['每日結束（時）', 21],
    ['沒中獎的祝福語', '銘謝惠顧、新年快樂、平安喜樂、再接再厲、心想事成、身體健康、大吉大利、萬事如意、工作順治 生活康熙、體魄雍正 事業乾隆、萬事嘉慶 前途道光、財富咸豐 內外同治、千秋光緒 萬眾宣統、不糾結往事 永遠朝前看'], ['保底獎代號', ''], ['每個手機號碼每天得獎上限', 2], ['登記期限（分鐘）', 30], ['最短遊戲秒數', 60], ['需要入場碼', false], ['個資保留天數', 7], ['聯絡方式', '']]);
  make('場次', [['場次', '玩家', '種子', '開始', '結果', '兌獎碼', '完成']]);
  make('中獎紀錄', [['時間', '玩家', '代號', '獎項', '兌獎碼', '已領取', '姓名', '單位', '行動電話', '登記時間']]);
  make('入場碼', [['入場碼', '使用裝置', '使用時間']]);
  // 每天凌晨自動檢查，到期就刪除得獎人的姓名、單位、電話
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'autoClear') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('autoClear').timeBased().everyDays(1).atHour(3).create();
}

function doGet(e) {
  var p = (e && e.parameter) || {}, res;
  try { res = route(p); } catch (err) { res = { ok: false, reason: 'error' }; console.error(err); }
  var body = JSON.stringify(res);
  if (/^\w{1,40}$/.test(p.callback || '')) return ContentService.createTextOutput(p.callback + '(' + body + ');').setMimeType(ContentService.MimeType.JAVASCRIPT);
  return ContentService.createTextOutput(body).setMimeType(ContentService.MimeType.JSON);
}

// 得獎人登記：姓名、單位、行動電話必填，並確認有 FamilyMart App（獎品以 App 轉贈；獎名有「紅包」的另行領取，不需要 App）。領獎前可以更正
function doPost(e) {
  var res;
  try { res = claim(JSON.parse(e.postData.contents)); } catch (err) { res = { ok: false, reason: 'error' }; console.error(err); }
  return ContentService.createTextOutput(JSON.stringify(res)).setMimeType(ContentService.MimeType.JSON);
}
function words(v, n) { return String(v || '').replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, n); }
function claim(p) {
  var sid = clean(p.sid), name = words(p.name, 20), unit = words(p.unit, 30), tel = String(p.phone || '').replace(/\D/g, '').replace(/^886/, '0');
  if (p.action !== 'claim') return { ok: false, reason: 'unknown' };
  if (!name) return { ok: false, reason: 'name' };
  if (!unit) return { ok: false, reason: 'unit' };
  if (tel ? !/^09\d{8}$/.test(tel) : !p.same) return { ok: false, reason: 'phone' };
  var lock = LockService.getScriptLock(), s = settings();
  if (!lock.tryLock(25000)) return { ok: false, reason: 'busy' };
  CACHE = {};
  try {
    var r = rows('場次').slice(1).filter(function (x) { return sid && x[0] === sid; })[0], all = rows('中獎紀錄'), i;
    if (r && /^-./.test(r[4])) return { ok: false, reason: String(r[4]).slice(1), released: true, result: result(r) }; // 已放回的獎，重送得到同樣回覆
    if (!r || !r[5]) return { ok: false, reason: 'session' };
    for (i = 1; i < all.length; i++) if (all[i][4] === r[5]) {
      if (yes(all[i][5])) return { ok: false, reason: 'taken' };
      if (expired(all[i][0], s)) return { ok: false, reason: 'over' };
      if (p.app !== true && !/紅包/.test(all[i][3])) return { ok: false, reason: 'app' }; // 紅包另行領取，不需要 App
      if (!tel && !all[i][8]) return { ok: false, reason: 'phone' }; // 更正時可沿用原本的電話，但不能沒有
      // 這個號碼已經得過最大獎，或當天已領滿：第一次登記就把獎放回去；更正資料時只拒絕，不影響原本的登記
      var no = tel ? quota(s, '', tel, all[i][0], i) : '';
      if (no) {
        if (all[i][8]) return { ok: false, reason: no };
        release(i, no); return { ok: false, reason: no, released: true, result: { key: '-', name: wish(s, r[2]), code: '', off: no } };
      }
      // 開頭加單引號：一律存成文字，電話不掉 0，也不會被當成公式
      sheet('中獎紀錄').getRange(i + 1, 7, 1, 4).setValues([["'" + name, "'" + unit, "'" + (tel || String(all[i][8]).replace(/^'/, '')), new Date()]]);
      // 登記最大獎時，同一號碼在那之後得到、還沒領的獎要放回去
      if (tel && /^grand/.test(all[i][2])) all.forEach(function (x, j) { if (j && j !== i && !/^-/.test(x[2]) && digits(x[8]) === tel && !yes(x[5]) && new Date(x[0]) > new Date(all[i][0])) release(j, 'crown'); });
      return { ok: true };
    }
    return { ok: false, reason: 'session' };
  } finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}
function digits(v) { return String(v || '').replace(/\D/g, ''); }
// 得獎限制：同一號碼每天最多幾份；得過每日最大獎之後，整個活動都不能再得獎。回傳 ''、'full'（當天已滿）或 'crown'（已得最大獎）
// 登記時用號碼查（skip 是這一筆自己）；抽獎時還沒填號碼，用玩家查，也算進他登記過的號碼
function quota(s, who, tel, at, skip) {
  var all = rows('中獎紀錄'), t = {}, n = 0, crown = false, day = fmt(at, 'yyyy-MM-dd');
  if (tel) t[tel] = 1; else all.forEach(function (r, i) { if (i && r[1] === who && digits(r[8])) t[digits(r[8])] = 1; });
  all.forEach(function (r, i) {
    if (!i || i === skip || /^-/.test(r[2]) || !(t[digits(r[8])] || !tel && r[1] === who)) return;
    if (/^grand/.test(r[2]) && new Date(r[0]) <= new Date(at)) crown = true;
    if (fmt(r[0], 'yyyy-MM-dd') === day) n++;
  });
  return crown ? 'crown' : n >= (Number(s['每個手機號碼每天得獎上限']) || 2) ? 'full' : '';
}
// 把一份獎放回去：庫存加回、紀錄註明、該場改成沒中獎。i 是中獎紀錄的第幾列（從 0 起算，含標題）
function release(i, why) {
  var w = rows('中獎紀錄')[i], code = w[4];
  if (/^grand/.test(w[2])) rows('每日大獎').forEach(function (r, k) { if (k && r[3] === code) sheet('每日大獎').getRange(k + 1, 3, 1, 2).setValues([['', '']]); });
  else rows('獎項').forEach(function (r, k) { if (k && String(r[0]) === String(w[2])) sheet('獎項').getRange(k + 1, 4).setValue(Math.max(0, (Number(r[3]) || 0) - 1)); });
  sheet('中獎紀錄').getRange(i + 1, 3, 1, 2).setValues([['-', '已放回：' + w[3] + ({ crown: '（這個號碼已得過最大獎）', full: '（這個號碼當天已領滿）', late: '（逾時沒有登記）' })[why]]]);
  rows('場次').forEach(function (r, k) { if (k && r[5] === code) sheet('場次').getRange(k + 1, 5, 1, 2).setValues([['-' + why, '']]); });
  CACHE = {};
}
// 抽中後超過期限還沒登記的獎，自動放回去。看「登記時間」判斷：到期刪除姓名電話之後，登記時間還在，不會誤放
function mins(s) { return Number(s['登記期限（分鐘）']) || 30; }
function stale(s) {
  var now = new Date(), out = [];
  rows('中獎紀錄').forEach(function (r, i) { if (i && r[0] && !/^-/.test(r[2]) && !yes(r[5]) && !r[6] && !r[8] && !r[9] && now - new Date(r[0]) > mins(s) * 6e4) out.push(i); });
  return out;
}
function sweep(s) { stale(s).forEach(function (i) { release(i, 'late'); }); }
// 首頁查數量或開局時順便整理：有逾時的才排隊
function tidy(s) {
  if (!stale(s).length) return;
  var lock = LockService.getScriptLock(); if (!lock.tryLock(3000)) return;
  CACHE = {}; try { sweep(s); } finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}
// 個資最晚保留到活動最後一天之後幾天（設定可改，0 表示活動隔天就刪）
function keepDays(s) { var v = s['個資保留天數']; return v === '' || v == null || isNaN(v) ? 7 : Math.max(0, Number(v)); }
function expired(at, s) {
  var day = at ? fmt(at, 'yyyy-MM-dd') : '', first = s['開始日期'] ? fmt(s['開始日期'], 'yyyy-MM-dd') : '', end = day;
  if (first && day >= first) end = plus(first, (Number(s['活動天數']) || 1) - 1);
  return !!end && fmt(new Date(), 'yyyy-MM-dd') > plus(end, keepDays(s));
}
function plus(day, n) { return new Date(Date.parse(day + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10); }
// 由每日排程執行（setup 會自動建立）：到期的得獎人資料清空，保留中獎紀錄
function autoClear() {
  CACHE = {}; var s = settings(), lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    rows('中獎紀錄').forEach(function (r, i) { if (i && (r[6] || r[7] || r[8]) && expired(r[0], s)) sheet('中獎紀錄').getRange(i + 1, 7, 1, 3).setValues([['', '', '']]); });
  } finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}
// 想提早刪除時手動執行：清掉所有姓名、單位、電話，保留中獎紀錄
function clearContacts() {
  CACHE = {}; var n = rows('中獎紀錄').length - 1, v = [];
  for (var i = 0; i < n; i++) v.push(['', '', '']);
  if (n > 0) sheet('中獎紀錄').getRange(2, 7, n, 3).setValues(v);
}

// 試抽後的清理：在編輯器手動執行一次。清掉測試的場次與中獎紀錄，並把時段等設定改回預設
// 防呆：活動開放中，或中獎紀錄裡有不是「測試」開頭的姓名、已領取的獎，就不執行
function resetTest() {
  CACHE = {}; var s = settings();
  if (yes(s['活動開放'])) throw new Error('請先把「活動開放」改成 FALSE，再執行 resetTest。');
  rows('中獎紀錄').slice(1).forEach(function (r) { if (yes(r[5]) || (r[6] && !/^'?測試/.test(String(r[6])))) throw new Error('中獎紀錄裡有真的得獎人，不能清除。'); });
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    [['場次', 7], ['中獎紀錄', 10]].forEach(function (x) { var n = rows(x[0]).length - 1; if (n > 0) sheet(x[0]).getRange(2, 1, n, x[1]).clearContent(); });
    rows('獎項').forEach(function (r, i) { if (i && r[0]) sheet('獎項').getRange(i + 1, 4).setValue(0); });
    rows('每日大獎').forEach(function (r, i) { if (i) sheet('每日大獎').getRange(i + 1, 3, 1, 2).setValues([['', '']]); });
    rows('入場碼').forEach(function (r, i) { if (i && r[1]) sheet('入場碼').getRange(i + 1, 2, 1, 2).setValues([['', '']]); });
    var def = { '開始日期': '', '每日開始（時）': 9, '每日結束（時）': 21, '最短遊戲秒數': 60 };
    rows('設定').forEach(function (r, i) { if (def.hasOwnProperty(r[0])) sheet('設定').getRange(i + 1, 2).setValue(def[r[0]]); });
    var ps = PropertiesService.getScriptProperties(); Object.keys(ps.getProperties()).forEach(function (k) { if (/^grand-/.test(k)) ps.deleteProperty(k); });
  } finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}

function route(p) {
  CACHE = {};
  if (p.action === 'info') { tidy(settings()); return info(); }
  if (p.action !== 'start' && p.action !== 'spin') return { ok: false, reason: 'unknown' };
  var s = settings();
  // 開局先讀資料、出題，只有寫入那一刻才排隊；要核銷入場碼或計算保底獎庫存時全程排隊。抽獎一律全程排隊，才不會多發
  if (p.action === 'start' && !yes(s['需要入場碼']) && !String(s['保底獎代號'] || '').trim()) { tidy(s); return start(p, s, true); }
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(25000)) return { ok: false, reason: 'busy' };
  CACHE = {}; // 排到之後一定重讀，看得到前一個人的結果
  try { sweep(s); return p.action === 'start' ? start(p, s) : spin(p, s);
  } finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}

// 同一次請求裡，每個分頁只讀一次（讀試算表最花時間）
var CACHE = {};
function rows(name) { return CACHE[name] || (CACHE[name] = sheet(name).getDataRange().getValues()); }
function sheet(name) { return SpreadsheetApp.getActive().getSheetByName(name); }
function clean(s) { return String(s || '').replace(/[^\w-]/g, '').slice(0, 64); }
function settings() { var o = {}; rows('設定').forEach(function (r) { o[r[0]] = r[1]; }); return o; }
function yes(v) { return v === true || /^(true|是|1)$/i.test(String(v)); }
function fmt(d, f) { return Utilities.formatDate(new Date(d), Session.getScriptTimeZone(), f); }
// 今天是活動第幾天、現在的狀態：off 未開放、before 還沒開始、early 今天未到時間、open、late 今天已結束、over 活動結束
function day(s) {
  var now = new Date(), t = fmt(now, 'yyyy-MM-dd'), hm = fmt(now, 'H:m').split(':'), o = { days: Number(s['活動天數']) || 1, from: Number(s['每日開始（時）']) || 0, to: Number(s['每日結束（時）']) || 24, date: t, min: Number(hm[0]) * 60 + Number(hm[1]) };
  if (!yes(s['活動開放']) || !String(s['主辦單位']).trim() || !s['開始日期']) { o.n = 0; o.status = 'off'; return o; }
  o.first = fmt(s['開始日期'], 'yyyy-MM-dd');
  o.n = Math.round((Date.parse(t) - Date.parse(o.first)) / 864e5) + 1;
  o.status = o.n < 1 ? 'before' : o.n > o.days ? 'over' : o.min < o.from * 60 ? 'early' : o.min >= o.to * 60 ? (o.n === o.days ? 'over' : 'late') : 'open';
  return o;
}
// 每日最大獎：後台在每天開放時段的前七成裡，暗中選一個時刻；過了那個時刻，第一位扭蛋的人得獎
function grand(d) {
  var all = rows('每日大獎'), i;
  for (i = 1; i < all.length; i++) if (d.n > 0 && Number(all[i][0]) === d.n && all[i][1]) return { row: i + 1, key: 'grand' + d.n, name: String(all[i][1]), at: all[i][2], code: String(all[i][3] || '') };
  return null;
}
// 前幾天沒送出的最大獎併入今天：各自另選一個時刻，回傳到今天為止還沒送出的
function owed(d) {
  var out = [], i, g; if (d.n < 1 || d.n > d.days) return out;
  for (i = 1; i <= d.n; i++) { g = grand({ n: i }); if (g && !g.at) { g.n = i; out.push(g); } }
  return out;
}
// 首頁與開局用：今天的最大獎；more 是前幾天累加過來還沒送出的份數，added 是累加過來今天已送出的份數
function todayGrand(d) {
  if (d.n < 1 || d.n > d.days) return null;
  var o = owed(d), g = grand(d) || o[o.length - 1], v, i, x; if (!g) return null;
  v = showGrand(g); v.more = o.filter(function (z) { return z.key !== g.key; }).length; v.added = 0;
  for (i = 1; i < d.n; i++) { x = grand({ n: i }); if (x && x.at && fmt(x.at, 'yyyy-MM-dd') === d.date) v.added++; }
  return v;
}
function moment(d, n) {
  var p = PropertiesService.getScriptProperties(), k = 'grand-' + d.date + (n === d.n ? '' : '-' + n), v = p.getProperty(k);
  if (v === null || v === undefined) { v = String(Math.floor(d.from * 60 + Math.random() * (d.to - d.from) * 60 * .7)); p.setProperty(k, v); }
  return Number(v);
}
function showGrand(g) { return g && { key: g.key, name: g.name, out: !!g.at, time: g.at ? fmt(g.at, 'HH:mm') : '', code: g.at ? g.code.slice(0, 2) + '****' + g.code.slice(-2) : '' }; }
// 首頁公告：不需登記，任何人可看。只公佈今天與過去的最大獎，不透露釋出時刻
function info() {
  var s = settings(), d = day(s), o = pub(s), past = [], i, g;
  o.ok = true; o.status = d.status; o.day = d.n; o.days = d.days; o.from = d.from; o.to = d.to; o.first = d.first || '';
  o.chk = [RULE.nq, prizes().length, prizes().reduce(function (n, x) { return n + x.total; }, 0)]; // 更新後核對用：題數、獎項種類、獎品總數
  if (d.status === 'off') { o.prizes = []; return o; }
  o.grand = todayGrand(d);
  for (i = 1; i < d.n && i <= d.days; i++) { var raw = grand({ n: i }); g = showGrand(raw); if (g) { g.day = i; g.on = raw.at ? Math.round((Date.parse(fmt(raw.at, 'yyyy-MM-dd')) - Date.parse(d.first)) / 864e5) + 1 : 0; past.push(g); } }
  o.past = past; return o;
}
// 獎品的兌換期限：填日期或文字都可以，印在獎品券上；空白就只提醒注意期限
function until(v) { return !v ? '' : typeof v === 'object' ? fmt(v, 'yyyy-MM-dd').replace(/-0?/g, '/') : words(v, 12); }
function prizes() {
  return rows('獎項').slice(1).map(function (r, i) {
    return { row: i + 2, key: String(r[0]), name: String(r[1]), total: Number(r[2]) || 0, issued: Number(r[3]) || 0, p: Math.max(0, Number(r[4]) || 0), day: r[5] === '' ? Infinity : Number(r[5]) || 0, exp: until(r[6]), on: Number(r[7]) || 0 };
  }).filter(function (x) { return x.key && x.key !== '-'; });
}
// 填了「第幾天」的獎只在那一天提供，沒送完的留到之後
// 今天各獎的份數與剩餘。前幾天沒送出的累加到今天：今天份數＝每日上限 × 到今天為止的天數 − 前幾天已送出的，且不超過總數
function stockOf(s) {
  var d = day(s), n = Math.max(1, Math.min(d.n, d.days)), was = {}, now = {};
  rows('中獎紀錄').slice(1).forEach(function (r) {
    var t = r[0] ? fmt(r[0], 'yyyy-MM-dd') : ''; if (!t || t < d.first) return;
    var c = t < d.date ? was : now; c[r[2]] = (c[r[2]] || 0) + 1;
  });
  return function (x) {
    var a = was[x.key] || 0, b = now[x.key] || 0, lim = Math.max(0, Math.min(x.day * (x.on ? (n >= x.on ? 1 : 0) : n) - a, x.total - x.issued + b));
    return { limit: lim, left: Math.max(0, lim - b) };
  };
}
// 沒中獎時的祝福語：依場次種子挑一句，重送或重新整理都是同一句
function wishes(s) { var l = String(s['沒中獎的祝福語'] || '').split(/[、,，\n]/).map(function (x) { return x.trim(); }).filter(String); return l.length ? l : ['銘謝惠顧']; }
function wish(s, seed) { var l = wishes(s); return l[Number(seed) % l.length]; }
function baseOf(s, list) { var k = String(s['保底獎代號'] || '').trim(); return list.filter(function (x) { return x.key === k; })[0] || null; }
// 指定日的獎共用一份機率：前幾天留下的和今天的同時有貨時平分，總中獎率不變
function share(list, stock) {
  var k = list.filter(function (x) { return x.on && stock(x).left; }).length;
  list.forEach(function (x) { if (x.on) x.p = stock(x).left ? x.p / k : 0; }); return list;
}
function pub(s) {
  var list = prizes(), base = baseOf(s, list), stock = stockOf(s), sum = 0; share(list, stock);
  var out = list.map(function (x) {
    var q = stock(x), gone = !q.left, p = gone || x === base ? 0 : x.p; sum += p;
    return { key: x.key, name: x.name, p: p, out: gone, limit: q.limit, left: q.left, on: x.on };
  }).filter(function (x) { return !x.on || x.limit > 0; });   // 還沒輪到或已送完的指定日獎品不公佈
  out.forEach(function (x) { if (base && x.key === base.key) x.p = Math.max(0, 100 - sum); });
  return { host: String(s['主辦單位']), cap: Number(s['每個手機號碼每天得獎上限']) || 2, mins: mins(s), keep: keepDays(s), contact: String(s['聯絡方式'] || ''), base: base ? base.key : '', wishes: wishes(s), prizes: out };
}
// 扭蛋次數不限，只限制每個手機號碼的得獎份數。想限制的話，在「設定」加一列「每個瀏覽器每天抽獎次數」填數字
function spins(s) { return Number(s['每個瀏覽器每天抽獎次數']) || Infinity; }
// 這個人今天已扭過的場次
function drawn(who) { var t = fmt(new Date(), 'yyyy-MM-dd'); return rows('場次').slice(1).filter(function (r) { return r[1] === who && r[4] && fmt(r[6], 'yyyy-MM-dd') === t; }); }
function result(r) { // 場次列 → 玩家看到的結果
  var s = settings(), k = String(r[4]), n = '', exp = ''; prizes().forEach(function (x) { if (x.key === k) { n = x.name; exp = x.exp; } });
  if (/^grand\d+$/.test(k)) n = (grand({ n: Number(k.slice(5)) }) || { name: '今日最大獎' }).name;
  if (/^-/.test(k)) { n = { key: '-', name: wish(s, r[2]), exp: '', code: '', left: 0, grand: false, base: false }; if (k.length > 1) n.off = k.slice(1); return n; } // -full、-crown 是登記時放回的獎
  return { key: k, name: n, exp: exp, code: String(r[5]), left: Math.max(0, Math.round((new Date(r[6]) - new Date()) / 1000) + mins(s) * 60), grand: /^grand/.test(k), base: k === String(s['保底獎代號'] || '').trim() };
}

function start(p, s, alone) {
  var dev = clean(p.device);
  if (!dev) return { ok: false, reason: 'device' };
  var d0 = day(s); if (d0.status !== 'open') return { ok: false, reason: d0.status === 'off' ? 'closed' : d0.status, from: d0.from, to: d0.to };
  var who = 'D:' + dev;
  if (yes(s['需要入場碼'])) {
    var t = clean(p.ticket).toUpperCase(), hit = 0;
    rows('入場碼').forEach(function (r, i) { if (i && t && String(r[0]).trim().toUpperCase() === t && (!r[1] || r[1] === who)) hit = i + 1; });
    if (!hit) return { ok: false, reason: 'ticket' };
    sheet('入場碼').getRange(hit, 2, 1, 2).setValues([[who, new Date()]]);
    who = 'T:' + t;
  }
  var d = drawn(who), out = pub(s); out.grand = todayGrand(d0);
  if (d.length >= spins(s)) return { ok: false, reason: 'drawn', sid: d[d.length - 1][0], host: out.host, keep: out.keep, contact: out.contact, result: result(d[d.length - 1]) };
  var no = quota(s, who, '', new Date()); if (no) return { ok: false, reason: no };
  // 有設保底獎時：要夠分給兩小時內正在玩的人，不夠就不開新局
  var base = baseOf(s, prizes());
  if (String(s['保底獎代號'] || '').trim()) {
    var busy = {}; rows('場次').slice(1).forEach(function (r) { if (!r[4] && r[1] !== who && new Date() - new Date(r[3]) < 72e5) busy[r[1]] = 1; });
    if (!base || base.total - base.issued <= Object.keys(busy).length) return { ok: false, reason: 'empty' };
  }
  out.ok = true; out.sid = Utilities.getUuid(); 
  out.seed = pickSeed(rows('場次').slice(1).filter(function (r) { return r[1] === who; }).slice(-3).map(function (r) { return Number(r[2]); }), Math.random);
  // 多人同時寫入時，試算表偶爾會漏掉一列，所以每次寫入都要排隊
  var lock = alone && LockService.getScriptLock();
  if (lock && !lock.tryLock(25000)) return { ok: false, reason: 'busy' };
  try { sheet('場次').appendRow([out.sid, who, out.seed, new Date(), '', '', '']); }
  finally { if (lock) { SpreadsheetApp.flush(); lock.releaseLock(); } }
  return out;
}

// 場次編號的參數叫 game：網址參數 sid、c 是 Google 保留字，用了會被直接退回
function spin(p, s) {
  var sid = clean(p.game), all = rows('場次'), i, r = null;
  for (i = 1; i < all.length; i++) if (sid && all[i][0] === sid) { r = all[i]; break; }
  if (!r) return { ok: false, reason: 'session' };
  if (r[4]) return { ok: true, result: result(r) };            // 重送：回傳原結果，不重抽
  // 關門前已開局的人，多給 30 分鐘完成
  var d = day(s), late = d.n >= 1 && d.n <= d.days && d.min >= d.to * 60 && d.min < d.to * 60 + 30;
  if (d.status !== 'open' && !late) return { ok: false, reason: d.status === 'off' ? 'closed' : d.status, from: d.from, to: d.to };
  if (drawn(r[1]).length >= spins(s)) return { ok: false, reason: 'limit' };
  if (new Date() - new Date(r[3]) < (Number(s['最短遊戲秒數']) || 0) * 1000) return { ok: false, reason: 'fast' };
  if (!judge(makeGame(Number(r[2])), p.log).ok) return { ok: false, reason: 'unqualified' };
  var no = quota(s, r[1], '', new Date()); if (no) return { ok: false, reason: no };
  var g = owed(d).filter(function (x) { return d.min >= moment(d, x.n); })[0], big = !!g, win = big ? g : draw(s), now = new Date(), code = '';
  if (win) {
    code = newCode();
    if (big) sheet('每日大獎').getRange(win.row, 3, 1, 2).setValues([[now, code]]);
    else sheet('獎項').getRange(win.row, 4).setValue(win.issued + 1);
    sheet('中獎紀錄').appendRow([now, r[1], win.key, win.name, code, false]);
  }
  sheet('場次').getRange(i + 1, 5, 1, 3).setValues([[win ? win.key : '-', code, now]]);
  return { ok: true, result: { key: win ? win.key : '-', name: win ? win.name : wish(s, r[2]), exp: win && win.exp || '', code: code, left: win ? mins(s) * 60 : 0, grand: big, base: !!win && win.key === String(s['保底獎代號'] || '').trim() } };
}

// 機率是固定百分比：發完或達每日上限的獎項，那一段變成祝福語（有設保底獎則給保底獎），不會推高其他獎項
function draw(s) {
  var stock = stockOf(s), x = Math.random() * 100, sum = 0, list = share(prizes(), stock), base = baseOf(s, list), i;
  var left = function (z) { return z.issued < z.total; };
  for (i = 0; i < list.length; i++) {
    if (list[i] === base) continue;
    sum += list[i].p;
    if (x < sum) { if (stock(list[i]).left) return list[i]; break; }
  }
  if (!base) return null;                       // 沒設保底獎：送祝福語
  if (left(base)) return base;
  // 保底獎意外用完（例如活動中改小總數）：給剩最多的獎項，仍然有獎
  list = list.filter(function (z) { return left(z) && !z.on; }).sort(function (a, b) { return (b.total - b.issued) - (a.total - a.issued); });
  return list[0] || null;
}
function newCode() {
  var used = {}, c; rows('中獎紀錄').forEach(function (r) { used[r[4]] = 1; });
  do { c = ''; for (var i = 0; i < 8; i++) c += CODE_CHARS.charAt(Math.floor(Math.random() * CODE_CHARS.length)); } while (used[c] || !/\d/.test(c) || !/[A-Z]/.test(c)); // 一定同時有數字和英文
  return c;
}

/* === 共用規則開始：網頁與後台必須一字不差（tools/yidian-blender/test_lottery.js 會檢查） === */
var RULE = { clues: 8, need: 5, digs: 15, comp: 6, w: 750, br: 44, nq: 96, nv: 4, run: 2, ez: [0, 1, 3, 5, 9, 19, 24, 37, 46, 71, 76, 78, 79, 82, 92, 94, 95] };
var POS = [[.405,.497,.05],[.45,.622,.05],[.79,.453,.075],[.29,.292,.08],[.77,.25,.085],[.105,.352,.085],[.62,.84,.085],[.315,.12,.09],[.85,.685,.09],[.2,.855,.08],[.72,.088,.075],
  [.2,-.13,.08],[.43,-.15,.07],[.79,-.125,.09],[1.15,-.12,.08],[.045,.11,.07],[1.17,.147,.08],[1.36,.294,.08],[1.38,-.115,.085],[1.36,.75,.08],[1.1,.74,.08],[.98,.885,.07],[.68,1.12,.085],[1.24,1.115,.09]
].map(function (a) { return [a[0] / 1.5, (a[1] + .25) / 1.5, a[2] * 700]; });
function rng(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function pickN(R, n, k) { var a = [], i, j, t; for (i = 0; i < n; i++) a.push(i); for (i = n - 1; i > 0; i--) { j = Math.floor(R() * (i + 1)); t = a[i]; a[i] = a[j]; a[j] = t; } return a.slice(0, k); }
function steps(a, b) { return Math.sqrt(Math.pow((a[0] - b[0]) * RULE.w, 2) + Math.pow((a[1] - b[1]) * RULE.w * 1.25, 2)); }
function moveTo(p, d, n) { return [p[0] + Math.sin(d * Math.PI / 4) * n / RULE.w, p[1] - Math.cos(d * Math.PI / 4) * n / RULE.w / 1.25]; }
// 同一個種子永遠產生同一局：4 題地點謎語、1 題方位、3 題猜一猜
// 順序由淺入深：第 1 張是簡單的猜一猜（ez），第 2 張是地點謎語，方位推理排在第 3～5 張，其餘打散
function makeGame(seed) {
  var R = rng(seed), out = [], i, g, e = RULE.ez[Math.floor(R() * RULE.ez.length)];
  pickN(R, POS.length, 4).forEach(function (p) { out.push({ t: 'p', i: p, v: Math.floor(R() * RULE.nv), at: [POS[p][0], POS[p][1]], r: POS[p][2] }); });
  [e].concat(pickN(R, RULE.nq, 3).filter(function (q) { return q !== e; }).slice(0, 2)).forEach(function (q) { out.push({ t: 'q', i: q, o: pickN(R, 3, 3) }); });
  for (i = 0; i < 5000; i++) {
    g = { t: 'b', s: Math.floor(R() * POS.length), d: Math.floor(R() * 8), n: (6 + Math.floor(R() * 13)) * 10, w: (4 + Math.floor(R() * 9)) * 10, r: RULE.br };
    g.e = (g.d + (R() < .5 ? 2 : 6)) % 8;
    g.at = moveTo(moveTo(POS[g.s], g.d, g.n), g.e, g.w);
    if (g.at[0] > .05 && g.at[0] < .95 && g.at[1] > .05 && g.at[1] < .95 && POS.every(function (p) { return steps(p, g.at) > 60; })) break;
  }
  i = pickN(R, 5, 5).map(function (k) { return out[[1, 2, 3, 5, 6][k]]; });
  i.splice(Math.floor(R() * 3), 0, g);
  return [out[4], out[0]].concat(i);
}
// 挑種子：prev 是這位玩家最近幾局的種子。避開看過的地點和題目，第一張尤其不重複
function pickSeed(prev, rnd) {
  var ids = function (s) { return makeGame(s).map(function (g) { return g.t + (g.t === 'b' ? g.s + '-' + g.d : g.i); }); }, seen = {}, best = 0, low = 1e9, i, s, a, n;
  prev.forEach(function (x) { var g = ids(x); g.forEach(function (k) { seen[k] = 1; }); });
  for (i = 0; i < 40 && low > 0; i++) {
    s = Math.floor(rnd() * 2147483647) + 1; a = ids(s);
    n = a.reduce(function (t, k) { return t + (seen[k] ? 1 : 0); }, 0) + (seen[a[0]] ? 9 : 0);
    if (n < low) { low = n; best = s; }
  }
  return best;
}
// 紀錄格式：d題號.橫座標萬分比.縱座標萬分比（開挖）、q題號.選項（作答，0 為正解，答錯可再猜），以 _ 分隔
function judge(game, log) {
  var done = {}, digs = 0, n = 0, bad = false, run = 0, more = 0;
  // 連續 run 張沒有失手，多送 1 把鏟子；猜錯或挖錯就重新算
  var hit = function (k) { done[k] = 1; n++; if (++run % RULE.run === 0) more++; };
  String(log || '').split('_').forEach(function (e) {
    var m = /^([dq])(\d)\.(\d{1,5})(?:\.(\d{1,5}))?$/.exec(e), c = m && game[m[2]];
    if (!c || done[m[2]] || (m[1] === 'q') !== (c.t === 'q')) { bad = true; return; }
    if (c.t === 'q') { if (m[3] === '0') hit(m[2]); else run = 0; return; }
    digs++; if (digs > RULE.digs + more) { bad = true; return; }
    if (steps([m[3] / 1e4, (m[4] || 0) / 1e4], c.at) <= c.r) hit(m[2]); else run = 0;
  });
  // 過關：完成 need 張，而且方位推理（關鍵題）必須完成
  var key = game.every(function (c, k) { return c.t !== 'b' || done[k]; });
  return { solved: n, digs: digs, run: run, more: more, key: key, ok: !bad && key && n >= RULE.need };
}
/* === 共用規則結束 === */
