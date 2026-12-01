<script setup>
import * as Vue from 'vue'
import InspectionHistory from './InspectionHistory.vue'
import ProcessRequirements from './ProcessRequirements.vue'
const ParameterComparison = Vue.defineAsyncComponent(() => import('./ParameterComparison.vue'))

defineOptions({ name: 'DyeControlCenter' })
const props = defineProps({ overviewUrl: String, inspectionUrl: String, comparisonUrl: String, processUrl: String, csrf: String })

const {
  root,
  BarList,
  AlarmList,
  vSpark,
  state,
  ui,
  C,
  PHASES,
  EN_META,
  LEVELS,
  totalsView,
  openAlarms,
  newAlarms,
  overview,
  overviewMachines,
  visibleOverviewPoints,
  overviewStatus,
  refreshOverview,
  liveEnergy,
  intensity,
  timeOfUse,
  electricityCost,
  drawerPoints,
  drawerEnergy,
  drawerOrder,
  eui,
  fps,
  fmt,
  clamp,
  switchTab,
  closeDrawer,
  machineColor,
  machineStatus,
  pointColor,
  drawerAction,
  energyCost,
  fullscreen
} = (() => {
/* SECTION: utils */
const root=Vue.ref(null);
const $=(selector,container)=>(container||root.value)?.querySelector(selector);
function rnd(a,b){return a+Math.random()*(b-a)}
function ri(a,b){return Math.floor(rnd(a,b+1))}
function pick(arr){return arr[ri(0,arr.length-1)]}
function clamp(v,a,b){return v<a?a:(v>b?b:v)}
function fmt(v,d){const p=Math.pow(10,d||0);const n=Math.round(v*p)/p;return n.toLocaleString('zh-CN',{minimumFractionDigits:d||0,maximumFractionDigits:d||0})}
function pad2(n){return n<10?'0'+n:''+n}
function hms(dt){return pad2(dt.getHours())+':'+pad2(dt.getMinutes())+':'+pad2(dt.getSeconds())}
function hm(dt){return pad2(dt.getHours())+':'+pad2(dt.getMinutes())}
const C={cy:'#08768a',gr:'#087653',ye:'#8a600b',or:'#a34818',rd:'#b82e43',pu:'#7151a3',bl:'#355fba',tx:'#1d2939',tx3:'#54677e',line:'#dbe4ed'};
const F_COEF={kwh:0.1229,steam:0.1286,gas:1.33,water:0.0857};/* kgce/单位：电按当量值，蒸汽按1.0MPa饱和汽 */
const BASE_EUI=200;/* 车间对标基准 kgce/t，可按企业能源考核制度调整 */
const F_PRICE={kwh:0.72,steam:268,gas:3.55,water:4.6};

/* SECTION: data config */
const PHASES=['准备','进水','化料进料','升温','保温','降温','排水','水洗','皂洗','固色','降温排水','出布'];
const TGT={'准备':30,'进水':45,'化料进料':60,'升温':0,'保温':0,'降温':75,'排水':70,'水洗':60,'皂洗':92,'固色':62,'降温排水':50,'出布':40};
const MACHINES_N=36;
const TYPE_DEF=[
  {name:'溢流染色机',pre:'OF',ht:true,load:[300,900]},
  {name:'气流染色机',pre:'AF',ht:true,load:[250,600]},
  {name:'筒子纱染色机',pre:'YB',ht:true,load:[120,400]},
  {name:'热熔染色机',pre:'HR',ht:false,load:[400,1200]},
  {name:'冷轧堆染色机',pre:'CD',ht:false,load:[600,1500]}
];
const FABRICS=['全涤针织汗布','涤棉混纺平纹','棉双面卫衣布','锦纶高弹泳布','涤纶塔丝隆','天丝混纺斜纹','腈纶毛衫纱线','涤氨罗纹'];
const CUSTOMERS=['华孚时尚','鲁泰纺织','申洲国际','互太针织','魏桥纺织','台华新材料','盛虹集团','航民股份'];
const COLORS=['藏青 19-4024','活性黑 BN','分散深蓝 S-5E','碰窗灰 12-0607','墨绿 19-5320','酒红 19-1725','本白','浅卡其 13-0609','宝蓝 19-4050','炭灰 19-3810'];
const LEVELS={1:'紧急',2:'重要',3:'提示'};
const LEVEL_COLOR={1:C.rd,2:C.ye,3:C.cy};

/* 组件（测点）定义：几十个量、可搜索可筛选 */
const COMP_DEF=[
  {k:'heat',n:'热熔箱温度',g:'温控类',u:'℃',lo:150,hi:215,ok:[150,210],unit1:0.5},
  {k:'t1',n:'染缸温度 PT100-1',g:'温控类',u:'℃',lo:20,hi:138,ok:[0,135]},
  {k:'t2',n:'染缸温度 PT100-2',g:'温控类',u:'℃',lo:20,hi:138,ok:[0,135]},
  {k:'t3',n:'回液温度',g:'温控类',u:'℃',lo:20,hi:135,ok:[0,132]},
  {k:'sv',n:'蒸汽调节阀开度',g:'执行类',u:'%',lo:0,hi:100,ok:[0,95]},
  {k:'cv',n:'冷却水阀开度',g:'执行类',u:'%',lo:0,hi:100,ok:[0,90]},
  {k:'rpm',n:'主循环电机转速',g:'驱动类',u:'rpm',lo:0,hi:1200,ok:[100,1050]},
  {k:'cur',n:'主循环电机电流',g:'驱动类',u:'A',lo:0,hi:90,ok:[5,72]},
  {k:'hz',n:'主循环变频器频率',g:'驱动类',u:'Hz',lo:0,hi:60,ok:[15,55]},
  {k:'pump',n:'加料泵电流',g:'驱动类',u:'A',lo:0,hi:24,ok:[1,20]},
  {k:'spd',n:'布速',g:'工艺类',u:'m/min',lo:0,hi:560,ok:[80,520]},
  {k:'noz',n:'喷嘴压力',g:'工艺类',u:'MPa',lo:0,hi:0.6,ok:[0.08,0.48],d:2},
  {k:'prs',n:'缸内压力',g:'工艺类',u:'MPa',lo:0,hi:0.45,ok:[0,0.36],d:2},
  {k:'lvl',n:'染缸液位',g:'工艺类',u:'%',lo:0,hi:100,ok:[45,92]},
  {k:'ph',n:'染液 pH 值',g:'质量类',u:'',lo:0,hi:14,ok:[3.5,11],d:1},
  {k:'bath',n:'浴比',g:'质量类',u:'1:x',lo:4,hi:12,ok:[4.5,10],d:1},
  {k:'dye',n:'色度值 ΔE',g:'质量类',u:'',lo:0,hi:6,ok:[0,1.4],d:2},
  {k:'flame',n:'燃烧器火焰状态',g:'安全类',u:'',lo:0,hi:1,ok:[1,1]},
  {k:'door',n:'缸门限位开关',g:'安全类',u:'',lo:0,hi:1,ok:[1,1]},
  {k:'exh',n:'排风温度',g:'辅助类',u:'℃',lo:20,hi:120,ok:[25,95]},
  {k:'air',n:'压缩空气压力',g:'辅助类',u:'MPa',lo:0,hi:1,ok:[0.45,0.8],d:2},
  {k:'vib',n:'主电机振动',g:'设备类',u:'mm/s',lo:0,hi:12,ok:[0,4.5],d:1}
];
const SHARED_DEF=[
  {n:'锅炉分汽缸压力',g:'公用工程',u:'MPa',ok:[0.6,1.1],d:2},
  {n:'蒸汽总管流量',g:'公用工程',u:'t/h',ok:[2,26],d:1},
  {n:'空压站露点',g:'公用工程',u:'℃',ok:[-28,3],d:1},
  {n:'冷却塔出水温度',g:'公用工程',u:'℃',ok:[22,38],d:1},
  {n:'回用水池 pH',g:'公用工程',u:'',ok:[6,9],d:1},
  {n:'污水处理站流量',g:'公用工程',u:'m³/h',ok:[40,320],d:0},
  {n:'化料间称重',g:'公用工程',u:'kg',ok:[10,900],d:0},
  {n:'车间总配电功率因数',g:'公用工程',u:'',ok:[0.9,1],d:2},
  {n:'余热回收器出口水温',g:'公用工程',u:'℃',ok:[45,88],d:1},
  {n:'中水回用率',g:'公用工程',u:'%',ok:[35,68],d:1}
];

/* SECTION: state */
const S=Vue.reactive({
  tick:0,machines:[],points:[],orders:[],alarms:[],alarmSeq:1,
  tab:'overview',
  cp:{q:'',group:'all',machine:'all',status:'all',page:0,size:24,byDev:false},
  od:{s:'all',q:''},al:{s:'all',open:false},
  en:{type:'kwh',range:'day'},
  energy:{kwh:0,steam:0,gas:0,water:0},hist:{},todayKg:0,planKg:0,
  sel:null,timer:null
});

/* SECTION: build data */
function buildMachines(){
  const counters={};
  for(let i=0;i<MACHINES_N;i++){
    const t=TYPE_DEF[i%TYPE_DEF.length];
    counters[t.pre]=(counters[t.pre]||0)+1;
    const code=t.pre+'-'+pad2(counters[t.pre]);
    const stateRoll=Math.random();
    let state='run';
    if(stateRoll>0.94)state='fault';else if(stateRoll>0.88)state='idle';else if(stateRoll>0.85)state='maint';
    const ph=state==='run'?ri(0,PHASES.length-1):ri(0,3);
    const load=ri(t.load[0],t.load[1]);
    const m={
      code:code,type:t.name,ht:t.ht,state:state,phIdx:ph,load:load,remain:ri(4,28),
      target:t.ht?rnd(128,132):rnd(95,99),temp:rnd(40,90),
      heat:rnd(160,200),rpm:state==='run'?rnd(380,980):rnd(0,40),cur:rnd(12,68),hz:rnd(18,54),
      spd:rnd(120,520),noz:rnd(.12,.46),prs:state==='run'?(t.ht?rnd(.18,.34):rnd(.02,.1)):.01,
      lvl:rnd(55,90),ph:rnd(4.2,10.5),bath:rnd(4.8,9.5),dye:rnd(.2,1.6),vib:rnd(.8,4.2),
      air:rnd(.5,.78),exh:rnd(38,92),flame:1,door:1,sv:rnd(10,88),cv:rnd(0,42),pump:rnd(3,18),
      kwh:0,steam:0,gas:0,water:0,runMin:ri(20,300),batches:ri(1,6),
      eui:rnd(152,236),fps:rnd(93,99.4),hist:[],el:null
    };
    for(let h=0;h<200;h++)m.hist.push({v:m.target*0.6+rnd(-3,3),t:m.target});
    m.order=pick(S.orders||[]);
    S.machines.push(m);
  }
}
function buildOrders(){
  const cust=CUSTOMERS,cols=COLORS,fab=FABRICS;
  for(let i=0;i<16;i++){
    const plan=ri(4,18)*1000;
    const done=Math.round(plan*rnd(i<10?0.25:0.98,i<10?0.9:1));
    let st='run';
    if(i>=11&&i<13)st='wait';else if(i>=13)st='done';else if(i===9)st='re';
    const d=new Date(Date.now()+ri(1,14)*86400000);
    S.orders.push({
      id:'DY'+(2601+i*7)+'-'+pad2(101+i),cust:pick(cust),fab:pick(fab),gsm:ri(90,320),
      color:pick(cols),proc:pick(['一浴法','两浴法','还原清洗','活性套色','分散热熔']),
      plan:plan,done:done,batTotal:ri(6,26),batDone:ri(1,8),st:st,
      ratio:rnd(4.8,9.2),eui:rnd(150,248),fps:rnd(92,99.6),
      due:pad2(d.getMonth()+1)+'-'+pad2(d.getDate()),machines:[]
    });
  }
}
function assignOrders(){
  S.machines.forEach(m=>{
    const pool=S.orders.filter(o=>o.st==='run'||o.st==='re');
    m.order=pick(pool);
    if(m.order&&m.order.machines.indexOf(m.code)<0)m.order.machines.push(m.code);
  });
}
function buildPoints(){
  let seq=1;
  S.machines.forEach(m=>{
    COMP_DEF.forEach(cd=>{
      S.points.push({
        tag:(cd.k==='cur'?'I':cd.k==='rpm'?'N':'T')+pad2(seq)+'.'+pad2(1),
        mcode:m.code,mid:S.machines.indexOf(m),def:cd,shared:false,
        v:m[cd.k]!==undefined?m[cd.k]:0,hist:[],st:'ok',up:new Date()
      });
      seq++;
    });
  });
  SShared:for(let i=0;i<SHARED_DEF.length;i++){
    const sd=SHARED_DEF[i];
    S.points.push({tag:'UT-'+pad2(i+1),mcode:'公用工程',mid:-1,def:Object.assign({k:'v'},sd),shared:true,
      v:sd.ok[0]+Math.random()*(sd.ok[1]-sd.ok[0]),hist:[],st:'ok',up:new Date()});
  }
  S.points.forEach(p=>{
    for(let h=0;h<14;h++)p.hist.push(p.v*(1+rnd(-.03,.03)));
  });
}
function buildEnergyHist(){
  const ranges={day:{n:24,lab:'时'},week:{n:7,lab:'日'},month:{n:30,lab:'日'}};
  Object.keys(ranges).forEach(rk=>{
    const n=ranges[rk].n;S.hist[rk]={};
    ['kwh','steam','gas','water'].forEach(k=>{
      const base={kwh:1180,steam:9.4,gas:76,water:112}[k];
      const arr=[];
      for(let i=0;i<n;i++){
        const shape=rk==='day'?(0.55+0.45*Math.sin((i-4)/24*Math.PI*2)+(i>7&&i<21?0.35:0)):1;
        arr.push(base*shape*rnd(.82,1.16));
      }
      S.hist[rk][k]=arr;
    });
    S.hist[rk].out=[];S.hist[rk].plan=[];
    for(let i=0;i<n;i++){
      const o=(rk==='day'?13.6:rk==='week'?318:74)*rnd(.7,1.25);
      S.hist[rk].out.push(o);S.hist[rk].plan.push(o*rnd(.94,1.12));
    }
  });
  S.energy={kwh:36400,steam:58.2,gas:2480,water:4060};
  S.todayKg=82.4*1000;S.planKg=92*1000;
}
function buildAlarms(){
  const seeds=[
    ['OF-03','cur','主循环电机电流过载，疑似喷嘴堵塞',2],
    ['AF-08','t1','实际温度低于工艺目标 3.2℃，保温段偏差越限',1],
    ['HR-04','heat','热熔箱温度超上限，加热器可能失控',1],
    ['YB-02','ph','染液 pH 偏离工艺窗口，建议补加缓冲剂',2],
    ['OF-05','lvl','染缸液位偏低，循环可能带气',2],
    ['CD-01','vib','主电机振动趋势上升，建议安排点检',3],
    ['公用工程','air','空压站压力波动，影响气动阀动作',3],
    ['OF-11','noz','喷嘴压力偏低，布速不稳',2],
    ['AF-06','door','缸门限位未确认，禁止启动程序',1]
  ];
  const now=Date.now();
  seeds.forEach((s,i)=>{
    const m=S.machines.filter(x=>x.code===s[0])[0];
    const def=s[0].indexOf('公用')>=0?{u:'MPa',ok:[0.45,0.8],d:2}:COMP_DEF.filter(c=>c.k===s[1])[0];
    const val=m?(m[s[1]]||rnd(1,9)):rnd(.3,.44);
    S.alarms.push({id:S.alarmSeq++,t:new Date(now-(i*7+ri(1,5))*60000),mc:s[0],tag:s[1],def:def,
      msg:s[2],lv:s[3],val:val,dur:ri(1,42),st:i<3?'new':(i<6?'ack':'closed'),owner:pick(['张工','李工','王工','赵工'])});
  });
}

/* SECTION: sim step */
function stepMachine(m){
  if(m.state==='fault'){
    m.rpm=Math.max(0,m.rpm*rnd(.7,.9));m.cur=clamp(m.cur*rnd(.5,.8),0,90);
    m.sv=0;m.temp+=(28-m.temp)*0.02+rnd(-.3,.3);return;
  }
  if(m.state==='idle'||m.state==='maint'){
    m.temp+=(26-m.temp)*0.03+rnd(-.2,.2);m.rpm=0;m.cur=rnd(0,3);return;
  }
  const phase=PHASES[m.phIdx];
  let target=TGT[phase];
  if(phase==='升温'||phase==='保温')target=m.ht?130:98;
  if(phase==='升温')target=clamp(m.temp+rnd(1.2,2.6),20,m.ht?132:100);
  m.target=target;
  m.temp+=(target-m.temp)*0.07+rnd(-.45,.45);
  m.heat=clamp(m.heat+rnd(-1.6,1.7),m.ht?150:130,m.ht?219:196);
  m.rpm=clamp(m.rpm+rnd(-26,26),90,1150);
  m.spd=clamp(m.spd+rnd(-14,14),60,545);
  m.cur=clamp(11+m.rpm/1150*46+rnd(-3,3.4),2,92);
  m.hz=clamp(m.cur/1.25+rnd(-1.5,1.5),12,58);
  m.noz=clamp(m.noz+rnd(-.02,.02),.05,.56);
  m.prs=clamp(m.prs+rnd(-.012,.013),0,m.ht?.38:.14);
  m.lvl=clamp(m.lvl+rnd(-1.3,1.3),38,96);
  m.ph=clamp(m.ph+rnd(-.08,.08),3,12);
  m.dye=clamp(m.dye+rnd(-.06,.07),0,4.4);
  m.vib=clamp(m.vib+rnd(-.2,.22),.4,9);
  m.sv=clamp(m.sv+rnd(-4,4.2),0,100);m.cv=clamp(m.cv+rnd(-4,4),0,100);
  m.pump=clamp(m.pump+rnd(-.9,.9),1,23);m.air=clamp(m.air+rnd(-.02,.02),.4,.85);
  m.exh=clamp(m.exh+rnd(-1.4,1.4),26,118);
  m.hist.push({v:m.temp,t:m.target});if(m.hist.length>220)m.hist.shift();
  if(S.tick%4===0){
    m.remain-=1;m.runMin+=1;
    if(m.remain<=0){
      m.phIdx++;m.remain=ri(4,26);
      if(m.phIdx>=PHASES.length){
        m.phIdx=0;m.batches++;
        if(m.order){m.order.done=Math.min(m.order.plan,m.order.done+m.load);m.order.batDone=Math.min(m.order.batTotal,m.order.batDone+1)}
        S.todayKg+=m.load;
        m.state='idle';m.eui=clamp(m.eui+rnd(-9,9),140,262);
      }
    }
  }
  m.kwhInst=8+m.rpm/1150*46*1.72+(m.state==='run'?4:0);
  m.steamInst=m.temp>70?(m.ht?285:190)*rnd(.75,1.18):rnd(8,34);
  m.gasInst=m.ht&&m.temp>60?rnd(6,17):rnd(.4,2);
  m.waterInst=phase==='进水'||phase==='水洗'||phase==='皂洗'?rnd(4.5,12):rnd(.2,1.6);
}
function phaseGroup(m){
  if(m.state==='fault')return 'fault';
  if(m.state==='idle'||m.state==='maint')return 'idle';
  const p=PHASES[m.phIdx];
  if(p==='升温'||p==='保温')return 'heat';
  if(p==='水洗'||p==='皂洗'||p==='固色'||p==='降温'||p==='降温排水'||p==='排水')return 'wash';
  return 'run';
}
function pointStatus(p){
  const ok=p.def.ok;
  if(p.off)return 'off';
  if(p.v<ok[0]-0.0001||p.v>ok[1]+0.0001)return p.v<ok[0]*0.6||p.v>ok[1]*1.25?'alarm':'warn';
  const margin=(ok[1]-ok[0])*0.08;
  if(p.v>ok[1]-margin||p.v<ok[0]+margin)return 'warn';
  return 'ok';
}
function raiseAlarm(m,p,lv,msg){
  const mc=m?m.code:'公用工程';
  const dup=S.alarms.filter(a=>a.st!=='closed'&&a.mc===mc&&a.tag===(p&&p.tag))[0];
  if(dup){dup.dur+=1;dup.t2=Date.now();return}
  S.alarms.unshift({id:S.alarmSeq++,t:new Date(),mc:mc,tag:p?p.tag||p.def.k:'',def:p?p.def:{u:'',ok:[0,1],d:1},
    msg:msg,lv:lv,val:p?p.v:0,dur:1,st:'new',owner:'—'});
  if(S.alarms.length>160)S.alarms.pop();
}
function initializeSnapshot(){
  S.tick++;
  S.machines.forEach(stepMachine);
  /* 组件值与机台联动 */
  S.points.forEach(p=>{
    if(p.shared){
      const d=p.def;const mid=(d.ok[0]+d.ok[1])/2;
      p.v=clamp(p.v+(mid-p.v)*0.05+rnd(-.06,.06)*(d.ok[1]-d.ok[0]),d.ok[0]*.6,d.ok[1]*1.4);
    }else{
      const m=S.machines[p.mid];const d=p.def;
      const base=d.k==='cur'?m.cur:d.k==='rpm'?m.rpm:d.k==='hz'?m.hz:d.k==='spd'?m.spd:d.k==='noz'?m.noz:
        d.k==='prs'?m.prs:d.k==='lvl'?m.lvl:d.k==='ph'?m.ph:d.k==='bath'?m.bath:d.k==='dye'?m.dye:d.k==='vib'?m.vib:
        d.k==='air'?m.air:d.k==='exh'?m.exh:d.k==='sv'?m.sv:d.k==='cv'?m.cv:d.k==='pump'?m.pump:d.k==='heat'?m.heat:
        d.k==='t1'?m.temp:d.k==='t2'?m.temp-rnd(.4,1.6):d.k==='t3'?m.temp-rnd(1.5,4):d.k==='flame'?(m.state==='run'?1:0):d.k==='door'?1:0;
      p.v=clamp(base+rnd(-1,1)*(d.ok[1]-d.ok[0])*0.012,d.lo,d.hi);
      p.up=new Date();
    }
    p.hist.push(p.v);if(p.hist.length>14)p.hist.shift();
    p.st=pointStatus(p);
  });
  /* 报警生成 */
  S.machines.forEach(m=>{
    if(m.state==='run'&&PHASES[m.phIdx]==='保温'&&m.target-m.temp>3.2&&Math.random()<.1)raiseAlarm(m,{tag:'t1',def:{k:'t1',n:'染缸温度 PT100-1',u:'℃',ok:[0,135],d:1},v:m.temp},'1','实际温度低于工艺目标 '+fmt(m.target-m.temp,1)+'℃，保温段偏差越限');
    if(m.heat>212&&Math.random()<.08)raiseAlarm(m,{tag:'heat',def:{k:'heat',n:'热熔箱温度',u:'℃',ok:[150,210],d:1},v:m.heat},'1','热熔箱温度超上限，需检查加热回路与PID输出');
    if(m.cur>74&&Math.random()<.07)raiseAlarm(m,{tag:'cur',def:{k:'cur',n:'主循环电机电流',u:'A',ok:[5,72],d:1},v:m.cur},'2','主循环电机电流越上限，注意喷嘴堵塞与叠布');
    if(m.dye>1.5&&Math.random()<.04)raiseAlarm(m,{tag:'dye',def:{k:'dye',n:'色度值 ΔE',u:'',ok:[0,1.4],d:2},v:m.dye},'3','ΔE 接近放行限，建议取样对色');
  });
}

/* SECTION: top kpi */
function totals(){
  let run=0,fault=0,idle=0,heat=0,wash=0,kw=0,stm=0,wt=0,gs=0;
  S.machines.forEach(m=>{
    const g=phaseGroup(m);
    if(g==='fault')fault++;else if(g==='idle')idle++;else{run++;if(g==='heat')heat++;if(g==='wash')wash++}
    kw+=(m.kwhInst||0);stm+=(m.steamInst||0);wt+=(m.waterInst||0);gs+=(m.gasInst||0);
  });
  return {run:run,fault:fault,idle:idle,heat:heat,wash:wash,kw:kw,stm:stm,wt:wt,gs:gs};
}
function kgceTotal(e){
  return e.kwh*F_COEF.kwh+e.steam*1000*F_COEF.steam+e.gas*F_COEF.gas+e.water*F_COEF.water;
}
function euiToday(){
  const t=S.todayKg/1000;
  return t>0?kgceTotal(S.energy)/t:0;
}
const overview=Vue.reactive({points:[],machine:'',sort:'code',loading:false,error:false,readAt:''});
const overviewStatus={
  READ_OK:['读取成功',C.gr,0], UNSUPPORTED:['不支持',C.tx3,0],
  NOT_CONFIGURED:['未配置连接',C.ye,1], UNAVAILABLE:['通信不可用',C.rd,1], READ_ERROR:['读取异常',C.rd,1],
};
const overviewMachines=Vue.computed(()=>[...new Set(overview.points.map(point=>point.machine))].sort());
const visibleOverviewPoints=Vue.computed(()=>overview.points
  .filter(point=>!overview.machine||point.machine===overview.machine)
  .sort((left,right)=>(overview.sort==='alarm'?overviewStatus[right.read_status][2]-overviewStatus[left.read_status][2]:0)
    ||left.machine.localeCompare(right.machine)));
let overviewRequest;
async function refreshOverview(){
  if(overview.loading||!props.overviewUrl)return;
  overview.loading=true;overview.error=false;
  overviewRequest=new AbortController();
  const timeout=setTimeout(()=>overviewRequest.abort(),15000);
  try{
    const response=await fetch(props.overviewUrl,{signal:overviewRequest.signal});
    if(!response.ok||response.redirected)throw new Error('Overview request failed');
    const snapshot=await response.json();
    overview.points=snapshot.points;
    if(!overviewMachines.value.includes(overview.machine))overview.machine='';
    overview.readAt=hms(new Date(snapshot.read_at));
  }catch{
    overview.error=true;
  }finally{
    clearTimeout(timeout);overview.loading=false;overviewRequest=undefined;
  }
}
/* SECTION: charts */
function prep(cv,hint){
  if(!cv.dataset.h){
    const attrH=parseInt(cv.getAttribute('height'),10);
    const cssH=parseFloat(getComputedStyle(cv).height);
    const base=(attrH>0?attrH:0)||((cssH>0&&cssH<400)?cssH:0)||hint||180;
    cv.dataset.h=base;cv.style.height=base+'px';
  }
  const H=parseFloat(cv.dataset.h);
  const w=cv.clientWidth||parseInt(getComputedStyle(cv).width,10)||320;
  const dpr=window.devicePixelRatio||1;
  cv.width=Math.round(w*dpr);cv.height=Math.round(H*dpr);
  const c=cv.getContext('2d');
  c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,w,H);
  c.font='11px '+getComputedStyle(root.value).fontFamily;
  return {c:c,w:w,h:H};
}
function axis(c,x0,y0,x1,y1,ymax,labels,unit){
  c.strokeStyle=C.line;c.lineWidth=1;c.fillStyle=C.tx3;
  for(let i=0;i<=4;i++){
    const y=y1-(y1-y0)*i/4;
    c.beginPath();c.moveTo(x0,y+.5);c.lineTo(x1,y);c.stroke();
    c.textAlign='right';c.textBaseline='middle';
    c.fillText(fmt(ymax*i/4,ymax<10?2:0),x0-6,y);
  }
  c.textAlign='center';c.textBaseline='top';
  const step=Math.max(1,Math.ceil(labels.length/8));
  labels.forEach((l,i)=>{if(i%step===0)c.fillText(l,(x0+(x1-x0)*(i+0.5)/labels.length),y1+6)});
  if(unit){c.textAlign='left';c.fillText(unit,2,2)}
}
function lineChart(cv,cfg){
  const p=prep(cv,220);const c=p.c;
  const x0=44,y0=16,x1=p.w-12,y1=p.h-24;
  const ymax=cfg.ymax||Math.max.apply(null,cfg.series.map(s=>Math.max.apply(null,s.data)))*1.15;
  axis(c,x0,y0,x1,y1,ymax,cfg.labels,cfg.unit);
  if(cfg.bands){
    cfg.bands.forEach(b=>{
      c.fillStyle=b.color;
      const yA=y1-(y1-y0)*clamp(b.hi/ymax,0,1),yB=y1-(y1-y0)*clamp(b.lo/ymax,0,1);
      c.fillRect(x0,yA,x1-x0,yB-yA);
    });
  }
  cfg.series.forEach(s=>{
    const n=s.data.length;
    c.beginPath();
    s.data.forEach((v,i)=>{
      const x=x0+(x1-x0)*(i+0.5)/n,y=y1-(y1-y0)*clamp(v/ymax,0,1);
      if(i)c.lineTo(x,y);else c.moveTo(x,y);
    });
    if(s.fill){
      c.save();c.lineTo(x0+(x1-x0)*(n-0.5)/n,y1);c.lineTo(x0+(x1-x0)*0.5/n,y1);c.closePath();
      c.fillStyle=s.fill;c.fill();c.restore();
    }
    c.strokeStyle=s.color;c.lineWidth=s.width||2;
    if(s.dash)c.setLineDash([5,4]);else c.setLineDash([]);
    c.stroke();
  });
  c.setLineDash([]);
}
function barChart(cv,cfg){
  const p=prep(cv,220);const c=p.c;
  const x0=44,y0=16,x1=p.w-12,y1=p.h-24;
  const all=cfg.groups.reduce((a,g)=>a.concat(g.values),[]);
  const ymax=cfg.ymax||Math.max.apply(null,all)*1.15;
  axis(c,x0,y0,x1,y1,ymax,cfg.groups.map(g=>g.label),cfg.unit);
  const gw=(x1-x0)/cfg.groups.length;
  cfg.groups.forEach((g,gi)=>{
    g.values.forEach((v,vi)=>{
      const bw=Math.min(26,gw*0.7/g.values.length);
      const bx=x0+gw*gi+(gw-bw*g.values.length)/2+bw*vi;
      const bh=(y1-y0)*clamp(v/ymax,0,1);
      const grad=c.createLinearGradient(0,y1-bh,0,y1);
      grad.addColorStop(0,g.colors[vi]);grad.addColorStop(1,'rgba(255,255,255,.06)');
      c.fillStyle=grad;c.fillRect(bx,y1-bh,bw-2,bh);
    });
  });
  if(cfg.line){
    c.beginPath();
    cfg.line.data.forEach((v,i)=>{
      const x=x0+gw*(i+0.5),y=y1-(y1-y0)*clamp(v/cfg.line.max,0,1)*0.98;
      if(i)c.lineTo(x,y);else c.moveTo(x,y);
    });
    c.strokeStyle=cfg.line.color;c.lineWidth=2;c.stroke();
    cfg.line.data.forEach((v,i)=>{
      const x=x0+gw*(i+0.5),y=y1-(y1-y0)*clamp(v/cfg.line.max,0,1)*0.98;
      c.beginPath();c.arc(x,y,3,0,Math.PI*2);c.fillStyle=cfg.line.color;c.fill();
    });
  }
}
function hBars(cv,items,opts){
  const p=prep(cv,opts.h||200);const c=p.c;
  let labelW=0;
  items.forEach(it=>{c.font='11px '+getComputedStyle(root.value).fontFamily;labelW=Math.max(labelW,c.measureText(it.label).width)});
  const x0=Math.min(p.w*0.42,Math.max(54,labelW+12)),x1=p.w-46;const n=items.length;const rh=p.h/n;
  items.forEach((it,i)=>{
    const y=rh*i+rh*0.22,bh=rh*0.5;
    c.fillStyle=C.tx3;c.textAlign='right';c.textBaseline='middle';
    c.fillText(it.label,x0-8,y+bh/2);
    c.fillStyle='rgba(120,160,210,.12)';c.fillRect(x0,y,x1-x0,bh);
    const w=(x1-x0)*clamp(it.value/opts.max,0.02,1);
    const g=c.createLinearGradient(x0,0,x0+w,0);g.addColorStop(0,it.color||C.cy);g.addColorStop(1,'rgba(255,255,255,.35)');
    c.fillStyle=g;c.fillRect(x0,y,w,bh);
    c.fillStyle=C.tx;c.textAlign='left';
    c.fillText(fmt(it.value,opts.d||1)+(opts.unit||''),x1+6,y+bh/2);
  });
}
function donut(cv,items){
  const p=prep(cv,200);const c=p.c;
  const cx=p.w*0.34,cy=p.h/2,R=Math.min(p.w*0.3,p.h*0.42),r=R*0.62;
  const tot=items.reduce((a,b)=>a+b.value,0)||1;let ang=-Math.PI/2;
  items.forEach(it=>{
    const a2=ang+it.value/tot*Math.PI*2;
    c.beginPath();c.arc(cx,cy,R,ang,a2);c.arc(cx,cy,r,a2,ang,true);c.closePath();
    c.fillStyle=it.color;c.fill();c.strokeStyle='#fff';c.lineWidth=1.5;c.stroke();
    ang=a2;
  });
  c.fillStyle=C.tx;c.textAlign='center';c.textBaseline='middle';
  c.font='700 17px '+getComputedStyle(root.value).fontFamily;
  c.fillText(fmt(tot,0),cx,cy-7);
  c.font='11px '+getComputedStyle(root.value).fontFamily;c.fillStyle=C.tx3;
  c.fillText('折标煤 tce',cx,cy+12);
  const lx=p.w*0.66;
  items.forEach((it,i)=>{
    const y=12+i*(p.h-24)/items.length+8;
    c.fillStyle=it.color;c.fillRect(lx,y-4,9,9);
    c.fillStyle=C.tx;c.textAlign='left';c.textBaseline='middle';
    c.font='11px '+getComputedStyle(root.value).fontFamily;
    c.fillText(it.label+'  '+fmt(it.value/tot*100,1)+'%',lx+15,y);
  });
}
function drawSpark(cv,data,color){
  const p=prep(cv,18);
  if(!data||data.length<2){
    p.c.fillStyle='rgba(84,140,210,.35)';p.c.fillRect(0,p.h/2,p.w,1);return;
  }const c=p.c;
  const mn=Math.min.apply(null,data),mx=Math.max.apply(null,data);
  const rg=(mx-mn)||1;
  c.beginPath();
  data.forEach((v,i)=>{
    const x=(p.w)*(i/(data.length-1||1)),y=p.h-2-(p.h-4)*((v-mn)/rg);
    if(i)c.lineTo(x,y);else c.moveTo(x,y);
  });
  c.strokeStyle=color||C.cy;c.lineWidth=1.4;c.stroke();
  c.lineTo(p.w,p.h);c.lineTo(0,p.h);c.closePath();
  c.fillStyle='rgba(49,220,255,.14)';c.fill();
}
/* SECTION: energy render */
const EN_META={
  kwh:{name:'电力',unit:'kWh',flow:'kW',color:C.ye,ico:'⚡',label:'有功负荷',base:1180},
  steam:{name:'蒸汽',unit:'t',flow:'t/h',color:C.cy,ico:'♨',label:'蒸汽流量',base:9.4},
  gas:{name:'天然气',unit:'Nm³',flow:'Nm³/h',color:C.or,ico:'🔥',label:'燃气流量',base:76},
  water:{name:'工业水',unit:'m³',flow:'m³/h',color:C.bl,ico:'💧',label:'给水流量',base:112}
};
function renderEnergyChart(){
  const k=S.en.type,m=EN_META[k];
  const range=S.en.range;const H=S.hist[range];
  const labels=range==='day'?H.kwh.map((v,i)=>pad2(i)+':00'):
    (range==='week'?H.kwh.map((v,i)=>'D-'+(7-i)):H.kwh.map((v,i)=>i+1+'日'));
  const cv=$('#ch-energy');
  barChart(cv,{groups:H[k].map((v,i)=>({label:labels[i],values:[v],colors:[m.color]})),
    line:{data:H.out,color:C.cy,max:Math.max.apply(null,H.out)*1.1},unit:m.unit+'/'*(1)+'每'+(S.en.range==='day'?'时':'日')});
}
function renderEnergyMix(){
  const e=S.energy;
  const items=[
    {label:'染色',value:e.kwh*F_COEF.kwh*0.42+e.steam*F_COEF.steam*1000*0.5,color:C.cy},
    {label:'定型/热熔',value:e.kwh*F_COEF.kwh*0.22+e.gas*F_COEF.gas*0.55,color:C.or},
    {label:'水洗/皂洗',value:e.water*F_COEF.water*1000+e.steam*F_COEF.steam*1000*0.22,color:C.bl},
    {label:'前处理',value:e.steam*F_COEF.steam*1000*0.18,color:C.gr},
    {label:'空压/动力',value:e.kwh*F_COEF.kwh*0.1,color:C.pu},
    {label:'照明空调',value:e.kwh*F_COEF.kwh*0.04,color:C.tx3}
  ];
  donut($('#ch-mix'),items);
}
function renderTopMachines(){
  const arr=S.machines.slice().sort((a,b)=>b.eui-a.eui).slice(0,10)
    .map(m=>({label:m.code,value:m.eui,color:m.eui>BASE_EUI+22?C.rd:(m.eui>BASE_EUI?C.or:C.gr)}));
  hBars($('#ch-top'),arr,{max:260,unit:'',h:200,d:1});
}
/* SECTION: components render */
function compList(){
  const f=S.cp;
  const arr=S.points.filter(p=>{
    if(f.group!=='all'&&p.def.g!==f.group)return false;
    if(f.machine!=='all'&&p.mcode!==f.machine)return false;
    if(f.status!=='all'&&p.st!==f.status)return false;
    if(f.q){
      const q=f.q.toLowerCase();
      if((p.tag+p.def.n+p.mcode+p.def.g).toLowerCase().indexOf(q)<0)return false;
    }
    return true;
  });
  if(f.byDev){
    const dev=p=>{const o=p.def.ok;return Math.max(0,p.v-o[1],o[0]-p.v)/(o[1]-o[0])};
    arr.sort((a,b)=>dev(b)-dev(a));
  }else{
    const order={alarm:0,warn:1,off:2,ok:3};
    arr.sort((a,b)=>order[a.st]-order[b.st]||a.mcode.localeCompare(b.mcode)||a.tag.localeCompare(b.tag));
  }
  return arr;
}
const ST_META={ok:['正常',C.gr],warn:['预警',C.ye],alarm:['越限',C.rd],off:['离线',C.tx3]};
/* SECTION: orders render */
function orderList(){
  const f=S.od;
  return S.orders.filter(o=>{
    if(f.s!=='all'&&o.st!==f.s)return false;
    if(f.q){const q=f.q.toLowerCase();if((o.id+o.cust+o.color+o.fab).toLowerCase().indexOf(q)<0)return false}
    return true;
  }).sort((a,b)=>(a.st==='run'?0:1)-(b.st==='run'?0:1)||a.due.localeCompare(b.due));
}
const OST={run:['生产中',C.gr],wait:['待排缸',C.ye],re:['返缸重染',C.or],done:['已完工',C.tx3]};

/* SECTION: alarms render */
function alarmList(){
  const f=S.al;
  return S.alarms.filter(a=>{
    if(f.s!=='all'&&String(a.lv)!==String(f.s))return false;
    if(f.open&&a.st==='closed')return false;
    return true;
  }).sort((a,b)=>b.t-a.t);
}
function drawTempCurve(m){
  const win=ui.window;
  const h=m.hist.slice(-win);
  const act=h.map(x=>x.v),tgt=h.map(x=>x.t||m.target);
  const labels=h.map((x,i)=>{
    const mm=win-i;return '-'+mm+'′';
  });
  const ymax=Math.max(140,Math.max.apply(null,act.concat(tgt))*1.06);
  lineChart($('#ch-dw'),{labels:labels,ymax:ymax,unit:'℃',bands:[{lo:Math.max(0,Math.max.apply(null,tgt)-2),hi:Math.max.apply(null,tgt)+2,color:'rgba(255,85,102,.10)'}],
    series:[{name:'目标',data:tgt,color:C.tx3,dash:true,width:1.6},{name:'实际',data:act,color:C.cy,fill:'rgba(49,220,255,.10)',width:2}]});
}

const ui=Vue.reactive({window:45,toasts:[]});
const toastTimers=new Set();
let toastSequence=0;


function toast(message,kind){
  const id=++toastSequence;
  ui.toasts.push({id,message,kind:kind||''});
  const timer=setTimeout(()=>{
    ui.toasts=ui.toasts.filter(item=>item.id!==id);
    toastTimers.delete(timer);
  },3000);
  toastTimers.add(timer);
}
function machineColor(machine){
  return {fault:C.rd,heat:C.or,wash:C.cy,idle:C.tx3,run:C.gr}[phaseGroup(machine)];
}
function machineStatus(machine){
  return machine.state==='fault'?'故障停机':machine.state==='idle'?'待机出布':machine.state==='maint'?'计划保养':PHASES[machine.phIdx];
}
function pointColor(value,definition){
  if(value<definition.ok[0]||value>definition.ok[1])return C.rd;
  const margin=(definition.ok[1]-definition.ok[0])*0.08;
  return value>definition.ok[1]-margin||value<definition.ok[0]+margin?C.ye:C.tx;
}
function openDrawer(machine){
  if(machine)S.sel=machine;
}
function closeDrawer(){S.sel=null;}
function switchTab(name){
  S.tab=name;
  window.scrollTo({top:0,behavior:'smooth'});
}
function alarmAct(id,command){
  const alarm=S.alarms.find(item=>item.id===id);
  if(!alarm)return;
  if(command==='ack'){
    alarm.st='ack';alarm.owner=pick(['张工','李工','王工','赵工']);
    toast('报警 #'+id+' 已确认，派工给'+alarm.owner+'（模拟指令）','warn');
  }else if(command==='close'){
    alarm.st='closed';toast('报警 #'+id+' 已闭环（模拟记录）','ok');
  }else toast('批次追溯：工艺曲线与加料记录（原型演示）');
}
function drawerAction(command){
  const machine=S.sel;
  if(!machine)return;
  if(command==='recipe')toast('已向 '+machine.code+' 下发标准工艺 v3.2（模拟，未连接 PLC）','ok');
  else if(command==='pause'){
    machine.state='fault';machine.remain=0;toast(machine.code+' 已暂停运行（模拟指令）','warn');
  }else if(command==='ack'){
    S.alarms.filter(item=>item.mc===machine.code&&item.st==='new').forEach(item=>item.st='ack');
    toast(machine.code+' 报警已确认（模拟指令）','ok');
  }else toast('批次追溯：温度曲线、加料记录、能耗明细与对色结果（原型演示）');
}
function exportCsv(){
  const points=compList();
  const rows=[['位号','组件','类别','机台','数值','单位','下限','上限','状态']];
  points.forEach(point=>rows.push([point.tag,point.def.n,point.def.g,point.mcode,fmt(point.v,point.def.d||1),point.def.u||'',point.def.ok[0],point.def.ok[1],ST_META[point.st][0]]));
  const csv=rows.map(row=>row.map(value=>'"'+String(value).replace(/"/g,'""')+'"').join(',')).join('\r\n');
  const url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));
  const link=document.createElement('a');link.href=url;link.download='组件测点快照.csv';link.click();
  const timer=setTimeout(()=>{URL.revokeObjectURL(url);toastTimers.delete(timer);},1000);
  toastTimers.add(timer);
  toast('已导出 '+points.length+' 条测点快照（CSV）','ok');
}

const BarList={
  props:{rows:{type:Array,default:()=>[]}},
  methods:{clamp,fmt},
  render:(()=>{
const { renderList: _renderList, Fragment: _Fragment, openBlock: _openBlock, createElementBlock: _createElementBlock, toDisplayString: _toDisplayString, createElementVNode: _createElementVNode, normalizeStyle: _normalizeStyle } = Vue

return function render(_ctx) {
  return (_openBlock(), _createElementBlock("div", { class: "bar-list" }, [
    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(_ctx.rows, (row) => {
      return (_openBlock(), _createElementBlock("div", {
        key: row[0],
        class: "bl",
        style: _normalizeStyle({'--bl-c':row[3]})
      }, [
        _createElementVNode("span", {
          textContent: _toDisplayString(row[0])
        }, null, 8 /* PROPS */, ["textContent"]),
        _createElementVNode("span", { class: "track" }, [
          _createElementVNode("i", {
            style: _normalizeStyle({width:_ctx.clamp(Number(row[1])/row[2]*100,2,100)+'%'})
          }, null, 4 /* STYLE */)
        ]),
        _createElementVNode("b", {
          textContent: _toDisplayString(row[4]===undefined?_ctx.fmt(row[1],1):row[4])
        }, null, 8 /* PROPS */, ["textContent"])
      ], 4 /* STYLE */))
    }), 128 /* KEYED_FRAGMENT */))
  ]))
}
})()
};
const AlarmList={
  props:{alarms:{type:Array,default:()=>[]}},
  methods:{hm},
  data:()=>({LEVEL_COLOR,C}),
  render:(()=>{
const { renderList: _renderList, Fragment: _Fragment, openBlock: _openBlock, createElementBlock: _createElementBlock, normalizeStyle: _normalizeStyle, createElementVNode: _createElementVNode, toDisplayString: _toDisplayString, createCommentVNode: _createCommentVNode } = Vue

return function render(_ctx) {
  return (_openBlock(), _createElementBlock("div", { class: "aside-list" }, [
    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(_ctx.alarms, (alarm) => {
      return (_openBlock(), _createElementBlock("div", {
        key: alarm.id,
        class: "as-item"
      }, [
        _createElementVNode("span", {
          class: "lv",
          style: _normalizeStyle({background:_ctx.LEVEL_COLOR[alarm.lv]||_ctx.C.cy})
        }, null, 4 /* STYLE */),
        _createElementVNode("span", { class: "m" }, [
          _createElementVNode("b", {
            textContent: _toDisplayString(alarm.mc+' · '+(alarm.def.n||alarm.tag))
          }, null, 8 /* PROPS */, ["textContent"]),
          _createElementVNode("span", {
            textContent: _toDisplayString(alarm.msg)
          }, null, 8 /* PROPS */, ["textContent"])
        ]),
        _createElementVNode("span", {
          class: "t",
          textContent: _toDisplayString(_ctx.hm(alarm.t))
        }, null, 8 /* PROPS */, ["textContent"])
      ]))
    }), 128 /* KEYED_FRAGMENT */)),
    (!_ctx.alarms.length)
      ? (_openBlock(), _createElementBlock("div", {
          key: 0,
          class: "empty"
        }, "暂无未闭环报警。"))
      : _createCommentVNode("v-if", true)
  ]))
}
})()
};
const PointRow={
  props:{point:{type:Object,required:true}},
  methods:{fmt,hms,openDrawer},
  data:()=>({ST_META,state:S}),
  render:(()=>{
const { toDisplayString: _toDisplayString, createElementVNode: _createElementVNode, normalizeStyle: _normalizeStyle, resolveDirective: _resolveDirective, withDirectives: _withDirectives, openBlock: _openBlock, createElementBlock: _createElementBlock } = Vue

return function render(_ctx) {
  const _directive_spark = _resolveDirective("spark")

  return (_openBlock(), _createElementBlock("tr", {
    onClick: () => (_ctx.openDrawer(_ctx.state.machines[_ctx.point.mid]))
  }, [
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.point.tag)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.point.def.n)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.point.def.g)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.point.mcode)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      class: "mono",
      style: _normalizeStyle({color:_ctx.ST_META[_ctx.point.st][1]}),
      textContent: _toDisplayString(_ctx.fmt(_ctx.point.v,_ctx.point.def.d||1))
    }, null, 12 /* STYLE, PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.point.def.u||'—')
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.fmt(_ctx.point.def.ok[0],_ctx.point.def.d||0)+' ~ '+_ctx.fmt(_ctx.point.def.ok[1],_ctx.point.def.d||0))
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", null, [
      _withDirectives(_createElementVNode("canvas", { class: "spark" }, null, 512 /* NEED_PATCH */), [
        [_directive_spark, {data:_ctx.point.hist,color:_ctx.ST_META[_ctx.point.st][1]}]
      ])
    ]),
    _createElementVNode("td", null, [
      _createElementVNode("span", {
        class: "st",
        style: _normalizeStyle({color:_ctx.ST_META[_ctx.point.st][1]})
      }, [
        _createElementVNode("i", {
          class: "lv",
          style: _normalizeStyle({background:_ctx.ST_META[_ctx.point.st][1]})
        }, null, 4 /* STYLE */),
        _createElementVNode("span", {
          textContent: _toDisplayString(_ctx.ST_META[_ctx.point.st][0])
        }, null, 8 /* PROPS */, ["textContent"])
      ], 4 /* STYLE */)
    ]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.hms(_ctx.point.up))
    }, null, 8 /* PROPS */, ["textContent"])
  ], 8 /* PROPS */, ["onClick"]))
}
})()
};
const OrderRow={
  props:{order:{type:Object,required:true}},
  methods:{fmt,clamp},data:()=>({OST}),
  render:(()=>{
const { toDisplayString: _toDisplayString, createElementVNode: _createElementVNode, normalizeStyle: _normalizeStyle, openBlock: _openBlock, createElementBlock: _createElementBlock } = Vue

return function render(_ctx) {
  return (_openBlock(), _createElementBlock("tr", null, [
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.order.id)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.order.cust+' / '+_ctx.order.fab)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.order.gsm+' g/m²')
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.order.color+' · '+_ctx.order.proc)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.order.machines.length?_ctx.order.machines.slice(0,3).join(' ')+(_ctx.order.machines.length>3?' +'+(_ctx.order.machines.length-3):''):'待分配')
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.order.batDone+'/'+_ctx.order.batTotal)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.fmt(_ctx.order.done,0)+' / '+_ctx.fmt(_ctx.order.plan,0))
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", null, [
      _createElementVNode("span", { class: "pbar" }, [
        _createElementVNode("span", { class: "track" }, [
          _createElementVNode("i", {
            style: _normalizeStyle({width:_ctx.clamp(_ctx.order.done/_ctx.order.plan*100,0,100)+'%'})
          }, null, 4 /* STYLE */)
        ]),
        _createElementVNode("b", {
          textContent: _toDisplayString(_ctx.fmt(_ctx.clamp(_ctx.order.done/_ctx.order.plan*100,0,100),0)+'%')
        }, null, 8 /* PROPS */, ["textContent"])
      ])
    ]),
    _createElementVNode("td", {
      textContent: _toDisplayString('1:'+_ctx.fmt(_ctx.order.ratio,1))
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.fmt(_ctx.order.eui,1))
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", null, [
      _createElementVNode("span", {
        class: "st",
        style: _normalizeStyle({color:_ctx.OST[_ctx.order.st][1]})
      }, [
        _createElementVNode("i", {
          class: "lv",
          style: _normalizeStyle({background:_ctx.OST[_ctx.order.st][1]})
        }, null, 4 /* STYLE */),
        _createElementVNode("span", {
          textContent: _toDisplayString(_ctx.OST[_ctx.order.st][0])
        }, null, 8 /* PROPS */, ["textContent"])
      ], 4 /* STYLE */)
    ]),
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.order.due)
    }, null, 8 /* PROPS */, ["textContent"])
  ]))
}
})()
};
const AlarmRow={
  props:{alarm:{type:Object,required:true}},
  methods:{fmt,hm,alarmAct},
  data:()=>({LEVELS,LEVEL_COLOR,statuses:{new:['未确认',C.rd],ack:['处理中',C.ye],closed:['已闭环',C.gr]}}),
  render:(()=>{
const { toDisplayString: _toDisplayString, createElementVNode: _createElementVNode, normalizeStyle: _normalizeStyle, openBlock: _openBlock, createElementBlock: _createElementBlock } = Vue

return function render(_ctx) {
  return (_openBlock(), _createElementBlock("tr", {
    "data-id": _ctx.alarm.id
  }, [
    _createElementVNode("td", {
      class: "mono",
      textContent: _toDisplayString(_ctx.hm(_ctx.alarm.t))
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", null, [
      _createElementVNode("span", {
        class: "st",
        style: _normalizeStyle({color:_ctx.LEVEL_COLOR[_ctx.alarm.lv]})
      }, [
        _createElementVNode("i", {
          class: "lv",
          style: _normalizeStyle({background:_ctx.LEVEL_COLOR[_ctx.alarm.lv]})
        }, null, 4 /* STYLE */),
        _createElementVNode("span", {
          textContent: _toDisplayString(_ctx.LEVELS[_ctx.alarm.lv])
        }, null, 8 /* PROPS */, ["textContent"])
      ], 4 /* STYLE */)
    ]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.alarm.mc)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString((_ctx.alarm.def.n||_ctx.alarm.tag)+' · '+_ctx.alarm.tag)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.alarm.msg)
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.fmt(_ctx.alarm.val,_ctx.alarm.def.d||1)+' / '+_ctx.alarm.def.ok[0]+'~'+_ctx.alarm.def.ok[1]+' '+(_ctx.alarm.def.u||''))
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", {
      textContent: _toDisplayString(_ctx.alarm.dur+'min')
    }, null, 8 /* PROPS */, ["textContent"]),
    _createElementVNode("td", null, [
      _createElementVNode("span", {
        class: "st",
        style: _normalizeStyle({color:_ctx.statuses[_ctx.alarm.st][1]})
      }, [
        _createElementVNode("i", {
          class: "lv",
          style: _normalizeStyle({background:_ctx.statuses[_ctx.alarm.st][1]})
        }, null, 4 /* STYLE */),
        _createElementVNode("span", {
          textContent: _toDisplayString(_ctx.statuses[_ctx.alarm.st][0])
        }, null, 8 /* PROPS */, ["textContent"])
      ], 4 /* STYLE */)
    ]),
    _createElementVNode("td", null, [
      (_ctx.alarm.st==='new')
        ? (_openBlock(), _createElementBlock("button", {
            key: 0,
            class: "mini",
            onClick: () => (_ctx.alarmAct(_ctx.alarm.id,'ack'))
          }, "确认派工", 8 /* PROPS */, ["onClick"]))
        : (_ctx.alarm.st==='ack')
          ? (_openBlock(), _createElementBlock("button", {
              key: 1,
              class: "mini",
              onClick: () => (_ctx.alarmAct(_ctx.alarm.id,'close'))
            }, "闭环", 8 /* PROPS */, ["onClick"]))
          : (_openBlock(), _createElementBlock("button", {
              key: 2,
              class: "mini",
              onClick: () => (_ctx.alarmAct(_ctx.alarm.id,'trace'))
            }, "查看追溯", 8 /* PROPS */, ["onClick"]))
    ])
  ], 8 /* PROPS */, ["data-id"]))
}
})()
};

