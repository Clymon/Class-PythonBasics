/* 独立试样：比较结构与文字，不执行Python、不保存学生信息。 */
const data=JSON.parse(document.getElementById('content-data').textContent);
const stage=document.getElementById('stage');
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const lines=xs=>xs.map(x=>`<span>${esc(x)}</span>`).join('');
const code=()=>data.code.map((x,i)=>`<div class="code-line"><span class="line-number">${i+1}</span><code>${esc(x)}</code></div>`).join('');
let variant='A',view='lesson',revealed=false,hint=0;
const pageTop=(name)=>`<div class="page-top"><span>PYTHON · 第一次输出文字</span><span>${name} / ${view==='lesson'?'讲解':'练习'}</span></div>`;
const hints=()=>`<div class="help"><button data-action="hint">${hint?'再给一点提示':'卡住了，给我一点提示'}</button><span class="hint-text">${hint?esc(data.hints[Math.min(hint-1,1)]):''}</span></div>`;
function VariantA(){
 if(view==='lesson')return `${pageTop('A 板书')}<h1>${data.lessonTitle}</h1><p class="lead">${data.lessonLead}</p><div class="board-code">${code()}</div><div class="board-result ${revealed?'shown':''}">${revealed?`<span class="result-lead">运行后</span><pre>${lines(data.output)}</pre>`:`<p class="predict">先想一想：会显示什么？</p><button class="primary" data-action="reveal">看看运行结果</button>`}</div><p class="board-note">${revealed?data.explanation:'看清引号里面写了什么，再运行。'}</p><div class="board-bottom">${data.question}</div>`;
 return `${pageTop('A 板书')}<div class="task-kicker">现在你来写</div><h1>${data.taskTitle}</h1><p class="lead">${data.taskInstruction}</p><div class="board-target"><pre>${lines(data.target)}</pre></div><p class="check-sentence">${data.taskCheck}</p>${hints()}<div class="submission">写好后，运行一次给老师看。</div>`;
}
function VariantB(){
 if(view==='lesson')return `${pageTop('B 讲义')}<div class="reading"><div class="chapter-number">01</div><article><h1>一条命令，一行文字。</h1><p class="reading-lead">想让电脑说两句话，就写两条 <code>print()</code>。</p><div class="notebook-code">${code()}<span class="margin-note">把要说的话<br>放在引号里</span></div><div class="reading-run"><span class="section-word">点击运行</span><pre>${lines(data.output)}</pre></div><p class="explain">${data.explanation}</p><div class="reading-question"><span>动一下试试</span>${data.question}</div></article></div>`;
 return `${pageTop('B 讲义')}<div class="reading task-reading"><div class="chapter-number">练</div><article><h1>${data.taskTitle}</h1><p class="reading-lead">自习室门口需要一张提醒大家的小告示。<br>这次由你来写程序，把它显示出来。</p><div class="worksheet"><div class="directions"><span class="section-word">你要做的事</span><ol><li>新建文件 <code>h01.py</code>。</li><li>用三条 <code>print()</code>，<br>每条显示一句提醒。</li><li>点击运行，检查有没有<br>漏字、错字或顺序颠倒。</li></ol></div><div class="reading-target"><span class="section-word">运行后，应出现这三行</span><pre>${lines(data.target)}</pre></div></div>${hints()}<p class="small-close">做完后，把程序和运行结果交给老师。</p></article></div>`;
}
function VariantC(){
 if(view==='lesson')return `${pageTop('C 示范台')}<div class="demo-heading"><h1>${revealed?'这两行代码，显示了这两句话。':'先看结果，再找是哪行代码。'}</h1><button data-action="reveal" class="demo-toggle">${revealed?'先只看结果':'对照代码看一遍'}</button></div><div class="demo-table ${revealed?'with-code':''}">${revealed?`<div class="editor"><div class="window-title"><i></i><i></i><i></i><span>hello.py</span></div><div class="editor-body">${code()}</div><p>按从上到下的顺序执行</p></div><span class="run-arrow">运行 →</span>`:''}<div class="screen"><span class="screen-label">程序运行的窗口</span><pre>${lines(data.output)}</pre><span class="cursor">▍</span></div></div><div class="demo-callout"><strong>${revealed?'读代码，也看结果':'先认清这两句话'}</strong><p>${revealed?data.explanation:'它们是程序运行后的结果，不是我们在键盘上临时输入的。'}</p></div><div class="demo-question">${data.question}</div>`;
 return `${pageTop('C 示范台')}<div class="task-kicker">这次的成品</div><h1>做出自习室门口的这张告示。</h1><div class="workbench"><div class="work-instructions"><span class="round-step">你来完成</span><p>打开 <code>h01.py</code>，<br>用三条 <code>print()</code><br>显示右边的三句话。</p><p class="work-check">不需要在运行窗口输入。<br>点击运行后，三句话就应出现。</p><div class="work-complete">完成标准<br><b>文字相同，顺序相同。</b></div></div><div class="notice"><span class="notice-pin"></span><div class="notice-label">自习室 · 温馨提示</div><pre>${lines(data.target)}</pre><p>上面是你要做出的效果。</p></div></div>${hints()}<div class="submission">先自己试一遍；需要帮助时，指出卡在哪一行。</div>`;
}
function VariantD(){
 const c=data.clear;
 const header=`<div class="clear-header"><span>Python编程基础</span><span>${view==='knowledge'?'知识讲解':view==='lesson'?'程序讲解':'课堂练习'}</span></div>`;
 if(view==='knowledge')return header+`<h1>${esc(c.knowledgeTitle)}</h1><div class="clear-rule"></div><div class="clear-knowledge"><section><h2>知识点</h2><ol>${c.points.map(x=>`<li>${esc(x)}</li>`).join('')}</ol></section><figure class="syntax-figure"><svg viewBox="0 0 610 320" role="img" aria-label="print输出语句的组成：print是函数名，括号中是成对引号括起来的文字"><g class="syntax-code"><text x="26" y="151">print</text><text x="174" y="151">(</text><text x="210" y="151">&quot;</text><text x="242" y="151">你好</text><text x="342" y="151">&quot;</text><text x="377" y="151">)</text></g><path d="M85 119V64H28 M302 119V64H361 M180 180V225H67 M352 180V225H465"/><text x="25" y="45">函数名</text><text x="365" y="45">要显示的文字</text><text x="24" y="265">英文括号 ( )</text><text x="363" y="265">英文引号 &quot; &quot;</text></svg><figcaption>print()语句结构示意图</figcaption></figure></div><div class="clear-operation"><b>操作：</b>在PyCharm中新建 demo01.py，输入右图的代码并运行，检查是否显示“你好”。</div>`;
 if(view==='lesson')return header+`<h1>程序讲解：输出两行文字</h1><div class="clear-rule"></div><ol class="clear-steps">${c.demoSteps.map(x=>`<li>${esc(x)}</li>`).join('')}</ol><figure class="clear-run"><div><h2>demo01.py</h2><div class="clear-code">${code()}</div></div><div class="clear-arrow">运行 →</div><div><h2>运行结果</h2><pre>${lines(data.output)}</pre></div></figure><p class="clear-caption">第1行代码输出第1句话，第2行代码输出第2句话。</p><div class="clear-operation"><b>操作：</b>交换两行代码的位置，再运行一次，检查输出顺序是否交换。</div>`;
 return header+`<h1>练习H01：输出自习室提示</h1><div class="clear-rule"></div><div class="clear-practice"><section><h2>编程要求</h2><ol>${c.exerciseSteps.map(x=>`<li>${esc(x)}</li>`).join('')}</ol><h2 class="clear-standard">完成标准</h2><p>三句话与右图一致；<br>一行一句，顺序不变。</p></section><figure class="clear-target"><div class="result-title">h01.py 运行结果</div><pre>${lines(data.target)}</pre><figcaption>写好程序后，屏幕应显示这三行文字。</figcaption></figure></div><div class="clear-operation"><b>提交：</b>${esc(c.submit)}</div>`;
}
function render(){
 const v=data.variants.find(x=>x.key===variant);stage.className='variant-'+variant+' view-'+view;
 stage.innerHTML=({A:VariantA,B:VariantB,C:VariantC,D:VariantD})[variant]();
 document.getElementById('variant-description').textContent=v.key+' · '+v.name+' — '+v.description;
 document.getElementById('variants').innerHTML=data.variants.map(x=>`<button data-variant="${x.key}" ${x.key===variant?'aria-current="true"':''}>${x.key} ${x.name}</button>`).join('');
 document.querySelectorAll('[data-view]').forEach(b=>{b.hidden=b.dataset.view==='knowledge'&&variant!=='D';b.setAttribute('aria-pressed',String(b.dataset.view===view));});
}
function setState(v,w){variant=v;view=w==='knowledge'&&v!=='D'?'lesson':w;revealed=false;hint=0;const url=new URL(location.href);url.searchParams.set('variant',variant);url.searchParams.set('view',view);history.replaceState({},'',url);render();}
function cycle(n){setState(data.variants[(data.variants.findIndex(x=>x.key===variant)+n+data.variants.length)%data.variants.length].key,view);}
document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
 if(b.dataset.variant)setState(b.dataset.variant,view);
 else if(b.dataset.view)setState(variant,b.dataset.view);
 else if(b.id==='next')cycle(1);else if(b.id==='previous')cycle(-1);
 else if(b.dataset.action==='reveal'){revealed=!revealed;render();}
 else if(b.dataset.action==='hint'){hint=hint%2+1;render();}
});
document.addEventListener('keydown',e=>{if(e.target.closest('input,textarea,select,button,[contenteditable]'))return;if(e.key==='ArrowRight'){e.preventDefault();cycle(1);}if(e.key==='ArrowLeft'){e.preventDefault();cycle(-1);}});
function resize(){const scale=Math.min(innerWidth/1280,(innerHeight-120)/720);stage.style.transform=`scale(${Math.max(.1,scale)})`;stage.parentElement.style.height=(720*Math.max(.1,scale))+'px';stage.parentElement.style.width=(1280*Math.max(.1,scale))+'px';}
const p=new URLSearchParams(location.search);variant=['A','B','C','D'].includes(p.get('variant'))?p.get('variant'):'D';view=['knowledge','lesson','practice'].includes(p.get('view'))?p.get('view'):(variant==='D'?'knowledge':'lesson');if(view==='knowledge'&&variant!=='D')view='lesson';render();resize();addEventListener('resize',resize);
