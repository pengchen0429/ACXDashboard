"use strict";
/* SECTION: data */
const PLAN_FACTOR = 0.85;
function defaultDateRange(now=new Date()){
  const parts=new Intl.DateTimeFormat('en-US',{
    timeZone:'Asia/Shanghai', year:'numeric', month:'2-digit', day:'2-digit'
  }).formatToParts(now);
  const dateParts=Object.fromEntries(parts.map(({type,value})=>[type,value]));
  const date2=`${dateParts.year}-${dateParts.month}-${dateParts.day}`;
  const start=new Date(`${date2}T00:00:00Z`);
  start.setUTCDate(start.getUTCDate()-6);
  const end=new Date(`${date2}T00:00:00Z`);
  end.setUTCDate(end.getUTCDate()+1);
  return {date1:start.toISOString().slice(0,10)+'T08:30',date2:end.toISOString().slice(0,10)+'T08:30'};
}
function completeProductionDays(start, end){
  const days=[];
  if(!start || !end || start>=end) return days;
  const day=new Date(start.slice(0,10)+'T00:00:00Z');
  if(start.slice(11)>'08:30') day.setUTCDate(day.getUTCDate()+1);
  while(days.length<31){
    const label=day.toISOString().slice(0,10);
    day.setUTCDate(day.getUTCDate()+1);
    if(day.toISOString().slice(0,10)+'T08:30'>end) break;
    days.push(label);
  }
  return days;
}

const TRACE_SCOPE={plant:'ACX', process:'织造'};
function setActual(row, actual){
  row.plan=row.theory==null ? null : row.theory*PLAN_FACTOR;
  row.actual=actual; row.act=actual??0; row.missing=actual===null;
  row.diff=row.plan==null || row.missing ? null : row.actual-row.plan;
  row.rate=row.plan>0 && !row.missing ? row.actual/row.plan : null;
}
let TOPS=[];
let ROWS=[];
let DAILY=[];

function loomCategory(lineType,machineType){
  if(lineType==='webbing') return '拉带';
  if(lineType!=='seatbelt') return null;
  if(machineType==='NG3') return '双针';
  return machineType==='NG' || machineType==='ND' ? '单针' : null;
}
function traceRow({product,machine,machine_type,line_type,quantity,theory,reasons,day}){
  const meters=Number(quantity);
  const theoretical=theory==null ? null : Number(theory);
  if(!Number.isFinite(meters) || (theoretical!=null && !Number.isFinite(theoretical))) throw new Error('Invalid trace quantities');
  const row={...TRACE_SCOPE, code:machine, product, loom:machine_type, loomCategory:loomCategory(line_type,machine_type), theory:theoretical, reasons, day, parent:product};
  setActual(row,meters);
  return row;
}
function combineRows(rows, code, children=[], loom=null){
  const total=sumRows(rows);
  const row={...TRACE_SCOPE, code, loom, theory:total.theory, children, parent:null,
    reasons:[...new Set(rows.flatMap(entry=>entry.reasons))].sort()};
  setActual(row,total.hasActual ? total.actual : null);
  return row;
}
function applyTraceRows(rows,dailyRows=[]){
  const products=new Map();
  rows.map(traceRow).forEach(row=>{
    if(!products.has(row.product)) products.set(row.product,[]);
    products.get(row.product).push(row);
  });
  DAILY=dailyRows.map(traceRow);
  TOPS=[...products.keys()].sort().map(code=>{
    const entries=products.get(code);
    const children=entries.filter(row=>row.code).sort((left,right)=>left.code.localeCompare(right.code));
    return combineRows(entries,code,children);
  });
  ROWS=TOPS.flatMap(row=>[row,...row.children]);
}

/* SECTION: helpers */
const planBoard = document.getElementById('productionplan');
const $ = s => planBoard.querySelector(s);
const NF = new Intl.NumberFormat('zh-CN');
function fmt(n){ return NF.format(Math.round(n)); }
const TRACE_NF = new Intl.NumberFormat('zh-CN', {maximumFractionDigits:6});
function roundDifference(value){ return value==null ? null : Math.sign(value)*Math.round(Math.abs(value)); }
function formatDifference(value){
  const meters=roundDifference(value);
  return meters==null ? '—' : meters===0 ? '0' : (meters>0?'+':'')+NF.format(meters);
}
function pct(v,d){ return (v*100).toFixed(d===undefined?0:d) + '%'; }
function h(tag, cls, text){ const e=document.createElement(tag); if(cls) e.className=cls; if(text!=null) e.textContent=String(text); return e; }
function sv(tag, attrs){ const e=document.createElementNS('http://www.w3.org/2000/svg', tag);
  if(attrs) for(const k in attrs) e.setAttribute(k, attrs[k]); return e; }