const vSpark={mounted:(element,binding)=>drawSpark(element,binding.value.data,binding.value.color),updated:(element,binding)=>drawSpark(element,binding.value.data,binding.value.color)};
PointRow.directives={spark:vSpark};

function renderCharts(){
  if(!S.machines.length)return;
  if(S.tab==='energy'){renderEnergyChart();renderEnergyMix();renderTopMachines();}
  if(S.sel)drawTempCurve(S.sel);
}


    const totalsView=Vue.computed(totals);
    const openAlarms=Vue.computed(()=>S.alarms.filter(alarm=>alarm.st!=='closed'));
    const newAlarms=Vue.computed(()=>openAlarms.value.filter(alarm=>alarm.st==='new').length);
    const visiblePoints=Vue.computed(compList);
    const pointPages=Vue.computed(()=>Math.max(1,Math.ceil(visiblePoints.value.length/S.cp.size)));
    const pointPage=Vue.computed(()=>Math.min(S.cp.page,pointPages.value-1));
    const pointRows=Vue.computed(()=>visiblePoints.value.slice(pointPage.value*S.cp.size,(pointPage.value+1)*S.cp.size));
    const pointInfo=Vue.computed(()=>{
      const start=pointPage.value*S.cp.size;
      return '共 '+visiblePoints.value.length+' 个测点 · 第 '+(pointPage.value+1)+' / '+pointPages.value+' 页 · 当前显示 '+(visiblePoints.value.length?start+1:0)+'-'+(start+pointRows.value.length);
    });
    const liveEnergy=Vue.computed(()=>({kwh:totalsView.value.kw,steam:totalsView.value.stm/1000,gas:totalsView.value.gs,water:totalsView.value.wt}));
    const pointSummary=Vue.computed(()=>Object.keys(ST_META).map(status=>[ST_META[status][0],S.points.filter(point=>point.st===status).length,S.points.length,ST_META[status][1],S.points.filter(point=>point.st===status).length+' 个']));
    const intensity=Vue.computed(()=>{
      const tonnes=S.todayKg/1000||1;
      return [['电耗',S.energy.kwh/tonnes,'kWh/t',620],['蒸汽',S.energy.steam/tonnes,'t/t',1],['天然气',S.energy.gas/tonnes,'Nm³/t',40],['新鲜水',S.energy.water/tonnes,'m³/t',95],['综合能耗',euiToday(),'kgce/t',BASE_EUI]];
    });
    const timeOfUse=Vue.computed(()=>{
      const day=S.hist.day?S.hist.day.kwh.reduce((sum,value)=>sum+value,0):0;
      return [['峰时段 0.98元',day*.34,day,C.rd,fmt(day*.34,0)+' kWh'],['平时段 0.72元',day*.41,day,C.ye,fmt(day*.41,0)+' kWh'],['谷时段 0.38元',day*.25,day,C.gr,fmt(day*.25,0)+' kWh']];
    });
    const electricityCost=Vue.computed(()=>S.hist.day?S.hist.day.kwh.reduce((sum,value)=>sum+value,0)*.72/10000:0);
    const alarmStats=Vue.computed(()=>[
      ['未确认',newAlarms.value,C.rd,'紧急 '+openAlarms.value.filter(alarm=>String(alarm.lv)==='1').length,'重要 '+openAlarms.value.filter(alarm=>String(alarm.lv)==='2').length],
      ['处理中',openAlarms.value.filter(alarm=>alarm.st==='ack').length,C.ye,'责任人 已派工','平均响应 4.6min'],
      ['今日已闭环',S.alarms.filter(alarm=>alarm.st==='closed').length,C.gr,'闭环率 '+fmt(S.alarms.length?S.alarms.filter(alarm=>alarm.st==='closed').length/S.alarms.length*100:0,1)+'%','MTTR 18min'],
      ['静默屏蔽',3,C.tx3,'维保计划 2 台','通信检修 1 段']
    ]);
    const drawerPoints=COMP_DEF.filter(definition=>['t1','heat','rpm','cur','hz','spd','noz','prs','lvl','ph','bath','dye','vib','sv','air','exh'].includes(definition.k));
    const drawerEnergy=Vue.computed(()=>{
      const machine=S.sel;if(!machine)return [];
      return [['电力',(machine.kwhInst||0)*machine.remain/60,12,C.ye],['蒸汽',(machine.steamInst||0)*machine.remain/60/1000,2.2,C.cy],['天然气',(machine.gasInst||0)*machine.remain/60,20,C.or],['工业水',(machine.waterInst||0)*machine.remain/60,14,C.bl]].map((row,index)=>row.concat(fmt(row[1],index===1?3:2)+' '+['kWh','t','Nm³','m³'][index]));
    });
    const drawerOrder=Vue.computed(()=>{
      const machine=S.sel;if(!machine)return [];
      const order=machine.order;
      return [
        [order?'工单 '+order.id:'未分配工单',order?order.cust+' · '+order.fab+' '+order.gsm+'g':'—',C.cy],
        [order?'色号 '+order.color:'—',order?'工艺 '+order.proc+' · 浴比 1:'+fmt(machine.bath,1):'—',C.pu],
        ['本缸布重 '+fmt(machine.load,0)+' kg','已运行 '+fmt(machine.runMin,0)+' min · 剩余 '+machine.remain+' min',C.gr],
        ['ΔE '+fmt(machine.dye,2)+' / pH '+fmt(machine.ph,1),'在线测色判定：'+(machine.dye<1?'合格':machine.dye<1.4?'临界':'需复测'),machine.dye<1?C.gr:C.ye],
        ['批次累计产量 '+fmt(machine.batches*machine.load/1000,2)+' t','一次成功率 '+fmt(machine.fps,1)+'%',C.bl]
      ];
    });
    let resizeTimer=null,chartPending=false,disposed=false;
    const requestCharts=()=>{
      if(chartPending)return;
      chartPending=true;
      Vue.nextTick(()=>{chartPending=false;if(!disposed)renderCharts();});
    };
    const keyboard=event=>{
      if(event.key==='Escape'){closeDrawer();return;}
      if(event.target.closest('input,select,textarea,[contenteditable="true"]'))return;
      const tab=['overview','energy','comp','order','process'][Number(event.key)-1];
      if(tab)switchTab(tab);
    };
    const resize=()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(requestCharts,260);};
    Vue.watch(()=>[S.cp.q,S.cp.group,S.cp.machine,S.cp.status,S.cp.size,S.cp.byDev],()=>{S.cp.page=0;});
    Vue.watch(()=>[S.tick,S.tab,S.en.type,S.en.range,ui.window,S.sel&&S.sel.code],requestCharts,{flush:'post'});
    Vue.onMounted(()=>{
      refreshOverview();
      buildOrders();buildMachines();assignOrders();buildPoints();buildEnergyHist();buildAlarms();
      for(let index=0;index<3;index++){
        const point=S.points[ri(0,S.points.length-1)];point.off=true;point.st='off';
        raiseAlarm(point.mid>=0?S.machines[point.mid]:null,point,'3','测点通信中断，'+point.def.n+' 数据保持上次有效值');
      }
      initializeSnapshot();
      document.addEventListener('keydown',keyboard);window.addEventListener('resize',resize);
      requestCharts();
    });
    Vue.onBeforeUnmount(()=>{
      disposed=true;
      overviewRequest?.abort();
      clearTimeout(resizeTimer);
      toastTimers.forEach(timer=>clearTimeout(timer));toastTimers.clear();
      document.removeEventListener('keydown',keyboard);window.removeEventListener('resize',resize);
    });
    return {
      root,BarList,AlarmList,PointRow,OrderRow,AlarmRow,vSpark,state:S,ui,C,PHASES,EN_META,ST_META,LEVELS,totalsView,openAlarms,newAlarms,pointRows,pointInfo,pointPage,pointPages,
      overview,overviewMachines,visibleOverviewPoints,overviewStatus,refreshOverview,visibleOrders:Vue.computed(orderList),visibleAlarms:Vue.computed(alarmList),
      pointGroups:Vue.computed(()=>Array.from(new Set(S.points.map(point=>point.def.g)))),liveEnergy,pointSummary,intensity,timeOfUse,electricityCost,alarmStats,drawerPoints,drawerEnergy,drawerOrder,
      eui:Vue.computed(euiToday),fps:Vue.computed(()=>{const orders=S.orders.filter(order=>order.st==='run'||order.st==='re');return orders.length?orders.reduce((sum,order)=>sum+order.fps,0)/orders.length:96;}),
      fmt,clamp,switchTab,openDrawer,closeDrawer,machineColor,machineStatus,pointColor,drawerAction,exportCsv,
      energyCost:key=>fmt(S.energy[key]*F_COEF[key]*(key==='steam'?1000:1)/1000,2)+' tce · '+fmt(S.energy[key]*F_PRICE[key]/10000,2)+' 万元',
      fullscreen:async()=>{
        try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}
        catch(error){toast('无法切换全屏：'+error.message,'warn');}
      }
    };
})();
</script>

