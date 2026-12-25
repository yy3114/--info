// 後台測試：node tools/yidian-blender/test_lottery.js（以記憶體試算表模擬 Apps Script）
const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('assert'),R=path.join(__dirname,'../..');
const gs=fs.readFileSync(R+'/backend/taijiang-lottery/Code.gs','utf8'),html=fs.readFileSync(R+'/yi-dian-map.html','utf8');
const cut=s=>s.slice(s.indexOf('/* === 共用規則開始'),s.indexOf('/* === 共用規則結束')); assert(cut(gs).length>1000&&cut(gs)===cut(html),'共用規則不一致');
let clock=Date.parse('2027-01-20T04:00:00Z');
function env(){const S={};class D extends Date{constructor(...a){a.length?super(...a):super(clock)}}
 const sh=n=>({appendRow:r=>S[n].push([...r]),getDataRange:()=>({getValues:()=>S[n].map(r=>[...r])}),getRange:(r,c)=>({setValue:v=>S[n][r-1][c-1]=v,setValues:v=>v.forEach((q,i)=>q.forEach((x,j)=>S[n][r-1+i][c-1+j]=x))})});
 const ss={getSheetByName:n=>S[n]?sh(n):null,insertSheet:n=>(S[n]=[],sh(n))};let u=0;
 const c=vm.createContext({console,Date:D,SpreadsheetApp:{getActive:()=>ss,flush(){}},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},Session:{getScriptTimeZone:()=>'Asia/Taipei'},Utilities:{getUuid:()=>'sid-'+(++u),formatDate:d=>new Date(+d+288e5).toISOString().slice(0,10)}});
 vm.runInContext(gs,c);c.setup();const set=(k,v)=>S['設定'].find(r=>r[0]===k)[1]=v;return{S,c,set,call:p=>c.route(p)}}
const e6=(c,seed,skip=2)=>c.makeGame(seed).map((g,k)=>g.t==='q'?`q${k}.0`:`d${k}.${Math.round(g.at[0]*1e4)}.${Math.round(g.at[1]*1e4)}`).slice(0,8-skip).join('_');
let {S,c,set,call}=env();
assert.equal(call({action:'start',device:'x'}).reason,'closed'); set('活動開放',true); assert.equal(call({action:'start',device:'x'}).reason,'closed'); set('主辦單位','測試');
let a=call({action:'start',device:'x'}); assert(a.ok&&a.prizes.length===6&&a.base===''&&a.wishes[0]==='新年快樂'&&a.prizes.reduce((t,x)=>t+x.p,0)===50);
assert.equal(call({action:'spin',sid:a.sid,log:e6(c,a.seed)}).reason,'fast'); clock+=9e4;
assert.equal(call({action:'spin',sid:a.sid,log:e6(c,a.seed,3)}).reason,'unqualified');
assert.equal(call({action:'spin',sid:a.sid,log:e6(c,a.seed,0).split('_')[0].concat('_')+Array(8).fill(e6(c,a.seed,0).split('_')[0]).join('_')}).reason,'unqualified');
const b=call({action:'start',device:'x'}); clock+=9e4; // 同一人同時開兩局
const r1=call({action:'spin',sid:a.sid,log:e6(c,a.seed)}); assert(r1.ok); assert.deepEqual({...call({action:'spin',sid:a.sid,log:''}).result},{...r1.result});
assert.equal(call({action:'spin',sid:b.sid,log:e6(c,b.seed)}).reason,'limit'); assert.equal(call({action:'start',device:'x'}).reason,'drawn');
assert.equal(call({action:'spin',sid:'nope',log:''}).reason,'session'); assert(!S['場次'].some(r=>/^=/.test(r[1])));
// 入場碼
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');set('需要入場碼',true);S['入場碼'].push(['AB12','','']);
assert.equal(call({action:'start',device:'p'}).reason,'ticket');assert(call({action:'start',device:'p',ticket:'ab12'}).ok);assert.equal(call({action:'start',device:'q',ticket:'AB12'}).reason,'ticket');
// 庫存、每日上限與機率：3000 人、跨 10 天
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');S['獎項'].splice(1,3,['a','頭獎',2,0,5,''],['b','貳獎',900,0,20,40],['c','參獎',9999,0,30,'']);S['獎項'].length=4;set('保底獎代號','');
let got={},perDay={};for(let i=0;i<1500;i++){const t=call({action:'start',device:'d'+i});clock+=(i%150===149)?864e5:61e3;const q=call({action:'spin',sid:t.sid,log:e6(c,t.seed)});assert(q.ok,q.reason);got[q.result.key]=(got[q.result.key]||0)+1}
S['中獎紀錄'].slice(1).filter(r=>r[2]==='b').forEach(r=>{const d=new Date(+r[0]+288e5).toISOString().slice(0,10);perDay[d]=(perDay[d]||0)+1});
assert(got.a<=2&&S['獎項'][1][3]===got.a);assert(Object.values(perDay).every(n=>n<=40));assert(Math.abs(got.c/1500-.3)<.045,'機率 '+got.c/1500);
assert.equal(new Set(S['中獎紀錄'].slice(1).map(r=>r[4])).size,S['中獎紀錄'].length-1);
// 沒中獎：得到祝福語、沒有兌獎碼，重送是同一句
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');S['獎項'].slice(1).forEach(r=>r[4]=0);
{const seen=new Set();for(let i=0;i<40;i++){const t=call({action:'start',device:'w'+i});clock+=9e4;const o={action:'spin',sid:t.sid,log:e6(c,t.seed)},q=call(o);assert(q.result.key==='-'&&!q.result.code&&t.wishes.includes(q.result.name));assert.equal(call(o).result.name,q.result.name);assert.equal(call({action:'start',device:'w'+i}).result.name,q.result.name);seen.add(q.result.name)}assert(seen.size>3);assert.equal(S['中獎紀錄'].length,1)}
// 選用保底獎：400 人搶 30 份小獎＋380 份保底，每個開局的人都有獎，保底不夠就不開局
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');S['獎項'].splice(1,9,['red','百元紅包',5,0,10,''],['choco','巧克力',25,0,20,''],['noodle','科學麵',380,0,'','']);set('保底獎代號','noodle');
let all={},shut=0;for(let i=0;i<40;i++){const T=[];for(let j=0;j<11;j++){const t=call({action:'start',device:`g${i}-${j}`});t.ok?T.push(t):(assert.equal(t.reason,'empty'),shut++)}clock+=9e4;for(const t of T){const q=call({action:'spin',sid:t.sid,log:e6(c,t.seed)});assert(q.ok&&q.result.key!=='-'&&q.result.code,'沒拿到獎');all[q.result.key]=(all[q.result.key]||0)+1}}
S['獎項'].slice(1).forEach(r=>assert(r[3]<=r[2]&&r[3]===(all[r[0]]||0)));assert(shut>0);console.log('保底模式',all,'發完後擋下',shut);
// 出題：每局 5 謎語＋2 考題＋1 方位，且全部可解
const seen=new Set;for(let s=1;s<20000;s++){const g=c.makeGame(s*7919);assert.equal(g.map(x=>x.t).sort().join(''),'bpppppqq');g.forEach(x=>{if(x.t==='b'){assert(x.at[0]>.05&&x.at[0]<.95&&x.at[1]>.05&&x.at[1]<.95)}else seen.add(x.t+x.i)})}assert.equal(seen.size,24+23);
console.log('後台測試全部通過',got);