function svt(x,y,text,anchor,cls){ const t=sv('text',{x,y,'text-anchor':anchor||'middle'}); if(cls) t.setAttribute('class',cls); t.textContent=text; return t; }
function toast(msg){ const t=$('#toast'); t.textContent=msg; t.classList.add('on'); clearTimeout(toast._t); toast._t=setTimeout(()=>t.classList.remove('on'),1900); }

/* SECTION: state */
const state = {
  ...defaultDateRange(), plant:'ALL', process:'织造', loom:'ALL', machine:'ALL',
  target:100, sortKey:'none', sortDir:-1,
  open:new Set(), sel:null, traceState:'loading', traceMessage:''
};

let traceRequest;
async function loadTraceOutput(){
  traceRequest?.abort();
  const request=new AbortController();
  traceRequest=request;
  applyTraceRows([]);
  state.traceState='loading';
  state.traceMessage='正在同步追溯产量…';
  $('#csv').disabled=true;
  closeDrawer();
  renderAll();
  try {
    if(!state.date1 || !state.date2 || state.date1>=state.date2) throw new Error('400');
    const params=new URLSearchParams({start:state.date1,end:state.date2});
    const response=await fetch(planBoard.dataset.traceUrl+'?'+params, {signal:request.signal});
    if(!response.ok) throw new Error(String(response.status));
    const {rows,daily_rows}=await response.json();
    if(traceRequest!==request) return;
    applyTraceRows(rows,daily_rows);
    buildFilters();
    state.traceState='ready';
    $('#csv').disabled=false;
  } catch(error){
    if(traceRequest!==request) return;
    state.traceState='error';
    state.traceMessage=error.message==='400' ? '结束时间须晚于开始时间，区间最多 31 天。' : '追溯产量暂不可用，请刷新页面后重试。';
  }
  renderAll();
}

/* SECTION: filter widgets */
function fillSelect(el, opts, val){
  el.textContent='';
  opts.forEach(o=>{ const op=document.createElement('option'); op.value=o.v; op.textContent=o.t; if(o.v===val) op.selected=true; el.appendChild(op); });
}
function buildFilters(){
  $('#f-date1').value=state.date1;
  $('#f-date2').value=state.date2;
  fillSelect($('#f-plant'), [{v:'ALL',t:'所有'},{v:TRACE_SCOPE.plant,t:TRACE_SCOPE.plant}], state.plant);
  fillSelect($('#f-process'), [{v:'ALL',t:'所有'},{v:TRACE_SCOPE.process,t:TRACE_SCOPE.process}], state.process);
  const loomFilter=$('#f-loom');
  if(loomFilter){
    fillSelect(loomFilter, [{v:'ALL',t:'所有'}].concat(['单针','双针','拉带'].map(type=>({v:type,t:type}))), state.loom);
  }
  buildMachineFilter();
}
function buildMachineFilter(){
  const codes=new Set(ROWS.filter(row=>row.parent).map(row=>row.code));
  if(state.machine!=='ALL') codes.add(state.machine);
  fillSelect($('#f-machine'), [{v:'ALL',t:'所有'}].concat([...codes].sort().map(code=>({v:code,t:code}))), state.machine);
}

/* SECTION: filtering */
function match(r){
  if(state.plant!=='ALL' && r.plant!==state.plant) return false;
  if(state.process!=='ALL' && r.process!==state.process) return false;
  if(state.loom!=='ALL' && r.loomCategory!==state.loom) return false;
  if(state.machine!=='ALL' && r.code!==state.machine) return false;
  return true;
}
function visibleTops(){
  return TOPS.flatMap(row=>{
    if(state.loom==='ALL' && state.machine==='ALL') return match(row) ? [{row,kids:row.children}] : [];
    const kids=row.children.filter(match);
    return kids.length ? [{row:combineRows(kids,row.code,kids),kids}] : [];
  });
}
function visibleMachines(){
  const groups=new Map();
  ROWS.filter(row=>row.parent && match(row)).forEach(row=>{
    if(!groups.has(row.code)) groups.set(row.code,[]);
    groups.get(row.code).push(row);
  });
  return [...groups].map(([code,rows])=>({...combineRows(rows,code,[],rows[0].loom),isMachine:true}));
}
function sumRows(rows){
  const s={theory:null,plan:null,actual:0,hasActual:false};
  rows.forEach(r=>{
    if(r.theory!=null) s.theory=(s.theory??0)+r.theory;
    if(r.plan!=null) s.plan=(s.plan??0)+r.plan;
    s.actual+=r.act;
    if(!r.missing) s.hasActual=true;
  });
  s.diff=s.hasActual && s.plan!=null ? s.actual-s.plan : null;
  s.hasComparison=s.hasActual && s.plan>0;
  s.rate=s.hasComparison ? s.actual/s.plan : null;
  return s;
}
function sumVisibleGroups(groups){
  return sumRows(groups.map(({row})=>row));
}
function totals(){
  return sumVisibleGroups(visibleTops());
}
function productAttainment(){
  const products=visibleTops().map(group=>group.row).filter(row=>row.rate!=null);
  const met=products.filter(row=>row.rate>=state.target/100).length;
  return {met,total:products.length,rate:products.length ? met/products.length : null};
}

