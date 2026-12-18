const aliases=['我卡了','我没开麦','我在路上']
let state,config={sound:true,scare:true,film:true},audio,bus,subTimer,busy=false
const key='lab404.v1'
try{state=JSON.parse(localStorage.getItem(key));Object.assign(config,JSON.parse(localStorage.getItem(key+'.settings')))}catch{}
if(state&&state.stage<7)$('#enter').textContent='继续值班　→'
document.body.classList.toggle('clean',!config.film)
function save(){
 try{if(state)localStorage.setItem(key,JSON.stringify(state));localStorage.setItem(key+'.settings',JSON.stringify(config))}
 catch{$('#hint').textContent='浏览器未允许本地保存，本次进度仅在当前页面有效。'}
}
function sound(){
 if(!config.sound){if(bus)bus.gain.value=0;return}
 try{
 if(!audio){
 audio=new AudioContext();bus=audio.createGain();bus.connect(audio.destination)
 for(let n of [49,98.7,148]){
 let o=audio.createOscillator(),g=audio.createGain();o.frequency.value=n;g.gain.value=.029;o.connect(g);g.connect(bus);o.start()
 }
 let buf=audio.createBuffer(1,audio.sampleRate*4,audio.sampleRate),noise=buf.getChannelData(0)
 for(let i=0;i<noise.length;i++)noise[i]=Math.random()*2-1
 let source=audio.createBufferSource(),f=audio.createBiquadFilter(),g=audio.createGain()
 source.buffer=buf;source.loop=true;f.frequency.value=1100;g.gain.value=.043;source.connect(f);f.connect(g);g.connect(bus);source.start()
 }
 audio.resume();bus.gain.value=.65
 }catch{}
}
function tone(hz=600,d=.14,v=.08,type='sine'){
 if(!config.sound||!audio||!bus)return
 let o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime
 o.type=type;o.frequency.setValueAtTime(hz,t);o.frequency.exponentialRampToValueAtTime(hz*.7,t+d)
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0001,t+d)
 o.connect(g);g.connect(bus);o.start();o.stop(t+d)
}
function say(text,ms=5200){clearTimeout(subTimer);$('#sub').innerText=text;subTimer=setTimeout(()=>$('#sub').innerText='',ms)}
function eerie(){if(!config.scare)return;shock=performance.now()/1000;tone(69,1.9,.2,'triangle');setTimeout(()=>tone(101,.5,.07),500)}
function popup(name,html,tag='404  /  夜间值班'){
 pressed={};drag=null;clearTimeout(subTimer);$('#sub').innerText=''
 $('section').innerHTML='<div class="label">'+tag+'</div><h2>'+name+'</h2>'+html
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
function btn(s,fn,hot=false){return '<button class="'+(hot?'primary':'')+'" onclick="'+esc(fn.replaceAll('\n','\\n'))+'">'+s+'</button>'}
function settings(){
 popup('录像设置','<p>用 WASD 或方向键移动，左右方向键转身，拖动画面环视。点击场景里的实物，或对准后按 E。手机可用左下角方向键。按 J 查线索。</p><div class="row">'+['sound','scare','film'].map((k,i)=>btn(['声音','人影与暗灯','录像纹理'][i]+' · '+(config[k]?'开':'关'),"toggle('"+k+"')")).join('')+'</div><p>不设倒计时。惊悚效果可以关闭，剧情和题目不变。推荐使用桌面 Chrome。</p>'+btn('返回','modal.close()',true)+(state?' '+btn('重新开局','restart()'):'')+'<p><small>班内自练 · 样题经改写，答案未经官方答案表核定。编程题只核对输出，不评算法步骤。Three.js MIT · Pyodide 0.27.7 MPL-2.0</small></p>')
}
function toggle(k){config[k]=!config[k];document.body.classList.toggle('clean',!config.film);sound();save();settings()}
function restart(){popup('重新值班？','<p>本次进度会被替换，新一轮的机位和题目会变化。</p>'+btn('取消','modal.close()')+' '+btn('重新开始','begin(true)',true))}
const pick=a=>a[Math.floor(Math.random()*a.length)],pad=n=>String(n).padStart(2,'0')
function begin(fresh=false){
 if(busy)return
 modal.close();sound()
 if(!state||fresh||state.stage===7){
 let first=!state,skip=first?3:pick([2,3,4,5]),ids=first?[8,6,9]:[pick([7,8]),pick([10,11]),pick([9,12])]
 state={stage:0,skip,ids,seen:[],seq:0,quiz:[pick(['125','223','323','378']),pick(['161','317','361','221'])],idx:0,miss:[],attempt:0,draft:'',help:false,events:[]}
 }
 playing=true;$('#title').hidden=true;$('#hud').hidden=false
 camera.position.set(0,1.62,6.2);yaw=0;pitch=-.11
 refresh();say(state.stage?'门卫：还没走？今晚系统又报多了一个人。':'门卫：麻烦核对一下在线名单。\n奇怪，最后那位刚才不是跟你一起出去了吗？',6800)
}
function change(o,m){
 let old=o.material;o.material=m;old.map?.dispose();old.dispose()
}
const goals=['查看讲台后方的点名板','点选前六台中不该在线的机器','取走左前方打印机吐出的纸条','按纸条顺序点选三台电脑','到讲台教师机核验两条记录','在教师机修复重复签到','去讲台右边的出口','交接完成']
function refresh(){
 save()
 let s=state.stage
 $('#task').innerHTML='<small>机房 404　/　0'+Math.min(7,s+1)+'　</small><b>'+goals[s]+(s===3?'　'+state.seq+'/3':'')+'</b>'
 let msg=['点击查看  /  点名程序','出勤核查中','打印任务：1 份','请按顺序断开连接','教师机  /  发现重复签到','在线 13 人　座位 12 个','允许离场','已结束'][s]
 change(chalk,label(msg,s>=4&&s<6?'#451819':'#133731',s>=4&&s<6?'#ffb5a1':'#c2e4c3',92,1024,310))
 let jokes=['这次一定','我没动代码','怎么又是我','已读不回','好好好','正在撤回','能跑就行','上次还好好的','是人机吗','收到请回复','在我电脑上能跑','我先走了']
 for(let o of stations){
 let i=o.id,off=i===state.skip&&s>=2||state.ids.slice().reverse().slice(0,state.seq).includes(i)
 let m=i==='desk'?'ADMIN':pad(i),txt=s<2?(i==='desk'?'门禁服务':'在线'):(i==='desk'?'核验异常':jokes[i-1])
 if(s===3&&state.ids.includes(i))txt=aliases[state.ids.indexOf(i)]
 if(s===6){txt='已下线';off=true}
 change(o.screen,off?label('OFFLINE','#050709','#325049',42):display(m,txt,s>=2&&s<6))
 }
 sheet.scale.z=s===2?.81:.17;sheet.position.z=s===2?-5.45:-5.78
 change(exitSign,label(s===6?'请 推 门 →':'安全出口 →','#187b48','#efffcd',76))
}
function step(n,text,scare=false){
 modal.close();state.stage=n;state.events.push(text);refresh();say(text);tone(768)
 if(scare)eerie()
}
function roll(){
 return '<p>前六台机器都亮着。值班脚本里有一台根本没被点到，找到它，手动断开。</p><pre>for i in range(1, 7):\n    if i == '+state.skip+':\n        continue\n    print(i)</pre>'
}
function receipt(){
 return '<p>三台电脑冒用你的账号发了消息。去后两排看屏幕，按程序输出的顺序，断开对应的电脑。</p><pre>msgs = ["我卡了", "我没开麦", "我在路上"]\nfor msg in msgs[::-1]:\n    print(msg)</pre><p>已断开　'+(state.ids.slice().reverse().slice(0,state.seq).map(pad).join(' → ')||'无')+'</p>'+
 '<p>查到的发言人　'+((state.seen||[]).map(k=>pad(k)+'「'+aliases[state.ids.indexOf(k)]+'」').join('、')||'暂未发现')+'</p>'
}
function journal(){
 let s=state.stage
 popup('值班记录', '<b>'+goals[s]+'</b>'+(s===1?roll():s===3?receipt():'')+
 '<pre>             黑板\n打印机       教师机       出口\n\n  01   02       03   04\n  05   06       07   08\n  09   10       11   12\n            起点</pre>'+
 (state.events.length?'<p>'+state.events.map(esc).join('<br>')+'</p>':'')+
 (s===1||s===3?'<details><summary>需要提示</summary>'+(s===1?'continue 只跳过本轮的 print，查看条件中的 i。':'步长 −1，从最后一个元素往前读。')+'</details>':'')+
 '<div class="row">'+btn('回到过道面向讲台','recenter()')+btn('继续调查','modal.close()',true)+'</div>')
}
function recenter(){modal.close();camera.position.set(0,1.62,5.8);yaw=0;pitch=-.12}
function interact(o){
 if(!o||!playing||modal.open||busy)return
 let s=state.stage,k=o.id;tone(390,.07)
 if(k==='board'){
 if(s>1)return journal()
 return popup('点名册上少了谁？',roll()+btn('去查机位',"step(1,'班长：名单里少的那台，刚才发了一句「到」。')",true),'教室前墙  /  点名记录')
 }
 if(k==='door'){
 if(s===6)return endingChoice()
 return say('门禁：请最后一位同学关机。\n'+goals[s])
 }
 if(k==='print'){
 if(s===2||s===3)return popup('打印时间　明天 00:01',receipt()+btn('记入值班记录',s===2?"step(3,'打印机：缺纸。已为你打印一张缺纸通知。\n后两排的屏幕亮了。',true)":"modal.close()",true),'打印队列  /  最终版_真的最终版.py')
 return say(s<2?'打印机正在等点名结果。':'打印机：已取消取消打印。')
 }
 if(k==='desk'){
 if(s===4)return quiz()
 if(s===5)return coding()
 return say(s<4?'教师机已锁定。'+goals[s]:'教师机：总人数已恢复，门禁解除。')
 }
 if(s===1){
 if(k!==state.skip){state.miss.push('点名 · '+pad(k));save();return say(k>6?'点名只查 01 到 06 号。':'这台确实打印了 '+k+'。被 continue 跳过的是哪台？')}
 step(2,'班群（13 人）：你把谁踢了？\n左前方传来一阵打印声。',true)
 for(let i=0;i<7;i++)setTimeout(()=>tone(155+i*16,.17,.045,'sawtooth'),i*110)
 return
 }
 if(s===3){
 let j=state.ids.indexOf(k)
 if(j<0)return say(pad(k)+' 号不是发言人。对照打印纸上的三句话再找找。')
 if(state.ids.slice().reverse().slice(0,state.seq).includes(k))return say('电源已切断。音箱里有人小声说了一句「谢谢」。')
 state.seen??=[]
 if(!state.seen.includes(k))state.seen.push(k)
 save()
 return popup('「'+aliases[j]+'」','<p>发送人：你　/　'+pad(k)+' 号机</p>'+receipt()+'<div class="row">'+btn('先不动它','modal.close()')+btn('断开这台电脑','unplug('+k+')',true)+'</div>','班群  /  你在其他设备上登录了')
 }
 say(pad(k)+' 号机：'+(s===0?'先看黑板，我也不知道谁没来。':s===2?'你听见打印机了吗？':goals[s]))
}
function unplug(k){
 modal.close()
 let correct=state.ids.slice().reverse()
 if(k!==correct[state.seq]){
 state.miss.push('断网 · '+pad(k));save();eerie()
 return say('顺序不对，已有进度保留。\n按 J 重看纸条，步长 −1 要从末尾向前读。')
 }
 state.seq++;refresh()
 if(state.seq===3)return step(4,'广播：机房目前无人。\n请在场的各位保持安静。',true)
 tone(800);say(pad(k)+' 号已断开　/　还剩 '+(3-state.seq)+' 台')
}
let selection=''
function quiz(){
 let q=Q.find(o=>o.id===state.quiz[state.idx]);selection=''
 popup('异常记录 '+(state.idx+1)+' / 2','<p>'+esc(q.t)+'</p>'+(q.c?'<pre>'+esc(q.c)+'</pre>':'')+
 q.o.map((o,i)=>'<button class="answer" onclick="selectAnswer('+i+',this)">'+String.fromCharCode(65+i)+'　'+esc(o)+'</button>').join('')+'<div id="feedback"></div>'+btn('确认记录','submitQuiz()',true),'教师机  /  客观题 · '+q.kind)
}
function selectAnswer(i,el){
 for(let o of document.querySelectorAll('.answer'))o.classList.remove('on')
 el.classList.add('on');selection=String.fromCharCode(i+65)
}
function submitQuiz(){
 let q=Q.find(o=>o.id===state.quiz[state.idx])
 if(!selection)return $('#feedback').innerText='请选择一项。'
 if(selection!==q.a){state.miss.push(q.id);save();tone(112,.4);$('#feedback').innerText='记录矛盾。'+q.why;return}
 state.idx++;tone(880)
 if(state.idx===2)return step(5,'同一个学号签到了两次。\n请在教师机修复人数统计。',true)
 save();popup('记录已核实','<p>'+esc(q.why)+'</p><p>班群：我就说有个人在用分身签到。</p>'+btn('核对第二条','quiz()',true))
}
function coding(){
 popup('十三条签到，十二台机器','<p>输入一行用空格隔开的十进制学号，输出不同学号的个数。请用程序验证人数，门禁才能恢复。</p><pre>输入　1 2 2 3 3 3\n输出　3</pre><div class="row"><b>main.py</b>'+btn('关键行填空','scaffold()')+btn('下载源码','download()')+'</div><textarea spellcheck="false" aria-label="Python 程序" placeholder="写完整程序，或上方切换填空" oninput="state.draft=this.value;save()">'+esc(state.draft)+'</textarea><div id="feedback"></div>'+btn('运行并修复门禁','runCode()',true)+'<p><small>按输出判定。替换填空中的 ____ 。可重复调试。</small></p>','教师机  /  E49 · 集合去重')
 $('textarea').onkeydown=e=>{if(e.key==='Tab'){e.preventDefault();e.target.setRangeText('    ',e.target.selectionStart,e.target.selectionEnd,'end');state.draft=e.target.value;save()}}
}
function scaffold(){
 if(busy)return
 let old=state.draft
 state.draft=state.other??'nums = list(map(int, input().split()))\nprint(len(____))'
 state.other=old;state.help=true;save();coding()
 $('#feedback').innerText='提示：集合 set 会合并相同的学号。再点一次可换回原稿。'
}
let checks=[...P.find(q=>q.id==='E49').cases,['1 2 3 4 5 6 7 8 9 10 11 12 3','12']]
async function runCode(){
 if(busy)return
 let code=state.draft
 if(!code.trim()||code.includes('____'))return $('#feedback').innerText='请先填完程序。'
 busy=true;state.attempt++;save();$('textarea').readOnly=true;$('#feedback').innerText='正在本机运行 Python…';$('#close').disabled=true
 try{
 let r=await evaluate({cases:checks},code)
 if(!r.ok){tone(135,.3);$('#feedback').innerHTML=r.info;return}
 step(6,'去重完成：应到 12 人，实到 12 人。\n门禁：那你是谁？',true)
 }catch(e){$('#feedback').innerText='运行环境异常，可重试。'+e.message}
 finally{busy=false;$('#close').disabled=false;if($('textarea'))$('textarea').readOnly=false}
}
modal.oncancel=e=>{if(busy)e.preventDefault()}
modal.onclose=()=>{drag=null}
function download(){
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([state.draft],{type:'text/plain'}));a.download='main.py';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function endingChoice(){
 popup('门已经开了','<p>身后传来你自己的声音。</p><p>“同学，能不能帮我也签个到？”</p><div class="row">'+btn('替他签到','ending(true)')+btn('拒绝，离开机房','ending(false)',true)+'</div>','00:00  /  最后一条消息')
}
function ending(yes){
 state.stage=7;save();tone(yes?89:665,1.2)
 playing=false;$('#hud').hidden=true;$('#title').hidden=false;$('#enter').innerText='再值一晚　→'
 popup(yes?'结局 B　/　明天还是你值班':'结局 A　/　已读不回',
 '<p>'+(yes?'你走出门，发现自己坐在 '+pad(state.skip)+' 号机前。班群里，你刚刚发了句「到」。':'门外天亮了。手机弹出提醒：你已将「另一个我」移出群聊。')+'</p><p>两条客观记录已通过 · '+(state.help?'使用过填空辅助':'独立编程')+' · 调试 '+state.attempt+' 次 · 误判 '+state.miss.length+' 次</p><details><summary>查看运行结果与错题</summary><pre>'+checks.map(([i,o])=>i+' → '+o).join('\n')+'</pre>'+state.miss.map(k=>{let q=Q.find(q=>q.id===k);return '<p>'+esc(q?q.t+' '+q.why:k)+'</p>'}).join('')+'</details><p>课堂验收请通过练习系统提交源码和两组运行结果。</p><div class="row">'+btn('下载 main.py','download()')+btn('再值一晚','begin(true)',true)+'</div>','录像结束  /  404')
}
requestAnimationFrame(paint)
