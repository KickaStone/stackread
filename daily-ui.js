const day = new URLSearchParams(location.search).get('date');
const current = editions.find(x=>x.date===day) || editions[0];
const articles = current.articles;
const archive = [...new Map(editions.flatMap(x=>x.articles).map(a=>[a.id,a])).values()];
const selector = document.getElementById('edition');
for(const issue of editions){
 const label=issue.date+(issue===editions[0]?' · 最新':'');
 selector.add(new Option(label,issue.date,false,issue===current));
}
selector.onchange=()=>location.search='?date='+selector.value;
document.getElementById('duration').textContent=articles.length?'约 '+Math.ceil(articles.length*0.8)+' 分钟':'已更新';
