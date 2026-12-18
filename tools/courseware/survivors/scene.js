// Low-resolution, layered pixel scene. Game time advances on answer, never on reading.
const $=s=>document.querySelector(s),canvas=$('canvas'),ctx=canvas.getContext('2d')
const themes=[
 ['霓虹街区','语法与输入输出','#344087','#bf78ba','#62ffea'],
 ['能量工厂','数字与运算','#553471','#fa9464','#ffd479'],
 ['幽影森林','字符串','#194668','#31a594','#b8ff98'],
 ['数据仓库','列表与字典','#393580','#9255ef','#68daff'],
 ['熔岩裂谷','分支与循环','#64264a','#ed5b4f','#ffbd65'],
 ['符文高塔','函数与递归','#40276c','#af75e2','#f89aea'],
 ['冰封档案馆','文件与数据组织','#234787','#59b3e2','#c5fff5'],
 ['星核禁区','标准库与应用','#213674','#736be9','#ffe786']]
const sprites=[
 ['..k.........k..','.kckkkkkkkkkck.','.kccccwcccccck.','kccwwwwccccccck','kcwcccccccccbbk','kckkkkkkkkkkkbk','kkdddddddddddkk','kkddccdddccddkk','kkddwwdddwwddkk','kkdddddddddddkk','.kkkkkkkkkkkkk.','..krrrrrrrrrk..','..kbbccwccbbk..','.kckbcccccbkck.','.kbkbbbbbbbkck.','..kkdddddddkk..','..kbckkkkcbk...','.kccbk..kbcck..','.kkkkk..kkkkk..'],
 ['...p.....p...','p..pp...pp..p','pppkkkkkkkppp','ppkvvvvvvvkpp','pkvpppppppvkp','.kvkwwkwwkvk.','..kvrrkrrvk..','..kvvvvvvvk..','...kpkpkpk...','....k...k....'],
 ['....kkkk....','..kkrrrrkk..','.krrwwrrrrk.','krrwrrrrrrrk','krrkkkkkkrrk','krkkwwwwkkrk','krrkkkkkkrrk','.krrrrrrrrk.','..kkkrrkkk..','..krk..krk..'],
 ['p....r.....r....p','pp..rrkkkkkrr..pp','pppkrvvvvvvvrkppp','kpvvrvvvpvvvrvvpk','.kvvvrrrrrrrvvvk.','..kkdddddddddkk..','..kvkwwdddwwkvk..','.kvvvkrwdwrkvvvk.','kvvvvvkkkkkvvvvvk','kppkvvvrrrvvvkppk','kk.kpvrwwwrvpk.kk','...kpvvvvvvvpk...','....kkpppppkk....','...kvk..k..kvk...']]
