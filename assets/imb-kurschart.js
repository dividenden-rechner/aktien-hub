(function(){
  "use strict";
  var root=document.getElementById("imb-kurschart");
  if(!root)return;
  var url=root.getAttribute("data-source");
  var fmt=new Intl.NumberFormat("de-DE",{minimumFractionDigits:2,maximumFractionDigits:2});
  function fail(){root.innerHTML='<p class="meta">Der Kursverlauf kann derzeit nicht geladen werden.</p>';}
  fetch(url,{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error("HTTP "+r.status);return r.json();}).then(function(j){
    var all=Array.isArray(j.kurse)?j.kurse:[];
    if(!all.length)throw new Error("Keine Kursdaten");
    var lastDate=all[all.length-1][0], end=new Date(lastDate+"T00:00:00Z");
    var start=new Date(end);start.setUTCDate(start.getUTCDate()-13);
    var points=all.filter(function(p){var d=new Date(p[0]+"T00:00:00Z");return d>=start&&d<=end&&Number.isFinite(+p[1]);});
    if(points.length<2)throw new Error("Zu wenige Kursdaten");
    var vals=points.map(function(p){return +p[1];}), min=Math.min.apply(null,vals),max=Math.max.apply(null,vals);
    var pad=Math.max((max-min)*.16,.35),lo=Math.floor((min-pad)*2)/2,hi=Math.ceil((max+pad)*2)/2;
    var W=760,H=300,L=68,R=24,T=22,B=48,iw=W-L-R,ih=H-T-B;
    function x(i){return L+(iw*i/(points.length-1));}
    function y(v){return T+((hi-v)/(hi-lo))*ih;}
    var grid="",labels="";
    for(var k=0;k<=4;k++){
      var v=lo+(hi-lo)*k/4, yy=y(v);
      grid+='<line x1="'+L+'" y1="'+yy+'" x2="'+(W-R)+'" y2="'+yy+'" stroke="#e5e9ee" stroke-width="1"/>';
      labels+='<text x="'+(L-10)+'" y="'+(yy+4)+'" text-anchor="end" fill="#687582" font-size="12">'+fmt.format(v)+' €</text>';
    }
    var path=points.map(function(p,i){return (i?"L":"M")+x(i).toFixed(1)+" "+y(+p[1]).toFixed(1);}).join(" ");
    var dots=points.map(function(p,i){return '<circle cx="'+x(i).toFixed(1)+'" cy="'+y(+p[1]).toFixed(1)+'" r="4" fill="#4caf50" stroke="#fff" stroke-width="2"><title>'+p[0]+': '+fmt.format(+p[1])+' €</title></circle>';}).join("");
    var first=points[0],last=points[points.length-1],change=(+last[1]/+first[1]-1)*100;
    var dateFmt=function(s){var a=s.split("-");return a[2]+"."+a[1]+".";};
    var svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Kursverlauf von Imperial Brands in Euro vom '+dateFmt(first[0])+' bis '+dateFmt(last[0])+'">'+grid+labels+'<path d="'+path+'" fill="none" stroke="#4caf50" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'+dots+'<text x="'+L+'" y="'+(H-14)+'" fill="#687582" font-size="12">'+dateFmt(first[0])+'</text><text x="'+(W-R)+'" y="'+(H-14)+'" text-anchor="end" fill="#687582" font-size="12">'+dateFmt(last[0])+'</text></svg>';
    root.innerHTML='<style>#imb-kurschart{width:100%;overflow:hidden}#imb-kurschart .imb-chart-frame{width:100%;background:#fff;border-radius:12px;padding:12px 8px 4px;box-shadow:0 2px 12px rgba(0,0,0,.06)}#imb-kurschart svg{display:block;width:100%;height:auto}#imb-kurschart .imb-chart-summary{display:flex;gap:12px;flex-wrap:wrap;align-items:baseline;margin:8px 4px 12px;font-variant-numeric:tabular-nums}#imb-kurschart .imb-chart-price{font-size:20px;font-weight:700}#imb-kurschart .imb-chart-change{font-size:14px;color:'+(change>=0?'#238636':'#c0392b')+';font-weight:600}#imb-kurschart .imb-chart-note{font-size:12px;color:#687582;margin:0 4px 4px}</style><div class="imb-chart-summary"><span class="imb-chart-price">'+fmt.format(+last[1])+' €</span><span class="imb-chart-change">'+(change>=0?"+":"")+fmt.format(change)+' % seit '+dateFmt(first[0])+'</span></div><div class="imb-chart-frame">'+svg+'</div><p class="imb-chart-note">Schlusskurse in Euro · '+points.length+' Handelstage</p>';
  }).catch(fail);
})();