// 後台測試：node tools/yidian-blender/test_lottery.js（以記憶體試算表模擬 Apps Script）
const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('assert'),R=path.join(__dirname,'../..');
const gs=fs.readFileSync(R+'/backend/taijiang-lottery/Code.gs','utf8'),html=fs.readFileSync(R+'/yi-dian-map.html','utf8');
const cut=s=>s.slice(s.indexOf('/* === 共用規則開始'),s.indexOf('/* === 共用規則結束')); assert(cut(gs).length>1000&&cut(gs)===cut(html),'共用規則不一致');
let clock=Date.parse('2027-01-20T04:00:00Z');
// 網頁來的請求，每次寫入試算表都要先排隊（真正的 Google 試算表同時寫入會漏列）
function env(){const S={},PR={},L={web:0,held:0},chkL=()=>{if(L.web&&!L.held)throw Error('沒有排隊就寫入試算表')};class D extends Date{constructor(...a){a.length?super(...a):super(clock)}}
 const sh=n=>({appendRow:r=>{chkL();S[n].push([...r])},getDataRange:()=>({getValues:()=>S[n].map(r=>[...r])}),getRange:(r,c,h,w)=>({clearContent:()=>{for(let i=0;i<h;i++)for(let j=0;j<w;j++)S[n][r-1+i][c-1+j]='';while(S[n].length>1&&S[n].at(-1).every(x=>x===''))S[n].pop()},setValue:v=>{chkL();S[n][r-1][c-1]=v},setValues:v=>chkL()||v.forEach((q,i)=>q.forEach((x,j)=>S[n][r-1+i][c-1+j]=x))})});
 const ss={getSheetByName:n=>S[n]?sh(n):null,insertSheet:n=>(S[n]=[],sh(n))};let u=0;
 const c=vm.createContext({console,Date:D,SpreadsheetApp:{getActive:()=>ss,flush(){}},LockService:{getScriptLock:()=>({tryLock:()=>{if(L.held)throw Error('重複排隊');return L.held=1,true},waitLock(){L.held=1},releaseLock(){L.held=0}})},Session:{getScriptTimeZone:()=>'Asia/Taipei'},Utilities:{getUuid:()=>'sid-'+(++u),formatDate:(d,z,f)=>{const t=new Date(+d+288e5).toISOString();return f=='HH:mm'?t.slice(11,16):f=='H:m'?+t.slice(11,13)+':'+ +t.slice(14,16):t.slice(0,10)}},ScriptApp:{getProjectTriggers:()=>[],deleteTrigger(){},newTrigger:n=>{const o={timeBased:()=>o,everyDays:()=>o,atHour:()=>o,create:()=>PR.trigger=n};return o}},PropertiesService:{getScriptProperties:()=>({getProperty:k=>PR[k]??null,setProperty:(k,v)=>PR[k]=v,getProperties:()=>({...PR}),deleteProperty:k=>delete PR[k]})}});
 vm.runInContext(gs,c);c.setup();const set=(k,v)=>S['設定'].find(r=>r[0]===k)[1]=v;set('開始日期','2026-01-01');set('活動天數',9999);set('每日開始（時）',0);set('每日結束（時）',24);set('登記期限（分鐘）',1e7);S['設定'].push(['每個瀏覽器每天抽獎次數',1]);const days=S['每日大獎'].splice(1);return{S,c,set,PR,days,call:p=>{for(const k of['sid','c'])if(k in p)throw Error('Google 保留的網址參數：'+k);L.web=1;try{return c.route(p)}finally{L.web=0;if(L.held)throw Error('排隊後沒有放開')}}}}