<template>
<div id="dyecontrol-app" ref="root">
  <div class="wrap">
    <header class="topbar">
      <div class="brand">
        <div class="logo"><span>DYE</span></div>
        <div><h1 class="brand-t">染色机集中控制界面</h1><div class="brand-s">Dyeing Machine Group Control Center</div></div>
      </div>
      <div class="top-meta">
        <button id="btn-full" class="btn" @click="fullscreen">全屏</button>
      </div>
    </header>

    <section class="kpis" id="kpis">
      <div class="kpi"><h4>开机机台</h4><div class="v"><span id="kpi-run" v-text="totalsView.run"></span><span class="u">/ <span v-text="state.machines.length"></span> 台</span></div><div class="s" v-text="'运行率 '+fmt(totalsView.run/(state.machines.length||1)*100,1)+'% · 升温保温 '+totalsView.heat+' 台 · 水洗皂洗 '+totalsView.wash+' 台'"></div></div>
      <div class="kpi k2"><h4>今日产量</h4><div class="v"><span v-text="fmt(state.todayKg/1000,1)"></span><span class="u">t</span></div><div class="s">计划达成 <b v-text="fmt(state.todayKg/(state.planKg||1)*100,1)+'%'"></b> · 在产 <b v-text="state.machines.filter(machine=>machine.state==='run').length"></b> 缸</div></div>
      <div class="kpi k3"><h4>实时综合负荷</h4><div class="v"><span v-text="fmt(totalsView.kw,0)"></span><span class="u">kW</span></div><div class="s" v-text="'蒸汽 '+fmt(totalsView.stm,0)+' kg/h · 水 '+fmt(totalsView.wt,1)+' m³/h · 燃气 '+fmt(totalsView.gs,1)+' Nm³/h'"></div></div>
      <div class="kpi k4"><h4>单位产品综合能耗</h4><div class="v"><span v-text="fmt(eui,1)"></span><span class="u">kgce/t</span></div><div class="s">较基准 <b :class="eui>200?'down':'up'" v-text="(eui>200?'+':'')+fmt(eui-200,1)+' kgce/t'"></b></div></div>
      <div class="kpi k5"><h4>一次染色成功率</h4><div class="v"><span v-text="fmt(fps,1)"></span><span class="u">%</span></div><div class="s">返缸 <b v-text="state.machines.filter(machine=>machine.order&&machine.order.st==='re').length"></b> 缸 · 色差预警 <b v-text="state.orders.filter(order=>order.eui>200).length"></b></div></div>
      <div class="kpi k6"><h4>未确认报警</h4><div class="v"><span id="kpi-al" v-text="newAlarms"></span><span class="u">条</span></div><div class="s"><span v-for="(name,level) in LEVELS" :key="level" v-text="name+' '+openAlarms.filter(alarm=>String(alarm.lv)===String(level)).length+' · '"></span></div></div>
    </section>

    <nav class="tabs" role="tablist" aria-label="染色控制视图">
      <button v-for="tab in [['overview','机群总览'],['energy','能耗中心'],['comp','历史巡检记录'],['order','参数比较'],['process','工艺参数']]" :key="tab[0]" class="tab" :class="{on:state.tab===tab[0]}" :data-tab="tab[0]" role="tab" :aria-selected="state.tab===tab[0]" :aria-controls="'p-'+tab[0]" @click="switchTab(tab[0])">
        <span v-text="tab[1]"></span>
      </button>
    </nav>

    <section id="p-overview" class="panel" :class="{on:state.tab==='overview'}" role="tabpanel">
      <div class="card-h">
        <h3>机群运行总览</h3>
        <span class="hint" role="status">{{ overview.loading ? '正在读取…' : overview.error ? '刷新失败，未更新测点' : `${visibleOverviewPoints.length} 个测点${overview.readAt ? ' · ' + overview.readAt : ''}` }}</span>
        <div class="right">
          <select class="sel" v-model="overview.machine" aria-label="筛选机台"><option value="">全部机台</option><option v-for="machine in overviewMachines" :key="machine">{{ machine }}</option></select>
          <select id="ov-sort" class="sel" v-model="overview.sort" aria-label="机台排序"><option value="code">按机台号</option><option value="alarm">读取异常优先</option></select>
          <button class="btn" :disabled="overview.loading || !props.overviewUrl" @click="refreshOverview">刷新测点</button>
        </div>
      </div>
      <div class="mgrid" id="ov-grid" :aria-busy="overview.loading">
        <article v-for="point in visibleOverviewPoints" :key="point.id" class="point-card" :style="{'--st':overviewStatus[point.read_status][1]}">
          <div class="mc-h"><span class="mc-code">{{ point.machine }}</span><span class="mc-st">{{ overviewStatus[point.read_status][0] }}</span></div>
          <h4>{{ point.item_name }}</h4>
          <div class="point-reading">{{ point.value ?? '—' }} <small v-if="point.value !== null && point.unit !== '?'">{{ point.unit }}</small></div>
          <div class="mc-f">{{ point.item_no }} · {{ point.address }} · {{ point.data_type }}</div>
        </article>
      </div>
      <div v-if="!overview.loading && !overview.error && !visibleOverviewPoints.length" class="empty">{{ props.overviewUrl ? '没有配置的测点。' : '测点接口未配置。' }}</div>
    </section>

    <section id="p-energy" class="panel" :class="{on:state.tab==='energy'}" role="tabpanel">
      <div class="ecards" id="ec-cards"><div v-for="(medium,key) in EN_META" :key="key" class="ec"><div class="ec-top"><span class="ec-ico" v-text="medium.ico"></span><span class="ec-name" v-text="medium.name+'（'+medium.unit+'）'"></span></div><div class="ec-v"><span v-text="fmt(liveEnergy[key],key==='steam'?3:1)"></span><u v-text="medium.flow"></u></div><div class="ec-row"><span>今日累计</span><b v-text="fmt(state.energy[key],0)+' '+medium.unit"></b></div><div class="ec-row"><span>折标煤 / 成本</span><b v-text="energyCost(key)"></b></div><canvas v-if="state.hist.day" class="ec-spark spark" v-spark="{data:state.hist.day[key],color:medium.color}"></canvas></div></div>
      <div class="card"><div class="card-h"><h3>能耗趋势</h3><div class="right chips"><button v-for="(medium,key) in EN_META" :key="key" class="chip" :class="{on:state.en.type===key}" :data-en="key" @click="state.en.type=key" v-text="medium.name"></button></div><select id="en-range" class="sel" v-model="state.en.range" aria-label="能耗时间范围"><option value="day">今日（24 小时）</option><option value="week">近 7 日</option><option value="month">近 30 日</option></select></div><div class="card-b"><canvas id="ch-energy" class="cv" height="260"></canvas><div class="legend"><span><s :style="{background:EN_META[state.en.type].color}"></s><em id="lg-en-name" v-text="EN_META[state.en.type].name+'消耗（'+EN_META[state.en.type].unit+'）'"></em></span><span><s :style="{background:C.cy}"></s>产量（t，右轴）</span></div></div></div>
      <div class="grid3 section-gap">
        <div class="card"><div class="card-h"><h3>能耗结构（折标煤）</h3></div><div class="card-b"><canvas id="ch-mix" class="cv" height="200"></canvas></div></div>
        <div class="card"><div class="card-h"><h3>机台单耗 TOP10</h3></div><div class="card-b"><canvas id="ch-top" class="cv" height="200"></canvas></div></div>
        <div class="card"><div class="card-h"><h3>分时用电与成本</h3></div><div class="card-b"><bar-list :rows="timeOfUse"></bar-list><div class="intensity section-gap"><div class="it"><h5>今日电费</h5><div class="n"><span v-text="fmt(electricityCost,2)"></span><u>万元</u></div></div><div class="it"><h5>碳排强度</h5><div class="n"><span v-text="fmt(eui*2.4,1)"></span><u>kgCO₂/t</u></div></div></div></div></div>
      </div>
      <div class="card section-gap"><div class="card-h"><h3>单位产品消耗对标</h3></div><div class="card-b"><div class="intensity"><div v-for="item in intensity" :key="item[0]" class="it"><h5 v-text="item[0]+'（'+item[2]+'）'"></h5><div class="n"><span v-text="fmt(item[1],item[0]==='蒸汽'?2:1)"></span><u v-text="item[2]"></u></div><div class="cmp" :class="item[1]<=item[3]?'up':'down'" v-text="(item[1]<=item[3]?'优于基准 ':'高于基准 ')+item[3]"></div></div><div class="it"><h5>回用水率</h5><div class="n"><span v-text="fmt(clamp(41+Math.sin(state.tick/40)*6,30,60),1)"></span><u>%</u></div><div class="cmp up">目标 ≥40%</div></div></div></div></div>
    </section>

    <section id="p-comp" class="panel" :class="{on:state.tab==='comp'}" role="tabpanel">
      <InspectionHistory v-if="state.tab === 'comp'" :url="props.inspectionUrl" />
    </section>

    <section id="p-order" class="panel" :class="{on:state.tab==='order'}" role="tabpanel">
      <ParameterComparison v-if="state.tab === 'order'" :url="props.comparisonUrl" />
    </section>

    <section id="p-process" class="panel" :class="{on:state.tab==='process'}" role="tabpanel">
      <ProcessRequirements v-if="state.tab === 'process'" :url="props.processUrl" :csrf="props.csrf" />
    </section>

  </div>

  <div class="mask" :class="{on:!!state.sel}" @click="closeDrawer"></div>
  <aside id="drawer" class="drawer" :class="{on:!!state.sel}" :aria-hidden="!state.sel" :inert="!state.sel" aria-label="单机详情">
    <template v-if="state.sel">
      <div class="dw-h"><span id="dw-code" class="code" v-text="state.sel.code"></span><span class="mc-st" :style="{'--st':machineColor(state.sel)}" v-text="machineStatus(state.sel)"></span><span v-text="state.sel.type+' · '+fmt(state.sel.load,0)+' kg'"></span><button id="dw-close" class="btn x" @click="closeDrawer">关闭</button></div>
      <div class="dw-b">
        <div><div>工艺流程 · 当前步骤 <b v-text="(state.sel.phIdx+1)+' / '+PHASES.length"></b></div><div class="flow"><div v-for="(phase,index) in PHASES" :key="phase" class="fl" :class="{done:index<state.sel.phIdx,cur:index===state.sel.phIdx}" v-text="phase"></div></div></div>
        <div class="card"><div class="card-h"><h3>温度工艺曲线</h3><div class="right"><select id="dw-win" class="sel" v-model.number="ui.window" aria-label="工艺曲线时间窗口"><option :value="45">近 45 min</option><option :value="90">近 90 min</option><option :value="180">近 180 min</option></select></div></div><div class="card-b"><canvas id="ch-dw" class="cv" height="210"></canvas><div class="legend"><span><s :style="{background:C.cy}"></s>实际温度</span><span><s :style="{background:C.tx3}"></s>工艺目标</span><span><s :style="{background:C.rd}"></s>允许偏差带 ±2℃</span></div></div></div>
        <div><h4>关键组件实时值</h4><div class="plist"><div v-for="definition in drawerPoints" :key="definition.k" class="pl"><h6><span v-text="definition.n"></span><span class="rg" v-text="definition.ok[0]+'~'+definition.ok[1]"></span></h6><div class="n"><span :style="{color:pointColor(state.sel[definition.k]||0,definition)}" v-text="fmt(state.sel[definition.k]||0,definition.d||1)"></span><u v-text="definition.u||'—'"></u></div></div></div></div>
        <div class="grid2"><div class="card"><div class="card-h"><h3>本缸能耗</h3></div><div class="card-b"><bar-list :rows="drawerEnergy"></bar-list></div></div><div class="card"><div class="card-h"><h3>工单与质量</h3></div><div class="card-b"><div class="aside-list"><div v-for="row in drawerOrder" :key="row[0]" class="as-item"><span class="lv" :style="{background:row[2]}"></span><span class="m"><b v-text="row[0]"></b><span v-text="row[1]"></span></span></div></div></div></div></div>
        <div class="card"><div class="card-h"><h3>该机台报警</h3></div><div class="card-b"><alarm-list :alarms="openAlarms.filter(alarm=>alarm.mc===state.sel.code).slice(0,5)"></alarm-list></div></div>
      </div>
      <div class="dw-f"><button class="btn" @click="drawerAction('recipe')">下发标准工艺</button><button class="btn" @click="drawerAction('pause')">暂停运行</button><button class="btn" @click="drawerAction('ack')">复位该机报警</button><button class="btn" @click="drawerAction('his')">调取批次追溯</button></div>
    </template>
  </aside>
  <div id="toasts" class="toasts" role="status" aria-live="polite"><div v-for="notice in ui.toasts" :key="notice.id" class="toast" :class="notice.kind"><i></i><span v-text="notice.message"></span></div></div>