/* SECTION: KPI render */
function kpiCard(k, v, m, cls, dotColor){
  const c=h('div','card kpi'+(cls?' '+cls:''));
  c.appendChild(h('span','bar'));
  const hh=h('div','k'); const d=h('i','dot'); if(dotColor) d.style.background=dotColor; hh.appendChild(d); hh.appendChild(document.createTextNode(k));
  c.appendChild(hh); c.appendChild(h('div','v',v)); c.appendChild(h('div','m',m)); return c;
}
function renderKPI(){
  const t=totals(), box=$('#kpis'); box.textContent='';
  const products=productAttainment();
  box.appendChild(kpiCard('理论产出', t.theory==null?'—':fmt(t.theory), '米 · 明细汇总口径', '', 'var(--g5)'));
  box.appendChild(kpiCard('计划产出米数', t.plan==null?'—':fmt(t.plan), '理论产出 × 85%', '', 'var(--g1)'));
  box.appendChild(kpiCard('追溯产出米数', t.hasActual?TRACE_NF.format(t.actual):'—', t.diff!=null?'产出差异 '+formatDifference(t.diff)+' 米':'', '', 'var(--g1)'));
  box.appendChild(kpiCard('追溯米数达成率', t.hasComparison?pct(t.rate,1):'—', '追溯产出 ÷ 计划产出 · 目标 ' + state.target + '%', '', 'var(--g4)'));
  box.appendChild(kpiCard('品种达成率 Items Peff', products.rate==null?'—':pct(products.rate,1), '达标品种 ÷ 有计划可比品种', '', 'var(--g4)'));
  box.appendChild(kpiCard('有追溯机台', state.traceState==='ready'?fmt(visibleMachines().length):'—', '台 · 按机台去重', '', 'var(--g2)'));
  box.appendChild(kpiCard('达标品种数', products.total?products.met+' / '+products.total:'—', '达到目标的品种数', '', 'var(--g4)'));
}

/* SECTION: gauge */
function gauge(host, value, label, color){
  const w=h('div','gwrap');
  const svg=sv('svg',{viewBox:'0 0 200 116',role:'img','aria-label':label+' '+pct(value)});
  const track=sv('path',{d:'M18 104 A82 82 0 0 1 182 104',fill:'none',stroke:'var(--border)','stroke-width':15,'stroke-linecap':'round'});
  svg.appendChild(track);
  const v=Math.max(0,Math.min(1,value));
  const arc=sv('path',{d:'M18 104 A82 82 0 0 1 182 104',fill:'none',stroke:color,'stroke-width':15,'stroke-linecap':'round'});
  svg.appendChild(arc);
  // 目标刻度线
  const f=Math.max(0,Math.min(1,state.target/100)), th=(180-f*180)*Math.PI/180;
  svg.appendChild(sv('line',{
    x1:100+70*Math.cos(th), y1:104-70*Math.sin(th),
    x2:100+94*Math.cos(th), y2:104-94*Math.sin(th),
    stroke:'var(--text)','stroke-width':2,opacity:.55 }));
  svg.appendChild(svt(100,112,label,'middle'));
  w.appendChild(svg);
  const num=h('div','gnum',pct(value,1)); num.style.color=color; w.appendChild(num);
  host.appendChild(w);
  requestAnimationFrame(()=>{ try{ const L=arc.getTotalLength(); arc.style.strokeDasharray=L; arc.style.strokeDashoffset=L;
    arc.style.transition='stroke-dashoffset .85s cubic-bezier(.4,0,.2,1)';
    requestAnimationFrame(()=>{ arc.style.strokeDashoffset=L*(1-v); }); }catch(e){} });
}
function renderGauges(){
  const t=totals(), g=$('#gauges'); g.textContent='';
  const products=productAttainment();
  if(t.hasComparison) gauge(g, t.rate, '追溯米数达成率 Qty Peff', t.rate>=state.target/100?'var(--ok)':'var(--bad)');
  else g.appendChild(h('div','gwrap','追溯米数达成率 —'));
  if(products.rate!=null) gauge(g, products.rate, '品种达成率 Items Peff', 'var(--g4)');
  else g.appendChild(h('div','gwrap','品种达成率 —'));
}