// 前 8-skip 張的正解；關鍵題（方位推理）排最前，key=0 時故意不答
const e6=(c,seed,skip=3,key=1)=>c.makeGame(seed).map((g,k)=>[g.t==='b'?0:1,g.t==='q'?`q${k}.0`:`d${k}.${Math.round(g.at[0]*1e4)}.${Math.round(g.at[1]*1e4)}`]).sort((a,b)=>a[0]-b[0]).slice(key?0:1).map(x=>x[1]).slice(0,8-skip).join('_');
let {S,c,set,call}=env();
assert.equal(call({action:'start',device:'x'}).reason,'closed'); set('活動開放',true); set('主辦單位',''); assert.equal(call({action:'start',device:'x'}).reason,'closed'); set('主辦單位','測試');
let a=call({action:'start',device:'x'}); assert(a.ok&&a.prizes.length===12&&a.prizes.filter(x=>x.on&&x.p===5).length===3&&a.base===''&&a.wishes[0]==='銘謝惠顧'&&a.prizes.reduce((t,x)=>t+x.p,0)===45);
assert.equal(call({action:'spin',game:a.sid,log:e6(c,a.seed)}).reason,'fast'); clock+=9e4;
assert.equal(call({action:'spin',game:a.sid,log:e6(c,a.seed,4)}).reason,'unqualified'); // 完成 4 張不過關，5 張（e6 預設）才過關
assert.equal(c.RULE.need,5);assert.equal(call({action:'spin',game:a.sid,log:e6(c,a.seed,1,0)}).reason,'unqualified','答對 7 張但沒解關鍵題，不能過關');for(let s=1;s<400;s++){const g=c.makeGame(s);assert(c.judge(g,e6(c,s)).ok);assert(!c.judge(g,e6(c,s,1,0)).ok)}assert.equal(c.RULE.digs,15);
{const g=c.makeGame(5),D=g.map((x,k)=>k).filter(k=>g[k].t!=='q'),Q=g.map((x,k)=>k).filter(k=>g[k].t==='q'),hit=k=>`d${k}.${Math.round(g[k].at[0]*1e4)}.${Math.round(g[k].at[1]*1e4)}`,miss=n=>Array.from({length:n},(_,i)=>`d${D[0]}.${(g[D[0]].at[0]>.5?100:9000)+i*7}.${(g[D[0]].at[1]>.5?100:9000)}`),q=Q.map(k=>`q${k}.0`),j=(...a)=>c.judge(g,a.flat().join('_')),b=g.findIndex(x=>x.t==='b'),o=D.filter(k=>k!==b);
 assert(j(miss(14),hit(b),q,hit(o[0])).ok,'第 15 鏟挖中，之後靠連續答對送的鏟子過關');assert(!j(miss(15),hit(b),q,hit(o[0])).ok,'超過 15 鏟應擋下');
 assert.equal(j(q[0],q[1]).more,1);assert.equal(j(q[0],`q${Q[1]}.1`,q[1]).more,0,'猜錯重新算');assert.equal(j(q[0],miss(1),hit(b)).more,0,'挖錯重新算');assert.equal(j(q,hit(b)).more,2);
 assert(j(q[0],q[1],miss(14),hit(b),q[2],hit(o[0])).ok,'多送 1 把後可以挖 16 鏟');assert(!j(q[0],q[1],miss(16),hit(b),q[2],hit(o[0])).ok,'超過多送的鏟子應擋下')}
