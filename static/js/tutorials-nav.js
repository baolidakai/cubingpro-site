/* Cubing Pro Tutorials navigation: one button, every page.
   Pick a puzzle by icon, then a tab. Replaces the old menu/drawer/sidebar.
   Language follows the global site language (localStorage cubingpro-lang). */
(function(){
"use strict";
if (window.__cpTutNav) return; window.__cpTutNav = true;
function cube(n,c){let s='',g=64/n;for(let y=0;y<n;y++)for(let x=0;x<n;x++)s+=`<rect x="${x*g+1}" y="${y*g+1}" width="${g-2}" height="${g-2}" rx="3" fill="${c}"/>`;return `<svg viewBox="0 0 64 64">${s}</svg>`}
const ICONS={
 c333:cube(3,'#22c55e'),c222:cube(2,'#ef4444'),c444:cube(4,'#3b82f6'),big:cube(5,'#f59e0b'),
 oh:`<svg viewBox="0 0 64 64">${cube(3,'#a855f7').slice(20,-6)}<text x="44" y="60" font-size="20">✋</text></svg>`,
 bld:`<svg viewBox="0 0 64 64">${cube(3,'#374151').slice(20,-6)}<rect x="6" y="24" width="52" height="14" rx="7" fill="#111"/><text x="24" y="36" font-size="13" fill="#fff">••</text></svg>`,
 fmc:`<svg viewBox="0 0 64 64"><rect x="10" y="6" width="44" height="52" rx="6" fill="#fff" stroke="#111" stroke-width="3"/><path d="M18 22h28M18 34h28M18 46h18" stroke="#111" stroke-width="4" stroke-linecap="round"/></svg>`,
 sq1:`<svg viewBox="0 0 64 64"><polygon points="32,4 58,18 58,46 32,60 6,46 6,18" fill="#facc15" stroke="#111" stroke-width="2"/><path d="M32 4v56M6 18l52 28M58 18L6 46" stroke="#111" stroke-width="2"/></svg>`,
 clock:`<svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="27" fill="#fff" stroke="#111" stroke-width="4"/><path d="M32 32V16M32 32l11 7" stroke="#111" stroke-width="4" stroke-linecap="round"/><circle cx="18" cy="18" r="4" fill="#ef4444"/><circle cx="46" cy="18" r="4" fill="#ddd"/><circle cx="18" cy="46" r="4" fill="#ddd"/><circle cx="46" cy="46" r="4" fill="#ef4444"/></svg>`,
 pyra:`<svg viewBox="0 0 64 64"><polygon points="32,5 60,56 4,56" fill="#22c55e" stroke="#111" stroke-width="2"/><path d="M32 5L18 56M32 5l14 51M12 39h40" stroke="#fff" stroke-width="3"/></svg>`,
 skewb:`<svg viewBox="0 0 64 64"><rect x="10" y="10" width="44" height="44" rx="5" fill="#3b82f6" stroke="#111" stroke-width="2"/><path d="M10 10l44 44M54 10L10 54" stroke="#fff" stroke-width="3"/><rect x="24" y="24" width="16" height="16" fill="#facc15" transform="rotate(45 32 32)"/></svg>`,
 fto:`<svg viewBox="0 0 64 64"><polygon points="32,3 61,32 32,61 3,32" fill="#fff" stroke="#111" stroke-width="2"/><polygon points="32,3 61,32 32,32" fill="#22c55e"/><polygon points="61,32 32,61 32,32" fill="#3b82f6"/><polygon points="32,61 3,32 32,32" fill="#facc15"/><polygon points="3,32 32,3 32,32" fill="#ef4444"/></svg>`,
 trainer:`<svg viewBox="0 0 64 64"><circle cx="32" cy="36" r="24" fill="#fff" stroke="#111" stroke-width="4"/><path d="M32 36V22M32 36l9 6M24 6h16" stroke="#111" stroke-width="4" stroke-linecap="round"/></svg>`,
 prog:`<svg viewBox="0 0 64 64"><path d="M8 54L24 36l12 8L52 14" fill="none" stroke="#22c55e" stroke-width="6" stroke-linecap="round"/><path d="M40 12h14v14" fill="none" stroke="#22c55e" stroke-width="6" stroke-linecap="round"/></svg>`};

const EVENTS=[
["c333","3x3x3 Cube","三阶魔方","CFOP · Roux · OH","CFOP · Roux · 单手",[
 ["Beginner","新手",[["Learn the 3x3","Solve your first cube","/3x3x3/beginner"],["2-Look OLL & PLL","Cheat sheet","/3x3x3/2look"],["Roadmap","Beginner to ZBLL","/3x3x3/roadmap"]]],
 ["CFOP","CFOP",[["CFOP Basics","","/3x3x3/cfop_basics"],["Cross","","/3x3x3/cross"],["F2L Algorithms","","/3x3x3/f2l"],["OLL Algorithms","","/3x3x3/oll"],["PLL Algorithms","","/3x3x3/pll"],["COLL","","/3x3x3/coll"],["VHLS","","/3x3x3/vhls"]]],
 ["Roux","Roux",[["Roux Method","","/3x3x3/roux"],["Second Block (SB)","","/3x3x3/roux_sb"],["EOLR","","/3x3x3/eolr"],["CLL vs CMLL","","/3x3x3/cll_vs_cmll"]]],
 ["One-Handed","单手",[["OH CMLL","","/3x3x3/oh_cmll"],["OH PLL","","/3x3x3/oh_pll"]]]]],
["c222","2x2x2 Cube","二阶魔方","Ortega · EG","Ortega · EG",[
 ["Beginner","新手",[["Learn the 2x2","Ortega","/2x2x2/beginner"]]],
 ["EG","EG",[["EG Introduction","","/2x2x2/eg_intro"],["EG Algorithms","","/2x2x2/eg_alg"],["EG Trainer","","/2x2x2/eg_trainer"]]]]],
["c444","4x4x4 Cube","四阶魔方","Reduction","降阶法",[
 ["Beginner","新手",[["Learn the 4x4","Reduction","/4x4x4/beginner"]]]]],
["big","Big Cubes","高阶","5x5 · 6x6 · 7x7","五阶 · 六阶 · 七阶",[
 ["Methods","方法",[["Yau Method","","/big_cube/yau"],["6x6 Last Two Centers","L2C","/big_cube/l2c_6x6"]]]]],
["bld","Blindfolded","盲拧","3BLD · 4BLD · 5BLD","三盲 · 四盲 · 五盲",[
 ["3BLD","三盲",[["Progression","","/3bld/progression.html"],["Memorization","","/3bld/memo"],["M2 / Old Pochmann","","/3bld/m2op"],["Orozco","","/3bld/orozco"],["Execution Trainer","","/3bld/exec_trainer"]]],
 ["4BLD / 5BLD","四盲 / 五盲",[["4BLD U2 / r2","","/4bld/u2r2"],["5BLD U2 / r2","","/5bld/u2r2"],["5BLD Trainer","","/5bld/trainer"]]]]],
["fmc","Fewest Moves","最少步还原","FMC · DR · HTR","FMC · DR · HTR",[
 ["Learn","教程",[["FMC Theory","","/fmc/theory"],["DR Guide","","/fmc/dr"],["Reconstructions","","/fmc/recon"]]],
 ["Trainer","训练器",[["DR / HTR Trainer","","/fmc/dr_htr_trainer"]]]]],
["sq1","Square-1","Square-1","CSP · EP · OBL","CSP · EP · OBL",[
 ["Beginner","新手",[["Beginner Tutorial","","/sq1/beginner"],["Advanced Tutorial","","/sq1/advanced"],["Cube Shape","","/sq1/cube_shape"]]],
 ["CSP","CSP",[["CSP","Cube Shape Parity","/sq1/csp"],["CSP Trainer","","/trainers/csp-trainer/"],["CSP Quiz","","/trainers/#csp"]]],
 ["Algorithms","公式",[["EO","","/sq1/eo"],["EP Algorithms","","/sq1/ep"],["EP (Sarah)","","/sq1/ep_sarah"],["OBL Algorithms","","/sq1/obl"],["Square-1 Trainer","","/sq1/trainer"]]]]],
["clock","Clock","魔表","7-Simul","7-Simul",[
 ["7-Simul","7-Simul",[["Introduction","","/clock/7simul_intro"],["Simplified","","/clock/7simul_simplified"]]],
 ["7-Simul Flip","7-Simul Flip",[["Flip Introduction","","/clock/7simul_flip_intro"],["2-Letter","","/clock/7simul_flip_2letter"],["Improved","","/clock/7simul_flip_improved"],["Why Tommy Is Optimal","","/clock/7simul_flip_theory"],["Flip Tool","","/clock/7simul_flip_tool"]]]]],
["pyra","Pyraminx","金字塔魔方","Corner First · V-First","先角 · V-First",[
 ["Methods","方法",[["Corner First","","/pyraminx/corner_first_intro"],["Corner First Algorithms","","/pyraminx/corner_first_alg"],["V-First Algorithms","","/pyraminx/v_first_alg"]]]]],
["skewb","Skewb","斜转魔方","Sarah's Method","Sarah 方法",[
 ["Sarah","Sarah",[["Beginner","","/skewb/sarah_beginner"],["Intermediate","","/skewb/sarah_intermediate"],["Advanced","","/skewb/sarah_advanced"]]]]],
["fto","FTO","面转八面体","Bencisco · 1L3T","Bencisco · 1L3T",[
 ["Learn","教程",[["Bencisco Tutorial","","/fto/tutorial/"],["Notation","","/fto/notation"],["Hardware","","/fto/hardware"]]],
 ["Algorithms","公式",[["FTO Algorithms","PF / TCP / 1L3T","/fto/algorithms"]]],
 ["Rankings","排名",[["FTO Live Rankings","WR · NR · Top 100","/fto/live/"]]],
 ["Trainer","训练器",[["TCP Trainer","","/trainers/#tcp"],["1L3T Trainer","","/trainers/#l3t"],["1L3T X Trainer","","/fto/1l3t-x-trainer/"]]]]],
["trainer","Trainers","训练器","CSP · TCP · 1L3T","CSP · TCP · 1L3T",[
 ["All","全部",[["All Trainers","","/trainers/"],["SQ-1 CSP Trainer","","/trainers/csp-trainer/"],["FTO TCP Trainer","","/trainers/#tcp"],["FTO 1L3T Trainer","","/trainers/#l3t"]]]]],
["prog","Progression","进阶建议","What to learn next","下一步学什么",[
 ["Advisor","建议",[["Progression Advisor","","/progression/"],["Competition Visualization","","/comp_visualization"],["Contact","2009deng01@gmail.com","/contact"]]]]]];

var UI = {
 en:{tutorials:"Tutorials",pick:"Pick a puzzle",all:"All puzzles",close:"Close"},
 zh:{tutorials:"教程",pick:"选择项目",all:"全部项目",close:"关闭"},
 ja:{tutorials:"チュートリアル",pick:"パズルを選ぶ",all:"すべてのパズル",close:"閉じる"},
 de:{tutorials:"Tutorials",pick:"Puzzle wählen",all:"Alle Puzzles",close:"Schließen"},
 fr:{tutorials:"Tutoriels",pick:"Choisir un puzzle",all:"Tous les puzzles",close:"Fermer"},
 it:{tutorials:"Tutorial",pick:"Scegli un puzzle",all:"Tutti i puzzle",close:"Chiudi"},
 ko:{tutorials:"튜토리얼",pick:"퍼즐 선택",all:"모든 퍼즐",close:"닫기"}};
var NAMES = { /* event id -> [ja,de,fr,it,ko]; en/zh live in EVENTS */
 c333:["3x3x3キューブ","3x3x3 Würfel","Cube 3x3x3","Cubo 3x3x3","3x3x3 큐브"],
 c222:["2x2x2キューブ","2x2x2 Würfel","Cube 2x2x2","Cubo 2x2x2","2x2x2 큐브"],
 c444:["4x4x4キューブ","4x4x4 Würfel","Cube 4x4x4","Cubo 4x4x4","4x4x4 큐브"],
 big:["ビッグキューブ","Big Cubes","Big Cubes","Big Cubes","빅큐브"],
 bld:["目隠し","Blindfolded","Blindfolded","Blindfolded","블라인드"],
 fmc:["最少手数","Fewest Moves","Fewest Moves","Fewest Moves","최소 회전"],
 sq1:["Square-1","Square-1","Square-1","Square-1","Square-1"],
 clock:["クロック","Clock","Clock","Clock","클락"],
 pyra:["ピラミンクス","Pyraminx","Pyraminx","Pyraminx","피라밍크스"],
 skewb:["スキューブ","Skewb","Skewb","Skewb","스큐브"],
 fto:["FTO","FTO","FTO","FTO","FTO"],
 trainer:["トレーナー","Trainer","Entraîneurs","Trainer","트레이너"],
 prog:["上達ガイド","Progression","Progression","Progressione","실력 향상"]};
function lang(){
  var v=""; try{ v=localStorage.getItem("cubingpro-lang")||""; }catch(e){}
  if(!v){ try{ var tz=Intl.DateTimeFormat().resolvedOptions().timeZone||"";
    v=/Asia\/(Shanghai|Chongqing|Harbin|Urumqi|Kashgar|Taipei|Hong_Kong|Macau)/.test(tz)||tz==="PRC"?"zh":"en"; }catch(e){ v="en"; } }
  v=String(v).toLowerCase();
  if(v.indexOf("zh")===0) return "zh";
  return UI[v] ? v : "en";
}
function evName(e){
  var l=lang();
  if(l==="zh") return e[2];
  if(l==="en") return e[1];
  var i=["ja","de","fr","it","ko"].indexOf(l);
  return (NAMES[e[0]] && NAMES[e[0]][i]) || e[1];
}
function evSub(e){ return lang()==="zh" ? e[4] : e[3]; }
function tabName(t){ return lang()==="zh" ? t[1] : t[0]; }

var css = document.createElement("style");
css.textContent =
"#nav-toggle,#site-nav,#cp-menu-btn,#cp-drawer{display:none!important}" +
"#cp-tut-btn{border:0;background:#111;color:#fff;border-radius:999px;padding:9px 16px;" +
"font-size:15px;font-weight:700;cursor:pointer;font-family:inherit;touch-action:manipulation;flex:none}" +
"#cp-tut-ov{position:fixed;inset:0;z-index:200;background:#fff;color:#111;overflow:auto;display:none;" +
"font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif}" +
"#cp-tut-ov.open{display:block}" +
".cp-tut-head{position:sticky;top:0;background:#fff;border-bottom:1px solid #eee;display:flex;align-items:center;gap:12px;padding:12px 16px;z-index:2}" +
".cp-tut-head h1{font-size:20px;margin:0}" +
".cp-tut-x{margin-left:auto;border:0;background:#f1f3f5;width:40px;height:40px;border-radius:50%;font-size:20px;cursor:pointer;touch-action:manipulation}" +
".cp-tut-wrap{max-width:980px;margin:0 auto;padding:18px 16px 50px}" +
".cp-tut-sec{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:#888;margin:6px 0 10px;font-weight:700}" +
".cp-tut-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:12px}" +
".cp-tut-card{border:1px solid #e5e7eb;background:#fff;border-radius:16px;padding:18px 8px 14px;text-align:center;cursor:pointer;font-family:inherit;touch-action:manipulation}" +
".cp-tut-card:hover{border-color:#111}.cp-tut-card svg{width:64px;height:64px}" +
".cp-tut-card b{display:block;margin-top:8px;font-size:16px;color:#111}" +
".cp-tut-card span{display:block;color:#777;font-size:13px;margin-top:2px}" +
".cp-tut-back{border:0;background:none;font-size:16px;cursor:pointer;padding:6px 0;font-weight:600;font-family:inherit;touch-action:manipulation}" +
".cp-tut-evhead{display:flex;align-items:center;gap:14px;margin:8px 0 4px}" +
".cp-tut-evhead svg{width:56px;height:56px}.cp-tut-evhead h1{margin:0;font-size:28px}" +
".cp-tut-evhead p{margin:2px 0;color:#777}" +
".cp-tut-tabs{display:flex;gap:8px;overflow-x:auto;padding:14px 0 10px;scrollbar-width:none}" +
".cp-tut-tabs::-webkit-scrollbar{display:none}" +
".cp-tut-tab{flex:none;border:1px solid #ddd;background:#fff;border-radius:999px;padding:8px 15px;font-size:15px;cursor:pointer;font-weight:600;font-family:inherit;touch-action:manipulation}" +
".cp-tut-tab.on{background:#111;color:#fff;border-color:#111}" +
".cp-tut-rows{background:#fff;border:1px solid #e5e7eb;border-radius:16px;overflow:hidden}" +
".cp-tut-row{display:flex;align-items:center;gap:10px;padding:16px;text-decoration:none;color:#111;border-bottom:1px solid #f0f0f0}" +
".cp-tut-row:last-child{border:0}.cp-tut-row b{font-size:16px}.cp-tut-row span{color:#777;font-size:14px}" +
".cp-tut-row i{margin-left:auto;font-style:normal;color:#bbb;font-size:20px}" +
".cp-tut-row.here{background:#eef4ff}" +
"@media(max-width:520px){.cp-tut-grid{grid-template-columns:repeat(3,1fr);gap:10px}.cp-tut-card svg{width:52px;height:52px}" +
"#cp-tut-btn{padding:8px 12px;font-size:14px}}";
document.head.appendChild(css);

var cur=null, curTab=0, ov=null, picker=null, evPage=null, titleEl=null, btn=null;
function normPath(p){ return p.replace(/index\.html$/,"").replace(/\/+$/,"") || "/"; }
function hereEvent(){
  var here = normPath(location.pathname);
  for(var i=0;i<EVENTS.length;i++){
    var tabs=EVENTS[i][5];
    for(var j=0;j<tabs.length;j++){
      var rows=tabs[j][2];
      for(var k=0;k<rows.length;k++){
        var u=rows[k][2], hash=u.indexOf("#")>=0?u.slice(u.indexOf("#")):"";
        if(normPath(u.split("#")[0])===here && (!hash || hash===location.hash)) return {ev:i,tab:j};
      }
    }
  }
  return null;
}
function renderPicker(){
  picker.innerHTML = '<div class="cp-tut-sec">'+UI[lang()].pick+'</div><div class="cp-tut-grid">' +
    EVENTS.map(function(e,i){
      return '<button class="cp-tut-card" data-ev="'+i+'">'+ICONS[e[0]]+"<b>"+evName(e)+"</b><span>"+evSub(e)+"</span></button>";
    }).join("") + "</div>";
  Array.prototype.forEach.call(picker.querySelectorAll("[data-ev]"),function(b){
    b.addEventListener("click",function(){ openEvent(+b.getAttribute("data-ev"),0); });
  });
}
function renderTabs(){
  var here = normPath(location.pathname);
  evPage.querySelector(".cp-tut-tabs").innerHTML = cur[5].map(function(t,i){
    return '<button class="cp-tut-tab'+(i===curTab?" on":"")+'" data-tab="'+i+'">'+tabName(t)+"</button>";
  }).join("");
  evPage.querySelector(".cp-tut-rows").innerHTML = cur[5][curTab][2].map(function(r){
    var isHere = normPath(r[2].split("#")[0])===here;
    return '<a class="cp-tut-row'+(isHere?" here":"")+'" href="'+r[2]+'"><b>'+r[0]+"</b><span>"+r[1]+"</span><i>›</i></a>";
  }).join("");
  Array.prototype.forEach.call(evPage.querySelectorAll("[data-tab]"),function(b){
    b.addEventListener("click",function(){ curTab=+b.getAttribute("data-tab"); renderTabs(); });
  });
}
function openEvent(i,tab){
  cur=EVENTS[i]; curTab=tab||0;
  picker.style.display="none"; evPage.style.display="block";
  evPage.querySelector(".cp-tut-evicon").innerHTML=ICONS[cur[0]];
  evPage.querySelector(".cp-tut-evname").textContent=evName(cur);
  evPage.querySelector(".cp-tut-evsub").textContent=evSub(cur);
  evPage.querySelector(".cp-tut-back span").textContent=UI[lang()].all;
  titleEl.textContent=evName(cur);
  renderTabs(); ov.scrollTop=0;
}
function showPicker(){
  cur=null; evPage.style.display="none"; picker.style.display="block";
  titleEl.textContent=UI[lang()].tutorials; renderPicker(); ov.scrollTop=0;
}
function build(){
  ov=document.createElement("div"); ov.id="cp-tut-ov"; ov.setAttribute("role","dialog");
  ov.setAttribute("aria-label",UI[lang()].tutorials);
  ov.innerHTML='<div class="cp-tut-head"><h1></h1><button class="cp-tut-x" aria-label="'+UI[lang()].close+'">×</button></div>' +
    '<div class="cp-tut-wrap"><div class="cp-tut-picker"></div>' +
    '<div class="cp-tut-ev" style="display:none"><button class="cp-tut-back">‹ <span></span></button>' +
    '<div class="cp-tut-evhead"><div class="cp-tut-evicon"></div><div><h1 class="cp-tut-evname"></h1><p class="cp-tut-evsub"></p></div></div>' +
    '<div class="cp-tut-tabs"></div><div class="cp-tut-rows"></div></div></div>';
  document.body.appendChild(ov);
  titleEl=ov.querySelector(".cp-tut-head h1");
  picker=ov.querySelector(".cp-tut-picker");
  evPage=ov.querySelector(".cp-tut-ev");
  ov.querySelector(".cp-tut-x").addEventListener("click",close);
  evPage.querySelector(".cp-tut-back").addEventListener("click",showPicker);
}
function open(){
  if(!ov) build();
  ov.classList.add("open");
  document.body.style.overflow="hidden";
  showPicker();
  var hit=hereEvent();
  if(hit){ var c=picker.querySelectorAll(".cp-tut-card")[hit.ev];
    if(c) c.style.borderColor="#111"; }
}
function close(){
  if(ov) ov.classList.remove("open");
  document.body.style.overflow="";
}
function placeButton(){
  if(document.getElementById("cp-tut-btn")) return;
  btn=document.createElement("button"); btn.id="cp-tut-btn"; btn.type="button";
  btn.innerHTML="📖 <span></span>";
  btn.querySelector("span").textContent=UI[lang()].tutorials;
  btn.addEventListener("click",open);
  var header=document.querySelector("header.site-header, #cp-top-banner, header.topbar, .topbar, body > header, body > nav");
  if(header){ header.insertBefore(btn,header.firstChild); }
  else{
    var banner=document.createElement("div"); banner.id="cp-top-banner";
    banner.setAttribute("style","position:sticky;top:0;z-index:120;display:flex;align-items:center;gap:.8em;padding:.55em 1.2em;background:#fff;border-bottom:1px solid #e9ecef;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif");
    var title=document.createElement("a"); title.href="/"; title.textContent="Cubing Pro";
    title.setAttribute("style","font-weight:800;font-size:17px;color:#111;text-decoration:none");
    banner.appendChild(btn); banner.appendChild(title);
    document.body.insertBefore(banner,document.body.firstChild);
  }
}
function refreshLang(){
  if(btn) btn.querySelector("span").textContent=UI[lang()].tutorials;
  if(ov && ov.classList.contains("open")){
    if(cur) openEvent(EVENTS.indexOf(cur),curTab); else showPicker();
  }
}
document.addEventListener("cubingpro:lang",refreshLang);
document.addEventListener("keydown",function(e){
  if(e.key==="Escape") close();
});
if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",placeButton);
else placeButton();
})();