/* SECTION: donut */
const DCOL=['var(--g1)','var(--g2)','var(--g3)','var(--text-3)'];
function donut(host, data, title, unit){
  const box=h('div','donut-box'); box.appendChild(h('h4',null,title));
  const svg=sv('svg',{viewBox:'0 0 120 120',style:'width:118px;height:118px;display:block;margin:0 auto'});
  const R=44, C=2*Math.PI*R, total=data.reduce((sum,item)=>sum+item.value,0); let acc=0;
  svg.appendChild(sv('circle',{cx:60,cy:60,r:R,fill:'none',stroke:'var(--surface-2)','stroke-width':17}));
  data.forEach((entry,i)=>{
    const frac=entry.value/total, length=C*frac;
    const seg=sv('circle',{cx:60,cy:60,r:R,fill:'none',stroke:DCOL[i],'stroke-width':17,
      'stroke-dasharray':length+' '+(C-length),'stroke-dashoffset':-C*acc,transform:'rotate(-90 60 60)','stroke-linecap':'butt'});
    const tip=sv('title'); tip.textContent=entry.label+'：'+fmt(entry.value)+' '+unit; seg.appendChild(tip);
    svg.appendChild(seg); acc+=frac;
  });
  svg.appendChild(svt(60,58,fmt(total),'middle'));
  svg.appendChild(svt(60,74,unit,'middle'));
  box.appendChild(svg);
  const lg=h('div','legend');
  data.forEach((entry,i)=>{ const r=h('div','lg'); const c=h('i'); c.style.background=DCOL[i];
    const label=h('span','n',entry.label); label.title=entry.label;
    r.appendChild(c); r.appendChild(label); r.appendChild(h('span','p',pct(entry.value/total,1))); lg.appendChild(r); });
  box.appendChild(lg); host.appendChild(box);
}
function shortfallReasons(rows){
  const groups=new Map();
  rows.forEach(row=>{
    if(row.rate==null || row.rate>=state.target/100) return;
    const label=row.reasons.length===0?'未登记':row.reasons.length===1?row.reasons[0]:'同日登记多项原因';
    if(!groups.has(label)) groups.set(label,{label,meters:0,count:0});
    const group=groups.get(label);
    group.meters+=row.plan*state.target/100-row.actual;
    group.count++;
  });
  return [...groups.values()];
}
function reasonSegments(groups,metric){
  const sorted=groups.map(group=>({label:group.label,value:group[metric]})).sort((left,right)=>right.value-left.value);
  if(sorted.length<=DCOL.length) return sorted;
  const keep=DCOL.length-1;
  return [...sorted.slice(0,keep),{label:'其余原因',value:sorted.slice(keep).reduce((sum,entry)=>sum+entry.value,0)}];
}
function renderDonuts(){
  const host=$('#donuts'); host.textContent='';
  const groups=shortfallReasons(DAILY.filter(match));
  if(!groups.length){ host.appendChild(h('div','empty',state.traceState==='ready'?'没有可分析的未达成记录。':state.traceMessage)); return; }
  donut(host, reasonSegments(groups,'meters'), '未达成缺口米数', '米');
  donut(host, reasonSegments(groups,'count'), '未达成记录数', '条');
}