for(let s=1;s<5000;s++){const g=c.makeGame(s*31),b=g.findIndex(x=>x.t==='b');assert(g[0].t==='q'&&c.RULE.ez.includes(g[0].i)&&g[1].t==='p'&&b>=2&&b<=4,'出題順序');assert.equal(new Set(g.filter(x=>x.t==='q').map(x=>x.i)).size,3)}
assert.equal(call({action:'spin',game:a.sid,log:e6(c,a.seed,0).split('_')[0].concat('_')+Array(8).fill(e6(c,a.seed,0).split('_')[0]).join('_')}).reason,'unqualified');
const b=call({action:'start',device:'x'}); clock+=9e4; // 同一人同時開兩局
const r1=call({action:'spin',game:a.sid,log:e6(c,a.seed)}); assert(r1.ok); assert.deepEqual({...call({action:'spin',game:a.sid,log:''}).result},{...r1.result});
assert.equal(call({action:'spin',game:b.sid,log:e6(c,b.seed)}).reason,'limit'); assert.equal(call({action:'start',device:'x'}).reason,'drawn');
assert.equal(call({action:'spin',game:'nope',log:''}).reason,'session'); assert(!S['場次'].some(r=>/^=/.test(r[1])));
// 入場碼
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');set('需要入場碼',true);S['入場碼'].push(['AB12','','']);
assert.equal(call({action:'start',device:'p'}).reason,'ticket');assert(call({action:'start',device:'p',ticket:'ab12'}).ok);assert.equal(call({action:'start',device:'q',ticket:'AB12'}).reason,'ticket');
// 同一人連開四局：第一張不看過，地點與考題幾乎不重複
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');{let rep=0;for(let i=0;i<60;i++){const ids=[];for(let g=0;g<4;g++){const t=call({action:'start',device:'r'+i});assert(t.ok);ids.push(c.makeGame(t.seed).map(x=>x.t+(x.t==='b'?x.s+'-'+x.d:x.i)));for(const p of ids.slice(0,-1)){assert(!p.includes(ids[g][0]),'第一張重複');rep+=ids[g].filter(x=>p.includes(x)).length}}}assert(rep/60<2,'重複 '+rep/60);console.log('隨機出題：每人四局平均重複',(rep/60).toFixed(2),'張')}
// 庫存、每日上限與機率：3000 人、跨 10 天
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');S['獎項'].splice(1,99,['a','頭獎',2,0,5,''],['b','貳獎',900,0,20,40],['c','參獎',9999,0,30,'']);S['獎項'].length=4;set('保底獎代號','');
let got={},perDay={};for(let i=0;i<1500;i++){const t=call({action:'start',device:'d'+i});clock+=(i%150===149)?864e5:61e3;const q=call({action:'spin',game:t.sid,log:e6(c,t.seed)});assert(q.ok,q.reason);got[q.result.key]=(got[q.result.key]||0)+1}
S['中獎紀錄'].slice(1).filter(r=>r[2]==='b').forEach(r=>{const d=new Date(+r[0]+288e5).toISOString().slice(0,10);perDay[d]=(perDay[d]||0)+1});
assert(got.a<=2&&S['獎項'][1][3]===got.a);{const D=Object.keys(perDay).sort(),t0=Date.parse('2026-01-01');let sum=0;for(const d of D){sum+=perDay[d];assert(sum<=40*((Date.parse(d)-t0)/864e5+1),'累計不超過每日上限 × 天數')}}assert(Math.abs(got.c/1500-.3)<.045,'機率 '+got.c/1500);
assert.equal(new Set(S['中獎紀錄'].slice(1).map(r=>r[4])).size,S['中獎紀錄'].length-1);
// 三天活動：每天恰好一個最大獎、開放時間、每日限量、隔天可再玩、公告內容
{const{S,c,set,call,PR,days}=env();S['每日大獎'].push(...days);set('活動開放',true);set('主辦單位','測');set('開始日期','2027-03-01');set('活動天數',3);set('每日開始（時）',10);set('每日結束（時）',21);
const at=(d,h,m=0)=>clock=Date.parse(`2027-03-0${d}T00:00:00+08:00`)+(h*60+m)*6e4,go=dev=>{const t=call({action:'start',device:dev});if(!t.ok)return t;clock+=61e3;return call({action:'spin',game:t.sid,log:e6(c,t.seed)})};
let champ='';clock=Date.parse('2027-02-27T12:00:00+08:00');assert.equal(call({action:'start',device:'z'}).reason,'before');assert.equal(call({action:'info'}).grand,null);
for(let d=1;d<=3;d++){at(d,9);assert.equal(call({action:'start',device:'z'}).reason,'early');at(d,10);const f=call({action:'info'});assert(f.day===d&&f.status==='open'&&f.grand.name==='500元紅包'&&!f.grand.out&&f.past.length===d-1&&f.prizes[1].left===5&&!JSON.stringify(f).includes('moment'));
 let n=0,first=0;if(d>1)assert.equal(go(champ).reason,'crown','前一天的最大獎得主不能再得獎');for(let i=0;i<200;i++){at(d,10,i*3);const q=go(d+'p'+i);assert(q.ok,q.reason);if(q.result.grand){n++;first=i*3+601;champ=d+'p'+i}}
 const mo=+PR['grand-2027-03-0'+d];assert(n===1&&first>=mo&&first<mo+4&&mo>=600&&mo<600+660*.7,'最大獎 '+[n,first,mo]);assert.equal(go(d+'p1').reason,'drawn');
 const e=call({action:'info'});assert(e.grand.out&&/^..\*{4}..$/.test(e.grand.code));S['獎項'].slice(1).forEach(r=>assert(S['中獎紀錄'].filter(x=>x[2]===r[0]&&new Date(+x[0]+288e5).toISOString().slice(0,10)<='2027-03-0'+d).length<=r[5]*d));
 at(d,20,58);const t=call({action:'start',device:'late'});at(d,21,10);assert.equal(call({action:'start',device:'q'}).reason,d<3?'late':'over');assert(call({action:'spin',game:t.sid,log:e6(c,t.seed)}).ok)}
at(4,12);assert.equal(call({action:'start',device:'z'}).reason,'over');assert.equal(call({action:'info'}).past.length,3);console.log('三天活動：每天最大獎各 1 份，共發',S['中獎紀錄'].length-1,'份')}
// 沒中獎：得到祝福語、沒有兌獎碼，重送是同一句
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');S['獎項'].slice(1).forEach(r=>r[4]=0);
{const seen=new Set();for(let i=0;i<40;i++){const t=call({action:'start',device:'w'+i});clock+=9e4;const o={action:'spin',game:t.sid,log:e6(c,t.seed)},q=call(o);assert(q.result.key==='-'&&!q.result.code&&t.wishes.includes(q.result.name));assert.equal(call(o).result.name,q.result.name);assert.equal(call({action:'start',device:'w'+i}).result.name,q.result.name);seen.add(q.result.name)}assert(seen.size>3);assert.equal(S['中獎紀錄'].length,1)}
// 選用保底獎：400 人搶 30 份小獎＋380 份保底，每個開局的人都有獎，保底不夠就不開局
({S,c,set,call}=env()); set('活動開放',true);set('主辦單位','測');S['獎項'].splice(1,9,['red','百元紅包',5,0,10,''],['choco','巧克力',25,0,20,''],['noodle','科學麵',380,0,'','']);set('保底獎代號','noodle');
let all={},shut=0;for(let i=0;i<40;i++){const T=[];for(let j=0;j<11;j++){const t=call({action:'start',device:`g${i}-${j}`});t.ok?T.push(t):(assert.equal(t.reason,'empty'),shut++)}clock+=9e4;for(const t of T){const q=call({action:'spin',game:t.sid,log:e6(c,t.seed)});assert(q.ok&&q.result.key!=='-'&&q.result.code,'沒拿到獎');all[q.result.key]=(all[q.result.key]||0)+1}}
S['獎項'].slice(1).forEach(r=>assert(r[3]<=r[2]&&r[3]===(all[r[0]]||0)));assert(shut>0);console.log('保底模式',all,'發完後擋下',shut);
// 出題：每局 4 謎語＋3 猜一猜＋1 方位，且全部可解
const seen=new Set;for(let s=1;s<20000;s++){const g=c.makeGame(s*7919);assert.equal(g.map(x=>x.t).sort().join(''),'bppppqqq');g.forEach(x=>{if(x.t==='b'){assert(x.at[0]>.05&&x.at[0]<.95&&x.at[1]>.05&&x.at[1]<.95)}else seen.add(x.t+x.i)})}assert.equal(seen.size,24+c.RULE.nq);
{const g=c.makeGame(5),k=g.findIndex(x=>x.t==='q'),L=e6(c,5,0).split('_');assert(c.judge(g,[`q${k}.1`,`q${k}.2`,...L].join('_')).ok,'猜錯再猜應可過關')}
// 得獎人登記：姓名、單位、電話必填且要有 App、領獎前可更正、不會變成公式、沒中獎不能登記
({S,c,set,call}=env());set('活動開放',true);set('主辦單位','測');S['獎項'].splice(1,9,['coffee','咖啡',1,0,100,'']);
{const t=call({action:'start',device:'n1'}),u=call({action:'start',device:'n2'});assert(t.keep===7);clock+=9e4;assert(call({action:'spin',game:t.sid,log:e6(c,t.seed)}).result.code);assert.equal(call({action:'spin',game:u.sid,log:e6(c,u.seed)}).result.key,'-');
const cl=(sid,o)=>c.claim({action:'claim',sid,phone:'0987654321',app:true,...o}).reason||'ok',row=()=>S['中獎紀錄'][1].slice(6,9);
assert.equal(cl(t.sid,{name:' '}),'name');assert.equal(cl(t.sid,{name:'王'}),'unit');assert.equal(cl(t.sid,{name:'王',unit:'  '}),'unit');assert.equal(cl(t.sid,{name:'王',unit:'個人',phone:'12345'}),'phone');for(const o of[{phone:''},{phone:'',same:true}])assert.equal(cl(t.sid,{name:'王',unit:'個人',...o}),'phone');for(const app of[false,undefined,'true'])assert.equal(cl(t.sid,{name:'王',unit:'個人',app}),'app');assert.deepEqual(row().join(''),'');{const n=S['中獎紀錄'][1],o=n[3];n[3]='500元紅包';assert.equal(cl(t.sid,{name:'王',unit:'個人',app:false,phone:''}),'phone');assert.equal(cl(t.sid,{name:'王',unit:'個人',app:false}),'ok');n[3]=o;n.splice(6,4,'','','','')}assert.equal(cl(u.sid,{name:'王',unit:'個人'}),'session');assert.equal(cl('x',{name:'王',unit:'個人'}),'session');
assert.equal(cl(t.sid,{name:'=1+1',unit:'<b>順流'}),'ok');assert.deepEqual(row(),["'=1+1","'b 順流","'0987654321"]);assert.equal(cl(t.sid,{name:'王小明',unit:'個人',phone:'+886 912-345-678'}),'ok');assert.deepEqual(row(),["'王小明","'個人","'0912345678"]);assert.equal(cl(t.sid,{name:'王小明',unit:'個人',phone:'',same:true}),'ok');assert.equal(row()[2],"'0912345678");
assert.equal(call({action:'claim',game:t.sid,name:'王'}).reason,'unknown');assert(!/王小明|0912/.test(JSON.stringify([call({action:'info'}),call({action:'start',device:'n1'})])));assert.equal(call({action:'start',device:'n1'}).sid,t.sid);
S['中獎紀錄'][1][5]=true;assert.equal(cl(t.sid,{name:'李',unit:'個人'}),'taken');c.clearContacts();assert.deepEqual(row(),['','','']);assert.equal(S['中獎紀錄'][1][3],'咖啡')}
// 個資到期自動刪除：活動最後一天＋保留天數之後才清，清掉後不能再登記
({S,c,set,call,PR}=(()=>env())());assert.equal(PR.trigger,'autoClear');set('活動開放',true);set('主辦單位','測');S['獎項'].splice(1,9,['coffee','咖啡',9,0,100,'']);clock=Date.parse('2027-03-01T04:00:00Z');set('開始日期','2027-03-01');set('活動天數',3);
{const t=call({action:'start',device:'k1'});clock+=9e4;call({action:'spin',game:t.sid,log:e6(c,t.seed)});const go=()=>c.claim({action:'claim',sid:t.sid,name:'王',unit:'個人',phone:'0912345678',app:true}),has=()=>S['中獎紀錄'][1].slice(6,9).filter(Boolean).length,at=d=>{clock=Date.parse(d+'T04:00:00Z');c.autoClear();return has()};assert(go().ok);
assert.equal(at('2027-03-03'),3);assert.equal(at('2027-03-10'),3);assert.equal(at('2027-03-11'),0);assert.equal(go().reason,'over');assert.equal(has(),0);assert.equal(S['中獎紀錄'][1][3],'咖啡');
set('個資保留天數',0);clock=Date.parse('2027-03-03T04:00:00Z');assert(go().ok);assert.equal(at('2027-03-04'),0)}
// 試抽後清理：開放中或有真的得獎人就拒絕；清完回到剛設定好的樣子
{const{S,c,set,call,PR,days}=env();S['每日大獎'].push(...days);set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);S['獎項'].splice(1,99,['coffee','咖啡',9,0,100,'']);clock=Date.parse('2027-04-01T04:00:00Z');set('開始日期','2027-04-01');set('活動天數',3);
 let w;for(let i=0;i<4;i++){const a=call({action:'start',device:'k'+i});w=call({action:'spin',game:a.sid,log:e6(c,a.seed)});assert(w.ok);assert(c.claim({action:'claim',sid:a.sid,name:'測試'+i,unit:'x',phone:'090000000'+i,app:true}).ok)}
 assert.throws(()=>c.resetTest(),/活動開放/);set('活動開放',false);S['中獎紀錄'][2][6]="'王小明";assert.throws(()=>c.resetTest(),/真的得獎人/);assert.equal(S['中獎紀錄'].length,5);S['中獎紀錄'][2][6]="'測試";c.resetTest();
 assert.equal(S['中獎紀錄'].length,1);assert.equal(S['場次'].length,1);assert.equal(S['獎項'][1][3],0);assert(S['每日大獎'].slice(1).every(r=>r[2]===''&&r[3]===''));assert(!Object.keys(PR).some(k=>/^grand-/.test(k)));assert.equal(S['設定'].find(r=>r[0]==='每日開始（時）')[1],9)}
