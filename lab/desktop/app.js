let own=[],rows=[],stats=[],sweep=[],labels=[],page=0,cap=50,report
const fmt=x=>x==null?'—':x.toFixed(4),pct=x=>x==null?'—':(100*x).toFixed(2)+'%'
const isOwn=()=>$('source').value==='own'
for(const f of new Set(demo.map(r=>r.font)))$('font').add(new Option(f,f))
function go(i){
 page=i
 document.querySelectorAll('nav button').forEach((b,j)=>b.classList.toggle('on',i===j-1))
 $('panel').hidden=i!==0&&i!==3
 $('charts').hidden=i!==0;$('compare').hidden=i!==3
 $('title').textContent=i===3?'方式比較':'誤差評価'
 document.querySelectorAll('main>section').forEach((s,j)=>s.hidden=(i===-1?1:i)!==[1,2,4][j])
 $('expert').hidden=i===-1
 if(i===1||i===-1)$('studio').contentWindow.simpleMode?.(i===-1)
 else render()
 window.scrollTo(0,0)
}
document.querySelectorAll('nav button').forEach((b,i)=>b.onclick=()=>go(i-1))
function calibration(data){
 const a=data.flatMap(r=>r.parts.filter((p,i)=>p.pred===r.truth[i]).map(p=>p.x[0]))
 const n=a.length,mu=n?a.reduce((a,b)=>a+b)/n:null,sd=n?Math.sqrt(a.reduce((a,b)=>a+(b-mu)**2,0)/n):null
 return {n,mu,sd}
}
const reference=calibration(demo)
function state(r,t,o,rf=false){
 if(!r.parts.length)return '分割失敗'
 const pass=r.parts.every(p=>(rf?p.rf>=.95:p.x[0]<=t&&p.x[2]>=.035)&&!(o&&p.reject))
 const ok=r.parts.every((p,i)=>p.pred===r.truth[i])
 return pass?(ok?'正しく確定':'誤確定'):(ok?'正解を保留':'誤読を保留')
}
function score(name,t,o,rf=false){
 const counts={'正しく確定':0,'誤確定':0,'正解を保留':0,'誤読を保留':0,'分割失敗':0}
 for(const r of rows)counts[state(r,t,o,rf)]++
 const good=counts['正しく確定'],bad=counts['誤確定'],accepted=good+bad
 return {name,t,o,good,bad,review:counts['正解を保留']+counts['誤読を保留'],miss:counts['分割失敗'],coverage:rows.length?accepted/rows.length:null,risk:accepted?bad/accepted:null,overall:rows.length?bad/rows.length:null}
}
const fields=['方式','上限','正解確定','誤確定','保留','分割失敗','確定率','確定中の誤り','全体の誤り']
const line=s=>[s.name,fmt(s.t),s.good,s.bad,s.review,s.miss,pct(s.coverage),pct(s.risk),pct(s.overall)]
function table(head,body){
 return '<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+body.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function graph(t,s){
 const bins=Array.from({length:21},()=>[0,0])
 for(const r of rows)r.parts.forEach((p,i)=>bins[Math.min(20,Math.floor(p.x[0]*50))][+(p.pred!==r.truth[i])]++)
 const top=Math.max(1,...bins.map(([a,b])=>a+b))
 const svg=body=>'<svg viewBox="0 0 480 220" font-size="12" fill="#49647b">'+body+'</svg>'
 function axes(max,labels){
  return [0,.5,1].map(k=>'<path d="M46 '+(186-160*k)+'h410" stroke="#dce5ed"/><text x="40" y="'+(190-160*k)+'" text-anchor="end">'+Math.round(max*k)+'</text>').join('')+labels.map((l,i)=>'<text x="'+(46+400*i/(labels.length-1))+'" y="207" text-anchor="middle">'+l+'</text>').join('')
 }
 $('hist').innerHTML=svg(axes(top,['0','0.1','0.2','0.3','≥0.4'])+bins.map(([a,b],i)=>[a,b].map((v,k)=>'<rect fill="'+(k?'#cf5528':'#008479')+'" x="'+(46+19.5*i)+'" y="'+(186-160*(k?a+b:a)/top)+'" width="17" height="'+160*v/top+'"><title>'+((i*2)/100).toFixed(2)+'〜 '+v+'文字</title></rect>').join('')).join('')+'<path d="M'+(46+975*Math.min(.42,t))+' 15v171" stroke="#142b43" stroke-width="2" stroke-dasharray="5 3"/>')
 const points=sweep.filter(p=>p.risk!==null),max=Math.max(5,...points.concat(s).map(p=>Math.ceil(100*p.risk)))
 const xy=p=>[46+400*p.coverage,186-160*100*p.risk/max]
 $('curve').innerHTML=svg(axes(max,['0%','25%','50%','75%','100%'])+'<polyline points="'+points.map(xy).join(' ')+'" fill="none" stroke="#08786b" stroke-width="2"/>'+points.concat(s).map(p=>p.risk==null?'':'<circle cx="'+xy(p)[0]+'" cy="'+xy(p)[1]+'" r="'+(p===s?6:3)+'" fill="'+(p===s?'#ce521b':'#08786b')+'"><title>'+p.name+' '+pct(p.risk)+'</title></circle>').join('')+(!points.length?'<text x="105" y="96">σ の算出または確定件数が不足</text>':''))
}
function cases(){
 const all=rows.map((r,i)=>[r,i]).filter(([r,i])=>$('filter').value==='すべて'||labels[i]===$('filter').value)
 $('count').textContent=all.length+' 件 ／ '+rows.length+' 件　距離は小さいほど近く、次点差は大きいほど明瞭'
 $('more').hidden=all.length<=cap
 $('cases').innerHTML=table(['入力','正解','最近傍','判定','予測→正解　距離（標準化）/ 次点差・理由'],all.slice(0,cap).map(([r,i])=>[
 r.thumb?'<a href="'+r.thumb+'" download="crop.png"><img alt="選択範囲" style="max-width:160px;max-height:60px" src="'+r.thumb+'"></a>':r.font+' '+r.size+'px',r.truth,r.parts.map(p=>p.pred).join('')||'—',labels[i],r.parts.map((p,j)=>'<span class="'+(p.pred===r.truth[j]?'ok':'bad')+'">'+(p.pred===r.truth[j]?p.pred:p.pred+'→'+r.truth[j])+' '+fmt(p.x[0])+(report.sd>0?' ('+((p.x[0]-report.mu)/report.sd).toFixed(2)+'σ)':'')+' / '+fmt(p.x[2])+(p.x[0]>report.limit?' 上限超':'')+(p.x[2]<.035?' 次点差不足':'')+(report.reject&&p.reject?' O拒否':'')+'</span>').join(' ・ ')||'文字数不一致または分割不能']))
}
function render(){
 const local=isOwn(),start=performance.now()
 $('font').hidden=local
 rows=local?own.filter(r=>!r.cal):demo.filter(r=>!$('font').value||r.font===$('font').value)
 const {mu,sd,n}=local?calibration(own.filter(r=>r.cal)):reference
 const valid=n>=2&&sd>1e-10
 const k=+$('k').value,adaptive=$('method').value==='k',t=adaptive&&valid?mu+k*sd:.14
 const canO=!local||!!own[0]?.hasO
 $('reject').disabled=!canO
 if(!canO)$('reject').checked=false
 const o=canO&&$('reject').checked
 $('kv').textContent=k.toFixed(2);$('k').disabled=!adaptive||!valid
 $('limit').textContent='上限 '+fmt(t)+'　／　次点差 0.035 以上　'+(adaptive&&!valid?'調整不足のため固定判定':'')
 $('detail').textContent='μ '+fmt(mu)+'　σ '+fmt(sd)+'　正解 '+n+' 文字から算出。'+(local?'調整用のみ使用。'+(!canO?' O見本なし。':''):'合成全体を使用した探索値。')+' O拒否は数字専用。'
 const s=score('選択中',t,o)
 stats=[s,score('固定',.14,false)]
 if(canO)stats.push(score('固定＋O拒否',.14,true))
 if(!local)stats.push(score('RF',null,false,true),score('RF＋O拒否',null,true,true))
 sweep=valid?Array.from({length:15},(_,i)=>score('k = '+i/4,mu+sd*i/4,o)):[]
 labels=rows.map(r=>state(r,t,o))
 report={source:local?'手動':$('font').value||'合成全体',mu,sd,n,k:adaptive&&valid?k:null,limit:t,reject:o,stats,sweep,ms:performance.now()-start}
 $('stats').innerHTML=[['正しく確定',s.good,'ok'],['誤確定',s.bad,'bad'],['保留 ＋ 分割失敗',s.review+' ＋ '+s.miss,''],['確定中の誤り',pct(s.risk),'bad']].map(([a,b,c])=>'<div class="card"><small>'+a+'</small><b class="'+c+'">'+b+'</b></div>').join('')
 const errors={}
 rows.forEach((r,i)=>{if(labels[i]==='誤確定')r.parts.forEach((p,j)=>{if(p.pred!==r.truth[j]){const key=r.truth[j]+' → '+p.pred;errors[key]=(errors[key]||0)+1}})})
 const worst=Object.entries(errors).sort((a,b)=>b[1]-a[1])[0]
 $('note').textContent=!rows.length?'認識・学習から評価画像を追加してください。':'確定率 '+pct(s.coverage)+'　'+(worst?'頻出の誤読　'+worst[0]+'（'+worst[1]+'文字）。別画像で両方の見本を確認してください。':'誤確定は観測されていません。保留・未検出も確認してください。')
 $('methods').innerHTML=table(fields,stats.map(line))
 $('sweep').innerHTML=valid?table(fields,sweep.map((p,i)=>['<button data-i="'+i+'">'+p.name+'</button>',...line(p).slice(1)])):'調整用の正解距離にばらつきが必要です。'
 $('rf').textContent='集計 '+report.ms.toFixed(1)+' ms（認識・描画を除く）。'+(local?'自分の画像では固定・σのみ対応。':'RFはUC_AutoMaiL 0.4.1b4の候補を使った書体別の事前計算。全4文字でスコア0.95以上を要求。')
 $('scope').textContent=report.source+' ／ '+rows.length+' 件。判定内訳の絞り込みにかかわらず全件を出力します。'
 $('own').textContent='自分の画像　調整 '+own.filter(r=>r.cal).length+' 件 ／ 評価 '+own.filter(r=>!r.cal).length+' 件'
 cap=50;graph(t,s);cases()
}
for(const id of ['source','font','method','k','reject'])$(id).oninput=render
$('filter').onchange=()=>{cap=50;cases()}
$('more').onclick=()=>{cap+=50;cases()}
$('sweep').onclick=e=>{if(e.target.dataset.i!=null){$('method').value='k';$('k').value=e.target.dataset.i/4;render()}}
$('standard').onclick=()=>{$('method').value='f';$('reject').checked=false;render()}
for(const id of ['cal','eval'])$(id).onclick=()=>{
 try{
 const r=$('studio').contentWindow.captureCase()
 if(own.some(a=>a.rev!==r.rev))throw Error('見本が変更されています。評価セットを消去してから追加してください。')
 if(own.some(a=>a.thumb===r.thumb))throw Error('同じ切り抜きは既に追加されています。')
 if(own.reduce((n,a)=>n+a.thumb.length,r.thumb.length)>32000000)throw Error('切り抜き容量の上限です。小さな範囲を選択してください。')
 r.cal=id==='cal'
 if(r.cal&&own.some(v=>!v.cal))throw Error('評価開始後は調整用を追加できません。評価セットを消去してやり直してください。')
 if(r.cal&&!r.parts.length)throw Error('文字分割に失敗しました。調整用には使えません。')
 own.push(r);$('source').value='own'
 $('msg').textContent=(r.cal?'調整':'評価')+'用に追加しました。'+(r.parts.length?'':'分割失敗として集計。')+' 合計 '+own.length+' 件'
 }catch(e){$('msg').textContent=e.message}
}
$('jump').onclick=()=>{$('source').value='own';$('filter').value='すべて';go(0)}
$('drop').onclick=()=>{if(confirm('調整・評価用の切り抜きと結果を消去します。登録見本は残ります。')){own=[];$('msg').textContent='';render()}}
$('reset').onclick=()=>{if(confirm('未保存の見本と評価データも含めて破棄します。'))location.reload()}
function download(ext,data){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:ext==='json'?'application/json':'text/csv'}))
 a.download='Digloq-Lab-'+Date.now()+'.'+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
$('csv').onclick=()=>download('csv','\ufeff'+[fields,...stats.concat(sweep).map(line)].map(a=>a.join(',')).join('\r\n'))
$('json').onclick=()=>download('json',JSON.stringify({version:'lab-0.6',...report,items:rows.map(({thumb,...r},i)=>({...r,state:labels[i]}))}))
$('studio').onload=()=>{if(page===-1)$('studio').contentWindow.simpleMode(true)}
go(-1)
