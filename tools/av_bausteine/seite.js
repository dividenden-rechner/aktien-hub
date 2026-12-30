(function(){
"use strict";
var $=function(i){return document.getElementById(i)},all=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var art=document.querySelector("article.wide"),L=JSON.parse($("av-liste").textContent),E=JSON.parse($("etf-data").textContent);
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function norm(s){return(s||"").toLowerCase().replace(/[^a-z0-9]/g,"")}
function lg(name,d){var s=el("span","av-lg",name.charAt(0));s.setAttribute("aria-hidden","true");if(d){var i=el("img");i.alt="";i.onload=function(){i.style.opacity=1};i.onerror=function(){i.remove()};i.src="https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url=https://"+d+"&size=64";s.appendChild(i)}return s}
/* Kopfhöhe für die klebende Navigation */
function hh(){var h=$("hub-global-header");art.style.setProperty("--hh",(h&&getComputedStyle(h).position==="sticky"?h.offsetHeight:0)+"px")}
hh();addEventListener("resize",hh);
/* Anker öffnen: Kapitel und Zeilen, die zugeklappt sind */
function oeffne(id){var z=id&&$(id);if(!z)return;for(var p=z;p;p=p.parentElement)if(p.tagName==="DETAILS")p.open=true;if(z.classList.contains("av-x")){zu=false;liste()}z.hidden=false;
z.scrollIntoView({block:"start"})}
addEventListener("hashchange",function(){oeffne(decodeURIComponent(location.hash.slice(1)))});
document.addEventListener("click",function(e){var a=e.target.closest('a[href^="#"]');if(a&&a.hash===location.hash)oeffne(a.hash.slice(1))});
/* Navigation: aktueller Abschnitt */
var nav=all(".av-nav a"),ziele=nav.map(function(a){return $(a.hash.slice(1))});
function akt(){var y=innerHeight*.35,k=0;ziele.forEach(function(z,i){if(z&&z.getBoundingClientRect().top<y)k=i});nav.forEach(function(a,i){if((a.getAttribute("aria-current")==="true")!==(i===k)){a.setAttribute("aria-current",i===k?"true":"false");if(i===k){var n=a.parentElement;n.scrollLeft=a.offsetLeft-n.offsetLeft-60}}})}
var t=0;addEventListener("scroll",function(){if(!t)t=requestAnimationFrame(function(){t=0;akt()})},{passive:true});akt();
/* 1. Anbieterliste */
var box=$("avl"),fa=$("av-f-art"),so=$("av-sort"),mb=$("av-mehr"),zu=true,N=8;
function wert(r,s){if(s==="n")return r.dataset.n.toLowerCase();var v=r.dataset[s];return v===""?1e9:parseFloat(v)}
function liste(){var s=so.value,a=fa.value,n=0,rows=all(".av-row",box);
rows.sort(function(x,y){var p=wert(x,s),q=wert(y,s);return p<q?-1:p>q?1:x.dataset.n.localeCompare(y.dataset.n)});
rows.forEach(function(r){var ok=!a||r.dataset.art===a;r.hidden=!ok;if(ok)n++;r.classList.toggle("av-x",ok&&zu&&n>N);if(ok&&zu&&n>N&&!r.open)r.hidden=true;box.appendChild(r)});
$("av-count").textContent=n+" von "+rows.length+" Depotmodellen";mb.hidden=n<=N;mb.setAttribute("aria-expanded",String(!zu));mb.textContent=zu?"Alle "+n+" anzeigen":"Weniger anzeigen"}
fa.addEventListener("change",function(){zu=true;liste()});so.addEventListener("change",liste);
mb.addEventListener("click",function(){zu=!zu;liste();if(zu)$("anbieter-bereich").scrollIntoView({block:"start"})});liste();
/* Übergabe an den Rechner */
function setze(id,v){var s=$(id);if(!s)return;s.value=String(v);s.dispatchEvent(new Event("change",{bubbles:true}))}
document.addEventListener("click",function(e){var b=e.target.closest("[data-calc]");if(!b)return;var p=b.dataset.calc.split(",");
if(b.dataset.als==="b")setze("av-prov2",p[0]);else{setze("av-prov",p[0]);if(p[1])setze("av-prov2",p[1])}
$("t-altersvorsorgedepot").scrollIntoView({block:"start"})});
/* 2. ETF-Suche: Treffer nach Anbieter */
var q=$("etf-q"),out=$("etf-treffer"),info=$("etf-info"),em=$("etf-mehr"),chips=all(".etf-chip"),aktiv="All-World",emZu=true;
function passt(z,s){var u=s.trim().toUpperCase().replace(/\s/g,""),n=norm(s);if(!n)return true;return(u.length>=4&&((z.i||"").indexOf(u)>=0||(z.w||"").indexOf(u)>=0))||z.k.indexOf(n)>=0}
function etf(){var s=q.value.trim(),al=!s&&aktiv?E.stichworte[aktiv]:null,g={},nam=[];
E.zeilen.forEach(function(z){if(s?!passt(z,s):al&&!al.some(function(b){return z.k.indexOf(b)>=0}))return;if(!g[z.a]){g[z.a]=[];nam.push(z.a)}g[z.a].push(z)});
nam.sort(function(a,b){return a.localeCompare(b)});out.textContent="";
info.textContent=nam.length?nam.length+(nam.length===1?" Anbieter führt ":" Anbieter führen ")+(s?"„"+s+"“":aktiv||"ETFs"):"Kein Anbieter mit veröffentlichter ETF-Liste führt „"+s+"“. Versuche den Indexnamen oder die ISIN.";
nam.forEach(function(name,i){var zs=g[name],d=el("details","av-row"),su=el("summary"),w=el("span","av-wer");
w.appendChild(el("b","",name));w.appendChild(el("small","",zs.length===1?zs[0].n:zs[0].n+" und "+(zs.length-1)+(zs.length===2?" weiterer":" weitere")));
su.appendChild(lg(name,zs[0].d));su.appendChild(w);su.appendChild(el("span"));d.appendChild(su);
var dt=el("div","av-det"),ul=el("ul");zs.forEach(function(z){var li=el("li","",z.n);li.appendChild(el("small","",[z.t||"Depotmodell nicht angegeben",[z.i,z.w].filter(Boolean).join(" / ")].filter(Boolean).join(" · ")));if(z.m)li.appendChild(el("small","",z.m));
if(z.q){var l=el("a","","Quelle");l.href=z.q;l.target="_blank";l.rel="noopener nofollow";l.style.cssText="display:inline-flex;align-items:center;min-height:44px;font-size:13px";li.appendChild(l)}ul.appendChild(li)});dt.appendChild(ul);
var r=L.filter(function(x){return x.n===name})[0];if(r){var ak=el("div","av-akt"),b=el("a","av-btn","Kosten von "+name);b.href="#a-"+r.id;ak.appendChild(b);dt.appendChild(ak)}
d.appendChild(dt);if(emZu&&i>=6)d.hidden=true;out.appendChild(d)});
em.hidden=nam.length<=6;em.textContent=emZu?"Alle "+nam.length+" Anbieter anzeigen":"Weniger anzeigen"}
em.addEventListener("click",function(){emZu=!emZu;etf()});
function chip(k){aktiv=k;chips.forEach(function(c){c.setAttribute("aria-pressed",String(c.dataset.stichwort===k))})}
q.addEventListener("input",function(){emZu=true;chip(q.value.trim()?null:"All-World");etf()});
chips.forEach(function(c){c.addEventListener("click",function(){q.value="";emZu=true;chip(c.dataset.stichwort);etf()})});chip("All-World");etf();
/* 3. Depot-Finder */
var ff=$("av-finder"),fo=$("av-fin-liste"),ft=$("av-fin-out"),fb=$("av-fin-akt");
var T={standard:"Standarddepot: Der Anbieter gibt zwei Fonds vor und schichtet vor der Rente um. Die Kosten sind gesetzlich auf 1,0 % gedeckelt.",gesteuert:"Gesteuertes Depot: Du wählst ein Risikoprofil, der Anbieter setzt es um. Einen Kostendeckel gibt es nicht.",frei:"Freies Depot: Du wählst ETFs und Fonds selbst. Die Kosten hängen von deiner Auswahl ab, einen Kostendeckel gibt es nicht.",beratung:"Mit Beratung: Ein Berater begleitet die Auswahl. Das kostet mehr als ein reines Onlinedepot."};
function find(){var a=(ff.querySelector("input[name=fa]:checked")||{}).value,k=(ff.querySelector("input[name=fk]:checked")||{}).value,ix=$("av-fin-index").value,al=ix?E.stichworte[ix]:null;
var r=L.filter(function(x){return x.art===a&&(k!=="start"||x.ks===0||a!=="standard"&&a!=="gesteuert")&&(!al||x.e.some(function(n){return al.some(function(b){return n.indexOf(b)>=0})}))});
r.sort(function(x,y){return(x.kd==null?1e9:x.kd)-(y.kd==null?1e9:y.kd)||x.n.localeCompare(y.n)});
fo.textContent="";ft.textContent=T[a]+" "+(r.length?(r.length===1?"Ein Modell passt":r.length+" Modelle passen")+" zu deinen Antworten"+(r.some(function(x){return x.kd!=null})?", sortiert nach den Kosten im 10. Jahr.":", alphabetisch sortiert."):"Zu dieser Kombination gibt es noch kein Modell mit veröffentlichten Angaben. Ändere den Index oder die Kostenfrage.");
r.slice(0,5).forEach(function(x){var d=el("details","av-row"),su=el("summary"),w=el("span","av-wer"),c=el("span","av-k"+(x.kd==null?" offen":""));w.appendChild(el("b","",x.n));w.appendChild(el("small","",x.p+(x.pr?"":" · nur Presse")));c.appendChild(el("b","",x.kt));if(x.st)c.appendChild(el("small","",x.st));
su.appendChild(lg(x.n,x.d));su.appendChild(w);su.appendChild(c);d.appendChild(su);var dt=el("div","av-det");dt.appendChild(el("p","",x.tx)).style.margin="0";var ak=el("div","av-akt"),b=el("a","av-btn","Alle Details");b.href="#a-"+x.id;ak.appendChild(b);dt.appendChild(ak);d.appendChild(dt);fo.appendChild(d)});
var c=r.filter(function(x){return x.i!=null}).slice(0,2);fb.textContent="";if(c.length){var b=el("button","av-btn p",c.length===2?c[0].n+" und "+c[1].n+" im Rechner vergleichen":c[0].n+" im Rechner ansehen");b.type="button";b.dataset.calc=c.map(function(x){return x.i}).join(",");fb.appendChild(b)}}
ff.addEventListener("change",find);find();
/* Tabellen im Text: Spaltennamen für die gestapelte Handy-Ansicht */
all("table.av-status").forEach(function(t){var h=all("thead th",t).map(function(x){return x.textContent});all("tbody tr",t).forEach(function(r){all("td",r).forEach(function(c,i){if(h.length>3)c.dataset.l=h[i+1]})})});
if(location.hash)setTimeout(function(){oeffne(decodeURIComponent(location.hash.slice(1)))},60);
/* Ergebnis als Bild */
var pb=$("av-png");if(pb)pb.addEventListener("click",function(){var c=document.createElement("canvas");c.width=1200;c.height=630;var x=c.getContext("2d");x.fillStyle="#fff";x.fillRect(0,0,1200,630);x.fillStyle="#1a7a45";x.fillRect(0,0,1200,12);x.fillStyle="#14202b";x.font="bold 40px Arial";x.fillText("Altersvorsorgedepot: Dein Rechner-Ergebnis",60,88);
all(".kpis .kpi").slice(0,8).forEach(function(k,i){var X=60+(i%2)*560,Y=168+Math.floor(i/2)*96;x.fillStyle="#1a7a45";x.font="bold 36px Arial";x.fillText(k.querySelector("b").textContent,X,Y);x.fillStyle="#56636f";x.font="22px Arial";x.fillText(k.querySelector("span").textContent.slice(0,64),X,Y+30)});
x.fillStyle="#56636f";x.font="20px Arial";x.fillText("dividenden-rechner.de · Keine Anlageberatung · Stand "+art.querySelector(".av-stand").dataset.s,60,596);
c.toBlob(function(b){var a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="altersvorsorgedepot-ergebnis.png";document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(a.href)},1000)},"image/png")});
})();