/* SECTION: ranking */
function renderRank(){
  const host=$('#rank'); host.textContent='';
  const rows=visibleMachines().filter(row=>row.rate!=null).sort((a,b)=>b.rate-a.rate || a.code.localeCompare(b.code));
  if(!rows.length){ host.appendChild(h('div','empty',state.traceState==='ready'?'没有可排名的机台。':state.traceMessage)); return; }
  const list=rows.length>6 ? rows.slice(0,3).concat(rows.slice(-3)) : rows;
  list.forEach(r=>{
    const it=h('div','bitem');
    const t=h('div','t'); t.appendChild(h('span',null,r.code)); const v=h('span',null,pct(r.rate,0));
    v.style.color = r.rate>=state.target/100?'var(--ok)':'var(--bad)'; t.appendChild(v); it.appendChild(t);
    const tr=h('div','track'); const fl=h('div','fill');
    fl.style.width=Math.max(0,Math.min(100,r.rate/1.3*100))+'%';
    fl.style.background = r.rate>=state.target/100?'var(--ok)':(r.rate>=0.7?'var(--warn)':'var(--bad)');
    tr.appendChild(fl);
    const tl=h('div','tline'); tl.style.left=(state.target/100/1.3*100)+'%'; tr.appendChild(tl);
    it.appendChild(tr); it.onclick=()=>openDrawer(r); host.appendChild(it);
  });
}

/* SECTION: trend */
function dailyTrend(rows){
  const groups=new Map();
  rows.forEach(row=>{
    if(!groups.has(row.day)) groups.set(row.day,[]);
    groups.get(row.day).push(row);
  });
  const trend=[];
  for(const date of completeProductionDays(state.date1,state.date2)){
    trend.push({date,...sumRows(groups.get(date)??[])});
  }
  return trend;
}
function renderTrendChart(host,rows,compact=false){
  const series=dailyTrend(rows);
  const samples=series.filter(point=>point.rate!=null);
  if(!samples.length){ host.appendChild(h('div','empty',state.traceState==='ready'?'所选日期内没有可比较的每日产出。':state.traceMessage)); return; }
  const W=compact?320:760,H=compact?126:220,P={l:54,r:25,t:16,b:26};
  const svg=sv('svg',{viewBox:'0 0 '+W+' '+H,style:'width:100%;height:auto;display:block'});
  const target=state.target/100;
  const min=Math.min(0,...samples.map(point=>point.rate));
  const max=Math.max(target,...samples.map(point=>point.rate))*1.08;
  const X=index=>P.l+(W-P.l-P.r)*(series.length===1?.5:index/(series.length-1));
  const Y=value=>P.t+(H-P.t-P.b)*(1-(value-min)/(max-min));
  for(let tick=0;tick<=4;tick++){
    const value=min+(max-min)*tick/4, y=Y(value);
    svg.appendChild(sv('line',{x1:P.l,x2:W-P.r,y1:y,y2:y,class:'axis','stroke-dasharray':'3 4'}));
    svg.appendChild(svt(P.l-6,y+3,pct(value,0),'end'));
  }
  const tg=Y(target);
  svg.appendChild(sv('line',{x1:P.l,x2:W-P.r,y1:tg,y2:tg,stroke:'var(--warn)','stroke-width':1.5,'stroke-dasharray':'6 4'}));
  svg.appendChild(svt(W-P.r-4,tg-6,'目标 '+state.target+'%','end'));
  const line=series.map((point,index)=>point.rate==null?'':(series[index-1]?.rate!=null?'L':'M')+X(index)+' '+Y(point.rate)).join(' ');
  svg.appendChild(sv('path',{d:line,fill:'none',stroke:'var(--brand)','stroke-width':2.4,'stroke-linejoin':'round'}));
  const gap=Math.max(1,Math.ceil((series.length-1)/(compact?4:8)));
  series.forEach((point,index)=>{
    const x=X(index), last=series.length-1;
    if(index===0 || index===last || (index%gap===0 && last-index>=gap)) svg.appendChild(svt(x,H-8,point.date.slice(5),'middle'));
    if(point.rate==null) return;
    const circle=sv('circle',{cx:x,cy:Y(point.rate),r:4.2,fill:'var(--surface)',stroke:point.rate>=target?'var(--ok)':'var(--bad)','stroke-width':2.4});
    const tip=sv('title');
    tip.textContent=point.date+' · 达成率 '+pct(point.rate,1)+' · 计划 '+fmt(point.plan)+' 米 · 追溯 '+TRACE_NF.format(point.actual)+' 米';
    circle.appendChild(tip); svg.appendChild(circle);
  });
  host.appendChild(svg);
}
function renderTrend(){
  const host=$('#trend'); host.textContent='';
  renderTrendChart(host,DAILY.filter(match));
}

