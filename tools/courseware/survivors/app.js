const panel=$('#panel'),overlay=$('#overlay'),main=$('main'),dlg=$('dialog'),all=Object.fromEntries([...Q,...P].map(q=>[q.id,q]))
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const paint=s=>'<pre>'+esc(s).replace(/(&quot;.*?&quot;|'.*?'|\b(?:if|elif|for|else|in|def|return|import|from|while|try|except|as|break|continue|pass|nonlocal|finally|raise|with)\b|\b(?:input|int|float|print|range|len|str|sum|list|set|map|sorted)\b)/g,w=>w.startsWith('&')||w.startsWith("'")?'<span>'+w+'</span>':/^(input|int|float|print|range|len|str|sum|list|set|map|sorted)$/.test(w)?'<u>'+w+'</u>':'<em>'+w+'</em>')+'</pre>'
const btn=(label,js,cls='')=>'<button class="'+cls+'" onclick="'+js+'">'+label+'</button>',row=(s,cls='')=>'<div class="row '+cls+'">'+s+'</div>',tag=s=>'<span class="k">'+s+'</span>',pick=a=>a[Math.floor(Math.random()*a.length)],shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){let j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
const modes=[['◈','经典生存','15 道客观题 + 2 次编程挑战'],['ϟ','极速生存','8 道客观题 · 随时开一局'],['♜','首领讨伐','3 道读题热身 + 1 道独立编程'],['↻','宿敌复仇','重新挑战答错的题'],['∞','无尽深渊','混合挑战 · 每 8 题遇到首领'],['▤','客观题模拟','原卷 85 题'],['⌘','编程题模拟','随机 7 题'],['◇','专项练习','自选编程题']]
const colors=['#85fcff','#ff904b','#b3baff','#ff69b4','#fdf189']
const skills=[['闪电链','每轮额外弹射一个目标'],['余烬','范围灼烧，命中多得 25 能量'],['冰盾','减速怪物，抵挡一次答错'],['共鸣','连对两题后额外攻击一个目标'],['星光','扩展拾取范围，答对多得 2 星晶']]
const synergy=[[0,1,'雷火风暴'],[2,3,'冰晶回响'],[0,4,'星轨电弧'],[3,4,'星辰共振'],[1,2,'霜焰']]
function comboList(r,add=-1){
 let have=[...r.skills,add]
 return synergy.filter(([a,b])=>have.includes(a)&&have.includes(b)).map(x=>x[2])
}
const frames={
 E23:'s = input()|print(____)',E24:'a = int(input())|b = int(input())|print(____, a)',E25:'a = int(input())|b = int(input())|print(a+b, ____)',E12:'a = int(input())|b = int(input())|print(a // b, ____)',E21:'n = int(input())|print(____)',E22:'n = int(input())|if ____:|    print("yes")|else:|    print("no")',E34:'s = input()|print(____)',E37:'s = input()|print(s[____])',E40:'s = input()|print(s.____())',E46:'a = list(map(int, input().split()))|print(len(a), ____)',E49:'a = input().split()|print(len(____))',E52:'a = map(int, input().split())|print(*sorted(____))',E57:'s = int(input())|if ____:|    print("pass")|else:|    print("fail")',E61:'n = int(input())|total = 0|for i in range(1, ____):|    total += i|print(total)',E62:'n = int(input())|total = 0|for i in range(2, n+1, ____):|    total += i|print(total)',E64:'n = int(input())|p = 1|for i in range(1, n+1):|    p = ____|print(p)',E67:'def add(a,b):|    return ____|print(add(int(input()),int(input())))',E68:'def is_even(n):|    return ____|print(is_even(int(input())))',E69:'def sq(n):|    return ____|print(sq(int(input())))',M39:'n = int(input())|print(*[____ for i in range(1,n+1)])',M40:'a = map(int,input().split())|print(*[x for x in a if ____])',M41:'n = int(input())|print(*[i for i in range(____)])',E14:'import math|x = float(input())|print(math.____(x))',H19:'import os|s = input()|print(os.path.____(s))',H14:'import math|r = float(input())|print(f"{____:.2f} {math.pi:.2f}")'}
const tips={
 E23:'input 读到的字符串可以直接交给 print。',E24:'输出时交换两个变量的顺序。',E25:'第二个结果用第一个数减去第二个数。',E12:'整除得到商，用取余运算符求剩余量。',E21:'求余数时把除数 3 放在 % 的右边。',E22:'偶数除以 2 的余数是 0。',E34:'len 可以接收字符串。',E37:'切片起止留空，把步长设为负一。',E40:'strip 方法去掉两端空白。',E46:'sum 可以直接处理整数列表。',E49:'先将列表转为集合再统计。',E52:'先用 set 去重，外面的 sorted 负责排序。',E57:'临界值 60 也算达标。',E61:'range 不包含右端点，要比 n 多一。',E62:'从 2 出发，相邻偶数之间相差多少？',E64:'将已有乘积乘上本轮的 i。',E67:'在 return 后写出用两个形参表示的和。',E68:'返回余数与 0 的比较结果。',E69:'可以把 n 与自身相乘。',M39:'在 for 前写 i 的平方。',M40:'筛选条件是除以 2 的余数为 0。',M41:'注意右端点要包含 n。',E14:'math.ceil 向上取整。',H19:'os.path.basename 取最后一个文件名。',H14:'使用 math.sqrt 对 r 开平方。'}
const frameZone=k=>k==='E14'?7:all[k].z
const storage='python-survive-v1'
let db={history:{},wrong:{},stars:0,best:0,logs:[],mode:0,area:-1},run=null,ac
try{Object.assign(db,JSON.parse(localStorage.getItem(storage)||'{}'))}catch{}
function save(){try{localStorage.setItem(storage,JSON.stringify(db));$('#status').innerText='进度已保存在本机'}catch{$('#warning').innerText='浏览器未允许保存，关闭页面前请导出战绩。'}}
function beep(hz=550){if(!db.audio)return;try{ac??=new AudioContext();let o=ac.createOscillator(),g=ac.createGain();o.type='triangle';o.frequency.value=hz;g.gain.setValueAtTime(.15,ac.currentTime);g.gain.exponentialRampToValueAtTime(.001,ac.currentTime+.3);o.connect(g);g.connect(ac.destination);o.start();o.stop(ac.currentTime+.3)}catch{}}
function audioToggle(){db.audio=!db.audio;save();beep();soundText()}
function soundText(){$('#sound').textContent='音效 · '+(db.audio?'开':'关')}
function modal(title,body){dlg.innerHTML=row('<h2>'+title+'</h2>'+btn('关闭','dlg.close()','end narrow'))+body;if(!dlg.open)dlg.showModal();dlg.scrollTop=0}
function guide(){modal('生存指南','<h3>答对充能，进入战斗</h3><p>读题时怪物停下。答对后有 6 秒自动攻击，首领战 8 秒。用方向键、WASD、点击或拖动走位，金色星晶在清场时自动回收，绿色十字要主动靠近才能额外得到 30 能量。碰撞缩短 0.55 秒，学习分不受影响。</p><p>每波能放一次脉冲，金圈是范围。等怪物靠近再按空格或点按钮。全清另得 2 星晶，首领全清得 6 枚。可提前进入下一题。</p><h3>连击与复活</h3><p>每连对 3 题提升伤害，编程通过再加 1 点永久局内伤害。每 150 能量可选强化，双技能联动再加伤害。答错损失一颗心，读完解析可以马上重答一次救回生命，首次答错仍计入复盘。耗尽生命仍可练习，答对可复活。</p><p>战绩中可用累计星晶解锁角色配色。模拟考试不计战斗，另开一局会替换进度。</p>'+skills.map(([a,b])=>'<div class="line"><b>'+a+'</b>　'+b+'</div>').join(''))}
function about(){modal('题库与判定','<p>25 软件技术 2 班 · 三套客观题共 255 个题位（含重复），编程题 159 道。保留来源题号，部分题按 Python 3 修订，包括图片、缩进、输入、矩阵样例及歧义选项。</p><p>客观答案与解析为教学推导，未经官方答案表复核。多选全对计分，填空接受部分同义写法。程序按样例及自编复测的输出判定，保留行首空格，忽略行末空白。固定输出题可能仅有一组样例。按指定算法、函数定义和过程分需另行复核。</p><p>编程组卷为 4 易、2 中、1 稍难，每个知识点最多两题。使用随机练习卷，未复刻机器码或时间种子。请仅作班内自练。</p><small>本地运行 · Pyodide 0.27.7 / MPL 2.0 · <a href="https://github.com/pyodide/pyodide/tree/0.27.7" target="_blank" rel="noopener">运行时源码及许可</a> · 建议新版 Chrome 或 Edge。请只运行自己理解的代码。</small>')}
function home(){
 if(run&&!run.done)stash()
 if(arena?.active)endArena(true);arena=null;run=null;battle=boss=false;main.className='';$('#view').className='';soundText()
 zone=Math.max(db.area,0)
 overlay.innerHTML='<div class="hero"><h1>代码幸存者</h1>'+tag('CODE SURVIVORS')+'</div><div class="bottom stats">'+[[Object.keys(db.history).filter(k=>all[k].kind).length+' / 255','已练客观题'],[Object.values(db.history).filter(h=>h.solo).length+' / 159','独立通过'],[db.stars,'累计星晶']].map(([v,l])=>'<div><strong>'+v+'</strong><small>'+l+'</small></div>').join('')+'</div>'
 panel.innerHTML=row(tag('01　/　选择战区')+btn('模拟卷与题库 ↗','papers()','end flat'))+'<select aria-label="选择战区" onchange="db.area=Number(this.value);home()">'+['全域随机 · 所有知识点',...themes.map(t=>t[0]+'　/　'+t[1])].map((s,i)=>'<option value="'+(i-1)+'" '+(db.area==i-1?'selected':'')+'>'+s+'</option>').join('')+'</select><div class="menu">'+modes.slice(0,5).map(([ico,t,d],i)=>btn('<i>'+ico+'</i><span><strong>'+t+'</strong><small>'+(i===3?'待订正 '+Object.keys(db.wrong).length+' 题 · 跨战区':d)+'</small></span><span class="end">'+(db.mode===i?'◆':'')+'</span>','db.mode='+i+';home()','mode '+(db.mode===i?'on':''))).join('')+'</div>'+btn('开始挑战　→','start(db.mode)','cta full')+(db.run?btn('继续上局 · '+modes[db.run.m][1]+'　'+(db.run.i+1)+' / '+db.run.ids.length,'resume()','full actions'):'')
 save();scrollTo(0,0)
}
function papers(){modal('模拟卷与题库','<h3>客观题模拟</h3><p class="muted">每卷 85 题 · 单选 40、多选 15、填空 10、判断 20</p>'+row([1,2,3].map(n=>btn('第 '+n+' 套','start(5,'+n+')')).join(''))+'<hr><h3>编程题模拟</h3><p class="muted">按原卷型抽 7 题，可打印或另存 PDF。支持离线写程序。</p>'+row(btn('随机组卷','start(6)','cta')+btn('只生成打印卷','printPaper(compose())'))+'<hr><h3>编程专项 · 159 题</h3><select onchange="library(this.value)"><option value="">全部知识点</option>'+[...new Set(P.map(q=>q.tag))].map(t=>'<option>'+t+'</option>').join('')+'</select><div id="library"></div>');library('')}
function library(tag){$('#library').innerHTML=P.filter(q=>!tag||q.tag===tag).map(q=>'<div class="line">'+btn(q.id+'　'+esc(q.t),'start(7,\''+q.id+'\')','opt')+'<small>'+q.tag+' · '+(db.history[q.id]?.solo?'已独立通过':q.points+' 分')+'</small></div>').join('')}
function compose(){let a=[],counts={};for(let [level,num] of [['E',4],['M',2],['H',1]]){
 for(let q of shuffle(P.filter(q=>q.id[0]===level))){if(counts[q.tag]>=2)continue;a.push(q.id);counts[q.tag]=(counts[q.tag]||0)+1;if(!--num)break}
 if(num)throw Error('组卷数量不足')
}return a}
function printPaper(ids){
 const open=dlg.open;if(open)dlg.close()
 $('.paper').innerHTML='<h2>Python 编程自练卷　/　100 分</h2>班级 __________　姓名 __________　学号 __________'+ids.map((k,i)=>{let q=all[k];return '<section><strong>'+(i+1)+'　'+q.id+'　'+q.tag+'　'+q.points+' 分</strong><br>'+esc(q.t)+'<br>'+esc(q.fmt)+'<pre>输入　'+esc(q.cases[0][0]||'（无）')+'\n输出　'+esc(q.cases[0][1])+'</pre></section>'}).join('')
 window.print();if(open)dlg.showModal()
}
function least(a){return shuffle(a).sort((x,y)=>(db.history[x.id]?.n||0)-(db.history[y.id]?.n||0))}
// Reserve related items immediately before code challenges.
const pairs={
 E23:[108,142,241],E24:[242,157],E25:[341,142],E12:[116,174,270],E21:[258,270],E22:[258,202,270],
 E34:[245,309],E37:[214,215,313],E40:[335,245],E46:[147,261],E49:[161,317,361],E52:[119,317,217],
 E57:[122,126,249],E61:[125,323,169],E62:[223,323,125],E64:[129,323,125],
 E67:[150,128,106],E68:[150,181],E69:[181,128,150],
 M39:[352,153,183],M40:[352,153,383],M41:[153,183,352],H14:[330,228],E14:[151,330],H19:[165,238]
}
function wave(m){
 let pool=least(Q.filter(q=>db.area<0||db.area===q.z)),list=[],seen=new Set()
 let fr=shuffle(Object.keys(frames).filter(k=>frameZone(k)===zone))
 if(m===2){
 let target=least(P.filter(q=>q.z===zone))[0]
 return [...pool.sort((a,b)=>Number(!!b.c)-Number(!!a.c)).slice(0,3).map(q=>q.id),target.id]
 }
 let links={}
 if(m!==1)for(let j of (m===0?[6,14]:[6])){
 let f=fr[j===6?0:1],a=pool.find(q=>pairs[f].includes(+q.id)&&!seen.has(q.t+q.c))
 if(a){links[j]=a.id;seen.add(a.t+a.c)}
 }
 let types=['单选','判断','单选','多选','单选','判断','填空','单选','多选','判断','单选','填空','单选','多选','单选']
 for(let j=0;j<(m===0?15:m===1?8:7);j++){
 if(links[j])list.push(links[j])
 else{
 let q=pool.find(q=>!seen.has(q.t+q.c)&&q.kind===types[j])||pool.find(q=>!seen.has(q.t+q.c))
 if(q){seen.add(q.t+q.c);list.push(q.id)}
 }
 if(m===0&&j===6)list.push(fr[0])
 }
 if(m!==1)list.push(m===0?fr[1]:fr[0])
 return list
}
function start(m,param,confirmed=false){
 if(m===3&&!Object.keys(db.wrong).length)return modal('暂无宿敌','答错的题会自动收录到这里。')
 if(db.run&&!confirmed)return modal('替换未完成的进度？',row(btn('继续上局','resume()')+btn('另开一局','start('+m+',\''+(param||'')+'\',true)','cta')))
 dlg.close();zone=db.area<0?Math.floor(Math.random()*8):db.area
 let ids=m===5?Q.filter(q=>q.id[0]==param).map(q=>q.id):m===6?compose():m===7?[param]:m===3?shuffle(Object.keys(db.wrong)):wave(m)
 run={ids,m,i:0,zone,exam:m===5||m===6,stats:{},answers:{},help:{},draft:{},skills:[],shields:0,life:3,energy:0,kills:0,combo:0,stars:0,evo:0,earned:0}
 if(m===0){let i=ids.findIndex(k=>!all[k].kind);run.help[i]=true}
 show()
}
function stash(){if(run&&!run.done){db.run=run;save()}}
function resume(){dlg.close();run=db.run;zone=run.zone;show()}
const current=()=>all[run.ids[run.i]],letter=i=>String.fromCharCode(65+i),worth=q=>q.points||(q.kind==='多选'?2:1),source=q=>q.kind?'卷 '+q.id[0]+' · 第 '+Number(q.id.slice(1))+' 题':q.id+' · '+q.tag
function hud(){
 if(!battle){arena=null;return}
 prepareArena()
 let r=run
 overlay.innerHTML='<div class="hud">'+row(tag(themes[zone][0]+'　/　'+(boss?'BOSS':'WAVE '+(r.i+1)))+'<strong class="end gold">'+(r.life?'♥ '.repeat(r.life):'练习中')+'</strong>')+'<div class="meter"><i style="width:'+Math.min(100,r.energy/1.5)+'%"></i></div>'+row('<small>Lv.'+(r.skills.length+1)+'　能量 '+r.energy+'/150</small><b class="end">'+r.combo+' 连击</b>')+'</div><div class="bottom">'+row((r.skills.length?[...new Set(r.skills)].map(s=>'<span class="chip" style="color:'+colors[s]+'">'+skills[s][0]+' ×'+r.skills.filter(x=>x===s).length+'</span>').join(''):'')+(r.evo?'<b>进化 × '+r.evo+'</b>':'')+'<span class="end" id="tally">击败 '+r.kills+'　<span class="gold">◆ '+r.stars+'</span></span>')+'</div>'
 let st=r.stats[r.i],done=st?.round
 let label=r.level?'选择下一项强化':done?done.win?'本波全清　◆ +'+done.bonus:'本波结束':st&&!st.saved&&!st.ok?'战线受阻':boss?'首领待战　/　答对启动 8 秒战斗':'答对开战　·　移动 + 空格'
 overlay.innerHTML+='<div id="arenaInfo">'+label+'</div>'
 $('#view').classList.toggle('active',!!arena.active)
}
function show(){
 let r=run,q=current(),i=r.i,code=!q.kind
 battle=!r.exam;boss=code||i===r.ids.length-1;main.className=r.exam?'single':code?'coding':'';$('#view').className='play';hud()
 panel.innerHTML=row(tag(modes[r.m][1]+'　'+(i+1)+' / '+r.ids.length)+(r.exam?btn('答题卡','sheet()','end narrow')+btn('交卷','submitExam()','narrow'):btn('保存退出','home()','end flat')))+(r.m===6?btn('打印本卷','printPaper(run.ids)','narrow actions'):'')
 if(r.level){upgrade();scrollTo(0,0);return}
 panel.innerHTML+='<div class="meter"><i style="width:'+100*(i+1)/r.ids.length+'%"></i></div>'+row('<small>'+source(q)+'</small><b class="end">'+(q.kind||'编程')+' · '+worth(q)+' 分</b>')+'<div class="question">'+esc(q.t)+'</div>'+(q.c?paint(q.c):'')+'<div id="field"></div><div id="result" aria-live="polite"></div><div id="actions" class="row actions"></div>'
 if(code)editor();else options()
 if(r.stats[i]&&!r.rescue)feedback()
 else if(r.exam)$('#actions').innerHTML=(i?btn('上一题','jump(run.i-1)'):'')+(i+1<r.ids.length?btn('下一题 →','jump(run.i+1)','cta end'):btn('核对交卷','submitExam()','cta end'))
 else if(r.rescue)$('#actions').innerHTML=btn('放弃救援','rescueCheck(true)','flat')+btn('重答救援 →','rescueCheck(false)','cta end')
 else $('#actions').innerHTML=btn('暂时跳过','mark(false,true)','flat')+btn(code?'运行并核对 →':'确认作答 →',code?'testCode()':'check()','cta end')
 stash();scrollTo(0,0)
}
function options(){
 let q=current(),a=run.answers[run.i]||'',locked=!run.rescue&&run.stats[run.i]
 $('#field').innerHTML=q.o.length?q.o.map((o,i)=>{let l=letter(i);return btn('<b>'+l+'</b><span>'+esc(o)+'</span>','choose('+i+')','opt '+(locked?q.a.includes(l)?'right':a.includes(l)?'wrong':'':a.includes(l)?'on':''))}).join(''):'<input id="blank" aria-label="填空" placeholder="填写答案" value="'+esc(a)+'" '+(locked?'readonly':'')+' oninput="writeAnswer(this.value)" onkeydown="if(event.key===\'Enter\'&&!event.isComposing&&!run.exam&&!run.stats[run.i])check()">'
}
function choose(i){if(run.stats[run.i]&&!run.rescue)return;let l=letter(i),a=run.answers[run.i]||'';writeAnswer(current().kind==='多选'?a.includes(l)?a.replace(l,''):[...a,l].sort().join(''):l);options()}
function writeAnswer(x){run.answers[run.i]=x;stash()}
function judge(q,a=''){
 if(q.o.length)return a===q.a
 const norm=s=>{s=s.trim().replace(/[，]/g,',').replace(/\s+/g,' ');if(q.id==='256')return s.replace(/\s/g,'')
 if(q.id==='364')return s.replace(/[\s,、；;]+/g,' ');if(['165','264','356'].includes(q.id))return s.replace(/\(\)$/,'');return s.replace(/^(['"])(.*)\1$/,'$2')}
 return q.a.split('|').some(v=>norm(v)===norm(a))
}
function check(){if(!run.answers[run.i]?.trim())return $('#result').innerText='请先作答。';mark(judge(current(),run.answers[run.i]))}
function editor(){
 let r=run,q=current(),i=r.i,a=r.answers[i]??(r.help[i]?frames[q.id].replaceAll('|','\n'):'')
 $('#field').innerHTML='<small>'+esc(q.fmt)+'</small><div class="pair previews">'+['样例输入','样例输出'].map((l,j)=>'<div><small>'+l+'</small><pre>'+esc(q.cases[0][j]||'（无）')+'</pre></div>').join('')+'</div>'+row('<b>main.py</b>'+(frames[q.id]&&!r.exam&&!r.stats[i]?btn(r.help[i]?'切回独立编辑':'关键行填空','toggleFrame()','end narrow'):'')+btn('下载源码','downloadCode()','narrow'))+(r.help[i]?'<small>用表达式替换 ____，本题记为辅助练习。</small>':'')+'<textarea aria-label="Python 源码" spellcheck="false" autocapitalize="off" autocomplete="off" placeholder="在此输入 Python 代码，支持 Tab 缩进" oninput="writeAnswer(this.value)" '+(r.stats[i]?'readonly':'')+'>'+esc(a)+'</textarea><small>离线 Python · '+q.cases.length+' 组输出检查，算法要求另行核对</small>'
 if(!r.exam&&r.help[i]&&tips[q.id])$('#field').insertAdjacentHTML('beforeend','<details><summary>卡住了？查看提示</summary>'+tips[q.id]+'</details>')
 if(r.help[i]){r.used??={};r.used[i]=true}
 if(!r.stats[i])writeAnswer(a)
 $('textarea').onkeydown=e=>{let el=e.target;if(el.readOnly)return
 if(e.key==='Tab'||e.key==='Enter'&&!e.isComposing){e.preventDefault();let last=el.value.slice(0,el.selectionStart).split('\n').pop();el.setRangeText(e.key==='Tab'?'    ':'\n'+last.match(/^ */)[0]+(last.trimEnd().endsWith(':')?'    ':''),el.selectionStart,el.selectionEnd,'end');writeAnswer(el.value)}}
}
function toggleFrame(){let r=run,i=r.i,tmp=r.answers[i];r.answers[i]=r.draft[i];r.draft[i]=tmp;r.help[i]=!r.help[i];r.used??={};r.used[i]=true;editor();$('#result').innerHTML=''}
async function python(code,inputs){
 try{
 let raw=Uint8Array.from(atob(runtime[0]),c=>c.charCodeAt(0))
 let js=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).blob()
 let url=URL.createObjectURL(new Blob([js],{type:'text/javascript'}))
 return await new Promise(resolve=>{
 let w=new Worker(url),timer
 const close=result=>{clearTimeout(timer);w.terminate();URL.revokeObjectURL(url);resolve(result)}
 timer=setTimeout(()=>close({error:'运行时加载超时，请重试。'}),25000)
 w.onerror=e=>close({error:e.message||'浏览器无法运行，请使用新版 Chrome。'})
 w.onmessage=e=>{if(e.data.ready){clearTimeout(timer);timer=setTimeout(()=>close({results:[{err:'超时 · 请检查循环条件或递归出口。'}]}),4000)}else close(e.data)}
 w.postMessage({assets:runtime[1],inputs,code})
 })
 }catch(e){return {error:String(e)}}
}
async function evaluate(q,code){
 if(!code?.trim())return {ok:false,info:'未填写程序'}
 let {results,error}=await python(code,q.cases.map(x=>x[0]))
 if(error||!Array.isArray(results))throw Error(error||'运行时错误')
 let clean=s=>s.replace(/[ \t]+$/gm,'').replace(/\n+$/,'')
 for(let [i,[input,target]] of q.cases.entries()){
 let r=results[i]
 if(r?.err){let advice={SyntaxError:'检查冒号、括号和引号',IndentationError:'检查语句块的缩进',NameError:'检查变量拼写和定义顺序',ValueError:'检查转换前的输入格式',EOFError:'检查读取次数和输入行数',TypeError:'检查运算两侧的类型',IndexError:'检查下标范围'}
 return {ok:false,info:esc(r.err)+'<p>'+esc(advice[r.err.split(' ')[0]]||'对照题目检查这一行和输入数据。')+'</p>'}}
 if(!r||clean(r.out)!==clean(target))return {ok:false,info:'第 '+(i+1)+' 组未通过，核对空格和换行。<pre>输入\n'+esc(input||'（空）')+'\n预期\n'+esc(target)+'\n实际\n'+esc(r?.out||'（无输出）')+'</pre>'}
 }
 return {ok:true,info:q.cases.length+' 组输出一致。请再核对题目要求的函数或算法。'}
}
let busy=false
async function testCode(){
 if(busy)return
 let r=run,i=r.i,q=current(),code=r.answers[i];if(!code?.trim()||r.help[i]&&code.includes('____'))return $('#result').innerText='请先完成代码。'
 busy=true;$('#result').innerText='正在本机运行 Python…';$('#actions').innerHTML='';$('#field').inert=true
 try{
 let res=await evaluate(q,code);if(run!==r||i!==r.i||r.stats[i])return
 if(res.ok)mark(true,false,res.info)
 else{r.failed??={};if(!r.failed[i])logAttempt(q,false,false);r.failed[i]=true;stash();show();$('#result').innerHTML='<div class="feedback bad">'+res.info+'</div>';$('#result').scrollIntoView({block:'nearest'})}
 }catch(e){if(run===r){show();$('#result').innerText='无法判题，未扣分。'+e.message}}finally{busy=false}
}
function logAttempt(q,ok,help){
 let h=db.history[q.id]??={n:0,hits:0};h.n++;if(ok){h.hits++;if(!q.kind&&!help)h.solo=true;if(db.wrong[q.id]&&!--db.wrong[q.id])delete db.wrong[q.id]}
 else db.wrong[q.id]=2
}
function mark(ok,skip=false,info=''){
 let r=run,i=r.i,q=current();if(r.stats[i]||busy&&skip)return
 let help=r.help[i]||r.used?.[i]||false
 r.stats[i]={ok,skip,info,help}
 let st=r.stats[i];st.original=r.answers[i];st.before=r.life;st.guard=r.shields
 if(!skip)logAttempt(q,ok,help);else db.wrong[q.id]=2
 let extra=s=>r.skills.filter(v=>v===s).length
 if(ok){
  r.combo++;if(!q.kind)r.evo++
  st.xp=(!q.kind?120:worth(q)*65)+extra(1)*25
  r.energy+=st.xp
  st.gain=(q.kind?worth(q):help?4:9)+extra(4)*2
  r.stars+=st.gain;db.stars+=st.gain
  if(!r.life){r.life=1;st.revived=true}
 }else if(!skip){
  if(r.shields)r.shields--
  else{r.life=Math.max(0,r.life-1);r.combo=0}
 }
 show();launch();hud();feedback();updateArena();stash()
 beep(ok?660:185)
}
function rescue(){
 let r=run
 r.rescue=true;r.answers[r.i]='';show()
}
function rescueCheck(giveUp){
 let r=run,s=r.stats[r.i],a=r.answers[r.i]
 if(!giveUp&&!a.trim())return $('#result').innerText='请先作答。'
 s.tried=true;s.saved=!giveUp&&judge(current(),a);r.rescue=false;r.answers[r.i]=s.original
 if(s.saved){
  r.life=Math.min(3,Math.max(1,s.before));r.energy+=35
  beep(784);show();launch();hud();feedback();updateArena()
 }else{beep(160);show()}
 stash()
}
function explanation(q,stat,a=''){
 if(!q.kind)return (stat.info||'未完成')+(stat.help?'<small>本题使用过填空辅助</small>':'')
 if(stat.ok)return '<b>答对了　'+esc(a)+'</b><p>'+esc(q.why)+'</p>'
 let diff=q.o.map((text,i)=>{
  let k=letter(i)
  if(a.includes(k)===q.a.includes(k))return ''
  return '<div class="'+(a.includes(k)?'bad':'mint')+'">'+(a.includes(k)?'误选':q.kind==='多选'?'漏选':'应选')+' '+k+'　'+esc(text)+'</div>'
 }).join('')
 return '<p>'+esc(q.why)+'</p>'+diff+'<b>参考答案　'+esc(q.a.split('|')[0])+'</b>　首次作答　'+esc(a||'未作答')
}
function feedback(){
 let r=run,i=r.i,stat=r.stats[i],q=current(),t=stat.round,live=arena.active
 let title=stat.saved?'救援成功':stat.skip?'已加入宿敌':stat.ok?(stat.revived?'重新上阵':!q.kind?'编程通过 · 火力进化':r.combo>=3?r.combo+' 连击！':'回答正确'):stat.tried?'本题留待复习':stat.guard?'冰盾抵挡了失误':'答错了 · 再看一步'
 let delta=stat.saved?'救援能量 +35　首次错误保留':stat.ok?'能量 +'+(stat.xp||0)+'　星晶 +'+(stat.gain||0)+(q.kind?'':'　伤害 +1'):stat.skip?'可在宿敌复仇中重做':stat.guard?'冰盾 −1　连击保留':stat.before>0?'生命 −1　连击中断':'下次答对即可复活'
 let canSave=!stat.ok&&!stat.skip&&!stat.tried&&q.kind&&stat.before!==undefined
 let nextText=i===r.ids.length-1&&r.m!==4?'本局结算':r.energy>=150?'选择强化 →':'下一波 →'
 let more=(r.m===4?btn('结束并结算','finish()','flat'):'')
 let review='<details class="line"><summary>回看原题</summary><p class="question">'+esc(q.t)+'</p>'+(q.c?paint(q.c):'')+(q.kind?q.o.map((o,j)=>'<div class="'+(q.a.includes(letter(j))?'mint':'')+'">'+letter(j)+'　'+esc(o)+'</div>').join(''):paint(r.answers[i]||'未作答')+btn('下载源码','downloadCode()','narrow'))+'</details>'
 panel.innerHTML=row(tag(modes[r.m][1]+'　'+(i+1)+' / '+r.ids.length)+btn('保存退出','home()','end flat'))+
 '<div class="report '+(stat.ok||stat.saved?'':'loss')+'"><h2>'+title+'</h2><strong>'+delta+'</strong></div>'+
 (live?'<h3>抢绿色能量，等怪进圈再放脉冲</h3><p class="muted">拖动或用方向键走位，拾取绿色十字 +30 能量。碰撞会缩短战斗时间。</p>'+'<button class="cta full" id="cast" onclick="pulse()">释放脉冲　SPACE</button>':'')+
 (t?'<div id="live" class="line gold">击败 '+t.kills+' / '+t.total+'　拾取 ◆ '+t.gems+(t.cell?'　能量 +30':'')+(t.hits?'　碰撞 '+t.hits:'')+'</div>':'')+
 ((t&&t.win&&!live)?'<h3 class="gold">'+(boss?'首领已击败':'全清奖励')+'　◆ +'+t.bonus+'</h3>':'')+'<div class="feedback" id="result" aria-live="polite">'+explanation(q,stat,r.answers[i])+'</div>'+
 (canSave?btn(stat.guard?'再答一次 · 争取能量':'再答一次 · 救回生命','rescue()','cta full'):'')+
 row(btn(live?'提前撤离，进入下一步':nextText,'advance()',canSave||live?'flat full':'cta full')+more,'actions')+review
}
function advance(){
 if(arena?.active)endArena(true);
 if(run.i===run.ids.length-1&&run.m!==4)return finish()
 if(run.energy>=150){run.level=shuffle([0,1,2,3,4]).slice(0,3);stash();return show()}
 next()
}
function upgrade(){panel.innerHTML=tag('LEVEL UP　/　'+(run.skills.length+2))+'<h2>选择本次强化</h2><p class="muted">效果持续到本局结束，可以重复叠加。</p>'+run.level.map(s=>btn('<i style="color:'+colors[s]+'">◆</i><span><strong>'+skills[s][0]+'</strong><small>'+skills[s][1]+'</small></span>','gain('+s+')','mode full actions')).join('')}
function gain(s){run.skills.push(s);if(s===2)run.shields++;run.energy-=150;run.level=null;beep(880);next()}
function next(){arena=null;if(++run.i===run.ids.length)run.ids.push(...wave(4));show()}
function jump(i){dlg.close();run.i=i;show()}
function filled(r,i){return !!r.answers[i]?.trim()}
function sheet(){let r=run;modal('答题卡','<p>绿色表示已填写。</p><div class="grid">'+r.ids.map((k,i)=>btn(i+1,'jump('+i+')',filled(r,i)?'on':'')).join('')+'</div>')}
function submitExam(){let n=run.ids.filter((_,i)=>!filled(run,i)).length;modal('确认交卷？','<p>还剩 '+n+' 道未作答，交卷后显示结果。</p>'+row(btn('返回检查','dlg.close()')+btn('确认交卷','grade()','cta')))}
async function grade(){
 let r=run;dlg.oncancel=e=>e.preventDefault()
 try{
 let stats={}
 for(let [i,k] of r.ids.entries()){
 let q=all[k],a=r.answers[i]
 dlg.innerText='本机判题中　'+(i+1)+' / '+r.ids.length
 stats[i]=q.kind?{ok:judge(q,a)}:await evaluate(q,a)
 }
 r.stats=stats;r.ids.forEach((k,i)=>logAttempt(all[k],r.stats[i].ok,false))
 dlg.close();finish()
 }catch(e){modal('未交卷，进度已保留',esc(e.message))}finally{dlg.oncancel=null}
}
function finish(){
 if(arena?.active)endArena(true);arena=null;let r=run;r.done=true;delete db.run;let n=Object.keys(r.stats).length,ok=0,total=0,score=0,miss=[],solo=0
 let review=r.ids.slice(0,n).map((k,i)=>{
 let q=all[k],s=r.stats[i];total+=worth(q);if(s.ok){ok++;score+=worth(q);if(!q.kind&&!s.help)solo++}else miss.push(k)
 return '<details class="line"><summary class="'+(s.ok?'mint':'bad')+'">'+(s.ok?'✓':'×')+'　'+(i+1)+' · '+source(q)+'　'+esc(q.t)+'</summary>'+(q.c?paint(q.c):'')+(q.kind?q.o.map((o,j)=>'<div>'+letter(j)+'　'+esc(o)+'</div>').join(''):paint(r.answers[i]||'未作答'))+explanation(q,s,r.answers[i])+'</details>'
 }).join('')
 db.best=Math.max(db.best,r.kills);db.logs.unshift({time:new Date().toLocaleString(),mode:modes[r.m][1],ok,n,score,total,solo,kills:r.kills,miss});db.logs=db.logs.slice(0,50);save()
 battle=false;main.className='single'
 panel.innerHTML=tag('RESULTS　/　'+modes[r.m][1])+(r.exam?'':'<div class="report"><h2>'+((r.clears||0)>0?'全清 '+r.clears+' 波':'本次战斗结束')+'　首领战胜利 '+(r.bosses||0)+' 次</h2>击败 '+r.kills+' 只　'+(comboList(r).join(' · ')||'星晶 +'+r.stars)+'</div>')+'<h2>'+(r.exam?'自测 '+score+' / '+total+' 分':'本局命中 '+ok+' / '+n)+'</h2><p>独立编程通过 '+solo+' 题　'+(r.exam?'程序仅按输出估分，多选全对计分。':'击败 '+r.kills+'　星晶 +'+r.stars+'　'+(r.life?'':'练习完成'))+'</p>'+row(btn('返回大厅','home()','cta')+(miss.length?btn('再练错题','retry()'):'')+btn('下载本局记录','exportRun()'))+'<p class="muted actions">展开题目查看作答和解析。课堂提交请将源码和运行结果交到练习系统。</p>'+review
 scrollTo(0,0)
}
function retry(){let a=db.logs[0].miss;start(3);if(run&&!run.done){run.ids=a;show()}}
function download(name,data){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'text/plain;charset=utf-8'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2500)}
function downloadCode(){download('main.py',run.answers[run.i]||'')}
function exportRun(){download('本局自练记录.txt',JSON.stringify({summary:db.logs[0],items:run.ids.slice(0,Object.keys(run.stats).length).map((k,i)=>({id:k,answer:run.answers[i],passed:run.stats[i].ok,assisted:!!run.stats[i].help}))},null,2))}
function records(){modal('生存战绩','<p>累计星晶 '+db.stars+'　最高击败 '+db.best+'　宿敌 '+Object.keys(db.wrong).length+'</p>'+row(['薄荷','琥珀','樱粉'].map((s,i)=>btn(s+(db.stars<i*30?' · '+i*30+' 星晶':''),'skin('+i+')',(db.skin||0)===i?'on':'')).join(''))+themes.map((t,i)=>{let bank=Q.filter(q=>q.z===i),hits=bank.filter(q=>db.history[q.id]?.hits).length;return '<div class="line">'+t[1]+'　'+hits+' / '+bank.length+' 题曾答对<div class="meter"><i style="width:'+100*hits/bank.length+'%"></i></div></div>'}).join('')+'<h3 class="actions">最近对局</h3>'+db.logs.map(l=>'<div class="line">'+l.mode+'　'+l.ok+'/'+l.n+'　独立编程 '+l.solo+'<br><small>'+l.time+'</small></div>').join('')+btn('导出战绩','download(\'自练战绩.json\',JSON.stringify(db.logs,null,2))','actions'))}
function skin(i){if(db.stars>=30*i){db.skin=i;save();records()}}
home()