let zone=0,battle=false,boss=false,back,stamp='',W,H,X,Y,last=0
function rect(c,x,y,w,h,g=ctx){g.fillStyle=c;g.fillRect(Math.floor(x),Math.floor(y),Math.ceil(w),Math.ceil(h))}
function line(c,x,y,u,v,w=1,g=ctx){g.beginPath();g.strokeStyle=c;g.lineWidth=w;g.moveTo(x,y);g.lineTo(u,v);g.stroke()}
function sprite(n,x,y,s,c,blink=false){
 let p={k:'#090e27',d:'#172348',b:'#287c9e',w:'#f7ffff',c,r:'#ff526e',v:'#5934a5',p:'#bc75ff'}
 let rows=sprites[n]
 rows.forEach((r,j)=>[...r].forEach((a,i)=>{if(a!='.')rect(blink?'#fff':p[a],x+(i-r.length/2)*s,y+(j-rows.length/2)*s,s,s)}))
}
function sky(){
 back=document.createElement('canvas');back.width=W;back.height=H
 let g=back.getContext('2d'),seed=89+zone,r=()=>((seed=seed*16807%2147483647)/2147483647)
 let [,,sky,horizon,accent]=themes[zone],grad=g.createLinearGradient(0,0,0,H*.84)
 ;['#090f30',sky,horizon,'#faabba'].forEach((a,i)=>grad.addColorStop([0,.55,.87,1][i],a))
 rect(grad,0,0,W,H,g)
 for(let i=0;i<W*.6;i++)rect(r()<.35?accent:'#ffffff97',r()*W,r()*H*.6,1,1,g)
 let x=W*.69,y=H*.415,R=Math.min(W,H)*.122
 let glow=g.createRadialGradient(x,y,0,x,y,R*1.85)
 glow.addColorStop(0,'#fffbe5');glow.addColorStop(.6,accent+'55');glow.addColorStop(1,accent+'00')
 rect(glow,0,0,W,H,g)
 for(let i=-Math.floor(R);i<R;i++){let a=Math.sqrt(R*R-i*i);if(i>R*.2&&i%5==0)continue;rect(i<0?'#fff6cf':'#ffbd9f',x-a,y+i,2*a,1,g)}
 for(let i=0;i<38;i++){
 let a=r()*W,b=(.3+r()*.33)*H
 rect('#fac0f42f',a,b,r()*55,2,g);rect('#febdeb33',a-14,b+2,r()*50,1,g)}
 for(let layer=0;layer<3;layer++){
 let c=['#464183','#29275d','#121934'][layer]
 for(let i=-4;i<W;){
 let w=7+Math.floor(r()*18),k=Math.abs(i/W-.5)*.7
 let t=Math.round((.61+layer*.105-r()*.18-k*r())*H)
 if(zone==2){
 for(let j=0;j<6;j++){for(let m=0;m<w;m++)rect(c,i-m/2,t+j*w*.54+m,m+1,1,g)}
 rect(c,i-2,t+w,4,H,g);i+=w*.55;continue}
 rect(c,i,t,w,H,g);rect(c,i+3,t-4,w*.55,5,g)
 if(r()<.5){rect(c,i+5,t-17,1,17,g);rect('#ff668f',i+5,t-17,1,2,g)}
 if(zone==5||zone==4)for(let m=0;m<w;m++)rect(c,i+m/2,t-m,w-m,1,g)
 for(let u=2;u<w-2;u+=4)for(let v=t+4;v<H*.87;v+=5)if(r()<.4)rect(r()<.5?accent+'94':'#ff9b9da8',i+u,v,2,2,g)
 if(layer==2&&w>14){rect('#120e30',i+w-5,t+5,7,25,g);rect(r()<.5?'#f759aa':accent,i+w-4,t+6,5,23,g);for(let l=0;l<4;l++)rect('#201536',i+w-3,t+8+l*5,3,3,g)}
 i+=w+1}}
 for(let side of [0,1]){
 let a=side?W*.93:W*.06,b=H*(side?.36:.42)
 rect('#090e25',a,b,4,H,g);rect('#090e25',a-7,b+5,18,2,g)
 for(let m=0;m<3;m++)for(let i=0;i<W*.38;i++){
 let f=i/(W*.38)
 rect('#12122d',a+(side?-i:i),b+6+m*4+Math.sin(f*2.3)*H*(.18+m*.042)+i*.22,1,1,g)}}
 let ground=Math.round(H*.82)
 rect('#090e23',0,ground,W,H,g);rect('#546089',0,ground,W,3,g)
 for(let i=0;i<W;i+=32){rect('#23294a',i,ground+4,30,10,g);rect(accent,i+4,ground+6,13,2,g);rect('#363357',i,ground-1,2,5,g)}
 for(let i=0;i<140;i++)rect('#1e2542',r()*W,ground+r()*H*.17,1+r()*12,1,g)
}
function draw(now){
 requestAnimationFrame(draw)
 if(now-last<33||!canvas.clientWidth)return
 last=now
 let scale=battle?Math.min(canvas.clientWidth/254,canvas.clientHeight/252):Math.max(1.55,canvas.clientHeight/265)
 W=Math.round(canvas.clientWidth/scale);H=Math.round(canvas.clientHeight/scale)
 let key=[W,H,zone].join()
 if(stamp!==key){stamp=key;canvas.width=W;canvas.height=H;sky()}
 ctx.drawImage(back,0,0)
 let t=now/1000,accent=themes[zone][4],s=Math.max(1,Math.round(Math.min(W,H)/(battle?97:68)))
 X=W*(boss?.32:.49);Y=H*.82-9.5*s+Math.sin(t*3)*1.6-1
 for(let i=0;i<40;i++){
 let x=(i*71+t*6)%W,y=H-(i*39+t*8)%H
 rect(i%2?'#ffd59b':accent,x,y,1,1)}
 if(battle){drawArena(now,accent);return}
 for(let i=0;i<5;i++){
 let a=(i%2?1:-1),x=W*.49+a*W*(.19+((i*17)%13)*.024),y=H*(.38+(i*7%10)*.037)+Math.cos(t*2+i)*4
 sprite(i%3?1:2,x,y,i%3?1:2,accent)
 }
 for(let i=0;i<s*14;i++)rect('#ff476e',X-s*4-i,Y+2*s+Math.sin(i*.18+t*5)*s,1,s*1.8)
 sprite(0,X,Y,s,['#62ffea','#ffcf73','#ff88ae'][db.skin||0])
}
requestAnimationFrame(draw)

