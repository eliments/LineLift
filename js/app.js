const KEY="linelift_v2";
const SEED_OFFICES=[
{id:"REG",name:"Registrar",cap:50,avg:6,svc:["Request TOR","Good Moral Certificate","Certificate of Registration","Certificate of Enrollment"]},
{id:"CSH",name:"Cashier",cap:50,avg:4,svc:["RLE","Pay Other Fees"]},
{id:"IDV",name:"ID Validation",cap:50,avg:2,svc:["ID Validation"]}];
const DOCS={"Request TOR":"Valid school ID, request form, clearance","Good Moral Certificate":"Valid school ID, clearance","Certificate of Registration":"Valid school ID","Certificate of Enrollment":"Valid school ID","RLE":"Assessment form, valid school ID","Pay Other Fees":"Valid school ID","ID Validation":"Valid school ID, Certificate of Registration"};
let S=load(),me=null,U=[],authMode="in",lastRaw="";const UK="linelift_users2";
const PERMS={student:["queue.view","ticket.create","ticket.cancel.own"],staff:["queue.view","queue.call","queue.complete","walkin.issue"],admin:["queue.view","capacity.set","reports.view","accounts.manage","data.reset","calendar.manage"]};
const PL=[["queue.view","View the live queue board"],["ticket.create","Get a queue number"],["ticket.cancel.own","Cancel own number"],["queue.call","Call next student (own office only)"],["queue.complete","Mark done or no-show (own office only)"],["walkin.issue","Issue walk-in number (own office only)"],["capacity.set","Set students to accommodate"],["reports.view","View reports"],["accounts.manage","Manage staff and admin accounts"],["data.reset","Clear today’s numbers"],["calendar.manage","Manage holidays and closures"]];
function can(p,oid){const ok=!!me&&(PERMS[me.role]||[]).includes(p)&&(oid==null||me.role!=="staff"||me.off===oid);if(!ok)toast("Your role isn’t allowed to do that.");return ok}
async function sha(t){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(t));return[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("")}
function saveU(){try{localStorage.setItem(UK,JSON.stringify(U))}catch(e){}}
async function init(){try{U=JSON.parse(localStorage.getItem(UK))||[]}catch(e){U=[]}
  if(!U.length){const D=[["admin","System Admin","admin",null,"admin123"],["registrar","Registrar Staff","staff","REG","staff123"],["cashier","Cashier Staff","staff","CSH","staff123"],["idvalidation","ID Validation Staff","staff","IDV","staff123"],["2412345","Demo Student","student",null,"student123"]];
    U=await Promise.all(D.map(async d=>({u:d[0],name:d[1],role:d[2],off:d[3],h:await sha(d[0]+":"+d[4])})));saveU()}
  let s=null;try{s=localStorage.getItem("ll_sess")}catch(e){}
  const a=U.find(x=>x.u===s);if(a){setSess(a);enterApp()}else render()}
function setSess(a){me={u:a.u,sid:a.u,name:a.name,role:a.role,off:a.off};try{localStorage.setItem("ll_sess",a.u)}catch(e){}render()}
function seed(){
  const s={day:new Date().toDateString(),offices:JSON.parse(JSON.stringify(SEED_OFFICES)),tickets:[],seq:{}};
  const names=["Ana Reyes","Mark Dela Cruz","Liza Santos","Paolo Ramos","Joy Navarro","Ken Villanueva"];
  const now=Date.now();
  names.forEach((n,i)=>{s.seq.REG=(s.seq.REG||0)+1;s.tickets.push({id:"t"+i,o:"REG",n:s.seq.REG,name:n,sid:"24"+(10000+i),svc:"Request TOR",st:i<2?"done":i==2?"serving":"waiting",walk:false,t0:now-(60-i*8)*60000,tc:i<3?now-(30-i*8)*60000:null,td:i<2?now-(24-i*8)*60000:null})});
  return s}