// 得獎限制：同一號碼每天最多 3 份、得過最大獎後不能再得獎；超過的獎要放回去
{const{S,c,set,call,days,PR}=env();set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);set('每個手機號碼每天得獎上限',3);set('每個瀏覽器每天抽獎次數',9);S['獎項'].splice(1,99,['coffee','咖啡',99,0,100,'']);clock=Date.parse('2027-05-01T04:00:00Z');set('開始日期','2027-05-01');set('活動天數',3);
 const win=dev=>{const a=call({action:'start',device:dev});if(!a.ok)return a;clock+=1000;const w=call({action:'spin',game:a.sid,log:e6(c,a.seed)});return w.ok?{...w.result,sid:a.sid}:w},cl=(sid,phone,o)=>c.claim({action:'claim',sid,name:'王',unit:'x',phone,app:true,...o}),left=()=>S['獎項'][1][3],P='0912345678';
 // 四個瀏覽器、同一號碼：第 4 份放回，重送結果相同，號碼格式不同也算同一個
 const W=[0,1,2,3].map(i=>win('b'+i));assert.equal(left(),4);assert(cl(W[0].sid,P).ok&&cl(W[1].sid,'+886 912-345-678').ok&&cl(W[2].sid,P).ok);assert(cl(W[2].sid,P).ok,'更正自己的登記不受影響');
 const x=cl(W[3].sid,P);assert(!x.ok&&x.reason==='full'&&x.released&&x.result.key==='-'&&!x.result.code);assert.equal(left(),3);assert(/^已放回：咖啡/.test(S['中獎紀錄'][4][3]));const y=cl(W[3].sid,P);assert(y.released&&y.reason==='full');assert.equal(left(),3,'重送不可重複放回');assert.equal(cl(W[3].sid,'0922222222').reason,'full','放回後不能換號碼再領');
 // 換成別的號碼可以領；之後想更正成已滿的號碼會被拒，原登記保留
 const v=win('b4');assert(cl(v.sid,'0933333333').ok);const z=cl(v.sid,P);assert(z.reason==='full'&&!z.released);assert.equal(S['中獎紀錄'][5][8],"'0933333333");assert.equal(left(),4);
 // 登記過的瀏覽器：這個號碼已滿，不能再開局；同一瀏覽器得 3 份也一樣；隔天恢復
 assert.equal(call({action:'start',device:'b0'}).reason,'full');for(let i=0;i<3;i++)assert(win('s').code);assert.equal(win('s').reason,'full');clock+=864e5;assert(win('b0').code);assert(win('s').code);
 // 最大獎：之後整個活動都不能再得獎，換瀏覽器登記同號碼也會放回；得獎前的獎不受影響
 clock=Date.parse('2027-05-02T11:00:00Z');const old=win('g1');days[0][2]=new Date(clock-864e5);days[0][3]='AB23CD9K';S['每日大獎'].push(...days);const g=win('g2');assert(g.grand);const Q='0955555555',late=win('g3');assert.equal(call({action:'start',device:'g2'}).reason,'crown','還沒登記也擋');
 assert(cl(late.sid,Q).ok);const n=left();assert(cl(g.sid,Q,{app:false}).ok);assert.equal(left(),n-1,'最大獎之後得到的獎要放回');assert(cl(old.sid,Q).ok,'最大獎之前得到的可以領');const l2=win('g4');assert.equal(cl(l2.sid,Q).reason,'crown');
 // 當天已領滿的號碼抽到最大獎：最大獎放回，下一位可以得到
 clock=Date.parse('2027-05-03T04:00:00Z');S['每日大獎'][3][1]='';const F=[0,1,2].map(i=>win('h'+i));F.forEach(f=>assert(cl(f.sid,'0966666666').ok));S['每日大獎'][3][1]='500元紅包';clock=Date.parse('2027-05-03T11:00:00Z');const h=win('h9');assert(h.grand);assert.equal(cl(h.sid,'0966666666').reason,'full');assert.equal(S['每日大獎'][3][2],'');assert(win('h10').grand,'放回後下一位得到');assert.equal(call({action:'info'}).cap,3);
 // 試算表沒有這個設定時，以 2 份計算
 S['設定'].splice(S['設定'].findIndex(r=>r[0]==='每個手機號碼每天得獎上限'),1);assert.equal(call({action:'info'}).cap,2)}
