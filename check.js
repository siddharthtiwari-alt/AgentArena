
const studies=__DATA__,$=id=>document.getElementById(id);
const add=(p,t,x,c='')=>{const e=document.createElement(t);e.textContent=x;e.className=c;p.append(e);return e};
const money=n=>'₹'+n.toLocaleString('en-IN'), pct=n=>(100*n/rows.length).toFixed(1)+'%';
const won=(r,m)=>r.results[m].pick===r.target;
const score=m=>rows.filter(r=>won(r,m)).length;
let data,rows,i=0,hidden=false,guesses={},mixed=false;
function loadStudy(which){
 mixed=which===1;data=studies[which];rows=data.rows;
 $('letters').setAttribute('aria-pressed',!mixed);$('amounts').setAttribute('aria-pressed',mixed);
 $('format').textContent=mixed?'Planner → ID · next four calls → remaining, total, remaining, total':'All roles return a train letter. Every ID is allowed.';
 $('cards').replaceChildren();$('scoreboard').replaceChildren();$('case').replaceChildren();
for(const [m,color] of [['Planner','--blue'],['Vote','--violet'],['Panel','--mint'],['Solo 5','--pink']]){
 const a=add($('cards'),'article','');a.style.setProperty('--accent','var('+color+')');
 add(a,'small',m.toUpperCase()+' · '+data.strategies[m].length+'×');
 add(a,'strong',score(m)+' / '+rows.length);add(a,'span',pct(score(m))+' correct');
}
rows.forEach((r,j)=>add($('case'),'option',r.name).value=j);
 leaderboard();compare();show();
}
function compare(){
 const [m,b]=$('pair').value.split(' vs ');
 const fixed=rows.filter(r=>won(r,m)&&!won(r,b)).length;
 const spoiled=rows.filter(r=>!won(r,m)&&won(r,b)).length;
 $('delta').textContent=m+' won '+fixed+' head-to-head, lost '+spoiled+' and tied on correctness in '+(rows.length-fixed-spoiled)+' cases.';
 $('disagree').disabled=!rows.some(r=>r.results[m].pick!==r.results[b].pick);
}
function role(p,name,id,r){
 const e=add(p,'div','','role');add(e,'span',name);add(e,'b',hidden?'?':id,hidden?'':id===r.target?'good':'bad')
}
function show(){
 const r=rows[i],f=r.facts,p=n=>r.trace[n].pick;
 $('case').value=i;$('number').textContent='TRIP '+(i+1)+' / '+rows.length;
 $('route').textContent=f.route.replace('-',' → ');$('hours').textContent=f.window.earliest+' – '+f.window.latest;
 $('quotes').replaceChildren();
 f.quotes.forEach((q,k)=>{
  const t=f.trains[k],tr=add($('quotes'),'tr','');
  for(const x of [q.id,t.depart+' – '+t.arrive,money(q.total)])add(tr,'td',x);
  add(tr,'td',q.ok?'Valid':q.reasons.join(', '),q.ok?'good':'bad')
 });
 $('reveal').textContent=hidden?'Reveal picks':'Hide picks';
 $('flow').replaceChildren();
 const group=add($('flow'),'div','','bar');
 for(const n of ['Planner','Budget','Schedule'])role(group,n,p(n),r);
 const end=add($('flow'),'div','','bar');role(end,'Majority vote',r.results.Vote.pick,r);
 role(end,'Critic',p('Critic'),r);add(end,'span','→','arrow');role(end,'Judge',p('Judge'),r);
 $('message').textContent=hidden?'Make a prediction, then reveal the decisions.':'Critic saw all three nominations. Judge saw those same IDs plus the Critic’s pick. '+(new Set(['Planner','Budget','Schedule'].map(p)).size===3?'The vote tied and defaulted to Planner.':'');
 $('messages').replaceChildren();
 if(!hidden)for(const [k,x] of Object.entries(r.trace)){
  const tr=add($('messages'),'tr','');
  const col=['Budget','Critic','Review 2','Review 4'].includes(k)?'left':'total';
  const raw=mixed&&k!=='Planner'?col+' '+money(f.quotes.find(q=>q.id===x.pick)[col]):x.pick;
  for(const v of [k,Object.values(x.heard).join(', ')||'—',raw,x.pick])add(tr,'td',v)
 }
 $('audit').hidden=hidden;
 $('steps').textContent=hidden?'Solo reviews hidden':'Solo decisions · '+data.strategies['Solo 5'].map(p).join(' → ');
 $('choices').querySelectorAll('button').forEach(b=>{b.disabled=i in guesses;b.setAttribute('aria-pressed',b.textContent===guesses[i])});
 $('outcome').textContent=hidden?'Answers hidden. Choose a train or reveal the picks.':(i in guesses?(guesses[i]===r.target?'Correct. ':'Try the next trip. '):'')+'Best train '+r.target+' · '+money(f.quotes.find(q=>q.id===r.target).total);
 $('record').textContent='Your score · '+Object.keys(guesses).filter(k=>guesses[k]===rows[k].target).length+' / '+Object.keys(guesses).length+' attempted';
}
for(const id of 'ABC')add($('choices'),'button',id).onclick=()=>{if(!(i in guesses))guesses[i]=id;hidden=false;show()};
$('reset').onclick=()=>{guesses={};hidden=true;show()};
$('case').onchange=()=>{i=Number($('case').value);show()};
$('swap').onclick=()=>{i=i^1;show()};
$('next').onclick=()=>{i=(i+1)%rows.length;show()};
$('pair').onchange=compare;
$('disagree').onclick=()=>{
 const [a,b]=$('pair').value.split(' vs ');
 for(let k=1;k<=rows.length;k++){const j=(i+k)%rows.length;if(rows[j].results[a].pick!==rows[j].results[b].pick){i=j;break}}
 show();
};
$('reveal').onclick=()=>{hidden=!hidden;show()};
function leaderboard(){
for(const m of Object.keys(data.strategies).sort((a,b)=>score(b)-score(a))){
 const tr=add($('scoreboard'),'tr','',m==='Panel'?'highlight':'');
 add(tr,'td',m);add(tr,'td',data.strategies[m].length);add(tr,'td',score(m)+' / '+rows.length);
 const td=add(tr,'td',''),bar=add(td,'progress','');bar.max=rows.length;bar.value=score(m);td.append(pct(score(m)));
 add(tr,'td',rows.filter(r=>!r.facts.quotes.find(q=>q.id===r.results[m].pick).ok).length);
 add(tr,'td',(rows.reduce((a,r)=>a+r.results[m].ms,0)/rows.length/1000).toFixed(2)+' s');
}
}
$('letters').onclick=()=>loadStudy(0);$('amounts').onclick=()=>loadStudy(1);
loadStudy(0);