function load(){try{const s=JSON.parse(localStorage.getItem(KEY));if(s&&s.day===new Date().toDateString())return s}catch(e){}const s=seed();try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}return s}
function save(){try{localStorage.setItem(KEY,lastRaw=JSON.stringify(S))}catch(e){}render()}
const $=s=>document.querySelector(s),esc=t=>String(t).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const off=id=>S.offices.find(o=>o.id===id);
const code=t=>t.o+"-"+String(t.n).padStart(3,"0");
const issued=o=>S.tickets.filter(t=>t.o===o.id&&t.st!=="cancelled").length;
const waiting=o=>S.tickets.filter(t=>t.o===o.id&&t.st==="waiting").sort((a,b)=>a.n-b.n);
const serving=o=>S.tickets.find(t=>t.o===o.id&&t.st==="serving");
const mins=ms=>Math.round(ms/60000);
function toast(m){const e=$("#toast");e.textContent=m;e.classList.add("on");clearTimeout(toast.t);toast.t=setTimeout(()=>e.classList.remove("on"),2600)}

function issue(oid,svc,name,sid,walk){
  const cw=closedInfo(new Date());if(cw){toast("No transactions today ("+cw+").");return null}
  const o=off(oid);
  if(issued(o)>=o.cap){toast("Daily limit reached for "+o.name+". No more numbers today.");return null}
  if(!walk&&S.tickets.some(t=>t.sid===sid&&["waiting","serving"].includes(t.st))){toast("You already have an active number. Cancel it to get a new one.");return null}
  S.seq[oid]=(S.seq[oid]||0)+1;
  const t={id:"t"+Date.now()+Math.random().toString(36).slice(2,5),o:oid,n:S.seq[oid],name,sid,svc,st:"waiting",walk:!!walk,t0:Date.now(),tc:null,td:null};
  S.tickets.push(t);save();toast("Your number is "+code(t));return t}

/* Student actions */
async function doAuth(){const u=$("#au").value.trim().toLowerCase(),p=$("#ap").value;
  if(!u||!p){toast("Enter your username and password.");return}
  const h=await sha(u+":"+p);
  if(authMode==="up"){const name=$("#an").value.trim();
    if(!name||!/^(?=.*\d)[a-z0-9]{7,}$/i.test(u)){toast("Enter your full name and a student ID with 7 or more letters or numbers, like 2412345.");return}
    if(p.length<6){toast("Use a password with at least 6 characters.");return}
    if(U.some(x=>x.u===u)){toast("That ID is already registered. Sign in instead.");return}
    U.push({u,name,role:"student",off:null,h});saveU();authMode="in";render();$("#au").value=u;toast("Account created. Please sign in with your new account.");return}
  const a=U.find(x=>x.u===u&&x.h===h);
  if(!a){toast("Wrong username or password.");return}
  setSess(a);go("main")}
function logout(){me=null;authMode="in";hist=["home","login"];try{localStorage.removeItem("ll_sess")}catch(e){}render()}
async function addAcct(){if(!can("accounts.manage"))return;
  const u=$("#nu").value.trim().toLowerCase(),name=$("#nn").value.trim(),p=$("#np").value,r=$("#nr").value,o=$("#no").value;
  if(!/^[a-z0-9._-]{3,20}$/.test(u)||!name||p.length<6){toast("Use a username of 3–20 letters or numbers, a name, and a 6+ character password.");return}
  if(U.some(x=>x.u===u)){toast("That username is taken.");return}
  U.push({u,name,role:r,off:r==="staff"?o:null,h:await sha(u+":"+p)});saveU();render();toast("Account created for "+name+".")}