// 抽中後 30 分鐘沒登記：自動放回；登記過的、個資到期刪除過的都不會誤放
{const{S,c,set,call,days}=env();set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);set('每個瀏覽器每天抽獎次數',9);set('登記期限（分鐘）',30);S['獎項'].splice(1,99,['coffee','咖啡',2,0,100,2]);clock=Date.parse('2027-06-01T04:00:00Z');set('開始日期','2027-06-01');set('活動天數',2);
 const spin=dev=>{const a=call({action:'start',device:dev});assert(a.ok,a.reason);const w=call({action:'spin',game:a.sid,log:e6(c,a.seed)});assert(w.ok,w.reason);return{...w.result,sid:a.sid}},cl=(sid,phone)=>c.claim({action:'claim',sid,name:'王',unit:'x',phone,app:true}),left=()=>S['獎項'][1][3],T=n=>clock+=n*6e4;
 const a=spin('a'),b=spin('b');assert.equal(a.left,1800);assert(cl(a.sid,'0911111111').ok);assert.equal(spin('c').key,'-','兩份都占住');T(29);assert.equal(call({action:'info'}).prizes[0].left,0);assert.equal(left(),2);T(1);assert.equal(left(),2);assert(call({action:'info'}).prizes[0].left===0,'剛好 30 分鐘還不放回');T(.1);assert.equal(call({action:'info'}).prizes[0].left,1,'查數量時就放回');assert.equal(left(),1);assert.match(S['中獎紀錄'][2][3],/^已放回：咖啡（逾時/);
 const x=cl(b.sid,'0922222222');assert(x.released&&x.reason==='late'&&x.result.key==='-');assert.equal(left(),1);const d=spin('d');assert.equal(d.key,'coffee','放回後別人抽得到');T(31);
 // 逾時但還沒有人抽走：仍可登記；登記後不再放回，刪除姓名電話後也不放回
 assert(cl(d.sid,'0933333333').ok);c.clearContacts();T(60);call({action:'info'});assert.equal(left(),2);assert(c.stale(c.settings()).length===0);
 // 最大獎逾時沒登記：下一位扭蛋的人得到，查首頁或直接開局、抽獎都會先整理
 S['每日大獎'].push(...days);clock=Date.parse('2027-06-01T12:00:00Z');assert(spin('g').grand);T(31);const e=call({action:'start',device:'h'});assert(e.ok&&!e.grand.out);assert(call({action:'spin',game:e.sid,log:e6(c,e.seed)}).result.grand);T(10);const q=call({action:'start',device:'j'});assert(q.grand.out);T(21);assert(call({action:'spin',game:q.sid,log:e6(c,q.seed)}).result.grand,'抽獎前先放回');
 S['設定'].splice(S['設定'].findIndex(r=>r[0]==='登記期限（分鐘）'),1);assert.equal(call({action:'info'}).mins,30)}
