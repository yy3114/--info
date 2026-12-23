/**
 * 聖誕網站實體獎品後台（Google Apps Script）
 * 部署方式與步驟見同資料夾的 README.md
 *
 * 試算表兩個分頁：
 *   庫存：key | 名稱 | 單位 | 總數 | 已發出
 *   裝置：device | plays（已拆輪數） | block（冷卻到第幾輪） | updated
 *
 * 網頁呼叫方式（JSONP，避免跨網域問題）：
 *   ?action=round&device=ID&callback=cb   開新一輪：輪數 +1，回傳是否冷卻中、各項剩餘數量
 *   ?action=claim&device=ID&key=kexuemian&callback=cb   領一份實體：檢查冷卻與庫存，成功回傳編號
 */

var SHEET_STOCK = "庫存";
var SHEET_DEV = "裝置";
var COOL_ROUNDS = 15;   // 中一樣實體後，之後連續 15 輪不再出實體

// 第一次使用時手動執行一次：建立分頁、填入獎品數量（之後要改數量直接改試算表即可）
function setup() {
  var ss = SpreadsheetApp.getActive();
  var st = ss.getSheetByName(SHEET_STOCK) || ss.insertSheet(SHEET_STOCK);
  st.clear();
  st.appendRow(["key", "名稱", "單位", "總數", "已發出"]);
  [
    ["kexuemian", "科學麵", "包", 20, 0],
    ["coffee", "全家特濃經典拿鐵大杯", "杯", 10, 0],
    ["77bar", "七七乳加巧克力", "條", 6, 0],
    ["guaiguai", "乖乖", "包", 5, 0]
  ].forEach(function (r) { st.appendRow(r); });
  var dv = ss.getSheetByName(SHEET_DEV) || ss.insertSheet(SHEET_DEV);
  dv.clear();
  dv.appendRow(["device", "plays", "block", "updated"]);
}

function doGet(e) {
  var p = (e && e.parameter) || {};
  var res;
  try {
    res = route(p);
  } catch (err) {
    res = { ok: false, error: String(err) };
  }
  var body = JSON.stringify(res);
  if (p.callback) {
    return ContentService.createTextOutput(p.callback + "(" + body + ");")
      .setMimeType(ContentService.MimeType.JAVASCRIPT);
  }
  return ContentService.createTextOutput(body).setMimeType(ContentService.MimeType.JSON);
}

function route(p) {
  var dev = String(p.device || "").slice(0, 64);
  if (!dev) return { ok: false, error: "no device" };
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var ss = SpreadsheetApp.getActive();
    var st = ss.getSheetByName(SHEET_STOCK);
    var dv = ss.getSheetByName(SHEET_DEV);
    var stock = readStock(st);
    var rec = findDevice(dv, dev);

    if (p.action === "round") {
      rec.plays += 1;
      saveDevice(dv, rec);
      var rem = {};
      stock.forEach(function (s) { rem[s.key] = Math.max(0, s.total - s.issued); });
      return { ok: true, plays: rec.plays, blocked: rec.plays <= rec.block, stock: rem };
    }

    if (p.action === "claim") {
      var item = null;
      stock.forEach(function (s) { if (s.key === p.key) item = s; });
      if (!item) return { ok: false, reason: "unknown" };
      if (rec.plays <= rec.block) return { ok: false, reason: "cooldown" };
      if (item.issued >= item.total) return { ok: false, reason: "soldout" };
      item.issued += 1;
      st.getRange(item.row, 5).setValue(item.issued);
      rec.block = rec.plays + COOL_ROUNDS;
      saveDevice(dv, rec);
      return { ok: true, no: item.issued, name: item.name, unit: item.unit };
    }

    return { ok: false, error: "unknown action" };
  } finally {
    lock.releaseLock();
  }
}

function readStock(st) {
  var vals = st.getDataRange().getValues();
  var out = [];
  for (var i = 1; i < vals.length; i++) {
    if (!vals[i][0]) continue;
    out.push({
      row: i + 1, key: String(vals[i][0]), name: String(vals[i][1]),
      unit: String(vals[i][2]), total: Number(vals[i][3]) || 0, issued: Number(vals[i][4]) || 0
    });
  }
  return out;
}

function findDevice(dv, dev) {
  var vals = dv.getDataRange().getValues();
  for (var i = 1; i < vals.length; i++) {
    if (String(vals[i][0]) === dev) {
      return { row: i + 1, plays: Number(vals[i][1]) || 0, block: Number(vals[i][2]) || 0 };
    }
  }
  dv.appendRow([dev, 0, 0, new Date()]);
  return { row: dv.getLastRow(), plays: 0, block: 0 };
}

function saveDevice(dv, rec) {
  dv.getRange(rec.row, 2, 1, 3).setValues([[rec.plays, rec.block, new Date()]]);
}