function delAcct(u){if(!can("accounts.manage"))return;if(me.u===u){toast("You can’t remove your own account.");return}U=U.filter(x=>x.u!==u);saveU();render();toast("Account removed.")}
function loginView(){const up=authMode==="up";
  return `<div class="card lg-card" style="max-width:440px;margin:0 auto"><h2 style="margin-top:0">${up?"Create your student account":"Sign in to LineLift"}</h2>
  <p class="mu">Skip the guard house line. Get your number and watch the queue from your phone.</p>
  ${up?'<label for="an">Full name</label><input id="an" autocomplete="name" style="width:100%">':""}
  <label for="au">${up?"Student ID (e.g. 2412345)":"Username or student ID"}</label><input id="au" autocomplete="username" style="width:100%">
  <label for="ap">Password</label><input id="ap" type="password" autocomplete="${up?"new-password":"current-password"}" style="width:100%">
  <div class="row" style="margin-top:14px"><button class="b g" onclick="doAuth()">${up?"Create account":"Sign in"}</button><button class="b o" onclick="authMode='${up?"in":"up"}';render()">${up?"I have an account":"Register as a student"}</button></div>
  <p class="mu">Registration always creates a student account. Staff and admin accounts are made by an administrator. We only keep your name and ID to run the queue, as required by the Data Privacy Act of 2012.</p>
  <p class="mu">Demo accounts: admin / admin123, registrar / staff123 (also cashier, idvalidation), 2412345 / student123.</p></div><h2>Live queue board</h2>${board()}`}
function accountsView(){const st=U.filter(x=>x.role!=="student");
  return `<h2>Accounts and roles</h2><div class="grid"><div class="card"><h3>Add staff or admin account</h3>
  <label for="nu">Username</label><input id="nu" style="width:100%">
  <label for="nn">Full name</label><input id="nn" style="width:100%">
  <label for="np">Password (6+ characters)</label><input id="np" type="password" style="width:100%">
  <label for="nr">Role</label><select id="nr" style="width:100%"><option value="staff">Office staff</option><option value="admin">Administrator</option></select>
  <label for="no">Assigned office (staff only)</label><select id="no" style="width:100%">${S.offices.map(o=>`<option value="${o.id}">${esc(o.name)}</option>`).join("")}</select>
  <div style="margin-top:12px"><button class="b" onclick="addAcct()">Create account</button></div></div>
  <div class="card wrap"><h3>Staff and admin accounts</h3><p class="mu">${U.length-st.length} student accounts registered.</p><table><tr><th>User</th><th>Role</th><th>Office</th><th></th></tr>${st.map(x=>`<tr><td>${esc(x.name)}<div class="mu">${esc(x.u)}</div></td><td>${x.role}</td><td>${x.off?esc(off(x.off).name):"All"}</td><td><button class="d" onclick="delAcct('${x.u}')">Remove</button></td></tr>`).join("")}</table></div></div>
  <h2>Permission matrix</h2><div class="card wrap"><table><tr><th>Permission</th><th>Student</th><th>Staff</th><th>Admin</th></tr>${PL.map(p=>`<tr><td>${p[1]}<div class="mu">${p[0]}</div></td>${["student","staff","admin"].map(r=>`<td>${PERMS[r].includes(p[0])?"Yes":"—"}</td>`).join("")}</tr>`).join("")}</table></div>`}
function getNum(oid){if(!can("ticket.create"))return;const svc=$("#sv-"+oid).value;issue(oid,svc,me.name,me.sid,false)}
function cancelMine(id){const t=S.tickets.find(x=>x.id===id);if(t&&can("ticket.cancel.own")&&t.sid===me.sid){t.st="cancelled";save();toast("Number cancelled. The slot is open again.")}}

/* Staff actions */
function callNext(oid){if(!can("queue.call",oid))return;const o=off(oid);if(serving(o)){toast("Finish the current student first.");return}
  const w=waiting(o);if(!w.length){toast("No one is waiting.");return}
  w[0].st="serving";w[0].tc=Date.now();save()}
function finish(oid,st){if(!can("queue.complete",oid))return;const t=serving(off(oid));if(!t)return;t.st=st;t.td=Date.now();save()}
function walkIn(oid){if(!can("walkin.issue",oid))return;const nm=($("#wn").value.trim())||"Walk-in student";issue(oid,off(oid).svc[0],nm,"walk-"+Date.now(),true)}

/* Admin actions */
function setCap(id,v){if(!can("capacity.set"))return;const o=off(id);const n=Math.max(0,parseInt(v)||0);o.cap=n;save();toast(o.name+" will accept "+n+" students today.")}
function setAvg(id,v){if(!can("capacity.set"))return;off(id).avg=Math.max(1,parseInt(v)||1);save()}
function resetDay(){if(!can("data.reset"))return;if(confirm("Clear all numbers for today?")){S=seed();S.tickets=[];S.seq={};save()}}