</div>
</template>

<style>
#dyecontrol-app [v-cloak]{display:none}
#dyecontrol-app .section-gap{margin-top:12px}
#dyecontrol-app .top-meta a.btn{text-decoration:none;display:inline-flex;align-items:center}
#dyecontrol-app .card-h>.inp{max-width:180px}
#dyecontrol-app .legend{margin-top:8px}
#dyecontrol-app .ecards .ec-row{flex-wrap:wrap;overflow-wrap:anywhere}
#dyecontrol-app .ecards .ec-row b{min-width:0}
#dyecontrol-app *,#dyecontrol-app *::before,#dyecontrol-app *::after{box-sizing:border-box}
#dyecontrol-app{
  --bg:#f1f5fa;--panel:#fff;--panel2:#f6f8fc;--active:#e3f3f6;
  --line:#dbe4ed;--line2:#bbcbd9;
  --tx:#1d2939;--tx2:#3d5067;--tx3:#54677e;
  --cy:#08768a;--gr:#087653;--ye:#8a600b;--or:#a34818;--rd:#b82e43;--pu:#7151a3;--bl:#355fba;
  --shadow:0 2px 8px rgba(29,41,57,.07);
  --mono:"DIN Alternate","Bahnschrift","Roboto Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  font-family:var(--sans);color:var(--tx);background:var(--bg);
  font-size:14px;line-height:1.45;min-height:100vh;
}
#dyecontrol-app :is(h1,h2,h3,h4,p){margin:0}
#dyecontrol-app :is(button,select,input){font-family:inherit}
#dyecontrol-app .num{font-family:var(--mono);font-variant-numeric:tabular-nums;letter-spacing:.02em}
#dyecontrol-app ::-webkit-scrollbar{width:9px;height:9px}
#dyecontrol-app ::-webkit-scrollbar-thumb{background:rgba(84,140,210,.32);border-radius:8px}
#dyecontrol-app ::-webkit-scrollbar-track{background:transparent}
#dyecontrol-app .wrap{width:100%;padding:12px 0 26px}
#dyecontrol-app .topbar{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;padding:10px 14px;
  border:1px solid var(--line);background:var(--panel);
  border-radius:8px;box-shadow:var(--shadow);position:relative;overflow:hidden}
