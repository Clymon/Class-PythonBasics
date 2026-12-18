const $=s=>document.querySelector(s),main=$('main'),dlg=$('dialog'),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const bank=[...Q,...P.sort((a,b)=>'EMH'.indexOf(a.id[0])-'EMH'.indexOf(b.id[0]))],byId=Object.fromEntries(bank.map(q=>[q.id,q]))
const topics=['基础语法与输入输出','数字与运算符','字符串','组合数据类型','分支、循环与异常','函数与递归','文件与数据组织','模块与标准库']
const difficulty={E:'容易',M:'中等',H:'稍难'},letter=i=>String.fromCharCode(65+i),score=q=>q.points||(q.kind==='多选'?2:1)
const type=q=>q.kind||'编程',tag=q=>q.tag||topics[q.z],source=q=>q.kind?'卷 '+q.id[0]+' · 第 '+Number(q.id.slice(1))+' 题':q.id+' · '+difficulty[q.id[0]]
const paths=['M4 5h16v14H4z M8 10l3 2-3 2m5 0h3','M4 5h6v14H4z M14 5l4-1 3 14-4 1z','M5 3h10l4 4v14H5z M14 3v6h5 M9 13h6 M9 17h5','M6 4h12v17l-6-4-6 4z']
const icon=i=>'<svg viewBox="0 0 24 24"><path d="'+paths[i]+'"/></svg>'
const btn=(s,f,c='',off=false)=>'<button class="'+c+'" onclick="'+esc(f)+'" '+(off?'disabled':'')+'>'+s+'</button>'
const row=(s,c='')=>'<div class="row '+c+'">'+s+'</div>',sub=s=>'<small>'+s+'</small>',head=(a,b)=>'<h1>'+a+'</h1><p class="sub">'+b+'</p>'
const py=q=>'<pre class="py">'+q.highlight.split('\n').map((v,i)=>'<span class="ln">'+(i+1)+'</span>'+v).join('\n')+'</pre>'
const options=(labels,val)=>labels.map((o,i)=>'<option value="'+i+'" '+(val==i?'selected':'')+'>'+esc(o)+'</option>').join('')
const select=(id,labels,value,fn)=>'<select id="'+id+'" aria-label="'+labels[0]+'" onchange="'+fn+'">'+options(labels,value)+'</select>'
let db={sessions:{},fav:{},wrong:{},history:{},notes:{},dark:false,size:17,log:[],seed:'',last:'daily'},page=0,focusMode=false,toastTimer,busy=false
const storeKey='py.reader.v1'
try{Object.assign(db,JSON.parse(localStorage.getItem(storeKey)||'{}'))}catch{}
function save(){try{localStorage.setItem(storeKey,JSON.stringify(db))}catch{$('#warn').innerText='本机无法保存进度，请在关闭前下载代码与记录。'}}
function toast(s){clearTimeout(toastTimer);let t=$('#toast');t.hidden=false;t.textContent=s;toastTimer=setTimeout(()=>t.hidden=true,2500)}
function popup(title,html){
 dlg.innerHTML=row('<h2>'+title+'</h2>'+btn('关闭 ×','dlg.close()','flat end'))+'<section>'+html+'</section>'
 if(!dlg.open)dlg.showModal()
 dlg.scrollTop=0
}
function download(name,text){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)}
function settings(){
 popup('阅读设置',row(btn('小号','font(16)',db.size===16?'active':'')+btn('标准','font(17)',db.size===17?'active':'')+btn('大号','font(20)',db.size===20?'active':'')+btn(db.dark?'浅色模式':'夜间模式','theme()','end'))+
 '<p class="divider">练习时单选、判断按字母或数字即核对，多选和填空按 Enter 核对。看完解析按 Enter 继续，左右方向键翻题。代码框用 Tab 缩进，Ctrl / ⌘ + Enter 运行。模拟卷提交前不显示答案。</p><p>当前文件离线可用。进度、收藏、笔记与卷面草稿存在本机浏览器，换设备或文件路径后可能无法读取。</p>'+
 row(btn('下载学习记录','exportData()')+btn('题库说明','about()')))
}
function font(n){db.size=n;save();skin();settings()}
function theme(){db.dark=!db.dark;save();skin();settings()}
function about(){popup('题库与自测规则','<p>25 软件技术 2 班三套样题共 255 个题位，含跨卷重复。题干已修复图片、缩进与部分歧义。客观答案和解析按 Python 3 推导，尚未经官方答案表核对。多选全部选对才得分，填空允许部分等价写法。</p><p>159 道编程题沿用生成器的题目和分层结构。修订了部分矛盾的样例与格式要求。提示与示例程序为自练编写。运行结果保留行首空格，忽略行末空白。输出通过不保证算法、函数定义和过程分。固定输出题可能只有一组测试。</p><p>编程卷按网页卷号复现，和 Windows 生成器的编号独立。班内自练使用，请只运行自己理解的代码。离线运行基于 <a href="https://github.com/pyodide/pyodide/tree/0.27.7" target="_blank" rel="noopener">Pyodide 0.27.7 · MPL 2.0</a>。</p>')}
function exportData(){download('Python自练记录.json',JSON.stringify(db,null,2))}
function skin(){document.body.classList.toggle('dark',db.dark);document.body.classList.toggle('focus',focusMode);document.body.style.setProperty('--font',db.size+'px')}
function newSession(title,ids,exam=false){return {title,ids,i:0,exam,started:Date.now(),a:{},res:{},alt:{},help:{},assisted:{},marks:{}}}
if(!db.sessions.daily)db.sessions.daily=newSession('今日练习',['223','378','125','323','E61','175','258','116','E12','356'])
let session=db.sessions[db.last]||db.sessions.daily
const current=()=>byId[session.ids[session.i]],testing=()=>session.exam&&!session.done,answered=(s,k)=>!!s.a[k]?.trim()
function switchTo(name,title,ids,exam=false){
 if(busy)return
 if(ids)db.sessions[name]=newSession(title,ids,exam)
 session=db.sessions[name];db.last=name;save();if(page===0){dlg.close();layout();reader()}else go(0)
}
function go(n){
 if(busy)return
 dlg.close();page=n;if(n!==0)focusMode=false
 layout();[reader,browse,papers,book,guide][page]();scrollTo(0,0)
}
function layout(){
 skin()
 $('header').innerHTML=btn('<span class="mark">Py</span>Python 期末自练','go(4)','brand flat')+'<span class="wide sub hideFocus">　/　25 软件技术 2 班</span><span class="end"></span>'+(page===0?btn(focusMode?'退出专注':'专注模式','focusMode=!focusMode;layout()','flat'):'')+btn('Aa　设置','settings()','flat')
 let counts=[Q,P].map(a=>a.filter(q=>db.history[q.id]?.tries).length)
 $('aside').innerHTML=[4,0,1,2,3].map(i=>btn(icon(i)+['单题练习','浏览题库','组卷模考','复习本','学习路线'][i],'go('+i+')',page===i?'active':'')).join('')+
 '<div class="rail"><div class="divider">'+sub('全题库 · 已练题位')+'</div>'+[255,159].map((v,i)=>row('<span>'+(i?'编程题':'客观题')+'</span>'+sub(counts[i]+' / '+v),'spread space')+bar(counts[i],v)).join('')+
 '<div class="sub">待订正　'+Object.keys(db.wrong).length+' 题<br>已收藏　'+Object.keys(db.fav).length+' 题</div><div class="divider">'+btn('使用说明 ↗','about()','flat')+'</div></div>'
}
function bar(v,n){return '<div class="bar"><span style="width:'+100*v/n+'%"></span></div>'}
function meta(q){return '<div class="meta"><strong>'+type(q)+'</strong>'+source(q)+'　·　'+tag(q)+'　·　'+score(q)+' 分</div>'}
function toggleMap(map,k){if(map[k])delete map[k];else map[k]=true;save()}
function star(){toggleMap(db.fav,current().id);layout();$('#star').innerHTML=db.fav[current().id]?'★ 已收藏':'☆ 收藏'}
function note(){let q=current();popup('我的笔记 · '+source(q),'<textarea aria-label="我的笔记" placeholder="记下容易混淆的地方…" oninput="updateNote(this.value)">'+esc(db.notes[q.id])+'</textarea>'+sub('自动保存在本机，可从复习本回看。'))}
function updateNote(v){let k=current().id;if(v.trim())db.notes[k]=v;else delete db.notes[k];save()}
function progress(s){let count=s.ids.filter(k=>s.exam?answered(s,k):s.res[k]).length;return count+' / '+s.ids.length}
function sheet(){
 let s=session
 popup(s.title,'<p class="sub">有底色的题目已作答，★ 为待检查。点击题号跳转。</p><div class="sheet">'+s.ids.map((k,i)=>{
 let r=s.res[k],c=r?r.ok?'active':'bad':answered(s,k)?'active':''
 return btn((i+1)+(s.marks[k]?'★':''),'jump('+i+')',c+(i===s.i?' here':''))
 }).join('')+'</div>'+row(btn('第一道未完成','unanswered()')+(testing()?btn('交卷','confirmExam()','solid end'):s.done?btn('查看成绩','summary()','solid end'):btn('练习小结','summary()','solid end'))))
}
function unanswered(){let s=session,i=s.ids.findIndex(k=>s.exam?!answered(s,k):!s.res[k]);if(i<0){dlg.close();toast('全部已完成')}else jump(i)}
function jump(i){if(busy||i<0||i>=session.ids.length)return;dlg.close();session.i=i;save();reader()}
function reader(){
 let s=session,q=current(),k=q.id,a=s.a[k]||'',r=s.res[k],n=s.ids.length
 let tools=testing()?btn(s.marks[k]?'★ 已标记':'☆ 标记','toggleMap(session.marks,current().id);reader()','flat'):('<button class="flat" id="star" onclick="star()">'+(db.fav[k]?'★ 已收藏':'☆ 收藏')+'</button>'+btn('笔记','note()','flat'))
 main.innerHTML='<div class="reader"><div class="task">'+row('<strong>'+esc(s.title)+'</strong>'+sub((s.exam?s.done?'复盘':'模考':'进度')+'　'+(s.i+1)+' / '+n)+'<span class="end"></span>'+btn('题号','sheet()')+(testing()?btn('交卷','confirmExam()'):btn('换一组','sets()')))+bar(s.i+1,n)+row(meta(q)+'<div class="row end">'+tools+'</div>')+
 '<h2 class="question">'+esc(q.t)+'</h2>'+(q.c?py(q):'')+'<div id="work"></div></div><div id="feedback" aria-live="polite"></div><div id="nav"></div></div>'
 if(q.kind)choices();else editor()
 if(r)showResult();nav()
}
function instant(){return !session.exam&&['单选','判断'].includes(current().kind)}
function forward(){
 let s=session
 if(s.i+1<s.ids.length)return jump(s.i+1)
 if(testing())return confirmExam()
 if(s.guided&&s.res[current().id])return startUnit()
 summary()
}
function nav(){
 let s=session,q=current(),r=s.res[q.id],last=s.i===s.ids.length-1
 let follow=last&&s.guided&&r?recommend():null
 let next=follow?follow.resume?'补做漏题':!follow.ids.length?'去模考':follow.title.endsWith('独立重练')?'再练一次':'下一组 →':last?testing()?'交卷':s.done?'成绩':'小结':'下一题 →'
 let can=!s.exam&&!r&&!instant()
 let hint=testing()?'已填 '+progress(s)+' · 交卷后统一核对':s.done?'复盘模式':follow?'接下来 · '+follow.title:r?'Enter 继续':instant()?'点选即核对 · Enter 继续':q.kind==='多选'?'选完后按 Enter 核对':q.kind?'填写后按 Enter 核对':'Ctrl / ⌘ + Enter 运行 · 课堂提交源码和运行结果'
 let extra=follow?btn('小结','summary()','flat'):!s.exam&&r&&q.kind?btn('重做','retry()','flat'):''
 $('#nav').innerHTML=row(btn('← 上题','jump(session.i-1)','',!s.i)+extra+'<small class="wide">'+hint+'</small>'+
 '<div class="row rightBtns">'+(can?btn(last?'小结':'跳过','forward()','flat')+btn(q.kind?'核对答案':'运行并核对',q.kind?'check()':'runCode()','solid'):btn(next,'forward()',!r&&instant()?'':'solid'))+'</div>','nav')
}
function choices(){
 let s=session,q=current(),k=q.id,v=s.a[k]||'',r=s.res[k]
 $('#work').innerHTML=q.o.length?q.o.map((o,i)=>{
 let l=letter(i),on=v.includes(l),correct=q.a.includes(l)
 let state=r?correct?'good':on?'bad':'':on?'active':''
 let tip=r?correct?on?'正确':'漏选':on?'误选':'':on?'已选':''
 return '<button class="choice '+state+'" aria-pressed="'+on+'" aria-disabled="'+!!r+'" onclick="choose('+i+')"><i>'+l+'</i><span>'+esc(o)+'</span><strong>'+tip+'</strong></button>'
 }).join(''):'<input aria-label="填写答案" placeholder="请填写答案" autocomplete="off" oninput="writeDraft(this.value)" value="'+esc(v)+'" '+(r?'readonly':'')+'>'
}
function writeDraft(v){
 let s=session,k=current().id
 if(s.done)return
 let hadResult=!!s.res[k]
 if(!current().kind&&$('#output'))$('#output').innerHTML=''
 s.a[k]=v
 if(hadResult){delete s.res[k];$('#feedback').innerHTML=''}
 save();if(s.exam||hadResult)nav()
}
function choose(i){
 let q=current(),k=q.id,v=session.a[k]||'',l=letter(i)
 if(!q.o[i]||session.res[k])return
 writeDraft(q.kind==='多选'?v.includes(l)?v.replace(l,''):[...v,l].sort().join(''):l)
 if(instant())check();else choices()
}
function log(q,r){
 let id=q.id,h=db.history[id]??={tries:0,right:0,independent:0}
 h.latest=r.ok?r.assist?'help':'solo':'wrong';h.time=Date.now()
 h.tries++;if(r.ok){h.right++;if(!r.assist){h.independent++;delete db.wrong[id]}}
 else db.wrong[id]=true
}
function record(r){
 let s=session,q=current()
 r.assist=!!s.assisted[q.id];s.res[q.id]=r;log(q,r);save();layout()
 if(q.kind)choices()
 showResult();nav()
}
function check(){
 let q=current(),a=session.a[q.id]
 if(!a?.trim())return toast('先填写或选择答案')
 if(!session.exam&&!session.res[q.id])record({ok:judge(q,a)})
}
function retry(){
 let s=session,k=current().id
 if(s.exam)return
 delete s.a[k];delete s.res[k];delete s.help[k];delete s.alt[k];delete s.assisted[k];save();if(current().kind){choices();$('#feedback').innerHTML='';nav()}else reader()
}
function showResult(){
 let q=current(),k=q.id,r=session.res[k]
 let text=q.kind?(r.ok?'':'　参考答案 <b>'+esc(q.a.split('|')[0])+'</b>')+'　'+esc(q.why):r.info
 $('#feedback').scrollTop=0
 $('#feedback').innerHTML='<div class="result '+(r.ok?'':'bad')+'"><strong class="'+(r.ok?'green':'red')+'">'+(r.ok?q.kind?'回答正确':'输出通过':q.kind?'再看一下':'还未通过')+(r.assist?' · 使用过辅助':'')+'</strong>'+text+'</div>'
}
function samples(q){
 return '<div class="pair">'+['输入样例','预期输出'].map((l,j)=>'<div>'+sub(l)+'<pre>'+esc(q.cases[0][j]|| (q.id==='E41'?'（空行）':'（无）'))+'</pre></div>').join('')+'</div>'
}
function editor(){
 let s=session,q=current(),k=q.id
 $('#work').innerHTML='<p class="sub">'+esc(q.fmt)+'</p>'+samples(q)+
 row('<b class="mono">main.py</b><span class="end"></span>'+(!s.exam?btn('提示','hint()','flat')+btn(s.help[k]?'切回原稿':'关键行填空','blank()','flat'):'')+(!testing()?btn('示例解法','solution()','flat'):'')+btn('下载源码','download("main.py",session.a[current().id]||"")','flat'))+
 '<textarea class="code" aria-label="Python 程序" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="在这里写 Python 程序，按 Tab 缩进" '+(s.done?'readonly':'')+' oninput="writeDraft(this.value)">'+esc(s.a[k])+'</textarea>'+
 (s.help[k]?sub('请把 ____ 换成代码。切回原稿会保留当前填空内容。'):'')+
 (!s.done?row(btn('试跑样例','sampleRun()','flat')+sub('不会计分　·　共 '+q.cases.length+' 组自测数据'))+'<div id="output"></div>':'')
 let el=$('textarea.code')
 el.onkeydown=e=>{if(el.readOnly||e.isComposing||e.ctrlKey||e.metaKey)return
 if(e.key==='Tab'&&!e.shiftKey||e.key==='Enter'){e.preventDefault();let line=el.value.slice(0,el.selectionStart).split('\n').pop()
 el.setRangeText(e.key==='Tab'?'    ':'\n'+line.match(/^ */)[0]+(line.trimEnd().endsWith(':')?'    ':''),el.selectionStart,el.selectionEnd,'end');writeDraft(el.value)}}
}
function assist(){if(!session.exam){session.assisted[current().id]=true;save()}}
function hint(){
 assist()
 let el=$('#feedback')
 if(el.querySelector('.tipText')){el.querySelector('.tipText').remove();return}
 el.insertAdjacentHTML('afterbegin','<div class="result tipText"><b>思路提示　</b>'+esc(current().hint)+'</div>')
 el.scrollTop=0
}
function solution(){if(testing())return;assist();let q=current();popup('示例解法 · '+q.id,'<p>'+esc(q.hint)+'</p>'+py(q)+sub('已通过本页 '+q.cases.length+' 组测试。其他符合要求的写法也可以。')+q.cases.map(([a,b],i)=>'<details><summary>第 '+(i+1)+' 组输入与输出</summary><pre>'+esc(a||'（空）')+'\n→\n'+esc(b)+'</pre></details>').join(''))}
function blank(){let s=session,k=current().id;assist();let prev=s.a[k]||'';s.a[k]=s.alt[k]??current().blank;s.alt[k]=prev;s.help[k]=!s.help[k];delete s.res[k];save();editor();$('#feedback').innerHTML='';nav();let t=$('textarea.code'),i=t.value.indexOf('____');t.focus({preventScroll:true});if(i>=0)t.setSelectionRange(i,i+4)}
function lock(v){busy=v;$('.shell').inert=v;$('header').inert=v}
async function runCode(sample=false){
 let q=current(),code=session.a[q.id],el=$(sample?'#output':'#feedback')
 if(busy||!code?.trim()||session.help[q.id]&&code.includes('____'))return toast('请先完成程序')
 lock(true);el.innerHTML='<p class="green">正在本机运行 Python…</p>'
 try{
 let r=await evaluate(sample?{cases:q.cases.slice(0,1)}:q,code)
 if(sample)el.innerHTML='<div class="result '+(r.ok?'':'bad')+'">'+(r.ok?'样例通过　·　未计分<pre>'+esc(q.cases[0][1])+'</pre>':r.info)+'</div>'
 else record(r)
 }catch(e){el.textContent='运行时未就绪，未计分。'+e.message}finally{lock(false)}
}
function sampleRun(){runCode(true)}
const kinds=['全部题型','单选','多选','填空','判断','编程'],tags=['全部知识点',...new Set(bank.map(tag))]
let filter={text:'',kind:0,topic:0,src:0,status:0,offset:0},results=[],collection=0
function sets(){
 let s=Object.keys(db.sessions)
 popup('选择练习','<div class="row">'+btn('随机 10 道客观题','batch(Q,10,"客观快练")')+btn('随机 3 道编程题','batch(P,3,"编程专项")')+btn('逛题库','go(1)')+'</div><h3 class="divider">保留的进度</h3>'+s.map(k=>{let r=db.sessions[k];return btn(esc(r.title)+'　'+(r.done?'已交卷':progress(r)),'switchTo("'+k+'")','listing')}).join(''))
}
function shuffle(a,rng=Math.random){a=a.slice();for(let i=a.length-1;i>0;i--){let j=Math.floor(rng()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function practice(ids,title,index=0){
 if(!ids.length)return
 let name='practice'+Date.now()
 let prev=Object.keys(db.sessions).filter(k=>k.startsWith('practice'))
 if(prev.length>=15)delete db.sessions[prev[0]]
 db.sessions[name]=newSession(title,ids);db.sessions[name].i=index;switchTo(name)
}
function batch(a,n,title){
 let seen=new Set(),items=shuffle(a).filter(q=>{let k=q.t+(q.c||'');if(seen.has(k))return false;seen.add(k);return true})
 practice(items.slice(0,n).map(q=>q.id),title)
}
function browse(){
 main.innerHTML=head('浏览题库','按题号、关键字或知识点查找。点开任意一题，即可在当前筛选结果中前后翻题。')+
 '<input type="search" id="search" value="'+esc(filter.text)+'" placeholder="搜索题干、代码或题号，例如 range、切片、E61" oninput="changeFilter(\'text\',this.value)">'+
 '<div class="filter">'+[['kind',kinds],['topic',tags],['src',['全部来源','客观卷 1','客观卷 2','客观卷 3','编程 · 容易','编程 · 中等','编程 · 稍难']],['status',['全部进度','未练过','待订正','已收藏','未独立通过']]].map(([id,a])=>select(id,a,filter[id],"changeFilter('"+id+"',+this.value)")).join('')+'</div><div id="matches"></div>'
 list()
}
function changeFilter(k,v){filter[k]=v;filter.offset=0;list()}
function list(){
 let f=filter
 results=bank.filter(q=>{
 let k=q.id
 return (!f.kind||type(q)===kinds[f.kind])&&(!f.topic||tag(q)===tags[f.topic])&&(!f.src||'123EMH'[f.src-1]===k[0])&&[true,!db.history[k],db.wrong[k],db.fav[k],level(k)!=='solo'][f.status]&&[k,q.t,q.c,tag(q),...(q.o||[])].join(' ').toLowerCase().includes(f.text.trim().toLowerCase())
 })
 let n=results.length
 if(f.offset>=n)f.offset=0
 $('#matches').innerHTML=row('<b>'+n+' 道</b>'+btn('重置','resetFilter()','flat')+'<span class="end"></span>'+btn('随机练 '+Math.min(10,n)+' 题','batch(results,10,"随机练习")','',!n)+btn('顺序练习','fromList(0)','solid',!n))+
 (n?results.slice(f.offset,f.offset+16).map((q,i)=>listing(q,i+f.offset)).join('')+row(btn('上一页','turn(-16)','',f.offset===0)+sub((f.offset+1)+'–'+Math.min(n,f.offset+16)+' / '+n)+btn('下一页','turn(16)','',f.offset+16>=n),'spread pages'):'<p class="pad">没有符合条件的题目，试试减少筛选条件。</p>')
}
function resetFilter(){filter={text:'',kind:0,src:0,topic:0,status:0,offset:0};browse()}
function turn(n){filter.offset+=n;list();scrollTo(0,0)}
function listing(q,i){
 let k=q.id,h=db.history[k]
 return btn(meta(q)+esc(q.t)+(q.c?'<div class="mono sub">'+esc(q.c.split('\n')[0])+' …</div>':'')+sub((db.fav[k]?'　★ ':'')+(h?'　'+levels[level(k)]:''))+(db.notes[k]?'<em>笔记　'+esc(db.notes[k])+'</em>':''),'fromList('+i+')','listing')
}
function fromList(i){practice(results.map(q=>q.id),page===3?['错题重练','收藏练习','笔记回顾'][collection]:'题库练习',i)}
function book(){
 let maps=[db.wrong,db.fav,db.notes],names=['错题','收藏','笔记']
 results=bank.filter(q=>maps[collection][q.id])
 main.innerHTML=head('复习本','独立答对后自动移出错题。用过提示、填空或解法的题目，留到下次再试。')+
 row(names.map((s,i)=>btn(s+' '+Object.keys(maps[i]).length,'collection='+i+';book()',i===collection?'active':'')).join('')+btn('开始重练','fromList(0)','solid end',!results.length))+
 (results.length?results.map(listing).join(''):'<p class="pad">这里还没有'+names[collection]+'。做题时可以收藏或记下自己的思路。</p>')+
 '<h3 class="divider">最近的模考</h3>'+db.log.map(l=>'<div class="line">'+esc(l.title)+'　<b>'+l.score+' / '+l.total+'</b>　'+sub(esc(l.time))+'</div>').join('')+btn('下载学习记录','exportData()','space')
}
function compose(seed){
 let x=Number(seed)+1
 function rng(){x=(Math.imul(1664525,x)+1013904223)>>>0;return x/4294967296}
 let ids=[],counts={}
 for(let [level,n] of [['E',4],['M',2],['H',1]]){
  for(let q of shuffle(P.filter(q=>q.id[0]===level),rng)){
   if(counts[q.tag]>=2)continue
   ids.push(q.id);counts[q.tag]=(counts[q.tag]||0)+1
   if(!--n)break
  }
  if(n)throw Error('组卷失败')
 }
 return ids
}
function seedNew(){let v;do{v=String(Math.floor(Math.random()*900000)+100000)}while(v===db.seed);db.seed=v;save()}
const paperIds=n=>n?Q.filter(q=>q.id[0]===String(n)).map(q=>q.id):compose(db.seed)
const paperTitle=n=>n?'客观卷 '+n:'编程卷 '+db.seed
function papers(){
 if(!db.seed)seedNew()
 main.innerHTML='<div class="ticket"><div class="k">PYTHON　 /　编程试卷生成器</div><h1>编程模拟卷　'+db.seed+'</h1><p>7 道题，100 分。每个知识点最多出现两次。</p><p>容易 4 × 15 分　　中等 2 × 10 分　　稍难 1 × 20 分</p>'+
 row(btn('预览与解析','preview(0)')+btn('直接组卷模考','exam(0)')+btn('换一套','seedNew();papers()')+btn('输入卷号','seedInput()'))+'</div>'+
 row('<h2>客观题样卷</h2>'+sub('每套 85 题 · 100 分'),'spread space')+
 [1,2,3].map(n=>row('<div class="grow"><strong>第 '+n+' 套</strong><br>'+sub('单选 40　多选 15　填空 10　判断 20')+'</div>'+btn('预览解析','preview('+n+')')+btn('逐题练','paperPractice('+n+')')+btn('模考','exam('+n+')','solid'),'line')).join('')+
 '<h2 class="space">我的试卷</h2>'+Object.entries(db.sessions).filter(([k,s])=>s.exam).reverse().map(([k,s])=>row('<div class="grow">'+esc(s.title)+'<br>'+sub(s.done?'已交卷 · '+points(s)+' 分':'已填 '+progress(s))+'</div>'+btn(s.done?'查看结果':'继续作答','switchTo("'+k+'")'+(s.done?';summary()':'')),'line')).join('')+
 '<p class="sub space">预览中可逐题练习、整卷模考或打印。发送六位编程卷号，同版本网页可复现同一套题。卷号与 Windows 版独立。'+btn('规则说明','about()','flat')+'</p>'
}
function seedInput(){popup('打开指定编程卷','<p>输入同版本网页生成的六位数字。</p><input inputmode="numeric" maxlength="6" id="seed" placeholder="例如 260101"><p id="msg" class="red"></p>'+btn('打开试卷','setSeed()','solid'))}
function setSeed(){let n=$('#seed').value.trim();if(!/^[0-9]{6}$/.test(n))return $('#msg').textContent='请输入六位数字';db.seed=n;save();dlg.close();papers()}
function paperPractice(n){practice(paperIds(n),paperTitle(n)+' · 自练')}
function exam(n,again=false){
 let id='paper'+(n||db.seed),s=db.sessions[id]
 if(s&&!again)return popup(s.title,'<p>'+(s.done?'已交卷。重考会替换上次的逐题记录，保留成绩。':'这套卷已填 '+progress(s)+'，可继续上次作答。')+'</p>'+row(btn(s.done?'复盘':'继续作答','switchTo("'+id+'")','solid')+btn('重新开始','exam('+n+',true)')))
 switchTo(id,paperTitle(n),paperIds(n),true)
}
function reading(q){
 let explanation=q.kind?'<b>参考答案　'+esc(q.a.split('|')[0])+'</b><p>'+esc(q.why)+'</p>':'<p>'+esc(q.hint)+'</p>'+py(q)
 return '<details><summary>'+(q.kind?'查看参考答案与解析':'查看思路和示例程序')+'</summary><div class="result">'+explanation+'</div></details>'
}
function paperBody(n,online=false){
 let last=''
 return '<h1>Python 期末自练 · '+paperTitle(n)+'</h1><p>姓名 ____________　学号 ______________　满分 100 分</p>'+paperIds(n).map((k,i)=>{
 let q=byId[k],t=q.kind||difficulty[k[0]],newTitle=t===last?'':'<h2>'+t+'题</h2>';last=t
 return '<section class="line">'+newTitle+'<strong>'+(i+1)+'.　'+esc(q.t)+'</strong>　'+sub((q.kind?'':k+' · ')+score(q)+' 分')+(q.c?py(q):'')+(q.kind?q.o.map((v,j)=>'<div class="wrap">'+letter(j)+'.　'+esc(v)+'</div>').join('')+(online?'':'<p>作答 ____________</p>'):'<p>'+esc(q.fmt)+'</p>'+samples(q))+(online?reading(q):'')+'</section>'
 }).join('')
}
function preview(n){
 dlg.close();page=2;layout()
 main.innerHTML=row(btn('← 全部试卷','go(2)')+btn('打印 / PDF','printSheet('+n+')')+btn('逐题练','paperPractice('+n+')')+btn('开始模考','exam('+n+')','solid'),'previewBtns')+'<div class="space">'+paperBody(n,true)+'</div>'
 scrollTo(0,0)
}
function printSheet(n){$('.printonly').innerHTML=paperBody(n);window.print()}
onbeforeprint=()=>{
 let paper=$('.printonly')
 if(paper.innerHTML)return
 if(page===2&&$('.previewBtns')){paper.innerHTML=main.querySelector('.space').innerHTML;paper.querySelectorAll('details').forEach(el=>el.remove());return}
 if(page===0){
  let s=session,q=current()
  paper.innerHTML='<h2>'+esc(s.title)+'</h2>'+meta(q)+'<h3>'+esc(q.t)+'</h3>'+(q.c?py(q):'')+(q.kind?q.o.map((v,i)=>'<div>'+letter(i)+'. '+esc(v)+'</div>').join(''):samples(q))+'<pre>'+esc(s.a[q.id])+'</pre>'
 }else paper.innerHTML=main.innerHTML
}
onafterprint=()=>$('.printonly').innerHTML=''
function confirmExam(){
 if(!testing()||busy)return
 let missing=session.ids.filter(k=>!answered(session,k)).length
 popup('确认交卷？','<p>'+ (missing?'有 '+missing+' 道未作答，空题得 0 分。':'已全部填写。')+'提交后统一核对答案并保存结果。</p>'+row(btn('返回检查','sheet()')+btn('确认交卷','grade()','solid')))
}
async function grade(){
 if(!testing()||busy)return
 let s=session,res={}
 lock(true)
 try{
  for(let [i,k] of s.ids.entries()){
   let q=byId[k];dlg.textContent='正在本机核对　'+(i+1)+' / '+s.ids.length
   res[k]=q.kind?{ok:judge(q,s.a[k])}:await evaluate(q,s.a[k])
  }
  s.res=res;s.done=true
  s.ids.filter(k=>answered(s,k)).forEach(k=>log(byId[k],res[k]))
  db.log.unshift({title:s.title,score:points(s),total:100,time:new Date().toLocaleString()})
  save();dlg.close();layout();reader();summary()
 }catch(e){popup('进度已保留','判题中断，请重新提交。'+esc(e.message))}finally{lock(false)}
}
function points(s){return s.ids.reduce((v,k)=>v+(s.res[k]?.ok?score(byId[k]):0),0)}
function summary(){
 let s=session,ok=s.ids.filter(k=>s.res[k]?.ok),miss=s.ids.filter(k=>s.res[k]&&!s.res[k].ok),independent=ok.filter(k=>!s.res[k].assist)
 popup(s.done?s.title+' · '+points(s)+' / 100 分':'练习小结',
 '<p>已核对 '+(ok.length+miss.length)+' / '+s.ids.length+'　答对 '+ok.length+'　独立通过 '+independent.length+'</p>'+nextStep()+row(btn('重练错题','wrongBatch()','',!miss.length)+btn('题号跳转','sheet()')+btn('导出本次作答','exportSession()'))+
 '<p class="sub space">点题目查看详情。编程以测试输出估分，过程与算法要求另核。</p>'+
 s.ids.map((k,i)=>btn((s.res[k]?s.res[k].ok?'✓ ':'× ':'· ')+(i+1)+'　'+esc(byId[k].t),'jump('+i+')','listing '+(s.res[k]&&!s.res[k].ok?'red':''))).join(''))
}
function wrongBatch(){practice(session.ids.filter(k=>session.res[k]&&!session.res[k].ok),'错题重练')}
function exportSession(){
 let s=session
 download(s.title+'.txt',s.title+'\n'+s.ids.map((k,i)=>{
 let q=byId[k],r=s.res[k]
 return [i+1,source(q),q.t,q.c||'',s.a[k]||'未填写',r?r.ok?'通过':'待订正':'未核对',r?.assist?'使用辅助':'',...(!q.kind&&r?.ok?q.cases.map(([a,b])=>'输入\n'+a+'\n输出\n'+b):[])].join('\n')
 }).join('\n\n'))
}
dlg.oncancel=e=>{if(busy)e.preventDefault()}
onkeydown=e=>{
 if(page||busy||dlg.open||e.isComposing||e.repeat||e.altKey)return
 let el=e.target
 if(e.ctrlKey||e.metaKey){if(e.key==='Enter'&&el.matches('textarea.code')&&!session.done){e.preventDefault();runCode(session.exam)}return}
 if(el.matches('textarea,select'))return
 if(e.key==='Enter'&&!current().kind&&session.res[current().id]&&!session.exam&&!el.matches('button')){e.preventDefault();forward();return}
 let q=current(),r=session.res[q.id]
 if(e.key==='Enter'&&q.kind&&!session.exam){if(el.matches('button:not(.choice)'))return;e.preventDefault();if(r)forward();else check();return}
 if(el.matches('input'))return
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();jump(session.i+(e.key==='ArrowLeft'?-1:1))}
 if(q.kind&&/^[a-eA-E1-5]$/.test(e.key)){e.preventDefault();choose(Number(e.key)?Number(e.key)-1:e.key.toUpperCase().charCodeAt(0)-65)}
}
paths.push('M6 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4v5h12v5m0 4a2 2 0 1 0 0-4 2 2 0 0 0 0 4')
const units=[
 ['输入与输出','读入两个数，交换顺序输出','控制两个数之间的分隔符','108 157 E24 207 241 E28'],
 ['整除与取余','分别算出商和余数','求一个数除以 3 的余数','116 258 E12 270 175 E21'],
 ['字符串','用切片反转字符串','取出第一个字符','214 215 E37 245 313 E38'],
 ['列表与集合','统计元素个数与总和','去重后再计数','117 261 E46 161 317 E49'],
 ['分支与循环','判断分数是否及格','用循环完成累加','122 249 E57 125 323 E61'],
 ['函数','定义加法函数并返回结果','调用函数判断奇偶','181 128 E67 106 150 E68'],
 ['数据组织','生成一列平方数','按行读取矩阵并计算','136 153 M39 332 352 M43'],
 ['标准库','用 math 计算并控制小数位','从路径中提取文件名','228 330 H14 165 238 H19']
].map(([title,a,b,ids])=>({title,goals:[a,b],ids:ids.split(' ')}))
const core=units.flatMap(u=>u.ids),levels={new:'未练',wrong:'待订正',help:'借助辅助通过',solo:'独立通过'}
function level(k){
 let h=db.history[k]
 return h?.latest||(db.wrong[k]?'wrong':h?.independent?'solo':h?.right?'help':h?.tries?'wrong':'new')
}
const passed=k=>level(k)==='solo',pending=k=>!passed(k)&&level(k)!=='new'
function plan(i){
 let u=units[i],round=u.ids.slice(0,3).every(passed)?1:0
 let group=u.ids.slice(round*3,round*3+3),ids=group.filter(k=>!passed(k))
 let review=u.ids.filter(pending).slice(0,3)
 if(review.length)ids=review
 let title=u.title+' · '+(review.length?'独立重练':round?'换题复测':'基础练习')
 return {title,ids,goal:review.length?review.map(k=>type(byId[k])+'题'+(level(k)==='wrong'?'答错了':'用过辅助')).filter((v,i,a)=>a.indexOf(v)===i).join('，')+'。这次先不看提示，自己再做一遍。':'这组的目标是'+u.goals[round]+'。'}
}
function recommend(){
 if(session.guided){
  let ids=session.ids.filter(k=>!session.res[k]&&!passed(k))
  if(ids.length)return {title:session.title,ids,goal:'接着完成上次没核对的题，草稿已保留。',resume:true}
 }
 let i=units.findIndex(u=>u.ids.some(pending))
 if(i<0)i=units.findIndex(u=>!u.ids.every(passed))
 if(i<0)return {title:'基础达标，试试整卷',ids:[],goal:'分别完成一套客观卷和一套编程卷，交卷后再看错题。'}
 return plan(i)
}
function startUnit(i){
 let p=i===undefined?recommend():plan(i)
 if(p.resume){session.i=session.ids.indexOf(p.ids[0]);switchTo(db.last);return}
 if(!p.ids.length){go(2);return}
 practice(p.ids,p.title);session.guided=true;save();nav()
}
function nextStep(){
 let p=recommend(),n=p.ids.length
 let unit=units.find(u=>session.ids.every(k=>u.ids.includes(k)))
 let progress=unit?'<p>'+unit.title+' · 已独立通过 '+unit.ids.filter(passed).length+' / 6'+(unit.ids.every(passed)?'　✓ 主题达标':'')+'</p>':''
 return '<div class="step">'+progress+row('<div><small>下一步</small><br><strong>'+p.title+'</strong></div>'+btn(n?'继续练 '+n+' 题 →':'去组卷','startUnit()','solid end'))+btn('查看学习路线与进度','go(4)','flat')+'</div>'
}
function unitDetail(i){
 let u=units[i],p=plan(i)
 popup(u.title+' · '+u.ids.filter(passed).length+' / 6',u.goals.map((goal,j)=>
  '<h3 class="space">'+(j?'换题复测':'基础练习')+' · '+goal+'</h3>'+u.ids.slice(j*3,j*3+3).map(k=>
   btn('<b>'+type(byId[k])+'　</b>'+esc(byId[k].t)+sub(source(byId[k])+'　·　'+levels[level(k)]),'practice(["'+k+'"],"单题复习")','listing')).join('')).join('')+
  row(p.ids.length?btn('开始本组剩余 '+p.ids.length+' 题','startUnit('+i+')','solid'):btn('再练全部 6 题','practice(units['+i+'].ids,"'+u.title+'")','solid'),'space'))
}
function guide(){
 let p=recommend(),n=p.ids.length,c=p.ids.filter(k=>byId[k].kind).length
 let done=units.filter(u=>u.ids.every(passed)).length,solo=core.filter(passed),obj=solo.filter(k=>byId[k].kind).length
 let fresh=!Object.keys(db.history).length&&!p.resume
 let counts=[[done,8,'主题达标'],[obj,32,'客观题独立通过'],[solo.length-obj,16,'编程题独立通过']]
 let resume=!p.resume&&!session.done&&session.ids.some(k=>!session.res[k])&&(session.exam||Object.keys(session.a).length)
 main.innerHTML='<div class="row spread"><h1>学习路线</h1>'+btn('怎么算达标？','criteria()','flat')+'</div>'+
 '<section class="lead"><div class="routeLabel">'+(fresh?'第一步　/　先做 3 道摸底题':p.resume?'接着上次练':'建议下一步')+'</div><h2>'+p.title+'</h2><p>'+p.goal+'</p>'+
 row(btn(n?(p.resume?'继续':'开始')+'练 '+n+' 题 →':'去组卷模考 →','startUnit()','solid')+
 [c?c+' 道客观题':'',n-c?n-c+' 道编程题':''].filter(Boolean).join(' ＋ '),'mix')+'</section>'+
 (resume?row(sub('上次打开　'+esc(session.title))+btn('返回作答 →','go(0)','flat end')):'')+
 '<div class="meters">'+counts.map(([v,total,name])=>'<div><small>'+name+'</small><div><strong>'+v+'</strong> / '+total+'</div>'+bar(v,total)+'</div>').join('')+'</div>'+
 '<h3>我的薄弱点与进度</h3><p class="sub">每个主题练两组，每组 2 道客观题和 1 道编程题。6 题都能独立做对就达标。</p>'+
 units.map((u,i)=>{
  let count=u.ids.filter(passed).length,wrong=u.ids.filter(k=>level(k)==='wrong').length,help=u.ids.filter(k=>level(k)==='help').length
  let status=[wrong?wrong+' 题待订正':'',help?help+' 题需脱离辅助':''].filter(Boolean).join(' · ')||(count===6?'✓ 已达标':count?'还差 '+(6-count)+' 题':'未开始')
  return btn('<span class="k">0'+(i+1)+'</span><strong>'+u.title+'</strong><span class="ticks">'+u.ids.map(k=>'<i class="'+level(k)+'"></i>').join('')+'</span><span>'+count+' / 6</span><small class="'+(help+wrong?'red':count===6?'green':'')+'">'+status+'</small><span>›</span>','unitDetail('+i+')','unit')
 }).join('')+'<p class="space sub">以上按 48 道核心题统计。全题库还有更多题，可到复习本查看其他错题。</p>'+row(btn('打开复习本','go(3)')+btn('组卷模考','go(2)'))
}
function criteria(){
 popup('怎么判断掌握程度？','<p>每个主题选了 4 道客观题和 2 道编程题。先做基础练习，再换题复测。点击主题可以逐题查看。</p><p>按每题最近一次核对计算。绿色表示独立通过，橙色表示答错或用过提示、填空、示例后通过，灰色表示未练。重复做同一道题只计一次。重练时不看辅助并答对，就能转绿。</p><p>题库练习和交卷后的已答题也计入。旧记录优先看待订正标记，再看是否曾独立通过。</p><p>编程题核对测试输出。达标仅说明这组题的表现，无法预测考试分数。</p>')
}
go(4)