// 預設不限扭蛋次數：沒中獎可一直抽，得獎滿 2 份才停；舊試算表的「每人每天抽獎次數」不再有作用
{const{S,c,set,call}=env();S['設定'].splice(S['設定'].findIndex(r=>r[0]==='每個瀏覽器每天抽獎次數'),1);S['設定'].push(['每人每天抽獎次數',1]);set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);S['獎項'].splice(1,99,['coffee','咖啡',99,0,0,'']);clock=Date.parse('2027-07-01T04:00:00Z');set('開始日期','2027-07-01');set('活動天數',2);
 const go=()=>{const a=call({action:'start',device:'n'});if(!a.ok)return a;clock+=1000;return{...call({action:'spin',game:a.sid,log:e6(c,a.seed)}).result,sid:a.sid}};for(let i=0;i<8;i++)assert.equal(go().key,'-');S['獎項'][1][4]=100;
 for(let i=0;i<2;i++){const w=go();assert.equal(w.key,'coffee');assert(c.claim({action:'claim',sid:w.sid,name:'王',unit:'x',phone:'0977777777',app:true}).ok)}assert.equal(go().reason,'full');clock+=864e5;assert.equal(go().key,'coffee')}
// 當天沒送出的獎品累加到隔天：一般獎加份數、最大獎另選時刻，總數不會超過
{const{S,c,set,call,days,PR}=env();S['設定'].splice(S['設定'].findIndex(r=>r[0]==='每個瀏覽器每天抽獎次數'),1);S['每日大獎'].push(...days);set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);set('登記期限（分鐘）',30);S['獎項'].splice(1,99,['coffee','咖啡',15,0,100,5]);set('開始日期','2027-08-01');set('活動天數',3);
 const at=(d,h,m=0)=>clock=Date.parse(`2027-08-0${d}T00:00:00+08:00`)+(h*60+m)*6e4,inf=()=>call({action:'info'}),q=()=>{const p=inf().prizes[0];return[p.limit,p.left]};let u=0;
 const spin=()=>{const a=call({action:'start',device:'v'+ ++u});assert(a.ok,a.reason);return{...call({action:'spin',game:a.sid,log:e6(c,a.seed)}).result,sid:a.sid}},reg=w=>assert(c.claim({action:'claim',sid:w.sid,name:'王',unit:'x',phone:'09'+String(10000000+u),app:true}).ok);
 set('每日開始（時）',10);set('每日結束（時）',21);at(1,9);assert.deepEqual(q(),[5,5],'還沒開門');at(1,10);PR['grand-2027-08-01']='99999';for(let i=0;i<2;i++)reg(spin());assert.deepEqual(q(),[5,3]);const lost=spin();assert.deepEqual(q(),[5,2]);assert.equal(inf().grand.more,0);
 at(1,22);assert.equal(inf().status,'late');assert(!inf().grand.out);
 at(2,10);assert.deepEqual(q(),[8,8],'第一天剩 3 份（含逾時放回的 1 份）加到第二天');let f=inf();assert(f.grand.more===1&&!f.grand.out&&f.past[0].on===0);
 PR['grand-2027-08-02']='700';PR['grand-2027-08-02-1']='800';at(2,11,39);assert.equal(spin().key,'coffee');at(2,11,45);let g=spin();assert(g.grand&&g.key==='grand2');reg(g);assert.equal(spin().key,'coffee');f=inf();assert(f.grand.out&&f.grand.more===1);assert.equal(call({action:'start',device:'chk'}).grand.more,1);
 at(2,13,30);g=spin();assert(g.grand&&g.key==='grand1'&&g.name==='500元紅包');reg(g);f=inf();assert(f.grand.more===0&&f.grand.added===1&&f.past[0].on===2&&f.past[0].out);
 let n=0;while(1){const w=spin();if(w.key==='-')break;reg(w);n++;assert(n<20)}assert.equal(n,8,'第二天最多 8 份（逾時的 2 份已放回）');assert.deepEqual(q(),[8,0]);
 at(3,10);assert.deepEqual(q(),[5,5],'發完就沒有累加');PR['grand-2027-08-03']='99999';n=0;while(1){const w=spin();if(w.key==='-')break;reg(w);n++}assert.equal(n,5);assert.equal(S['獎項'][1][3],15,'剛好等於總數');at(4,10);f=inf();assert(f.status==='over'&&f.past.length===3)}