#dyecontrol-app .topbar::after{content:"";position:absolute;inset:0 auto 0 0;width:3px;background:linear-gradient(180deg,var(--cy),var(--pu))}
#dyecontrol-app .brand{display:flex;align-items:center;gap:12px;min-width:0}
#dyecontrol-app .logo{width:38px;height:38px;flex:0 0 38px;border-radius:11px;border:1px solid var(--line2);
  background:var(--active);display:grid;place-items:center}
#dyecontrol-app .logo span{font-family:var(--mono);font-size:15px;font-weight:800;color:var(--cy)}
#dyecontrol-app .brand-t{font-size:19px;font-weight:700}
#dyecontrol-app .brand-s{font-size:11px;color:var(--tx3);text-transform:uppercase}
#dyecontrol-app .top-meta{display:flex;flex-wrap:wrap;gap:8px 14px;margin-left:auto;align-items:center}
#dyecontrol-app .pill{display:flex;align-items:center;gap:7px;padding:5px 11px;border:1px solid var(--line);border-radius:999px;
  background:var(--panel2);font-size:12px;color:var(--tx2);white-space:nowrap}
#dyecontrol-app .pill b{color:var(--tx);font-family:var(--mono)}
#dyecontrol-app .live{width:8px;height:8px;border-radius:50%;background:var(--gr);box-shadow:0 0 0 0 rgba(46,224,138,.7);animation:pulse 1.6s infinite}
#dyecontrol-app .live.off{background:var(--tx3);animation:none;box-shadow:none}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(46,224,138,.55)}70%{box-shadow:0 0 0 9px rgba(46,224,138,0)}100%{box-shadow:0 0 0 0 rgba(46,224,138,0)}}
#dyecontrol-app .btn{border:1px solid var(--line2);background:var(--panel);color:var(--tx);border-radius:8px;padding:6px 12px;
  font-size:12.5px;cursor:pointer;transition:.18s;min-height:34px}
