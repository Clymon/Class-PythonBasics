(function(){
  /* 1 下标体验 */
  document.querySelectorAll('.ixw').forEach(function(w){
    var raw=w.dataset.ix||'', s=raw.indexOf('|')>=0?raw.split('|'):raw.split(''), name=w.dataset.name||'s', neg=false;
    var cells=document.createElement('div'); cells.className='ixw-cells';
    var out=document.createElement('div'); out.className='ixw-out';
    for(var i=0;i<s.length;i++)(function(i){
      var c=document.createElement('button'); c.type='button'; c.className='ixw-cell'; c.dataset.i=i;
      c.innerHTML='<b>'+s[i]+'</b><i>'+i+'</i>';
      c.addEventListener('click',function(){
        cells.querySelectorAll('.ixw-cell').forEach(function(x){x.classList.remove('on')});
        c.classList.add('on');
        var idx=neg?(i-s.length):i;
        out.innerHTML='<code>'+name+'['+idx+']</code><span class="ixw-arrow">→</span><b class="ixw-res">'+s[i]+'</b>';
      });
      cells.appendChild(c);
    })(i);
    var tg=document.createElement('button'); tg.type='button'; tg.className='ixw-toggle'; tg.textContent='倒着数';
    tg.addEventListener('click',function(){
      neg=!neg; tg.textContent=neg?'正着数':'倒着数';
      cells.querySelectorAll('.ixw-cell').forEach(function(x){
        var i=+x.dataset.i; x.querySelector('i').textContent=neg?(i-s.length):i;
      });
    });
    out.innerHTML='<span class="ixw-hint">点一个格子，看它的下标</span>';
    w.appendChild(cells); w.appendChild(tg); w.appendChild(out);
  });

  /* 2 连线（圆点到圆点） */
  document.querySelectorAll('.mxw').forEach(function(w){
    var pairs=JSON.parse(w.dataset.pairs);
    var NS='http://www.w3.org/2000/svg';
    function shuf(a){return a.map(function(v){return [Math.random(),v]}).sort(function(x,y){return x[0]-y[0]}).map(function(x){return x[1]})}
    var wrap=document.createElement('div'); wrap.className='mxw-wrap';
    var lc=document.createElement('div'), rc=document.createElement('div');
    lc.className='mxw-col'; rc.className='mxw-col';
    var svg=document.createElementNS(NS,'svg'); svg.setAttribute('class','mxw-svg');
    var links=[], active=null;
    function dotOf(el){return el.querySelector('.mxw-dot')}
    function anchor(el){
      var d=dotOf(el), r=d.getBoundingClientRect(), c=w.getBoundingClientRect();
      return {x:r.left+r.width/2-c.left, y:r.top+r.height/2-c.top};
    }
    function curve(a,b){var mx=(a.x+b.x)/2;return 'M'+a.x+' '+a.y+' C '+mx+' '+a.y+' '+mx+' '+b.y+' '+b.x+' '+b.y;}
    function liveEnd(){return active.target?anchor(active.target):active.cursor}
    function drawAll(){
      links.forEach(function(l){l.path.setAttribute('d',curve(anchor(l.l),anchor(l.r)))});
      if(active) active.path.setAttribute('d',curve(anchor(active.el),liveEnd()));
    }
    function mk(cls){var p=document.createElementNS(NS,'path');p.setAttribute('class','mxw-line '+(cls||''));svg.appendChild(p);return p;}
    function clearActive(){if(active){ if(active.target){var d=dotOf(active.target);if(d)d.classList.remove('hot')} active.path.remove();active=null;}}
    function pos(e){var c=w.getBoundingClientRect();return {x:e.clientX-c.left,y:e.clientY-c.top};}
    function tryMatch(lEl,rEl){
      if(!active) return;
      var ok=pairs.some(function(p){return p[0]===lEl.dataset.t&&p[1]===rEl.dataset.t});
      if(ok){
        active.path.setAttribute('class','mxw-line ok');
        links.push({l:lEl,r:rEl,path:active.path});
        lEl.classList.add('done'); rEl.classList.add('done'); active=null;
        if(w.querySelectorAll('.mxw-item.done').length===pairs.length*2)
          w.querySelector('.mxw-msg').textContent='全对！';
      }else{
        var p=active.path, L=active.el, R=rEl, end=liveEnd(), start=anchor(L);
        p.setAttribute('d',curve(start,end));
        p.setAttribute('class','mxw-line bad');
        if(active.target){var d0=dotOf(active.target);if(d0)d0.classList.remove('hot')}
        var t0=performance.now(), dur=340;
        (function anim(t){
          var k=Math.min(1,(t-t0)/dur), e=1-Math.pow(1-k,3);
          var cur={x:end.x+(start.x-end.x)*e, y:end.y+(start.y-end.y)*e};
          p.setAttribute('d',curve(start,cur));
          if(k<1) requestAnimationFrame(anim); else p.remove();
        })(t0);
        L.classList.add('shake'); R.classList.add('shake');
        var msg0=w.querySelector('.mxw-msg'), oldtxt=msg0.textContent;
        msg0.textContent='这两个不配对，再试试'; msg0.classList.add('err');
        setTimeout(function(){ L.classList.remove('shake'); R.classList.remove('shake'); msg0.textContent=oldtxt; msg0.classList.remove('err'); }, 1000);
        active=null;
      }
    }
    function mkItem(t,side){
      var b=document.createElement('button'); b.type='button'; b.className='mxw-item '+side; b.dataset.t=t; b.textContent=t;
      var dot=document.createElement('span'); dot.className='mxw-dot'; b.appendChild(dot);
      b.addEventListener('pointerdown',function(e){
        e.preventDefault();
        if(b.classList.contains('done')) return;
        if(side==='left'){
          links=links.filter(function(l){ if(l.l===b){l.path.remove();l.r.classList.remove('done');return false} return true });
          clearActive();
          active={el:b,target:null,path:mk('active'),cursor:pos(e)};
          drawAll();
        }else if(active){ tryMatch(active.el,b); }
      });
      return b;
    }
    shuf(pairs.map(function(p){return p[0]})).forEach(function(t){lc.appendChild(mkItem(t,'left'))});
    shuf(pairs.map(function(p){return p[1]})).forEach(function(t){rc.appendChild(mkItem(t,'right'))});
    wrap.appendChild(lc); wrap.appendChild(rc); wrap.appendChild(svg);
    var msg=document.createElement('p'); msg.className='mxw-msg'; msg.textContent='按住左边拖到右边；或点左边再点右边';
    w.appendChild(wrap); w.appendChild(msg);
    window.addEventListener('pointermove',function(e){
      if(!active) return;
      var t=document.elementFromPoint(e.clientX,e.clientY);
      var hit=t?t.closest('.mxw-item.right'):null;
      if(hit&&hit.classList.contains('done')) hit=null;
      if(active.target&&active.target!==hit){var d1=dotOf(active.target);if(d1)d1.classList.remove('hot')}
      if(hit){var d2=dotOf(hit);if(d2)d2.classList.add('hot')}
      active.target=hit; active.cursor=pos(e); drawAll();
    });
    window.addEventListener('pointerup',function(e){
      if(!active) return;
      var t=document.elementFromPoint(e.clientX,e.clientY);
      if(t){ t=t.closest('.mxw-item.right'); if(t&&!t.classList.contains('done')) tryMatch(active.el,t); }
    });
    window.addEventListener('resize',drawAll);
  });

  /* 3 代码单步 */
  document.querySelectorAll('.cxw').forEach(function(w){
    var code=(w.dataset.code||'').split('\n');
    var runs=JSON.parse(w.dataset.runs||'[]');
    var pre=document.createElement('div'); pre.className='cxw-code';
    code.forEach(function(l,i){var d=document.createElement('div'); d.className='cxw-line'; d.dataset.i=i; d.textContent=l||' '; pre.appendChild(d)});
    var btns=document.createElement('div'); btns.className='cxw-btns';
    var run=document.createElement('button'); run.type='button'; run.className='cxw-run'; run.textContent='运行一步';
    var rst=document.createElement('button'); rst.type='button'; rst.className='cxw-reset'; rst.textContent='重来';
    var out=document.createElement('div'); out.className='cxw-out';
    var k=0;
    run.addEventListener('click',function(){
      if(k>=runs.length)return;
      var r=runs[k]; k++;
      pre.querySelectorAll('.cxw-line').forEach(function(x){x.classList.remove('on')});
      var line=pre.querySelector('.cxw-line[data-i="'+r[0]+'"]'); if(line)line.classList.add('on');
      var o=document.createElement('div'); o.className='cxw-o'; o.textContent='> '+r[1]; out.appendChild(o);
      if(k>=runs.length){run.textContent='已跑完';run.disabled=true}
    });
    rst.addEventListener('click',function(){k=0;out.innerHTML='';run.disabled=false;run.textContent='运行一步';pre.querySelectorAll('.cxw-line').forEach(function(x){x.classList.remove('on')})});
    btns.appendChild(run); btns.appendChild(rst);
    w.appendChild(pre); w.appendChild(btns); w.appendChild(out);
  });

  /* 4 随机按钮 */
  document.querySelectorAll('.rnw').forEach(function(w){
    var p=(w.dataset.range||'0,2').split(',').map(Number);
    var out=document.createElement('div'); out.className='rnw-out'; out.textContent='点一下试试';
    var hist=document.createElement('div'); hist.className='rnw-hist';
    var btn=document.createElement('button'); btn.type='button'; btn.className='rnw-btn'; btn.textContent='再取一次';
    btn.addEventListener('click',function(){
      var v=p[0]+Math.floor(Math.random()*(p[1]-p[0]+1));
      out.innerHTML='电脑出：<b>'+v+'</b>';
      var c=document.createElement('span'); c.textContent=v; hist.appendChild(c);
    });
    w.appendChild(btn); w.appendChild(out); w.appendChild(hist);
  });
  /* 5 文字变形动画（替换 / 大小写） */
  document.querySelectorAll('.tmw').forEach(function(w){
    var mode=w.dataset.mode||'upper', text=w.dataset.text||'', find=w.dataset.find||'', to=w.dataset.to||'';
    var line=document.createElement('div'); line.className='tmw-line';
    if(mode==='replace'){
      var parts=text.split(find);
      parts.forEach(function(p,i){
        if(p){var s=document.createElement('span'); s.className='tmw-ch'; s.dataset.orig=p; s.textContent=p; line.appendChild(s);}
        if(i<parts.length-1){var m=document.createElement('span'); m.className='tmw-hit'; m.dataset.orig=find; m.textContent=find; line.appendChild(m);}
      });
    }else{
      for(var i=0;i<text.length;i++){
        var s=document.createElement('span'); s.className='tmw-ch'; s.dataset.orig=text[i];
        s.dataset.to=(mode==='upper')?text[i].toUpperCase():text[i].toLowerCase();
        s.textContent=text[i]; line.appendChild(s);
      }
    }
    var btn=document.createElement('button'); btn.type='button'; btn.className='tmw-play'; btn.textContent='播放';
    var res=document.createElement('div'); res.className='tmw-res';
    w.appendChild(line); w.appendChild(btn); w.appendChild(res);
    function play(){
      res.textContent='看上面的原样，马上开始…';
      var els=[].slice.call(line.children);
      els.forEach(function(el){
        if(el.classList.contains('tmw-hit')){ el.textContent=find; el.classList.remove('hit','swap'); }
        else { el.textContent=el.dataset.orig; el.classList.remove('swap'); }
      });
      setTimeout(function(){
        res.textContent='';
        els.forEach(function(el,i){
          if(mode==='replace' && !el.classList.contains('tmw-hit')) return;
          setTimeout(function(){
            if(el.classList.contains('tmw-hit')){
              el.classList.add('hit');
              setTimeout(function(){
                el.textContent=to; el.classList.add('swap');
                setTimeout(function(){el.classList.remove('swap')},560);
              },240);
            }else{
              el.textContent=el.dataset.to||el.dataset.orig; el.classList.add('swap');
              setTimeout(function(){el.classList.remove('swap')},560);
            }
          }, i*65);
        });
        setTimeout(function(){
          var n=line.querySelectorAll('.tmw-hit').length;
          res.textContent=(mode==='replace')?('替换了 '+n+' 处'):(mode==='upper'?'全部变大写':'全部变小写');
        }, els.length*65+520);
      }, 900);
    }
    btn.addEventListener('click',play);
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){setTimeout(play,500);io.disconnect();}})},{threshold:.7});
    io.observe(w);
  });

})();