// 兌換期限：填日期或文字都能帶到得獎結果，舊試算表沒有這一欄也能用
{const{S,c,set,call}=env();set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);set('每個瀏覽器每天抽獎次數',9);const P=S['獎項'],go=x=>{P.splice(1,99,x);const a=call({action:'start',device:'e'+Math.random()});const o={action:'spin',game:a.sid,log:e6(c,a.seed)},w=call(o).result;assert.equal(call(o).result.exp,w.exp);return w.exp};assert.equal(go(['a','蛋',9,0,100,9,new Date('2027-02-28T00:00:00+08:00')]),'2027/2/28');assert.equal(go(['b','蛋',9,0,100,9,'2027/9/30']),'2027/9/30');assert.equal(go(['c','蛋',9,0,100,9]),'')}
// 指定第幾天的獎：只在當天出現，沒送完留到隔天，送完就不公佈；無限日上限也不會出錯
{const{S,c,set,call,PR}=env();set('活動開放',true);set('主辦單位','測');set('最短遊戲秒數',0);set('每個瀏覽器每天抽獎次數',99);set('開始日期','2027-09-01');set('活動天數',3);S['獎項'].splice(1,99,['d1','茶一',3,0,30,3,'',1],['d2','茶二',2,0,30,2,'',2],['d3','茶三',2,0,40,'','',3]);
 const at=(d,h)=>clock=Date.parse(`2027-09-0${d}T00:00:00+08:00`)+h*36e5,q=()=>call({action:'info'}).prizes.map(p=>p.key+p.limit+'/'+p.left).join(' ');let u=0;
 const day=(d,N)=>{at(d,12);PR['grand-2027-09-0'+d]='99999';for(let i=0;i<N;i++){const a=call({action:'start',device:'z'+ ++u});if(!a.ok)break;const w=call({action:'spin',game:a.sid,log:e6(c,a.seed)});assert(w.ok,w.reason);if(w.result.key!=='-')assert(c.claim({action:'claim',sid:a.sid,name:'王',unit:'x',phone:'09'+String(20000000+u),app:true}).ok)}};
 at(1,12);assert.equal(q(),'d13/3');let k=0;do day(1,1);while(++k<200&&q()!=='d13/2');assert.equal(q(),'d13/2');at(2,12);assert.equal(q(),'d12/2 d22/2','第一天剩 2 份留到第二天');day(2,80);assert.equal(q(),'d12/0 d22/0');at(3,12);assert.equal(q(),'d32/2','送完的不再公佈');day(3,60);assert.equal(S['獎項'].slice(1).map(r=>r[3]).join(),'3,2,2')}
console.log('後台測試全部通過',got);
