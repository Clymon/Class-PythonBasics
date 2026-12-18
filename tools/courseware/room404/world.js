const $=s=>document.querySelector(s),modal=$('dialog'),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const T=THREE,scene=new T.Scene(),camera=new T.PerspectiveCamera(68,1,.04,55)
let renderer
try{renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})}
catch{ $('#title p').innerText='当前浏览器没有启用 WebGL。请用开启硬件加速的 Chrome 或 Edge 打开。';$('#enter').disabled=true;throw Error('WebGL unavailable') }
const cv=renderer.domElement
document.body.prepend(cv)
scene.background=new T.Color(0x03070b);scene.fog=new T.FogExp2(0x0b1819,.044)
function resize(){
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.4,1800/innerWidth))
 renderer.setSize(innerWidth,innerHeight)
 camera.aspect=innerWidth/innerHeight;camera.fov=innerWidth<700?82:65;camera.updateProjectionMatrix()
}
onresize=resize;resize()
const cube=new T.BoxGeometry(),quad=new T.PlaneGeometry(),materials={},targets=[],bounds=[],stations=[],chairs=[],lights=[],bulbs=[],panes=[]
function mat(color){return typeof color==='object'?color:materials[color]??=new T.MeshLambertMaterial({color})}
function neon(color){return new T.MeshBasicMaterial({color})}
function mesh(geo,m,x,y,z,parent=scene){
 let o=new T.Mesh(geo,mat(m));o.position.set(x,y,z);parent.add(o);return o
}
function box(x,y,z,w,h,d,m,parent){let o=mesh(cube,m,x,y,z,parent);o.scale.set(w,h,d);return o}
function group(x,y,z){let o=new T.Group();o.position.set(x,y,z);scene.add(o);return o}
function face(x,y,z,w,h,m,rot=0,parent){
 let o=mesh(quad,m,x,y,z,parent);o.scale.set(w,h,1);o.rotation.y=rot;return o
}
function tex(w,h,fn){
 let c=document.createElement('canvas');c.width=w;c.height=h
 fn(c.getContext('2d'),w,h)
 let map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;return map
}
function label(text,bg='#0d211e',fg='#b6ebce',size=64,w=512,h=128){
 let map=tex(w,h,(g,w,h)=>{
  g.fillStyle=bg;g.fillRect(0,0,w,h);g.fillStyle=fg;g.font='bold '+size+'px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText(text,w/2,h/2,w*.94)
 })
 return new T.MeshBasicMaterial({map})
}
function focus(o,item){o.userData.item=item;targets.push(o);return o}
function obstacle(x,z,w,d){bounds.push([x,z,w/2+.24,d/2+.24])}
function dirt(g,w,h,n){
 for(let i=0;i<n;i++){g.fillStyle=Math.random()<.5?'#00000020':'#ffffff13';g.fillRect(Math.random()*w,Math.random()*h,1+Math.random()*3,2)}
}
let floor=tex(1536,1920,(g,w,h)=>{
 g.fillStyle='#27302e';g.fillRect(0,0,w,h)
 for(let i=0;i<w;i+=96)for(let j=0;j<h;j+=96){
  let c=68+Math.random()*16;g.fillStyle='rgb('+c+','+(c+8)+','+(c+5)+')';g.fillRect(i+1,j+1,94,94)
  g.fillStyle='#ffffff22';g.fillRect(i+1,j+1,94,1)
 }
 for(let x of [200,760,1336])for(let y of [330,930,1510]){
  g.save();g.translate(x,y);g.scale(1,.28)
  let gr=g.createRadialGradient(0,0,5,0,0,285);gr.addColorStop(0,'#e0fff95a');gr.addColorStop(1,'#a3dedd00')
  g.fillStyle=gr;g.fillRect(-300,-300,600,600);g.restore()
 }
 dirt(g,w,h,125000)
})
face(0,0,0,12,15,new T.MeshPhongMaterial({map:floor,specular:0x475458,shininess:22})).rotation.x=-Math.PI/2
const wallMap=tex(1024,512,(g,w,h)=>{
 g.fillStyle='#a29c83';g.fillRect(0,0,w,h);g.fillStyle='#315d52';g.fillRect(0,335,w,177);g.fillStyle='#153a32';g.fillRect(0,330,w,7)
 for(let i=0;i<96;i++){g.fillStyle='#100e0710';g.fillRect(Math.random()*w,0,5,Math.random()*h)}
 dirt(g,w,h,49000)
})
const wall=new T.MeshLambertMaterial({map:wallMap})
for(let sign of [-1,1]){
 box(0,2,7.55*sign,12,4,.1,wall);box(sign*6.05,2,0,.1,4,15,wall)
 box(0,.09,7.48*sign,12,.18,.05,0x132423);box(sign*5.98,.09,0,.05,.18,15,0x132423)
}
box(0,4,0,12,.1,15,0x626665)
for(let i=-7;i<8;i++)box(0,3.94,i,12,.035,.03,0x404341)
for(let i=-5;i<=5;i++)box(i,3.94,0,.03,.035,15,0x404341)
let glow=new T.HemisphereLight(0xc9e6e8,0x604d44,.63);scene.add(glow)
function lamp(x,y,z,c,p,d){
 let l=new T.PointLight(c,p,d,1.65);l.position.set(x,y,z);scene.add(l);return l
}
for(let z of [-5,-.7,3.8])for(let x of [-3.25,0,3.25]){
 box(x,3.82,z,1.92,.14,.44,0x293534)
 let m=neon(x===0?'#edffe3':'#92c2be');bulbs.push(m)
 for(let dz of [-.11,.11])box(x,3.73,z+dz,1.76,.045,.09,m)
 if(x===0)lights.push(lamp(x,3.46,z,0xc7ffef,11,8))
}
lamp(-5,2,-5.6,0xff8c39,7,5)
lamp(5,2,-6.3,0xff3524,6,4)
lamp(-4,2,2,0x588efc,5,8)
const clock=neon('#ff4432')
const shade=new T.MeshBasicMaterial({map:tex(256,256,(g,w,h)=>{
 let grad=g.createRadialGradient(128,128,20,128,128,127);grad.addColorStop(0,'#000000e0');grad.addColorStop(1,'#00000000');g.fillStyle=grad;g.fillRect(0,0,w,h)
}),transparent:true,depthWrite:false})
function shadow(x,y,z,w,d){face(x,y,z,w,d,shade).rotation.x=-Math.PI/2}
const ink=0x101516,metal=0x354443
function table(x,z,w){
 obstacle(x,z,w,.93);shadow(x,.009,z,w*1.7,2.2)
 let o=box(x,.785,z,w,.095,.93,0x887863)
 box(x,.718,z,w,.05,.94,metal)
 for(let a of [-1,1])box(x+a*(w/2-.12),.36,z,.08,.72,.76,metal)
 box(x,.49,z-.32,w,.39,.05,0x444c45)
 return o
}
function display(n,msg,red=false){
 let c=red?'#ff6958':'#6eebcd'
 return new T.MeshBasicMaterial({map:tex(512,300,(g,w,h)=>{
  let bg=g.createLinearGradient(0,0,0,h);bg.addColorStop(0,red?'#5c0e0e':'#103933');bg.addColorStop(1,'#03080a')
  g.fillStyle=bg;g.fillRect(0,0,w,h);g.fillStyle=c;g.font='19px monospace';g.fillText('LAB 404   //   '+(red?'REMOTE':'CONNECTED'),22,34)
  g.fillRect(22,50,468,2);g.font='bold 124px monospace';g.textAlign='center';g.fillText(n,256,192,465);g.font='bold 34px sans-serif';g.fillText(msg,256,256,464)
  for(let y=0;y<h;y+=4){g.fillStyle='#0002';g.fillRect(0,y,w,1)}
 })})
}
function pc(x,z,num){
 let item={name:num?'机位 '+String(num).padStart(2,'0'):'教师机',id:num||'desk',x,z}
 focus(table(x,z,num?2.12:2.65),item)
 box(x,.86,z-.14,.45,.05,.3,ink);box(x,1.06,z-.19,.075,.38,.07,metal)
 focus(box(x,1.27,z-.17,1.03,.65,.1,ink),item)
 item.screen=focus(face(x,1.27,z-.115,.96,.56,display(num?String(num).padStart(2,'0'):'ADMIN','等待提交')),item)
 box(x+.43,.97,z-.114,.03,.01,.01,neon('#97ffd1'))
 let kb=focus(box(x,.86,z+.21,.72,.04,.23,ink),item)
 for(let j=0;j<4;j++)box(x,.886,z+.13+j*.05,.67,.01,.033,0x344340)
 box(x+.56,.88,z+.23,.11,.06,.16,ink)
 box(x+.68,.33,z,.31,.63,.52,ink);box(x+.68,.52,z+.27,.21,.016,.02,metal)
 box(x+.68,.44,z+.27,.02,.02,.02,clock)
 focus(face(x-.76,.779,z+.469,.28,.083,label(num?'NO. '+String(num).padStart(2,'0'):'教师机','#d5d1b7','#07160f',96)),item)
 if(num){
 let chair=group(x,0,z+.87);chairs.push(chair)
 shadow(x,.014,z+.87,1.45,1.28)
 box(0,.29,0,.075,.51,.075,ink,chair);box(0,.06,0,.7,.06,.09,ink,chair);box(0,.06,0,.09,.06,.7,ink,chair)
 box(0,.51,0,.64,.105,.58,0x1a302e,chair);box(0,.74,.24,.07,.53,.07,metal,chair)
 focus(box(0,.94,.28,.61,.42,.09,0x223534,chair),item)
 box(0,.94,.33,.46,.042,.012,ink,chair)
 obstacle(x,z+.87,.56,.49)
 }
 stations.push(item)
}
for(let r=0;r<3;r++)for(let c=0;c<4;c++)pc([-3.92,-1.51,1.51,3.92][c],-3.52+r*3.35,4*r+c+1)
pc(0,-6.18,0)
const board={name:'点名程序',id:'board',x:0,z:-7.4}
focus(box(0,2.16,-7.38,6.66,2.12,.13,0x715d42),board)
const chalk=focus(face(0,2.16,-7.30,6.5,1.98,label('期末机考　·　禁止代签','#123932','#cee6ca',100,1024,310)),board)
face(0,3.52,-7.39,5.7,.39,label('诚 信 应 考　  /　  拒 绝 复 制 粘 贴','#8f1c10','#ffc375',60,1024,94))
const door={name:'出口',id:'door',x:4.6,z:-7.2}
box(4.6,1.42,-7.33,1.8,2.84,.22,ink)
const slab=focus(box(4.6,1.36,-7.19,1.56,2.7,.13,0x562e20),door)
focus(box(4.6,1.99,-7.108,1.11,.6,.04,neon('#13090b')),door)
box(4.04,1.14,-7.06,.19,.06,.12,0xb49067)
const exitSign=focus(face(4.6,3.08,-7.23,1.25,.31,label('安全出口 →','#124932','#afffb1',73)),door)
const printer={name:'打印机',id:'print',x:-4.48,z:-6.2}
focus(table(-4.48,-6.2,1.95),printer)
focus(box(-4.48,1.12,-6.2,1.22,.58,.73,0xbbac89),printer)
focus(box(-4.48,1.44,-6.2,1.28,.08,.75,ink),printer)
focus(box(-4.48,1.19,-5.82,1,.13,.04,ink),printer)
const sheet=focus(box(-4.48,1.16,-5.76,.61,.02,.2,0xfffce0),printer)
focus(face(-4.48,2.22,-7.38,1.66,.52,label('打印室  /  01','#45260f','#ffb26d',66)),printer)
for(let i=0;i<5;i++){
 let z=-5.6+i*2.8
 let map=tex(320,320,(g,w,h)=>{
 g.fillStyle='#1f344e';g.fillRect(0,0,w,h)
 for(let j=0;j<14;j++){
  let x=Math.random()*w,y=64+Math.random()*160;g.fillStyle='#0b1524';g.fillRect(x,y,52,h-y)
  for(let u=x;u<x+50;u+=11)for(let v=y+10;v<h;v+=14)if(Math.random()<.22){g.fillStyle='#e8b27599';g.fillRect(u,v,6,5)}
 }
 for(let j=0;j<700;j++){g.fillStyle='#d4eaff19';g.fillRect(Math.random()*w,Math.random()*h,1,Math.random()*20)}
 })
 face(-5.95,2.18,z,2.52,2.2,new T.MeshBasicMaterial({map}),Math.PI/2)
 for(let a of [-1,0,1])box(-5.86,2.18,z+a*1.25,.13,2.31,.058,metal)
 for(let y of [1.05,2.65,3.31])box(-5.86,y,z,.14,.085,2.6,metal)
 for(let j=0;j<6;j++)box(-5.79,3.22-j*.11,z,.15,.042,2.52,0x41504e).rotation.z=.28
 for(let j=0;j<3;j++){
  box(5.8,1.1,z+j*.76-.76,.36,2.2,.728,0x475854)
  box(5.603,1.23,z+j*.76-.96,.045,.16,.04,ink)
  for(let k=0;k<4;k++)box(5.607,1.95-k*.057,z+j*.76-.76,.032,.024,.34,ink)
 }
}
face(0,2.27,7.38,7,.82,label('今天不交卷　　明天交学费','#781608','#f9bf77',76,1024,124),Math.PI)
for(let x of [-4,-2,0,2,4]){
 box(x,1.05,7.17,1.8,2,.51,metal);box(x,1.06,6.89,1.64,1.82,.05,ink)
 for(let k=0;k<9;k++)box(x,1.78-k*.18,6.85,1.48,.038,.04,0x304646)
}
const visitor=group(0,0,-5)
const black=neon('#050708')
box(0,1.36,0,.48,1,.31,black,visitor)
for(let side of [-1,1]){box(.142*side,.5,0,.17,1,.19,black,visitor);box(.29*side,1.3,0,.118,1,.14,black,visitor)}
mesh(new T.SphereGeometry(.235,16,14),black,0,2,0,visitor).scale.y=1.25
for(let x of [-.079,.079])box(x,2,.226,.038,.015,.025,neon('#fff4c7'),visitor)
visitor.visible=false
// Batch static geometry of the same material for integrated GPUs.
let batches=new Map()
for(let o of scene.children.slice()){
 if(o.geometry!==cube||o.userData.item||o===sheet)continue
 let list=batches.get(o.material)||[];list.push(o);batches.set(o.material,list)
}
for(let [material,os] of batches){
 if(os.length<3)continue
 let m=new T.InstancedMesh(cube,material,os.length)
 os.forEach((o,i)=>{o.updateMatrix();m.setMatrixAt(i,o.matrix);scene.remove(o)});scene.add(m)
}
let yaw=0,pitch=-.11,pressed={},drag=null,focusItem,playing=false,steps=0,last=0,shock=-10,turn=0
let ray=new T.Raycaster()
function findAt(x,y){
 ray.setFromCamera({x:x*2/innerWidth-1,y:1-y*2/innerHeight},camera)
 return ray.intersectObjects(targets,false)[0]?.object.userData.item
}
function look(dx,dy){yaw-=dx*.005;pitch=Math.max(-1,Math.min(.78,pitch-dy*.005))}
cv.onpointerdown=e=>{
 if(!playing||modal.open)return
 cv.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,len:0}
}
cv.onpointermove=e=>{
 if(!drag)return
 let dx=e.clientX-drag.x,dy=e.clientY-drag.y
 drag.len+=Math.abs(dx)+Math.abs(dy);look(dx,dy);drag.x=e.clientX;drag.y=e.clientY
}
cv.onpointerup=e=>{
 if(drag&&drag.len<6)interact(findAt(e.clientX,e.clientY))
 drag=null
}
cv.onpointercancel=()=>drag=null
onkeydown=e=>{
 if(!playing||modal.open||e.ctrlKey||e.metaKey)return
 let k=e.key.toLowerCase()
 pressed[k]=1
 if(e.repeat)return
 if(k==='e')interact(focusItem)
 if(k==='j')journal()
 if(k==='escape')settings()
}
onkeyup=e=>pressed[e.key.toLowerCase()]=0
onblur=()=>{pressed={};drag=null}
for(let b of document.querySelectorAll('[data-key]')){
 b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);pressed[b.dataset.key]=1}
 b.onlostpointercapture=()=>pressed[b.dataset.key]=0
}
function free(x,z){
 return Math.abs(x)<5.24&&z<6.53&&z>-7&&!bounds.some(([a,b,w,d])=>Math.abs(x-a)<w&&Math.abs(z-b)<d)
}
function move(dt){
 let k=key=>pressed[key]||0
 yaw+=(k('arrowleft')-k('arrowright'))*dt*1.9
 let front=k('w')+k('arrowup')-k('s')-k('arrowdown'),right=k('d')-k('a')
 let l=Math.hypot(front,right)
 if(!l)return
 let r=dt*3.1/l,p=camera.position
 let x=p.x+r*(right*Math.cos(yaw)-front*Math.sin(yaw)),z=p.z-r*(front*Math.cos(yaw)+right*Math.sin(yaw))
 if(free(x,p.z))p.x=x
 if(free(p.x,z))p.z=z
 let before=steps;steps+=dt*2.4
 if(Math.floor(before)!==Math.floor(steps))tone(90,.12,.06)
}
function paint(now){
 let t=now/1000,dt=Math.min(.065,t-last);last=t
 if(!playing){camera.position.set(-.74+Math.sin(t*.14)*.22,1.67,6.36);yaw=.16;pitch=-.125}
 else if(!modal.open){
  move(dt)
  camera.position.y=1.62+Math.sin(steps*Math.PI*2)*.028
  focusItem=findAt(innerWidth/2,innerHeight/2)
  $('#use').hidden=!focusItem
  if(focusItem)$('#use').textContent='E　'+focusItem.name
 }
 camera.rotation.set(pitch,yaw,0,'YXZ')
 let age=t-shock
 if(playing&&state.stage===3){
  for(let i of state.ids){
   let m=stations[i-1].screen.material
   m.color.setScalar(.9+.25*Math.sin(t*4+i))
  }
 }
 let low=age<.48&&config.scare
 for(let i=0;i<lights.length;i++)lights[i].intensity=low?.45:11+Math.sin(t*1.9+i)*.3
 for(let m of bulbs)m.color.set(low?'#283637':'#dcf8ee')
 if(playing){
 chairs.forEach((o,i)=>{let target=config.scare&&state.stage>=2&&i%3===1?Math.PI*.73:0;o.rotation.y+=(target-o.rotation.y)*dt*2})
 visitor.visible=config.scare&&state.stage>=2&&state.stage<6
 if(visitor.visible){
  visitor.position.set(...(state.stage===2?[.05,0,-4.92]:state.stage===3?[.15,0,2.28]:[-1.75,0,-5.1]))
  visitor.rotation.y=Math.atan2(camera.position.x-visitor.position.x,camera.position.z-visitor.position.z)
  if(age>1.8&&age<3.6&&state.stage===3)visitor.visible=false
 }
 }
 renderer.render(scene,camera)
 requestAnimationFrame(paint)
}
