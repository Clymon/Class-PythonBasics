(() => {
  const drawer = document.querySelector('#drawer');
  const notes = drawer.querySelector('#notes');
  const find = (selector, root = document) => root.querySelector(selector);

  const updateProgress = () => {find('nav .rail i').style.width = (100*(current+1)/slides.length)+'%';};
  new MutationObserver(updateProgress).observe(counter,{childList:true});
  updateProgress();
  document.querySelectorAll('[data-jump]').forEach(btn => btn.onclick=()=>show(+btn.dataset.jump - 1));
  document.querySelectorAll('[data-switch]').forEach(container => {
    const buttons=container.querySelectorAll('[data-pick]');
    const views=container.querySelectorAll('[data-view]');
    buttons.forEach(btn => btn.onclick = () => {
      buttons.forEach(b => b.setAttribute('aria-pressed', String(btn === b)));
      views.forEach(panel => panel.hidden = panel.dataset.view !== btn.dataset.pick);
    });
  });
  document.querySelectorAll('[data-prompt]').forEach(btn => {
    btn.onclick=()=>{
      const original = find('[data-copy]',btn.parentNode);
      const name = btn.textContent.split('　')[0];
      notes.innerHTML = '<h2></h2><p>把这段话和你们的项目情况一起发给 AI。没有安装 Skill 也可以使用。</p>';
      find('h2',notes).textContent = name;
      const content=document.createElement('div');
      content.className='instruction';
      content.textContent=original.dataset.copy;
      const copyPrompt=controls('复制这段指令');
      enableCopy(copyPrompt,()=>original.dataset.copy);
      notes.append(content,copyPrompt);
      if(name==='/grill-me'){
        const fact=document.createElement('p');
        fact.textContent='已有代码时，可以用 /grill-with-docs 让 AI 先读项目资料，再向你确认它找不到的答案。';
        notes.append(fact);
      }
      drawer.showModal();
      drawer.scrollTop=0;
    };
  });
  document.querySelectorAll('[data-uncover]').forEach(btn => btn.onclick=()=>{
    btn.nextElementSibling.hidden=false;
    btn.hidden=true;
    btn.setAttribute('aria-expanded','true');
  });
  find('[data-hide-results]').onclick=()=>{
    document.querySelectorAll('[data-uncover]').forEach(btn=>{
      btn.nextElementSibling.hidden=true;
      btn.hidden=false;
      btn.setAttribute('aria-expanded','false');
    });
  };
  const predict=find('[data-predict]');
  predict.onclick=()=>{
    const open=predict.getAttribute('aria-expanded')!=='true';
    predict.setAttribute('aria-expanded',String(open));
    predict.textContent=open?'重新预测':'核对我写的名单';
  };
  const owners=[...document.querySelectorAll('[data-owner]')];
  owners.forEach(btn => btn.onclick=()=>{
    const picked = btn.getAttribute('aria-pressed')!=='true' ? btn.dataset.owner : '';
    owners.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.owner===picked)));
    document.querySelectorAll('#s14_pair tbody tr').forEach(tr=>{
      [tr.cells[1],tr.cells[2]].forEach(cell=>{
        const [author,reviewer]=cell.textContent.split(' → ');
        cell.classList.toggle('mine',author===picked);
        cell.classList.toggle('reviewing',reviewer===picked);
      });
    });
    find('.members span').textContent=picked ?
        (picked==='小陈'?'小陈在四人组里。':'')+'绿色是本人负责的任务，黄色是要检查的任务。' :
        '三人组和四人组都要让每个人有机会动手。';
  });
  const checks=[...document.querySelectorAll('.check input')];
  checks.forEach(input=>input.onchange=()=>{
    const count=checks.filter(x=>x.checked).length;
    find('#collected').textContent=count===checks.length?'全部核对完成':'已核对 '+count+' / '+checks.length;
    find('.finish-art').classList.toggle('complete',count===checks.length);
  });

  drawer.addEventListener('keydown', event => event.stopPropagation());
  find('#toc').onclick = () => {
    notes.innerHTML = '<h2>目录</h2>';
    let section;
    slides.forEach((slide, i) => {
      const label = find('header span', slide).textContent;
      if (section !== label) {
        const heading = document.createElement('h3');
        heading.textContent = section = label;
        notes.append(heading);
      }
      const button = document.createElement('button');
      button.textContent = String(i+1).padStart(2,'0') + '　' + find('h1', slide).textContent;
      if (i === current) button.setAttribute('aria-current', 'page');
      button.onclick = () => { drawer.close(); show(i); };
      notes.append(button);
    });
    drawer.showModal();
    find('[aria-current]', notes).scrollIntoView({block:'nearest'});
  };

  async function copy(value) {
    try {
      await navigator.clipboard.writeText(value);
      return true;
    } catch {
      const box = document.createElement('textarea');
      box.value = value;
      box.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
      const active = document.activeElement;
      (drawer.open ? drawer : document.body).append(box);
      box.select();
      try { return document.execCommand('copy'); }
      finally { box.remove(); active?.focus({preventScroll:true}); }
    }
  }
  function enableCopy(button, value) {
    const label = button.textContent;
    let reset;
    button.onclick = async () => {
      const ok = await copy(value()).catch(() => false);
      button.textContent = ok ? '已复制' : '请手动复制';
      clearTimeout(reset);
      reset = setTimeout(() => { button.textContent = label; }, 1500);
    };
  }

  const controls = (label, act) => {
    const btn = document.createElement('button');
    btn.textContent = label;
    btn.onclick = act;
    return btn;
  };
  document.querySelectorAll('[data-examples]').forEach(panel => {
    const mask = find('[data-mask]', panel);
    mask.onclick = () => {
      const covered = panel.classList.toggle('covered');
      mask.setAttribute('aria-pressed', String(covered));
      mask.textContent = covered ? '查看正例' : '遮住正例';
    };
  });
  const fields = [...document.querySelectorAll('[data-record]')];
  const sectionText = field => '【' + field.dataset.record + '】\n' + field.value;
  const sheetText = () => fields.map(sectionText).join('\n\n') + '\n';
  function openSection(node) {
    drawer.close();
    const slide = node.closest('.slide');
    show(slides.indexOf(slide));
    node.focus({preventScroll:true});
  }
  fields.forEach(field => {
    const block = field.closest('.writing');
    enableCopy(find('[data-copy-field]', block), () => sectionText(field));
  });

  const downloadSheet=()=>{
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob(['\uFEFF',sheetText()],{type:'text/plain;charset=utf-8'}));
    link.download='我的项目工作单.txt';
    (drawer.open?drawer:document.body).append(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),5000);
  };
  find('[data-save]').onclick=downloadSheet;
  find('#sheet').onclick = () => {
    notes.innerHTML = '<h2>我的工作单</h2><p>刷新或关闭前请保存。</p>';
    const copyAll = controls('复制全部记录');
    enableCopy(copyAll, sheetText);
    const save = controls('保存工作单为 TXT',downloadSheet);
    notes.append(copyAll, save);
    fields.forEach(field => {
      const number = slides.indexOf(field.closest('.slide')) + 1;
      const label = '第 ' + number + ' 页　' + field.dataset.record;
      const jump = controls(label + '　去填写', () => openSection(field));
      jump.className = 'jump';
      const value = document.createElement('pre');
      value.textContent = field.value;
      const one = controls('复制本段');
      enableCopy(one, () => sectionText(field));
      notes.append(jump, value, one);
    });
    drawer.showModal();
    drawer.scrollTop = 0;
  };
  find('[data-skills]').onclick = () => find('#skills').click();
  find('#skills').onclick = () => {
    const [title, ...lines] = find('#guide').content.textContent.trim().split('\n');
    const names = ['grill','spec','slice','implement','cases','review'];
    notes.innerHTML = '<h2>复制 AI 指令</h2><h3></h3><p>Skill 是一套教 AI 完成某项工作的步骤。点选一个任务就能复制中文指令，贴进对话即可使用。</p>';
    find('h3', notes).textContent = title;
    names.forEach((key, i) => {
      const original = find('#s14_' + key + ' [data-copy]');
      const button = controls(lines[i]);
      button.className = 'guide-step';
      enableCopy(button, () => original.dataset.copy);
      const prompt = document.createElement('p');
      prompt.className = 'instruction';
      prompt.textContent = original.dataset.copy;
      notes.append(button, prompt);
    });
    drawer.showModal();
    drawer.scrollTop = 0;
  };

  document.querySelectorAll('[data-copy]').forEach(button => {
    enableCopy(button, () => button.dataset.copy);
  });
  document.querySelectorAll('[data-fill-toggle]').forEach(fill => {
    const panels = fill.closest('.slide').querySelectorAll('[data-panel]');
    fill.onclick = () => {
      const open = !panels[0].hidden;
      panels[0].hidden = open;
      panels[1].hidden = !open;
      fill.setAttribute('aria-pressed', String(open));
      fill.textContent = open ? '返回骨架' : '关键行填空';
    };
  });

  // 图中按依赖顺序排好。撤回前一步，后续工作也要重验。
  const board = [...document.querySelectorAll('.board .node')];
  const progress = {面试:new Set(), 游戏:new Set()};
  let topic = '面试';
  const choices = document.querySelectorAll('[data-topic-select]');
  function refreshBoard() {
    const done = progress[topic];
    const available = [];
    choices.forEach(button => button.setAttribute('aria-pressed',String(button.dataset.topicSelect === topic)));
    document.querySelectorAll('[data-topic]').forEach(body => {body.hidden = body.dataset.topic !== topic;});
    for (const row of board) {
      if (row.parentNode.hidden) continue;
      const {id,prereq} = row.dataset;
      const button = find('button', row);
      const blocked = prereq !== '无' && !done.has(prereq);
      if (blocked) done.delete(id);
      button.disabled = blocked;
      if (!blocked && !done.has(id)) available.push(id);
      button.textContent = blocked ? '等 ' + prereq + ' 通过' : done.has(id) ? '已通过，点此撤回' : '验收通过';
      button.setAttribute('aria-pressed', String(done.has(id)));
      row.classList.toggle('passed',done.has(id));
    }
    find('#ready').textContent = done.size === find('.board [data-topic]:not([hidden])').children.length ? '全部通过。合并后再跑一次。'
        : '现在可以做　' + available.join('、');
  }
  board.forEach(row => {
    const {id} = row.dataset;
    find('button',row).onclick = () => {
      const done = progress[topic];
      if (done.has(id)) done.delete(id);
      else done.add(id);
      refreshBoard();
    };
  });
  choices.forEach(button => {
    button.onclick = () => {topic = button.dataset.topicSelect; refreshBoard();};
  });
  find('#rewind').onclick = () => {progress[topic].clear(); refreshBoard();};
  refreshBoard();
  function updateGrade() {
    const score = part => 10 * document.querySelectorAll('[data-grade="' + part + '"]:checked').length;
    const group = score('小组'), own = score('个人');
    find('.score-meter output').textContent = `自查覆盖　小组 ${group} / 60　＋　个人 ${own} / 40　＝ ${group+own} 分`;
    [...find('.meter-cubes').children].forEach((cube,i) =>
      cube.classList.toggle('earned', i < 6 ? i < group / 10 : i - 6 < own / 10));
  }
  document.querySelectorAll('[data-grade]').forEach(input => input.onchange = updateGrade);
  updateGrade();

  // 原创方块规则示例。无效操作保持当前回合，翻面立即消耗。
  const towers = document.querySelectorAll('[data-place]');
  const flip = find('#flip');
  let lengths, heights, round, score, flipped;
  function draw(message) {
    const done = round === lengths.length;
    towers.forEach((button, i) => {
      button.disabled = done;
      find('.levels', button).innerHTML = [1,2,3,4].map(level =>
        level <= heights[i] ? '<i class="on"></i>' : '<i></i>').join('');
      find('.level', button).textContent = heights[i] + ' / 4';
    });
    flip.disabled = flipped || done;
    flip.textContent = flipped ? '已用翻面' : '使用翻面';
    find('#pieces').innerHTML = lengths.map((length,i) => {
      const state = i < round ? 'past' : (i === round ? 'now' : '');
      return '<span class="' + state + '">' + length + '</span>';
    }).join('');
    find('#turn').textContent = '还剩 ' + (6-round) + ' 回合　得分 ' + score;
    find('#s14_tower .response').classList.toggle('pass',done && score >= 2);
    find('#s14_tower .response').textContent = done
      ? (score >= 2 ? '通关。' : '本局未达 2 分。') + '可以重新开局。' : message;
  }
  function start(replay = false) {
    lengths = [2,1,2,2,1,2];
    heights = [replay ? lengths[0] + lengths[1] : 0,0,0];
    round = replay ? 2 : 0;
    score = 0;
    flipped = false;
    draw(replay ? '一号塔剩 1 格。换塔保留机会，或翻面清塔。' : '当前块长 2。每局可翻面一次，1 和 2 互换。');
  }
  towers.forEach((button,i) => {
    button.onclick = () => {
      const nextHeight = heights[i] + lengths[round];
      if (nextHeight > 4) return draw('放不下。塔高、回合和分数都没变。');
      round++;
      heights[i] = nextHeight % 4;
      if (nextHeight === 4) score++;
      draw(nextHeight === 4 ? '刚好 4 格，清空这座塔，得 1 分。' : '放置成功，轮到下一块。');
    };
  });
  flip.onclick = () => {
    lengths[round] = 3 - lengths[round];
    flipped = true;
    draw('已翻面。当前长度变成 ' + lengths[round] + '，本局不能再用。');
  };
  find('#restart').onclick = () => start();
  find('#replay').onclick = () => start(true);
  start();

  // 同一个操作分别作用于两套名单，取消和再次预约都独立计算。
  const nameField = find('#name');
  const slots = Array.from(document.querySelectorAll('[data-slot]'), button =>
    ({button, original: [], booked: [], waiting: []}));
  const capacity = 2;
  let session = slots[0];
  function displayNames(element, names) {
    element.replaceChildren();
    if(!names.length) element.textContent='空';
    names.forEach((name,i)=>{
      if(i) element.append('、');
      const label=document.createElement('span');
      if ('甲乙丙丁'.includes(name)) label.className='who-'+name;
      label.textContent=name;
      element.append(label);
    });
  }
  function display(message) {
    const {original, booked, waiting} = session;
    for (const slot of slots) slot.button.setAttribute('aria-pressed', String(slot === session));
    displayNames(find('#original'),original);
    displayNames(find('#active'),booked);
    displayNames(find('#waiting'),waiting);
    find('#open-before').textContent = String(capacity - original.length);
    find('#open-after').textContent = String(capacity - booked.length);
    find('#s14_interview .response').textContent = message;
  }
  function reserve(name, places, queue) {
    if (places.includes(name) || queue?.includes(name)) return '重复预约，名单不变。';
    if (places.length < capacity) {
      places.push(name);
      return name + ' 预约成功。';
    }
    if (!queue) return '本场已满，' + name + ' 未约到。';
    queue.push(name);
    return name + ' 排在候补第 ' + queue.length + ' 位。';
  }
  function cancel(name, places, queue) {
    if (places.includes(name)) {
      places.splice(places.indexOf(name), 1);
      if (queue?.length) {
        const promoted = queue.shift();
        places.push(promoted);
        return name + ' 取消，' + promoted + ' 补位。';
      }
      return name + ' 取消，空出 1 个名额。';
    }
    if (queue?.includes(name)) {
      queue.splice(queue.indexOf(name), 1);
      return name + ' 退出候补。';
    }
    return '没有 ' + name + ' 的记录，名单不变。';
  }
  function compare(action, name) {
    if (!name) return display('代号不能为空。名单不变。');
    const {original, booked, waiting} = session;
    const before = action(name, original);
    const after = action(name, booked, waiting);
    display(before === after ? '两种规则下，' + before :
      '约满即止　' + before + '\n按序候补　' + after);
  }
  document.querySelectorAll('[data-person]').forEach(button => {
    button.onclick = () => compare(reserve, button.dataset.person);
  });
  find('#join').onclick = () => compare(reserve, nameField.value.trim());
  find('#cancel').onclick = () => compare(cancel, nameField.value.trim());
  function resetInterview() {
    session.original.length = session.booked.length = session.waiting.length = 0;
    nameField.value = '甲';
    display('同一次操作会同时更新两列。');
  }
  for (const slot of slots) {
    slot.button.onclick = () => {
      session = slot;
      display('已选' + slot.button.textContent + ' 场。两场的预约名单相互独立。');
    };
  }
  find('#clear').onclick = resetInterview;
  resetInterview();
})();