#dyecontrol-app .btn:hover,#dyecontrol-app .btn.on{border-color:var(--cy);color:var(--cy);background:var(--active)}
#dyecontrol-app .sel{background:var(--panel);color:var(--tx);border:1px solid var(--line2);border-radius:8px;padding:6px 8px;font-size:12.5px;min-height:34px}
#dyecontrol-app .inp{background:var(--panel);color:var(--tx);border:1px solid var(--line2);border-radius:8px;padding:6px 10px;font-size:13px;min-height:34px;min-width:0;width:100%}
#dyecontrol-app .inp::placeholder{color:var(--tx3)}
#dyecontrol-app .kpis{display:grid;gap:10px;margin-top:12px;grid-template-columns:repeat(6,minmax(0,1fr))}
#dyecontrol-app .kpi{border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:var(--panel);box-shadow:var(--shadow);position:relative;overflow:hidden;min-width:0}
#dyecontrol-app .kpi::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--cy);opacity:.8}
#dyecontrol-app .kpi.k2::before{background:var(--gr)}#dyecontrol-app .kpi.k3::before{background:var(--ye)}
#dyecontrol-app .kpi.k4::before{background:var(--or)}#dyecontrol-app .kpi.k5::before{background:var(--pu)}#dyecontrol-app .kpi.k6::before{background:var(--rd)}
#dyecontrol-app .kpi h4{font-size:11.5px;color:var(--tx2);font-weight:600;letter-spacing:.04em;display:flex;gap:6px;align-items:center}
#dyecontrol-app .kpi .v{font-family:var(--mono);font-size:clamp(19px,2.4vw,27px);font-weight:700;line-height:1.2;margin-top:3px;white-space:nowrap}
#dyecontrol-app .kpi .u{font-size:11px;color:var(--tx3);margin-left:4px;font-weight:400}
#dyecontrol-app .kpi .s{font-size:11px;color:var(--tx2);margin-top:2px;line-height:1.35;display:-webkit-box;line-clamp:2;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#dyecontrol-app .up{color:var(--gr)}#dyecontrol-app .down{color:var(--rd)}
#dyecontrol-app .tabs{display:flex;gap:8px;margin-top:14px;overflow-x:auto;padding-bottom:4px;scrollbar-width:thin}
#dyecontrol-app .tab{border:1px solid var(--line);background:var(--panel);border-radius:8px;padding:9px 15px;font-size:13.5px;
  cursor:pointer;white-space:nowrap;color:var(--tx2);transition:.18s;display:flex;align-items:center;gap:8px;min-height:40px}