/* SECTION: alerts */
function renderAlerts(){
  const host=$('#alerts'); host.textContent='';
  const comparable=visibleMachines().filter(row=>row.rate!=null);
  const low=comparable.filter(row=>row.rate<state.target/100);
  const rows=low.sort((a,b)=>a.rate-b.rate || a.code.localeCompare(b.code)).slice(0,8);
  $('#alertHint').textContent=state.traceState==='ready' && comparable.length?'低于目标 '+state.target+'% 共 '+low.length+' 台':'—';
  if(state.traceState!=='ready') return;
  if(!rows.length){ host.appendChild(h('div','empty',comparable.length?'当前筛选范围内无低达成预警。':'没有可比较的机台。')); return; }
  rows.forEach((r,i)=>{
    const it=h('div','al');
    it.appendChild(h('span','rk',i+1));
    it.appendChild(h('span','cd',r.code));
    it.appendChild(h('span','gap',formatDifference(r.diff)+' 米'));
    const p=h('span','pill '+(r.rate<0.7?'bad':'warn'),pct(r.rate,0)); it.appendChild(p);
    it.onclick=()=>openDrawer(r); host.appendChild(it);
  });
}

/* SECTION: table */
const COLS=[
  {k:'code',t:'生产单元 / 机台',num:false},
  {k:'theory',t:'理论产出',num:true},
  {k:'plan',t:'计划产出米数',num:true},
  {k:'actual',t:'追溯产出米数',num:true},
  {k:'diff',t:'产出差异',num:true},
  {k:'rate',t:'追溯米数达成率',num:true}
];
function renderHead(){
  const tr=$('#thead'); tr.textContent='';
  COLS.forEach(c=>{
    const th=h('th',state.sortKey===c.k?'sorted':'');
    th.appendChild(document.createTextNode(c.t));
    th.appendChild(h('span','ar', state.sortKey===c.k ? (state.sortDir>0?'▲':'▼') : '↕'));
    th.onclick=()=>{ if(state.sortKey===c.k) state.sortDir=-state.sortDir; else { state.sortKey=c.k; state.sortDir=c.num?-1:1; } renderHead(); renderTable(); };
    tr.appendChild(th);
  });
}
function cmpArr(a,b){
  const arr=a.slice();
  if(state.sortKey==='none') return arr;
  const key=state.sortKey, dir=state.sortDir;
  return arr.sort((x,y)=>{ const vx=x[key], vy=y[key];
    return (vx>vy?1:vx<vy?-1:0)*dir; });
}
function cell(row, c, isChild){
  let td=h('td');
  if(c.k==='code'){
    const box=h('div','code');
    if(!isChild){
      const exp=h('button','exp',row.openFlag?'－':'＋');
      exp.type='button';
      exp.setAttribute('aria-expanded',String(row.openFlag));
      exp.setAttribute('aria-label',(row.openFlag?'收起':'展开')+' '+row.code+' 的织机');
      exp.onclick=(e)=>{
        e.stopPropagation();
        const index=td.parentElement.rowIndex;
        row.openFlag?state.open.delete(row.code):state.open.add(row.code);
        renderTable();
        $('#tbl').rows[index]?.querySelector('.exp')?.focus({preventScroll:true});
      };
      box.appendChild(exp);
    }
    box.appendChild(h('span','nm',row.code));
    if(row.missing) box.appendChild(h('span','tag','未追溯'));
    if(!isChild && row.children.length) box.appendChild(h('span','tag',row.children.length+' 台机'));
    td.appendChild(box);
  } else if(c.k==='actual'){
    td.textContent=row.missing ? '—' : TRACE_NF.format(row.act);
  } else if(row[c.k]==null || (row.missing && (c.k==='diff' || c.k==='rate'))){
    td.textContent='—';
  } else if(c.k==='rate'){
    const m=h('div','mbar'); const tr=h('div','tr'); const fl=h('div','fl');
    const good=row.rate>=state.target/100;
    fl.style.width=Math.min(100,row.rate/(state.target/100)*78)+'%';
    fl.style.background=good?'var(--ok)':(row.rate>=0.7?'var(--warn)':'var(--bad)');
    tr.appendChild(fl); m.appendChild(tr); m.appendChild(h('span',good?'posv':'neg',pct(row.rate,1)));
    td.appendChild(m);
  } else if(c.k==='diff'){
    td.className=row.diff>=0?'posv':'neg'; td.textContent=formatDifference(row.diff);
  } else { td.textContent=fmt(row[c.k]); }
  return td;
}
function renderTable(){
  const tb=$('#tbody'); tb.textContent='';
  const ready=state.traceState==='ready';
  const groups=ready ? visibleTops() : [];
  const appendRow=(row,isChild)=>{
    const tr=h('tr',isChild?'child':'grp has-kids');
    COLS.forEach(column=>tr.appendChild(cell(row,column,isChild)));
    tr.onclick=()=>{ if(state.traceState==='ready') openDrawer(row); };
    tb.appendChild(tr);
  };
  const childrenByProduct=new Map(groups.map(group=>[group.row,group.kids]));
  cmpArr(groups.map(group=>group.row)).forEach(row=>{
    const children=childrenByProduct.get(row);
    row.openFlag=state.open.has(row.code);
    appendRow(row,false);
    if(!row.openFlag) return;
    if(children.length){ cmpArr(children).forEach(child=>appendRow(child,true)); return; }
    const message='所选日期和筛选条件下没有织机产量记录。';
    const tr=h('tr','child');
    const td=h('td','hint',message);
    td.colSpan=COLS.length;
    tr.appendChild(td); tb.appendChild(tr);
  });
  $('#empty').style.display = groups.length?'none':'block';
  $('#empty').textContent=ready ? (completeProductionDays(state.date1,state.date2).length ? '当前筛选条件下没有匹配的生产单元。' : '所选时间范围内没有完整生产日。') : state.traceMessage;
  $('#tbl').style.display = groups.length?'':'none';
  const machineCount=new Set(groups.flatMap(group=>group.kids.map(child=>child.code))).size;
  $('#rowHint').textContent='生产单元 '+groups.length+' 个 · 机台明细 '+machineCount+' 台';
  renderFoot(groups);
}
function renderFoot(groups){
  const tf=$('#tfoot'); tf.textContent='';
  const s=sumVisibleGroups(groups);
  const mk=(obj,label,cls)=>{
    const tr=h('tr',cls); tr.appendChild(h('td',null,label));
    tr.appendChild(h('td',null,obj.theory==null?'—':fmt(obj.theory)));
    tr.appendChild(h('td',null,obj.plan==null?'—':fmt(obj.plan)));
    const hasActual=obj.hasActual;
    tr.appendChild(h('td',null,hasActual?TRACE_NF.format(obj.actual):'—'));
    tr.appendChild(h('td',obj.diff>=0?'posv':'neg',formatDifference(obj.diff)));
    const rate=h('td',null,obj.hasComparison?pct(obj.rate,1):'—'); rate.style.fontWeight='700'; tr.appendChild(rate);
    tf.appendChild(tr);
  };
  mk(s,'合计（明细汇总）','');
}