// Positions are fractions of the playfield. The simulation only runs after a correct answer.
let arena=null,keys=new Set()
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v))
const distance=(a,b)=>Math.hypot((a.x-b.x)*W,(a.y-b.y)*H)
function prepareArena(){
 const r=run,st=r.stats[r.i]
 if(arena?.r===r&&arena.i===r.i)return
 keys.clear()
 const count=boss?7:Math.min(18,7+r.i)
 let enemies=Array.from({length:count},(_,j)=>{
  let a=j*2*Math.PI/count+.3
  let elite=boss?j===0:j%5===3,hp=elite?(boss?16+Math.min(12,r.i):2):1
  return {x:.5+.407*Math.cos(a),y:.54+.27*Math.sin(a),hp,max:hp,type:elite?(boss?3:2):1,flash:0}
 })
 arena={r,i:r.i,enemies,player:{x:.5,y:.54},drops:[],effects:[],time:0,last:0,next:0,inv:0,
  active:false,aim:null,blast:true,impact:0,remaining:6,stat:st}
 if(st?.round)arena.enemies=[]
}
function launch(){
 let a=arena,s=run.stats[run.i]
 a.stat=s
 if(!s.ok&&!s.saved){
  a.impact=performance.now()+480
  return
 }
 a.active=true;a.last=performance.now();a.stat.round={kills:0,gems:0,total:a.enemies.length,hits:0}
 a.remaining=boss?8:6
 let angle=run.i*2.4+.5
 a.cell={x:.5+.24*Math.cos(angle),y:.55+.17*Math.sin(angle)}
 a.enemies.forEach(e=>e.flash=0)
 updateArena()
}
function endArena(early=false){
 let a=arena
 if(!a?.active)return
 a.active=false
 let t=a.stat.round
 t.win=!a.enemies.length
 t.early=early&&!t.win
 if(t.win){
  run.clears=(run.clears||0)+1
  let bonus=boss?6:2
  t.bonus=bonus;run.stars+=bonus;db.stars+=bonus
  if(boss)run.bosses=(run.bosses||0)+1
  beep(990)
 }
 a.drops=[];keys.clear();stash();hud();feedback();updateArena()
}
function updateArena(){
 let a=arena,t=a.stat?.round,bar=$('#arenaInfo')
 if(!bar||!t)return
 let text=a.active?'剩余 '+a.enemies.length+' 只　·　'+a.remaining.toFixed(1)+' s':t.win?(boss?'首领已击败':'本波全清')+'　◆ +'+t.bonus:t.early?'已撤离':'战斗结束'
 bar.textContent=text
 let tally=$('#tally')
 if(tally)tally.innerHTML='击败 '+run.kills+'　<span class="gold">◆ '+run.stars+'</span>'
 let live=$('#live')
 if(live)live.textContent='击败 '+t.kills+' / '+t.total+'　拾取 ◆ '+t.gems+(t.cell?'　能量 +30':'')+(t.hits?'　碰撞 '+t.hits:'')
 let cast=$('#cast')
 if(cast){cast.disabled=!a.blast;cast.textContent=a.blast?'释放脉冲　SPACE':'脉冲已释放'}
}
function strike(a,e,power,color){
 if(e.hp<=0)return
 e.flash=.12;e.hp-=power
 a.effects.push({x:e.x,y:e.y,life:.42,color,txt:'−'+power})
 if(e.hp>0)return
 a.stat.round.kills++;run.kills++
 if(e.type===3||a.stat.round.kills%2===1)a.drops.push({x:e.x,y:e.y})
 for(let i=0;i<8;i++)a.effects.push({x:e.x,y:e.y,life:.34,color,angle:i*.785})
}
function pulse(){
 let a=arena
 if(!a?.active||!a.blast||dlg.open)return
 a.blast=false
 a.effects.push({...a.player,life:.46,color:'#fff29b',ring:true})
 for(let e of a.enemies)if(distance(a.player,e)<Math.min(W,H)*.38)strike(a,e,5+run.evo,'#ffdb78')
 beep(330)
}
function tick(a,dt){
 let p=a.player
 a.time+=dt;a.remaining-=dt;a.inv-=dt
 let dx=+keys.has('ArrowRight')-keys.has('ArrowLeft'),dy=+keys.has('ArrowDown')-keys.has('ArrowUp')
 if(dx||dy)a.aim=null
 else if(a.aim){dx=(a.aim.x-p.x)*W;dy=(a.aim.y-p.y)*H}
 let d=Math.hypot(dx,dy),step=a.aim?Math.min(d,dt*145):dt*145
 if(d>.01){p.x=clamp(p.x+dx/d*step/W,.055,.945);p.y=clamp(p.y+dy/d*step/H,.265,.79)}
 if(a.cell&&distance(a.cell,p)<16){
  run.energy+=30;a.stat.round.cell=true;a.cell=null
  a.effects.push({...p,life:.42,color:'#7cffe6',txt:'+30'})
  beep(1070);hud()
 }
 const level=i=>run.skills.filter(s=>s===i).length
 for(let e of a.enemies){
  if(e.hp<=0)continue
  let dist=distance(p,e)||1,speed=(e.type===3?18:24+Math.min(12,a.i)) / (1+.22*level(2))
  let step=dt*speed/dist
  e.x+=(p.x-e.x)*step;e.y+=(p.y-e.y)*step
  if(dist<(e.type===3?24:14)&&a.inv<=0){
   a.inv=.8;a.stat.round.hits++;a.remaining-=.55
   e.x=clamp(e.x+(e.x-p.x)*40/dist,.05,.95);e.y=clamp(e.y+(e.y-p.y)*40/dist,.25,.82)
   a.effects.push({...p,life:.42,color:'#ff838d',txt:'−0.55s'})
   beep(146)
  }
 }
 if(a.next<=a.time){
  let alive=a.enemies.filter(e=>e.hp>0).sort((x,y)=>distance(p,x)-distance(p,y))
  let from=p,power=1+run.evo+Math.min(2,Math.floor(run.combo/3))+comboList(run).length
  let count=1+level(0)+(run.combo>=2?level(3):0)
  for(let e of alive.slice(0,count)){
   let color=from===p?'#5fffee':'#fbb1ff'
   a.effects.push({x:from.x,y:from.y,end:{...e},life:.16,color})
   strike(a,e,power,color);from=e
  }
  if(level(1)&&alive.length){
   let center=alive[0]
   a.effects.push({...center,life:.3,flame:true,color:'#ff995d'})
   for(let e of alive)if(distance(e,center)<44)strike(a,e,level(1),'#ff995d')
  }
  a.next=a.time+Math.max(.16,.39-.02*run.combo-(boss?.075:0))
 }
 a.enemies=a.enemies.filter(e=>e.hp>0)
 a.drops=a.drops.filter(g=>{
  let d=distance(g,p)
  if(d<32+level(4)*42||!a.enemies.length){
   if(d<9||a.remaining<.05){run.stars++;db.stars++;a.stat.round.gems++;beep(805);return false}
   g.x+=(p.x-g.x)*Math.min(1,dt*270/d);g.y+=(p.y-g.y)*Math.min(1,dt*270/d)
  }
  return true
 })
 if(a.remaining<=0||(!a.enemies.length&&!a.drops.length))endArena()
 else updateArena()
}
function circle(x,y,r,c,w=1){
 ctx.strokeStyle=c;ctx.lineWidth=w;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.stroke()
}
function drawArena(now,accent){
 let a=arena
 if(!a)return
 let dt=Math.min(.06,(now-a.last)/1000);a.last=now
 if(a.active&&!dlg.open&&!document.hidden)tick(a,dt)
 let t=now/1000,p=a.player,x=p.x*W,y=p.y*H
 rect('#080f28bb',0,0,W,H)
 for(let i=W/2%24;i<W;i+=24)rect('#8caaff17',i,0,1,H)
 for(let j=H/2%24;j<H;j+=24)rect('#8caaff17',0,j,W,1)
 for(let i=1;i<4;i++)circle(W/2,H*.54,i*Math.min(W,H)*.11,accent+'35')
 if(a.stat?.round?.win){
  for(let i=0;i<22;i++){
   let a=i*2.4+t*.32,r=36+(i%4)*7
   rect(i%2?accent:'#ffe373',x+Math.cos(a)*r,y+Math.sin(a)*r,2,2)
  }
 }
 let hurt=a.impact>now||a.inv>.54
 if(hurt)rect('#ff476e44',0,0,W,H)
 if(a.active&&a.cell){
  let cx=a.cell.x*W,cy=a.cell.y*H
  circle(cx,cy,10+Math.sin(t*7)*2,'#59ffda')
  circle(cx,cy,8,'#0e9c88',3)
  rect('#81ffdf',cx-2,cy-5,4,11);rect('#81ffdf',cx-5,cy-2,11,4)
  ctx.fillStyle='#abffeb';ctx.font='bold 10px monospace';ctx.fillText('+30',cx-9,cy+23)
 }
 if(a.active&&a.aim)circle(a.aim.x*W,a.aim.y*H,6,'#fff29b')
 if(a.active&&a.blast)circle(x,y,Math.min(W,H)*.38,'#ffdc7c90')
 for(let e of a.enemies){
  e.flash-=dt
  let X=e.x*W,Y=e.y*H+Math.sin(t*3+e.x*9)*1.5,s=e.type===3?2:1
  sprite(e.type,X,Y,s,accent,e.flash>.04)
  if(e.max>1){
   let w=e.type===3?38:16
   rect('#361636',X-w/2,Y-10*s,w,3)
   rect('#ff6987',X-w/2,Y-10*s,w*e.hp/e.max,2)
  }
 }
 for(let g of a.drops){
  let gx=g.x*W,gy=g.y*H+Math.sin(t*7)
  circle(gx,gy,6,'#ffe07765')
  for(let i=-3;i<=3;i++)rect(i<0?'#fffab2':'#ffae3b',gx-3+Math.abs(i),gy+i,7-2*Math.abs(i),1)
 }
 for(let i=0;i<19;i++)rect('#ff476e',x-3-i,y+2+Math.sin(i*.3+t*6)*2,1,2)
 sprite(0,x,y,1,['#62ffea','#ffcf73','#ff88ae'][db.skin||0],hurt)
 if(run.shields)circle(x,y,15,colors[2])
 for(let f of a.effects){
  f.life-=dt;let X=f.x*W,Y=f.y*H
  if(f.end){
   line(f.color,X,Y,f.end.x*W,f.end.y*H,3)
   line('#fff',X,Y,f.end.x*W,f.end.y*H)
  }else if(f.ring||f.flame)circle(X,Y,f.ring?Math.min(W,H)*.38*(1-f.life/.46):44*(1-f.life/.3),f.color,2)
  else if(f.txt){ctx.fillStyle=f.color;ctx.font='bold 11px monospace';ctx.fillText(f.txt,X-7,Y-28+f.life*36)}
  else{let r=(.34-f.life)*80;rect(f.color,X+Math.cos(f.angle)*r,Y+Math.sin(f.angle)*r,2,2)}
 }
 a.effects=a.effects.filter(f=>f.life>0)
}
canvas.addEventListener('pointerdown',e=>{
 if(!arena?.active)return
 canvas.setPointerCapture(e.pointerId);aimAt(e)
})
canvas.addEventListener('pointermove',e=>{if(canvas.hasPointerCapture(e.pointerId)&&arena?.active)aimAt(e)})
function aimAt(e){
 let b=canvas.getBoundingClientRect()
 arena.aim={x:(e.clientX-b.left)/b.width,y:(e.clientY-b.top)/b.height}
}
function direction(e){return ({KeyA:'ArrowLeft',KeyD:'ArrowRight',KeyW:'ArrowUp',KeyS:'ArrowDown'})[e.code]||e.code}
addEventListener('keydown',e=>{
 if(!arena?.active||dlg.open||e.metaKey||e.ctrlKey||e.altKey)return
 let k=direction(e)
 if(k.startsWith('Arrow')){keys.add(k);e.preventDefault()}
 if(k==='Space'){e.preventDefault();if(!e.repeat)pulse()}
})
addEventListener('keyup',e=>keys.delete(direction(e)))
addEventListener('blur',()=>keys.clear())