#dyecontrol-app .tab:hover{color:var(--cy);border-color:var(--line2)}
#dyecontrol-app .tab.on{color:var(--cy);background:var(--active);border-color:var(--cy)}
#dyecontrol-app .tab .badge{font-family:var(--mono);font-size:11px;background:var(--rd);color:#fff;border-radius:999px;padding:1px 6px}
#dyecontrol-app .panel{display:none;margin-top:14px}
#dyecontrol-app .panel.on{display:block;animation:fade .3s ease}
@keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
#dyecontrol-app .card{border:1px solid var(--line);border-radius:8px;background:var(--panel);box-shadow:var(--shadow);min-width:0;overflow:hidden}
#dyecontrol-app .card-h{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:9px 13px;border-bottom:1px solid var(--line);
  background:var(--panel2)}
#dyecontrol-app .card-h h3{font-size:13.5px;font-weight:700;letter-spacing:.03em;display:flex;align-items:center;gap:8px}
#dyecontrol-app .card-h h3::before{content:"";width:6px;height:6px;border-radius:2px;background:var(--cy)}
#dyecontrol-app .card-h .hint{font-size:11px;color:var(--tx3)}
#dyecontrol-app .card-h .right{margin-left:auto;display:flex;gap:7px;align-items:center;flex-wrap:wrap}
#dyecontrol-app .card-b{padding:12px 13px}
#dyecontrol-app .grid2{display:grid;gap:12px;grid-template-columns:repeat(2,minmax(0,1fr))}
#dyecontrol-app .grid3{display:grid;gap:12px;grid-template-columns:repeat(3,minmax(0,1fr))}
@media (max-width:1180px){#dyecontrol-app .grid3{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:760px){#dyecontrol-app .grid2,#dyecontrol-app .grid3{grid-template-columns:minmax(0,1fr)}}
#dyecontrol-app .chips{display:flex;gap:7px;flex-wrap:wrap;align-items:center}
#dyecontrol-app .chip{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:5px 11px;font-size:12px;
  cursor:pointer;color:var(--tx2);display:flex;align-items:center;gap:6px;min-height:30px;transition:.15s}