/* SECTION: drawer */
function openDrawer(r){
  state.sel=r.code;
  $('#dTitle').textContent=r.code;
  $('#dMeta').textContent=[r.plant, r.process, r.loom?'机型 '+r.loom:null, r.parent?('上级 '+r.parent):r.isMachine?'机台汇总':('下级 '+r.children.length+' 台机')].filter(Boolean).join(' · ');
  const b=$('#dBody'); b.textContent='';
  const kv=h('div','dkv');
  const add=(l,v,cls)=>{ const d=h('div','dk'); d.appendChild(h('div','l',l)); const s=h('div','s',v); if(cls) s.className='s '+cls; d.appendChild(s); kv.appendChild(d); };
  add('计划产出', r.plan==null?'—':fmt(r.plan)+' 米');
  add('追溯产出', r.missing?'—':TRACE_NF.format(r.act)+' 米');
  add('产出差异', r.diff==null?'—':formatDifference(r.diff)+' 米', r.diff>=0?'posv':'neg');
  add('达成率', r.rate==null||r.missing?'—':pct(r.rate,1), r.rate>=state.target/100?'posv':'neg');
  b.appendChild(kv);
  if(r.rate!==null && !r.missing) renderDrawerComparison(b,r);
  const reasons=h('div','dsec'); reasons.appendChild(h('h4',null,'追溯系统登记原因'));
  const tags=h('div','rsn');
  (r.reasons.length?r.reasons:['无登记原因']).forEach(reason=>tags.appendChild(h('span',null,reason)));
  reasons.appendChild(tags); b.appendChild(reasons);
  const trend=h('div','dsec'); trend.appendChild(h('h4',null,'每日达成率'));
  const rows=DAILY.filter(row=>match(row) && (r.parent ? row.product===r.parent && row.code===r.code : r.isMachine ? row.code===r.code : row.product===r.code));
  renderTrendChart(trend,rows,true); b.appendChild(trend);
  $('#drawer').classList.add('on'); $('#mask').classList.add('on'); $('#drawer').setAttribute('aria-hidden','false');
}
function renderDrawerComparison(b,r){
  const sec=h('div','dsec'); sec.appendChild(h('h4',null,'产出对比（相对计划）'));
  const cmp=h('div','cmp');
  [['理论产出',r.theory,'var(--g5)'],['计划产出',r.plan,'var(--g1)'],['追溯产出',r.actual,r.rate>=state.target/100?'var(--ok)':'var(--bad)']].forEach(p=>{
    const row=h('div','r'); const hh=h('div','h'); hh.appendChild(h('span',null,p[0])); hh.appendChild(h('span',null,fmt(p[1])+' 米'));
    row.appendChild(hh); const tr=h('div','track'); const fl=h('div','fill');
    fl.style.width=Math.max(0,Math.min(100,p[1]/Math.max(r.theory,1)*100))+'%'; fl.style.background=p[2]; tr.appendChild(fl); row.appendChild(tr); cmp.appendChild(row);
  });
  sec.appendChild(cmp); b.appendChild(sec);
}
function closeDrawer(){ $('#drawer').classList.remove('on'); $('#mask').classList.remove('on'); $('#drawer').setAttribute('aria-hidden','true'); }