/* Views */
function board(){return `<div class="grid st">${S.offices.map(o=>{const s=serving(o),n=issued(o),full=n>=o.cap;
  return `<div class="card off"><div class="row sp"><h3>${esc(o.name)}</h3>${full?'<span class="tag">Full today</span>':''}</div>
  <div class="mu">Now serving</div><div class="now">${s?code(s):"—"}</div>
  <div class="meter" aria-hidden="true"><i class="${full?"full":""}" style="width:${o.cap?Math.min(100,n/o.cap*100):100}%"></i></div>
  <div class="mu">${n} of ${o.cap} numbers issued · ${waiting(o).length} waiting</div></div>`}).join("")}</div>`}

function studentView(){
  if(!me)return `<div class="card lg-card" style="max-width:440px;margin:0 auto"><h2 style="margin-top:0">Get your number from home</h2>
  <p class="mu">No need to line up at the guard house. Sign in with your student ID, pick an office, and watch the queue from your phone.</p>
  <label for="nm">Full name</label><input id="nm" autocomplete="name" style="width:100%">
  <label for="sid">Student ID</label><input id="sid" placeholder="23-1234" style="width:100%">
  <p class="mu">We only keep your name and ID to run the queue, as required by the Data Privacy Act of 2012.</p>
  <button class="b g" onclick="login()">Continue</button></div><h2>Live queue board</h2>${board()}`;
  const mine=S.tickets.find(t=>t.sid===me.sid&&["waiting","serving"].includes(t.st));
  let h=`<div class="row sp"><div>Hi, <b>${esc(me.name)}</b> <span class="mu">(${esc(me.sid)})</span></div><button class="b o" onclick="logout()">Sign out</button></div>`;
  if(mine){const o=off(mine.o),ahead=S.tickets.filter(t=>t.o===mine.o&&t.st==="waiting"&&t.n<mine.n).length,s=serving(o);
    const isNow=mine.st==="serving";
    if(isNow)h+=`<div class="alert" style="margin-top:12px">It’s your turn. Please go to the ${esc(o.name)} window now.</div>`;
    else if(ahead<=3)h+=`<div class="alert" style="margin-top:12px">Almost there: ${ahead} ${ahead==1?"person is":"people are"} ahead of you. Head to the office.</div>`;
    h+=`<h2>Your number</h2><div class="stub"><div class="l"><h3>${esc(o.name)}</h3><div>${esc(mine.svc)}</div>
    <p class="mu">Bring: ${esc(DOCS[mine.svc]||"Valid school ID")}</p>
    <div class="row"><span class="tag s">${isNow?"Being served":"Waiting"}</span><span>${isNow?"":ahead+" ahead · about "+(ahead*o.avg)+" min"}</span></div>
    <p class="mu">Now serving: <b>${s?code(s):"nobody yet"}</b></p>
    <button class="d" onclick="cancelMine('${mine.id}')" ${isNow?"disabled":""}>Cancel my number</button></div>
    <div class="r"><div style="font-size:13px">Your number</div><div class="big">${code(mine)}</div></div></div>`}
  else h+=`<h2>Get a number</h2><div class="grid st">${S.offices.map(o=>{const full=issued(o)>=o.cap;
    return `<div class="card off"><h3>${esc(o.name)}</h3><div class="mu">${full?"Full today":(o.cap-issued(o))+" numbers left"} · about ${o.avg} min each</div>
    <label for="sv-${o.id}">Service</label><select id="sv-${o.id}" style="width:100%">${o.svc.map(x=>`<option>${esc(x)}</option>`).join("")}</select>
    <div style="margin-top:12px"><button class="b g" onclick="getNum('${o.id}')" ${full?"disabled":""}>Get number</button></div></div>`}).join("")}</div>`;
  const hist=S.tickets.filter(t=>t.sid===me.sid&&!["waiting","serving"].includes(t.st));
  return h+`<h2>Live queue board</h2>${board()}`+(hist.length?`<h2>Today’s history</h2><div class="card">${hist.map(t=>`<div class="row sp"><span>${code(t)} · ${esc(t.svc)}</span><span class="tag">${t.st}</span></div>`).join("")}</div>`:"")}