#dyecontrol-app .chip:hover{color:var(--cy)}
#dyecontrol-app .chip.on{border-color:var(--cy);color:var(--cy);background:var(--active)}
#dyecontrol-app .chip i{width:8px;height:8px;border-radius:50%;background:currentColor;display:block}
#dyecontrol-app .mgrid{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(184px,1fr));margin-top:11px}
#dyecontrol-app .point-card{display:grid;align-content:start;gap:5px;min-width:0;padding:9px 10px;border:1px solid var(--line);border-top:2px solid var(--st);border-radius:8px;background:var(--panel);overflow-wrap:anywhere}
#dyecontrol-app .point-card .mc-h{justify-content:space-between;flex-wrap:wrap}
#dyecontrol-app .point-reading{font-family:var(--mono);font-size:23px;font-weight:700}
#dyecontrol-app .point-reading small{font-size:11px;color:var(--tx3)}
#dyecontrol-app .mc-h{display:flex;align-items:center;gap:7px;font-size:12px}
#dyecontrol-app .mc-code{font-family:var(--mono);font-weight:700;font-size:14px;color:var(--tx)}
#dyecontrol-app .mc-st{font-size:10.5px;padding:2px 7px;border-radius:999px;border:1px solid var(--st,var(--line));color:var(--st,var(--tx2));white-space:nowrap}
#dyecontrol-app .mc-f{margin-top:7px;font-size:10.5px;color:var(--tx3);display:flex;gap:7px;flex-wrap:wrap;min-width:0}
#dyecontrol-app .aside-list{display:grid;gap:8px}
#dyecontrol-app .as-item{display:flex;gap:9px;align-items:center;padding:7px 9px;border:1px solid var(--line);border-radius:8px;background:var(--panel2)}
#dyecontrol-app .as-item .t{font-family:var(--mono);font-size:10.5px;color:var(--tx3);white-space:nowrap}
#dyecontrol-app .as-item .m{min-width:0;flex:1}
#dyecontrol-app .as-item .m b{display:block;font-size:12.5px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#dyecontrol-app .as-item .m span{font-size:11px;color:var(--tx2);display:-webkit-box;line-clamp:2;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#dyecontrol-app .lv{width:7px;height:7px;border-radius:50%;flex:0 0 7px}
#dyecontrol-app .bar-list{display:grid;gap:7px}
#dyecontrol-app .bl{display:grid;grid-template-columns:78px minmax(0,1fr) 66px;gap:8px;align-items:center;font-size:11.5px}
#dyecontrol-app .bl .track{height:7px;border-radius:4px;background:rgba(120,160,210,.14);overflow:hidden}
#dyecontrol-app .bl .track i{display:block;height:100%;background:linear-gradient(90deg,var(--bl-c,var(--cy)),rgba(255,255,255,.35));width:0}
#dyecontrol-app .bl b{font-family:var(--mono);text-align:right;color:var(--tx)}
#dyecontrol-app .bl span{color:var(--tx2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#dyecontrol-app .ecards{display:grid;gap:11px;grid-template-columns:repeat(4,minmax(0,1fr));margin-bottom:12px}
@media (max-width:980px){#dyecontrol-app .ecards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:560px){#dyecontrol-app .ecards{grid-template-columns:minmax(0,1fr)}}
#dyecontrol-app .ec{border:1px solid var(--line);border-radius:8px;padding:11px 12px;background:var(--panel);box-shadow:var(--shadow);position:relative;overflow:hidden;min-width:0}
#dyecontrol-app .ec-top{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--tx2)}
#dyecontrol-app .ec-ico{width:26px;height:26px;border-radius:8px;display:grid;place-items:center;border:1px solid var(--line2);font-size:13px;flex:0 0 26px}
#dyecontrol-app .ec-v{font-family:var(--mono);font-size:24px;font-weight:700;margin-top:6px;white-space:nowrap}
#dyecontrol-app .ec-v u{font-size:12px;text-decoration:none;color:var(--tx3);margin-left:3px}
#dyecontrol-app .ec-row{display:flex;justify-content:space-between;gap:8px;font-size:11.5px;color:var(--tx2);margin-top:3px}
#dyecontrol-app .ec-row b{color:var(--tx)}
#dyecontrol-app .ec-name{color:var(--tx);font-weight:600}
#dyecontrol-app .ec-row b{font-family:var(--mono);color:var(--tx2);font-weight:600}
#dyecontrol-app .ec canvas{display:block;width:100%;height:34px;margin-top:7px}
#dyecontrol-app .intensity{display:grid;gap:9px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
#dyecontrol-app .it{border:1px dashed var(--line);border-radius:11px;padding:9px 10px;min-width:0}
#dyecontrol-app .it h5{margin:0 0 5px;font-size:11.5px;color:var(--tx3);font-weight:600}
#dyecontrol-app .it .n{font-family:var(--mono);font-size:18px;font-weight:700}
#dyecontrol-app .it .n u{font-size:11px;text-decoration:none;color:var(--tx3);margin-left:3px}
#dyecontrol-app .it .cmp{font-size:11px;margin-top:2px}
#dyecontrol-app .cv{width:100%;display:block}
#dyecontrol-app .tbl-wrap{overflow-x:auto;border-radius:10px}
#dyecontrol-app table.tbl{width:100%;border-collapse:collapse;font-size:12.5px;min-width:640px}
#dyecontrol-app .tbl th{position:sticky;top:0;background:var(--panel2);color:var(--tx2);font-weight:600;text-align:left;
  padding:8px 9px;border-bottom:1px solid var(--line2);white-space:nowrap;font-size:11.5px}
#dyecontrol-app .tbl td{padding:7px 9px;border-bottom:1px solid var(--line);white-space:nowrap;color:var(--tx)}
#dyecontrol-app .tbl tr:hover td{background:var(--active)}
#dyecontrol-app .tbl .mono{font-family:var(--mono)}
#dyecontrol-app .tbl .st{display:inline-flex;align-items:center;gap:6px;font-size:11.5px}
#dyecontrol-app .pbar{display:flex;align-items:center;gap:7px;min-width:110px}
#dyecontrol-app .pbar .track{flex:1;min-width:50px;height:6px;border-radius:4px;background:rgba(120,160,210,.16);overflow:hidden}
#dyecontrol-app .pbar .track i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--cy),var(--gr))}
#dyecontrol-app .pbar b{font-family:var(--mono);font-size:11.5px;min-width:38px;text-align:right}
#dyecontrol-app .pager{display:flex;gap:8px;align-items:center;justify-content:flex-end;font-size:12px;color:var(--tx2);flex-wrap:wrap;margin-top:9px}
#dyecontrol-app .mini{border:1px solid var(--line2);background:var(--panel);border-radius:7px;padding:3px 9px;font-size:11.5px;cursor:pointer;min-height:28px;color:var(--tx)}
#dyecontrol-app .mini:hover:not(:disabled){border-color:var(--cy)}
#dyecontrol-app .mini:disabled{opacity:.4;cursor:not-allowed}
#dyecontrol-app .tool{display:flex;gap:9px;flex-wrap:wrap;align-items:center;padding:10px 13px;border-bottom:1px solid var(--line);background:var(--panel2)}
#dyecontrol-app .tool .grow{flex:1;min-width:150px;max-width:260px}
#dyecontrol-app canvas.spark{width:62px;height:18px;display:block}
#dyecontrol-app .ec canvas.ec-spark{width:100%;height:34px}
#dyecontrol-app .empty{padding:26px 14px;text-align:center;color:var(--tx3);font-size:12.5px}
#dyecontrol-app .mask{position:fixed;inset:0;background:rgba(2,6,14,.6);backdrop-filter:blur(2px);opacity:0;pointer-events:none;transition:.25s;z-index:40}
#dyecontrol-app .mask.on{opacity:1;pointer-events:auto}
#dyecontrol-app .drawer{position:fixed;top:0;right:0;bottom:0;width:min(560px,100%);background:var(--bg);
  border-left:1px solid var(--line2);z-index:50;transform:translateX(102%);transition:transform .3s cubic-bezier(.4,.1,.2,1);
  display:flex;flex-direction:column;box-shadow:-12px 0 32px rgba(29,41,57,.18)}
#dyecontrol-app .drawer.on{transform:none}
#dyecontrol-app .dw-h{padding:13px 15px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:11px;flex-wrap:wrap}
#dyecontrol-app .dw-h .code{font-family:var(--mono);font-size:20px;font-weight:700}
#dyecontrol-app .dw-h .x{margin-left:auto}
#dyecontrol-app .dw-b{padding:13px 15px;overflow:auto;flex:1;display:grid;gap:12px;align-content:start}
#dyecontrol-app .flow{display:flex;gap:5px;overflow-x:auto;padding-bottom:5px}
#dyecontrol-app .fl{border:1px solid var(--line);border-radius:8px;padding:5px 8px;font-size:11px;color:var(--tx3);white-space:nowrap;background:var(--panel)}
#dyecontrol-app .fl.done{color:var(--gr);border-color:rgba(46,224,138,.4)}
#dyecontrol-app .fl.cur{color:var(--cy);border-color:var(--cy);background:var(--active)}
#dyecontrol-app .plist{display:grid;gap:7px;grid-template-columns:repeat(auto-fit,minmax(158px,1fr))}
#dyecontrol-app .pl{border:1px solid var(--line);border-radius:8px;padding:8px 9px;background:var(--panel);min-width:0}
#dyecontrol-app .pl h6{margin:0;font-size:11px;color:var(--tx3);font-weight:600;display:flex;justify-content:space-between;gap:6px}
#dyecontrol-app .pl .n{font-family:var(--mono);font-size:17px;font-weight:700;margin-top:3px}
#dyecontrol-app .pl .n u{font-size:11px;text-decoration:none;color:var(--tx3);margin-left:3px}
#dyecontrol-app .pl .rg{font-size:10.5px;color:var(--tx3);font-family:var(--mono)}
#dyecontrol-app .dw-f{padding:11px 15px;border-top:1px solid var(--line);display:flex;gap:8px;flex-wrap:wrap;background:var(--panel)}
#dyecontrol-app .toasts{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:80;display:grid;gap:8px;width:min(420px,92vw)}
#dyecontrol-app .toast{border:1px solid var(--line2);background:var(--panel);border-radius:8px;padding:10px 13px;font-size:13px;
  box-shadow:var(--shadow);display:flex;gap:9px;align-items:flex-start;animation:tin .25s ease}
#dyecontrol-app .toast i{width:8px;height:8px;border-radius:50%;margin-top:5px;flex:0 0 8px;background:var(--cy)}
#dyecontrol-app .toast.warn i{background:var(--ye)}#dyecontrol-app .toast.err i{background:var(--rd)}#dyecontrol-app .toast.ok i{background:var(--gr)}
@keyframes tin{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
#dyecontrol-app .foot{margin-top:16px;font-size:11.5px;color:var(--tx3);line-height:1.7;border-top:1px solid var(--line);padding-top:11px}
#dyecontrol-app .foot b{color:var(--tx2);font-weight:600}
#dyecontrol-app .legend{display:flex;gap:12px;flex-wrap:wrap;font-size:11.5px;color:var(--tx2)}
#dyecontrol-app .legend span{display:flex;align-items:center;gap:5px}
#dyecontrol-app .legend s{width:10px;height:3px;border-radius:2px;display:block;text-decoration:none}
@media (max-width:700px){
  #dyecontrol-app .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  #dyecontrol-app .mgrid{grid-template-columns:repeat(auto-fill,minmax(160px,1fr))}
  #dyecontrol-app .topbar{padding:9px 11px;gap:8px 12px}
  #dyecontrol-app .brand{flex:1 1 100%}
  #dyecontrol-app .top-meta{margin-left:0;flex:1 1 100%;gap:6px 8px}
  #dyecontrol-app .pill{padding:4px 9px;font-size:11.5px}
  #dyecontrol-app .btn,#dyecontrol-app .sel,#dyecontrol-app .inp{min-height:42px;font-size:13px}
  #dyecontrol-app .tab{padding:8px 12px;min-height:44px}
  #dyecontrol-app .tool,#dyecontrol-app .card-h{gap:8px}
  #dyecontrol-app .tool .grow{max-width:none;flex:1 1 100%}
  #dyecontrol-app .tool .chips{margin-left:0;width:100%}
  #dyecontrol-app .ecards{grid-template-columns:minmax(0,1fr)}
  #dyecontrol-app .pager{justify-content:space-between}
  #dyecontrol-app .mini{min-height:40px;padding:6px 12px}
}
</style>
