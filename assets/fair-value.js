/* Fair-Value-Rechner (Seite /aktien-hub/<slug>/fair-value/): Daten kommen als window.FVDATA aus tools/fair_value.py */
(function(){
const D=window.FVDATA,root=document.getElementById("fvapp");if(!D||!root)return;
const n=(v,d=2)=>(v+1e-6).toLocaleString("de-DE",{minimumFractionDigits:d,maximumFractionDigits:d});
const dm=s=>{try{const x=new Date(s);return x.toLocaleDateString("de-DE",{day:"2-digit",month:"2-digit"}).replace(/\.$/,"")+"."}catch(e){return ""}};
const C=["#7c3aed","#d97706","#2563eb","#15803d"],GOLD="#b7791f",INK="#14202b";
const kg=Math.round(D.kgv||15);
const M={};
if(D.fcf_ttm!=null){M.fcf={t:"Free Cashflow ÷ Zielrendite",lab:"Zielrendite (Free-Cashflow-Rendite)",min:2,max:10,step:.25,def:5,fan:[7,6,5,4],fl:v=>v+" % Ziel",dec:2,unit:" %",
  bases:[["Letzte vier Quartale",D.fcf_ttm],D.fcf_3!=null&&["Durchschnitt der letzten 3 Jahre",D.fcf_3],D.fcf_5!=null&&["Durchschnitt der letzten 5 Jahre",D.fcf_5]].filter(Boolean),
  fv:(b,y)=>b/(y/100),th:"Free Cashflow je Aktie, Fair Value bei deiner Zielrendite",
  tn:"Free Cashflow je Aktie: Cashflow aus dem laufenden Geschäft minus Investitionen, geteilt durch die Aktienzahl."+(Object.keys(D.jahre).length?" Jahreswerte: "+Object.entries(D.jahre).map(e=>e[0]+": "+n(e[1],0)+" Mio. USD").join(", ")+".":"")}}
if(D.eps!=null){M.kgv={t:"Gewinn × KGV",lab:"Faires KGV",min:5,max:40,step:.5,def:kg,fan:[Math.round(kg*.7),Math.round(kg*.85),kg,Math.round(kg*1.2)],fl:v=>"KGV "+v,dec:1,unit:"",
  bases:[["Gewinn je Aktie, letzte vier Quartale",D.eps],D.eps3!=null&&["Durchschnitt der letzten 3 Jahre",D.eps3]].filter(Boolean),
  fv:(b,y)=>b*y,th:"Gewinn je Aktie, Fair Value bei deinem KGV",
  tn:"Aktuelles KGV: "+n(D.kgv,1)+". Der Gewinn je Aktie bleibt in der Rechnung gleich, der Markt zahlt dafür das gewählte KGV."}}
let mode=D.start,bi=0,y=0,own=null;
root.innerHTML=`<div class="fv-tabs" role="group" aria-label="Rechenweg"></div>
<div class="fv-box"><div class="fv-ctl"><label><span id="fv-l1"></span><input type="range" id="fv-r1"></label>
<label><span>Basis: <b id="fv-lb"></b></span><select id="fv-sel"></select></label>
<label id="fv-wr" hidden><span>Eigener Wert je Aktie: <b id="fv-lv"></b></span><input type="range" id="fv-r2"></label></div></div>
<div class="fv-box"><div class="fv-res"><span class="fv-big" id="fv-fv"></span><span class="fv-v" id="fv-dd"></span><button type="button" class="fv-rs" id="fv-rs">Zurücksetzen</button></div>
<div class="fv-sc"><div id="fv-svg"></div></div><div class="fv-leg" id="fv-leg"></div>
<p class="fv-n">USD je Aktie. Kurs der letzten vier Wochen in US-Dollar umgerechnet, Stand ${D.datum?new Date(D.datum).toLocaleDateString("de-DE"):""}. Eigene Berechnung, kein Kursziel und keine Anlageempfehlung.</p></div>
<div class="fv-box"><b id="fv-th"></b><table><thead><tr><th>Basis</th><th>je Aktie</th><th>Fair Value</th><th>Kurs zum Fair Value</th></tr></thead><tbody id="fv-tb"></tbody></table><p class="fv-n" id="fv-tn"></p></div>`;
const $=id=>document.getElementById(id);
const tabs=root.querySelector(".fv-tabs");
Object.keys(M).forEach(k=>{const b=document.createElement("button");b.type="button";b.textContent=M[k].t;b.dataset.k=k;b.onclick=()=>{mode=k;setup()};tabs.appendChild(b)});
if(Object.keys(M).length<2)tabs.hidden=true;
function urteil(kp,fv){const a=(kp/fv-1)*100;
  if(a>100)return ["Dieses Modell passt hier nicht: Es rechnet ohne Wachstum. Der Abstand zeigt vor allem diese Grenze, nicht allein den Preis. Maßgeblich ist das KGV-Modell.","mid"];
  if(a>10)return [n(a,0)+" % teuer","neg"];if(a<-10)return [n(-a,0)+" % günstig","pos"];return ["fair bewertet","mid"]}
function svg(m,b,y){
  const W=740,H=330,l=10,t=26,bt=44,xs=D.pts.length>1?Math.round(W*.4):120,xe=W-100,P=D.pts,kp=D.kurs,N=P.length;
  const fan=m.fan.map((r,i)=>[r,C[i],m.fv(b,r)]),mine=m.fv(b,y),ex=m.bases.map(x=>m.fv(x[1],y));
  const vs=[...P,...fan.map(a=>a[2]),mine,kp,...ex],lo=Math.min(...vs),hi=Math.max(...vs),pad=(hi-lo)*.08||1,mn=Math.max(0,lo-pad),mx=hi+pad;
  const Y=v=>t+(H-t-bt)*(1-(v-mn)/(mx-mn)),X=i=>l+(xs-l-20)*i/Math.max(1,N-1);
  const tx=(x,yy,a,s,tt)=>`<text x="${x}" y="${yy}" text-anchor="${a}" style="font-size:13px;${s}">${tt}</text>`;
  let g=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Fair Value je Aktie bei verschiedenen Annahmen">`;
  const st=(mx-mn)/4;for(let i=0;i<=4;i++){const v=mn+st*i;g+=`<line x1="${l}" x2="${xe+24}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e8ecef"/>`+tx(W-4,Y(v)+4,"end","font-size:12px",n(v,0))}
  if(N>1){g+=`<polyline fill="none" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round" points="${P.map((p,i)=>X(i).toFixed(1)+","+Y(p).toFixed(1)).join(" ")}"/>`;
    g+=tx(l,H-20,"start","font-size:12px",dm(D.ab))+tx(X(N-1),H-20,"end","font-size:12px",dm(D.datum))}
  fan.forEach(a=>{const yy=Y(a[2]);g+=`<line x1="${xs}" y1="${Y(kp)}" x2="${xe}" y2="${yy}" stroke="${a[1]}" stroke-width="2"/><circle cx="${xe}" cy="${yy}" r="5" fill="${a[1]}"/>`+tx(xe+10,yy+1,"start","font-weight:700;font-size:14px;fill:"+a[1],n(a[2]))+tx(xe+10,yy+14,"start","font-weight:700;font-size:11px;fill:"+a[1],m.fl(a[0]))});
  m.bases.forEach((x,i)=>{if(i===bi&&own===null)return;const yy=Y(ex[i]);g+=`<line x1="${xs}" y1="${Y(kp)}" x2="${xe}" y2="${yy}" stroke="${GOLD}" stroke-width="2" stroke-dasharray="2 4"/><circle cx="${xe}" cy="${yy}" r="4" fill="#fff" stroke="${GOLD}" stroke-width="2"/>`});
  const ym=Y(mine);g+=`<line x1="${xs}" y1="${Y(kp)}" x2="${xe}" y2="${ym}" stroke="${INK}" stroke-width="2.8" stroke-dasharray="8 5"/><circle cx="${xe}" cy="${ym}" r="6.5" fill="#fff" stroke="${INK}" stroke-width="2.8"/>`;
  g+=`<circle cx="${xs}" cy="${Y(kp)}" r="6" fill="${INK}"/>`+tx(xs,Y(kp)+28,"middle","font-weight:700;fill:"+INK,"Heute "+n(kp)+" USD");
  return g+"</svg>"}
function draw(){
  const m=M[mode];let base=own!==null?own:m.bases[bi][1];
  $("fv-l1").innerHTML=m.lab+": <b>"+n(y,m.dec)+m.unit+"</b>";
  $("fv-lb").textContent=own!==null?"eigener Wert":m.bases[bi][0];
  const fv=m.fv(base,y),u=urteil(D.kurs,fv);
  $("fv-fv").textContent="Fair Value "+n(fv)+" USD";const dd=$("fv-dd");dd.textContent="Kurs "+n(D.kurs)+" USD: "+u[0];dd.className="fv-v "+u[1];
  $("fv-lv").textContent=n(base)+" USD";
  $("fv-svg").innerHTML=svg(m,base,y);
  $("fv-leg").innerHTML=`<span><i style="border-color:${INK};border-top-style:dashed"></i>dein Wert</span>`+m.fan.map((r,i)=>`<span><i style="border-color:${C[i]}"></i>${m.fl(r)}</span>`).join("")+(m.bases.length>1?`<span><i style="border-color:${GOLD};border-top-style:dotted"></i>andere Basis bei deinem Wert</span>`:"");
  $("fv-th").textContent=m.th;
  $("fv-tb").innerHTML=m.bases.map(x=>{const v=m.fv(x[1],y),w=urteil(D.kurs,v);return `<tr><td>${x[0]}</td><td>${n(x[1])} USD</td><td><b>${n(v)} USD</b></td><td class="${w[1]}">${w[0]}</td></tr>`}).join("");
  $("fv-tn").textContent=m.tn;
  tabs.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.k===mode))}