function staffView(){
  const o=off(me.off),s=serving(o),w=waiting(o);
  return `<h2 style="margin-top:0">${esc(o.name)} window</h2>
  <div class="grid" style="margin-top:14px"><div class="card"><div class="mu">Now serving</div><div class="now">${s?code(s):"—"}</div>
  <div class="mu">${s?esc(s.name)+" · "+esc(s.svc):"Press Call next to begin."}</div>
  <div class="row" style="margin-top:12px"><button class="b g" onclick="callNext('${o.id}')" ${s?"disabled":""}>Call next</button>
  <button class="b" onclick="finish('${o.id}','done')" ${s?"":"disabled"}>Mark done</button>
  <button class="d" onclick="finish('${o.id}','skipped')" ${s?"":"disabled"}>No-show</button></div></div>
  <div class="card"><h3>Issue walk-in number</h3><p class="mu">For students without a phone or internet.</p>
  <div class="row"><input id="wn" placeholder="Student name (optional)"><button class="b" onclick="walkIn('${o.id}')">Issue number</button></div>
  <p class="mu">${issued(o)} of ${o.cap} numbers issued today.</p></div></div>
  <h2>Waiting (${w.length})</h2><div class="card wrap">${w.length?`<table><tr><th>Number</th><th>Name</th><th>Service</th><th>Waiting</th></tr>${w.map(t=>`<tr><td><b>${code(t)}</b></td><td>${esc(t.name)}${t.walk?' <span class="tag">walk-in</span>':""}</td><td>${esc(t.svc)}</td><td>${mins(Date.now()-t.t0)} min</td></tr>`).join("")}</table>`:'<span class="mu">Nobody is waiting right now.</span>'}</div>`}

function adminView(){
  const rows=S.offices.map(o=>{const T=S.tickets.filter(t=>t.o===o.id),d=T.filter(t=>t.st==="done"),ns=T.filter(t=>t.st==="skipped").length,cx=T.filter(t=>t.st==="cancelled").length;
    const aw=T.filter(t=>t.tc).map(t=>t.tc-t.t0),as=d.map(t=>t.td-t.tc);
    const avg=a=>a.length?mins(a.reduce((x,y)=>x+y,0)/a.length)+" min":"—";
    const hrs={};T.forEach(t=>{const h=new Date(t.t0).getHours();hrs[h]=(hrs[h]||0)+1});
    const pk=Object.entries(hrs).sort((a,b)=>b[1]-a[1])[0];
    return `<tr><td>${esc(o.name)}</td><td>${issued(o)}</td><td>${d.length}</td><td>${ns}</td><td>${cx}</td><td>${avg(aw)}</td><td>${avg(as)}</td><td>${pk?(pk[0]%12||12)+(pk[0]<12?" AM":" PM"):"—"}</td></tr>`}).join("");
  return `<h2 style="margin-top:0">Students to accommodate today</h2><p class="mu">Set how many numbers each office will give out. When the limit is reached, students can’t get new numbers. Cancelled numbers free their slot.</p>
  <div class="grid st">${S.offices.map(o=>`<div class="card off"><h3>${esc(o.name)}</h3><div class="mu">${issued(o)} issued so far</div>
  <label for="c-${o.id}">Students to accommodate</label><input id="c-${o.id}" type="number" min="0" value="${o.cap}" onchange="setCap('${o.id}',this.value)" style="width:100%">
  <label for="a-${o.id}">Minutes per student (for wait estimates)</label><input id="a-${o.id}" type="number" min="1" value="${o.avg}" onchange="setAvg('${o.id}',this.value)" style="width:100%"></div>`).join("")}</div>
  <h2>Today’s report</h2><div class="card wrap"><table><tr><th>Office</th><th>Issued</th><th>Served</th><th>No-shows</th><th>Cancelled</th><th>Avg wait</th><th>Avg service</th><th>Peak hour</th></tr>${rows}</table></div>
  <h2>Transaction calendar</h2>${calendarView(true)}${accountsView()}<div style="margin-top:16px"><button class="d" onclick="resetDay()">Clear today’s numbers</button></div>`}

