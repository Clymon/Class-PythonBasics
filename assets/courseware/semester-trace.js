// Snapshots are captured by Python at build time. No browser-side Python runtime.
function replay(button){
  const slide=button.closest('.slide');
  const data=JSON.parse(slide.querySelector('.runs').textContent);
  const selected=slide.querySelector('.split>div+div [data-tab][aria-pressed=true]');
  const {frames,inputs}=data[Number(selected?.dataset.tab||0)];
  const surface=document.createElement('div');
  surface.className='player';
  surface.innerHTML='<div class="controls"><button data-back>← 上一步</button><button class="accent" data-step>下一步 →</button><button data-start>重新开始</button><input type="range" min="0" value="0" aria-label="执行进度"><span></span></div>'+
    '<div class="playbody"><pre class="py"></pre><div class="watch"><small></small><pre></pre><small>已经输出</small><pre></pre></div></div>';
  const code=surface.querySelector('.py');
  for(const line of slide.querySelectorAll('.split>div:first-child .line')){
    const row=line.cloneNode(true);
    row.classList.remove('pinned');
    code.append(row);
  }
  const lines=[...code.children];
  const [locals,output]=surface.querySelectorAll('.watch pre');
  const [back,step,reset]=surface.querySelectorAll('button');
  const slider=surface.querySelector('input');
  slider.max=frames.length-1;
  slider.oninput=()=>move(Number(slider.value));
  let pos=0;
  function move(index){
    pos=Math.max(0,Math.min(index,frames.length-1));
    slider.value=pos;
    const [number,scope,vars,stdout]=frames[pos];
    for(const row of lines)row.classList.toggle('current',Number(row.dataset.n)===number);
    const nextLine=lines[number-1];
    if(nextLine)code.scrollTop=nextLine.offsetTop-code.clientHeight/2;
    surface.querySelector('.controls span').textContent=(pos+1)+' / '+frames.length+(number?'　将执行第 '+number+' 行':'　执行完毕');
    surface.querySelector('.watch small').textContent=scope==='<module>'?'当前变量':'当前变量 · '+scope;
    locals.textContent=vars||'（暂无）';
    output.textContent=stdout||'（还没有输出）';
    output.scrollTop=output.scrollHeight;
    back.disabled=pos===0;
    step.disabled=pos===frames.length-1;
  }
  back.onclick=()=>move(pos-1);
  step.onclick=()=>move(pos+1);
  reset.onclick=()=>move(0);
  display('运行回放'+(inputs.length?'　输入 '+inputs.join(' ↵ '):''),surface,true);
  reader.onkeydown=event=>{
    event.stopPropagation();
    if(event.target===slider)return;
    if(event.key==='ArrowRight')move(pos+1);
    if(event.key==='ArrowLeft')move(pos-1);
  };
  reader.addEventListener('close',()=>{reader.onkeydown=event=>event.stopPropagation()},{once:true});
  move(0);
}
for(const button of document.querySelectorAll('[data-replay]'))button.onclick=()=>replay(button);