function setup(){
  const m=M[mode];y=m.def;bi=0;own=null;
  const r1=$("fv-r1");r1.min=m.min;r1.max=m.max;r1.step=m.step;r1.value=y;
  $("fv-sel").innerHTML=m.bases.map((x,i)=>`<option value="${i}">${x[0]} (${n(x[1])} USD)</option>`).join("")+`<option value="own">Eigener Wert …</option>`;$("fv-sel").value="0";
  const b=m.bases[0][1],r2=$("fv-r2");r2.min=(b*.4).toFixed(2);r2.max=(b*1.6).toFixed(2);r2.step="any";r2.value=b;$("fv-wr").hidden=true;draw()}
$("fv-r1").oninput=e=>{y=+e.target.value;draw()};
$("fv-sel").onchange=e=>{if(e.target.value==="own"){own=+$("fv-r2").value;$("fv-wr").hidden=false}else{own=null;bi=+e.target.value;$("fv-wr").hidden=true}draw()};
$("fv-r2").oninput=e=>{own=+e.target.value;draw()};
$("fv-rs").onclick=setup;
setup();
/* Alle Modelle des Aktien-Hubs im Vergleich zum Kurs */
if(D.modelle&&D.modelle.length>1&&D.mitte!=null){
  const Mo=D.modelle,kp=D.kurs,mid=D.mitte,nn=Mo.length,W=740,rh=42,tp=40,bb=44,l=176,r=64,H=tp+nn*rh+bb,mx=Math.max(...Mo.map(m=>m[1]),kp,mid)*1.1,X=v=>l+(W-l-r)*v/mx;
  const tx=(x,yy,a,s,tt)=>`<text x="${x}" y="${yy}" text-anchor="${a}" style="font-size:13px;${s}">${tt}</text>`;
  let g=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Modellwerte je Aktie im Vergleich zum Kurs">`;
  Mo.forEach((m,i)=>{const yy=tp+i*rh,w=Math.max(2,X(m[1])-l);g+=tx(l-10,yy+rh/2+5,"end","fill:"+INK,m[0])+`<rect x="${l}" y="${yy+7}" width="${w}" height="${rh-14}" rx="2" fill="${m[1]>=kp?"#15803d":"#c2552e"}" opacity=".9"/>`+tx(l+w-8,yy+rh/2+5,"end","font-weight:700;fill:#fff",n(m[1]))});
  const xk=X(kp),xm=X(mid),ye=tp+nn*rh+6,kr=xk>xm;
  g+=`<line x1="${l}" y1="${tp-6}" x2="${l}" y2="${ye-6}" stroke="#aab4bd"/><line x1="${xm}" y1="${tp-6}" x2="${xm}" y2="${ye}" stroke="#e0a21b" stroke-width="2.5" stroke-dasharray="6 4"/><line x1="${xk}" y1="${tp-14}" x2="${xk}" y2="${ye-6}" stroke="${INK}" stroke-width="2.5"/>`
   +tx(kr?xk+5:xk-5,tp-20,kr?"start":"end","font-weight:700;fill:"+INK,"Kurs "+n(kp))+tx(kr?xm-5:xm+5,ye+18,kr?"end":"start","font-weight:700;fill:"+GOLD,"Mitte "+n(mid))+"</svg>";
  const ab=v=>{const a=(kp/v-1)*100;return a>100?"Modell passt hier nicht (ohne Wachstum), siehe KGV-Modell":a>10?n(a,0)+" % teuer":a<-10?n(-a,0)+" % günstig":"fair bewertet"};
  const box=document.createElement("div");box.className="fv-box";
  box.innerHTML=`<b>Alle Modelle im Vergleich</b><p class="fv-n" style="margin:6px 0 8px">Der Aktien-Hub rechnet mehrere einfache Modelle. Jedes Modell sieht das Unternehmen aus einem anderen Blickwinkel, zusammen ergeben sie ein Bild. Die Mitte (Median) liegt bei <b>${n(mid)} USD</b>, der Kurs steht ${(kp/mid-1)*100>=0?n((kp/mid-1)*100,0)+" % darüber":n(-(kp/mid-1)*100,0)+" % darunter"}.</p><div class="fv-sc">${g}</div>
  <table><thead><tr><th>Modell</th><th>Wert je Aktie</th><th>Kurs zum Wert</th></tr></thead><tbody>${Mo.map(m=>`<tr><td>${m[0]}</td><td><b>${n(m[1])} USD</b></td><td>${ab(m[1])}</td></tr>`).join("")}<tr><td><b>Mitte der Modelle (Median)</b></td><td><b>${n(mid)} USD</b></td><td>${ab(mid)}</td></tr></tbody></table>
  <p class="fv-n">Annahmen: ${Mo.map(m=>"<b>"+m[0]+"</b>: "+m[2]).join(". ")}.</p>
  <p class="fv-n">Nicht jedes Modell passt zu jedem Geschäft. Die Graham-Zahl und die Dividenden-Diskontierung fallen zum Beispiel bei Firmen mit wenig Eigenkapital, hohen Aktienrückkäufen und niedriger Ausschüttung streng aus. Einfache Rechenmodelle, kein Kursziel und keine Anlageempfehlung.</p>`;
  root.appendChild(box)}
})();