const pad=n=>String(n).padStart(2,"0"),ds=d=>d.getFullYear()+"-"+pad(d.getMonth()+1)+"-"+pad(d.getDate());
const HOL="2026-01-01|New Year’s Day;2026-02-17|Chinese New Year;2026-03-20|Eid’l Fitr;2026-04-02|Maundy Thursday;2026-04-03|Good Friday;2026-04-04|Black Saturday;2026-04-09|Araw ng Kagitingan;2026-05-01|Labor Day;2026-05-27|Eid’l Adha;2026-06-12|Independence Day;2026-08-21|Ninoy Aquino Day;2026-08-31|National Heroes Day;2026-11-01|All Saints’ Day;2026-11-02|All Souls’ Day;2026-11-30|Bonifacio Day;2026-12-08|Feast of the Immaculate Conception;2026-12-24|Christmas Eve;2026-12-25|Christmas Day;2026-12-30|Rizal Day;2026-12-31|Last Day of the Year".split(";").map(x=>x.split("|"));
let CL=null;try{CL=JSON.parse(localStorage.getItem("linelift_closed"))}catch(e){}
if(!Array.isArray(CL))CL=HOL;
let cal=new Date(new Date().getFullYear(),new Date().getMonth(),1);
function saveCL(){CL.sort((a,b)=>a[0]<b[0]?-1:1);try{localStorage.setItem("linelift_closed",JSON.stringify(CL))}catch(e){}render()}
function closedInfo(d){const h=CL.find(x=>x[0]===ds(d));if(h)return h[1];const w=d.getDay();return w===0?"Sunday":w===6?"Saturday":null}
function nextOpen(){const d=new Date();do{d.setDate(d.getDate()+1)}while(closedInfo(d));return d.toLocaleDateString("en-PH",{weekday:"long",month:"long",day:"numeric"})}
function closedBanner(){const w=closedInfo(new Date());return w?`<div class="alert">No transactions today (${esc(w)}). Offices are open again on ${nextOpen()}.</div>`:""}
function calNav(n){cal=new Date(cal.getFullYear(),cal.getMonth()+n,1);render()}
function addClosure(){if(!can("calendar.manage"))return;const d=$("#cd").value,n=$("#cn").value.trim();
  if(!d||!n){toast("Pick a date and type the reason.");return}
  if(CL.some(x=>x[0]===d)){toast("That date is already marked closed.");return}
  CL.push([d,n]);saveCL();toast("Closure added.")}
function delClosure(k){if(!can("calendar.manage"))return;CL=CL.filter(x=>x[0]!==k);saveCL()}
function calendarView(adm){const y=cal.getFullYear(),m=cal.getMonth(),first=new Date(y,m,1).getDay(),dim=new Date(y,m+1,0).getDate(),td=ds(new Date());
  const title=cal.toLocaleDateString("en-PH",{month:"long",year:"numeric"});
  let c=["Su","Mo","Tu","We","Th","Fr","Sa"].map(x=>`<span class="dw">${x}</span>`).join(""),list=[];
  for(let i=0;i<first;i++)c+="<span></span>";
  for(let d=1;d<=dim;d++){const dt=new Date(y,m,d),w=closedInfo(dt),k=ds(dt),h=CL.find(x=>x[0]===k);if(h)list.push(h);
    c+=`<div class="cd${w?" x":""}${k===td?" t":""}" title="${esc(w||"Open")}" aria-label="${d}: ${esc(w||"Open")}">${d}</div>`}
  return `<div class="grid2"><div class="card off"><div class="row sp"><button class="b o" onclick="calNav(-1)" aria-label="Previous month">‹</button><h3>${title}</h3><button class="b o" onclick="calNav(1)" aria-label="Next month">›</button></div><div class="cal">${c}</div></div>
  <div class="card off"><h3>Transaction days</h3><div class="leg"><span><i class="sw"></i>Open</span><span><i class="sw x"></i>No transactions</span></div>
  <p class="mu">There are no transactions on Saturdays, Sundays and holidays.</p>
  <h3 style="margin-top:12px">Closed this month</h3>${list.length?list.map(h=>`<div class="row sp" style="margin-top:6px"><span><b>${new Date(h[0]+"T00:00").toLocaleDateString("en-PH",{weekday:"short",month:"short",day:"numeric"})}</b> · ${esc(h[1])}</span>${adm?`<button class="d" onclick="delClosure('${h[0]}')">Remove</button>`:""}</div>`).join(""):'<p class="mu">No holidays this month.</p>'}
  ${adm?'<label for="cd">Add a closure date</label><input id="cd" type="date" style="width:100%"><label for="cn">Reason</label><input id="cn" placeholder="e.g. Foundation Day" style="width:100%"><div style="margin-top:12px"><button class="b" onclick="addClosure()">Add closure</button></div>':""}</div></div>`}