/* SECTION: chips */
function renderChips(){
  const c=$('#chips'); c.textContent='';
  const items=[];
  if(state.plant!=='ALL') items.push(['PLANT',state.plant]);
  if(state.process!=='ALL') items.push(['PROCESS',state.process]);
  if(state.loom!=='ALL') items.push(['机型',state.loom]);
  if(state.machine!=='ALL') items.push(['机台',state.machine]);
  if(!items.length){ c.appendChild(h('span','hint','未设置筛选 · 显示全部生产单元')); return; }
  items.forEach(it=>{ const ch=h('span','chip'); ch.appendChild(document.createTextNode(it[0]+'：')); ch.appendChild(h('b',null,it[1])); c.appendChild(ch); });
}

/* SECTION: render all */
function renderAll(){ renderChips(); renderKPI(); renderGauges(); renderDonuts(); renderRank(); renderTrend(); renderAlerts(); renderTable(); }

/* SECTION: events */
function bind(){
  const map={'f-date1':'date1','f-date2':'date2','f-plant':'plant','f-process':'process','f-machine':'machine'};
  if($('#f-loom')) map['f-loom']='loom';
  Object.keys(map).forEach(id=>{
    $('#'+id).addEventListener('change',e=>{
      const k=map[id]; state[k]=e.target.value;
      if(k==='date1'||k==='date2') loadTraceOutput(); else renderAll();
    });
  });
  $('#reset').onclick=()=>{
    Object.assign(state,{...defaultDateRange(),plant:'ALL',process:'ALL',loom:'ALL',machine:'ALL',sortKey:'none'});
    buildFilters(); renderHead(); loadTraceOutput(); toast('已重置全部筛选');
  };
  $('#dClose').onclick=closeDrawer; $('#mask').onclick=closeDrawer;
  $('#csv').onclick=exportCSV;
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape') closeDrawer();
  });
}
function exportCSV(){
  const lines=[];
  const head=['类型','编号','工厂','工艺','机型','理论产出','计划产出米数','追溯产出米数','产出差异','追溯米数达成率','登记原因'];
  lines.push(head.join(','));
  const csvText=value=>{ const text=String(value??''); return '"'+(/^(?:\s*[=+@-]|[\t\r\n])/.test(text)?"'":'')+text.replace(/"/g,'""')+'"'; };
  visibleTops().forEach(g=>{
    const push=(r,t)=>lines.push([t,csvText(r.code),r.plant,r.process,csvText(r.loom),r.theory,r.plan,r.missing?'未登记':r.act,roundDifference(r.diff),r.rate==null||r.missing?'':pct(r.rate,1),csvText(r.reasons.join('；'))].join(','));
    push(g.row,'生产单元'); if(g.row.openFlag) g.kids.forEach(k=>push(k,'机台'));
  });
  const s=sumVisibleGroups(visibleTops());
  lines.push(['合计','','','','',s.theory,s.plan,s.hasActual?s.actual:'',roundDifference(s.diff),s.hasComparison?pct(s.rate,1):'',''].join(','));
  const blob=new Blob(['\uFEFF'+lines.join('\r\n')],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='生产计划达成率_'+state.date1.replace(':','')+'_'+state.date2.replace(':','')+'.csv';
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  toast('已导出 ' + (lines.length-1) + ' 行 CSV');
}

/* SECTION: init */
(function init(){
  buildFilters(); renderHead(); bind(); loadTraceOutput();
})();