function enterApp(){hist=me?["home","login","main"]:["home","login"];renderPage()}
const HB='<div class="row" style="margin-top:24px;justify-content:center"><button class="b o" onclick="goBack()">‹ Back</button></div>';
let hist=["home"];
function renderPage(){const h=hist[hist.length-1]==="home";document.body.classList.toggle("home",h);$("#home").hidden=!h;$("#app").hidden=h;if(!h)render();window.scrollTo(0,0)}
function go(p){hist.push(p);renderPage()}
function goBack(){if(hist.length>1)hist.pop();renderPage()}
function goHome(){hist=["home"];renderPage()}
function signedCard(){return `<div class="card lg-card" style="max-width:440px;margin:0 auto"><h2 style="margin-top:0">You’re signed in</h2><p>${esc(me.name)} · ${me.role}</p><div class="row"><button class="b g" onclick="go('main')">Continue</button><button class="b o" onclick="logout()">Sign out</button></div></div>`}
function startApp(){const sp=$("#splash"),rm=matchMedia("(prefers-reduced-motion:reduce)").matches;sp.classList.add("on");
  setTimeout(()=>{enterApp();sp.classList.add("out");setTimeout(()=>sp.classList.remove("on","out"),420)},rm?600:1900)}
function post(){document.querySelectorAll("table").forEach(t=>{const hs=[...t.rows[0].cells].map(c=>c.textContent);[...t.rows].slice(1).forEach(r=>[...r.cells].forEach((c,i)=>c.dataset.l=hs[i]||""))});
  if(me&&closedInfo(new Date()))document.querySelectorAll('button[onclick^="getNum"],button[onclick^="walkIn"],button[onclick^="callNext"]').forEach(b=>b.disabled=true)}
function render(){const nv=$("#nv"),cv="<h2>Transaction calendar</h2>"+calendarView();
  if(!me){nv.style.display="none";$("#app").innerHTML=loginView()+cv+HB;post();return}
  nv.style.display="flex";nv.innerHTML=`<span style="padding:6px 12px">${esc(me.name)} · ${me.role==="staff"&&off(me.off)?"staff, "+esc(off(me.off).name):me.role}</span><button onclick="logout()">Sign out</button>`;
  if(hist[hist.length-1]==="login"){$("#app").innerHTML=signedCard()+"<h2>Live queue board</h2>"+board()+cv+HB;post();return}
  $("#app").innerHTML=closedBanner()+(me.role==="student"?studentView()+cv:me.role==="staff"?staffView()+cv:adminView())+HB;post()}
setInterval(()=>{let raw;try{raw=localStorage.getItem(KEY)}catch(e){return}
  if(raw&&raw!==lastRaw&&!/INPUT|SELECT/.test(document.activeElement.tagName)){lastRaw=raw;try{S=JSON.parse(raw)}catch(e){return}render()}},2500);
lastRaw=JSON.stringify(S);init();
