(() => {
  /* ===== 1. P02 三联动成品模拟器 ===== */
  document.querySelectorAll('[data-s13-sim]').forEach(root => {
    const data = JSON.parse(root.querySelector('script[type="application/json"]').textContent);
    const buttons = [...root.querySelectorAll('.s13-sim-btn[data-step]')];
    const resetBtn = root.querySelector('.s13-sim-btn.reset');
    const caption = root.querySelector('[data-sim-caption]');
    const termEl = root.querySelector('[data-sim-term]');
    const memTag = root.querySelector('[data-sim-mem-tag]');
    const memBody = root.querySelector('[data-sim-mem-body]');
    const diskTag = root.querySelector('[data-sim-disk-tag]');
    const diskBody = root.querySelector('[data-sim-disk-body]');

    function renderStep(idx) {
      const s = data[idx];
      buttons.forEach((b, i) => {
        b.classList.toggle('active', i === idx);
        b.setAttribute('aria-pressed', String(i === idx));
      });
      caption.textContent = s.caption;
      termEl.innerHTML = s.terminalHtml;

      memTag.textContent = s.memTag;
      memTag.className = 's13-tag ' + s.memTagClass;
      if (!s.records.length) {
        memBody.innerHTML = '<div class="s13-disk-empty"><span>records = []</span><span>当前内存里还没有借阅记录</span></div>';
      } else {
        memBody.innerHTML = s.records.map(r => (
          `<div class="s13-loan-card${r.isNew ? ' new' : ''}${s.memDim ? ' dim' : ''}">` +
          `<div class="s13-loan-meta"><strong>#${r.number} ${r.reader} · 《${r.title}》</strong>` +
          `<span>Loan(${r.number}, "${r.reader}", "${r.title}", ${r.returned ? 'True' : 'False'})</span></div>` +
          `<span class="s13-status-pill ${r.returned ? 'ok' : 'out'}">${r.returned ? '已归还' : '借出'}</span>` +
          `</div>`
        )).join('');
      }

      diskTag.textContent = s.diskTag;
      diskTag.className = 's13-tag ' + s.diskTagClass;
      if (!s.diskJson) {
        diskBody.innerHTML =
          '<div class="s13-disk-empty">' +
          '<span>目录里还没有 <code>借阅记录.json</code></span>' +
          '<strong>此时如果直接关掉程序，左边记录会全丢！</strong>' +
          '</div>';
      } else {
        diskBody.innerHTML = `<pre class="s13-disk-json">${s.diskJson}</pre>`;
      }
    }

    buttons.forEach((btn, i) => btn.addEventListener('click', () => renderStep(i)));
    if (resetBtn) resetBtn.addEventListener('click', () => renderStep(0));
    renderStep(0);
  });

  /* ===== 2. P03 交互式三文件架构图 ===== */
  document.querySelectorAll('[data-s13-arch]').forEach(root => {
    const routes = {
      borrow: {
        nodes: ['main', 'loans'],
        edges: ['e-borrow'],
        text: '选 1「登记借书」：main.py 收姓名和书名 → 调用 loans.py 的 borrow_book() → 往内存列表 records 加一条新 Loan 对象。',
      },
      view: {
        nodes: ['main'],
        edges: ['e-view'],
        text: '选 2「查看记录」：main.py 的 show_records() 直接遍历内存列表 records，把每条编号、姓名、书名和状态印在屏幕上。',
      },
      ret: {
        nodes: ['main', 'loans'],
        edges: ['e-return'],
        text: '选 3「归还书籍」：main.py 的 read_number() 先防崩转整数 → 调用 loans.py 的 return_book() 找到编号并把 returned 改为 True。',
      },
      save: {
        nodes: ['main', 'storage', 'disk'],
        edges: ['e-save', 'e-disk-w'],
        text: '选 0「退出保存」：main.py 调 storage.py 的 save_records() → 调用你写的 write_json() 把记录写入硬盘 借阅记录.json。',
      },
      load: {
        nodes: ['main', 'storage', 'disk'],
        edges: ['e-load', 'e-disk-r'],
        text: '重开程序「启动恢复」：main.py 的 load_at_start() 调 storage.py 的 load_records() → 从硬盘读 JSON 并还原成 Loan 列表。',
      },
    };
    const btns = [...root.querySelectorAll('.s13-arch-btn')];
    const note = root.querySelector('[data-arch-note]');
    const svg = root.querySelector('svg');

    function activate(key) {
      const r = routes[key];
      btns.forEach(b => b.classList.toggle('active', b.dataset.route === key));
      note.textContent = r.text;
      svg.querySelectorAll('[data-node]').forEach(el => {
        el.style.opacity = r.nodes.includes(el.dataset.node) ? '1' : '0.28';
      });
      svg.querySelectorAll('[data-edge]').forEach(el => {
        const on = r.edges.includes(el.dataset.edge);
        el.style.opacity = on ? '1' : '0.16';
        el.style.strokeWidth = on ? '3.5' : '2';
      });
    }

    btns.forEach(b => b.addEventListener('click', () => activate(b.dataset.route)));
    activate('borrow');
  });

  /* ===== 3. P13 按编号查找单步追踪器 ===== */
  document.querySelectorAll('[data-s13-tracer]').forEach(root => {
    const codeBox = root.querySelector('[data-tr-code]');
    const cards = [...root.querySelectorAll('[data-tr-card]')];
    const logBox = root.querySelector('[data-tr-log]');
    const nextBtn = root.querySelector('[data-tr-next]');
    const resetBtn = root.querySelector('[data-tr-reset]');
    const modeBtns = [...root.querySelectorAll('[data-tr-mode]')];
    const targetBtns = [...root.querySelectorAll('[data-tr-target]')];

    const CODE = {
      bug: [
        'def find_title(records, number):',
        '    for record in records:',
        '        if record.number == number:',
        '            return record.title',
        '        else:  # ❌ 写在了循环里面！',
        '            return f"找不到编号 {number}。"',
      ],
      good: [
        'def find_title(records, number):',
        '    for record in records:',
        '        if record.number == number:',
        '            return record.title',
        '    # ✅ 整个循环跑完还没找到，才兜底返回',
        '    return f"找不到编号 {number}。"',
      ],
    };

    function buildSteps(mode, target) {
      if (mode === 'bug' && target === 2) {
        return [
          { line: 1, card: 0, state: 'inspect', msg: '进入第 1 轮循环：取出 records[0]（编号 1 · 小林《西游记》）。' },
          { line: 2, card: 0, state: 'miss', msg: '检查条件：record.number (1) == 2 ？结果是 False（不相等）！' },
          { line: 4, card: 0, state: 'miss', msg: '直接滑进循环里面的 else 分支……' },
          { line: 5, card: 0, state: 'miss', bug: true, msg: '立刻执行 return "找不到编号 2。" 函数直接结束！', result: '❌ 翻车了：明明 2 号就在下一格，循环还没看第 2 条就提前退出了！', kind: 'bug' },
        ];
      }
      if (mode === 'bug' && target === 99) {
        return [
          { line: 1, card: 0, state: 'inspect', msg: '进入第 1 轮循环：取出 records[0]（编号 1）。' },
          { line: 2, card: 0, state: 'miss', msg: '1 == 99 是 False，进入 else 直接返回「找不到编号 99。」' },
          { line: 5, card: 0, state: 'miss', bug: true, msg: '巧合答对了 99，但其实它根本没检查过 2 号！', result: '⚠️ 假象：只测 99 测不出这个 Bug，必须测试归还 2 号才能抓出来！', kind: 'bug' },
        ];
      }
      if (mode === 'good' && target === 2) {
        return [
          { line: 1, card: 0, state: 'inspect', msg: '第 1 轮循环：取出 records[0]（编号 1 · 小林《西游记》）。' },
          { line: 2, card: 0, state: 'miss', msg: '检查 1 == 2 → False。没有 else，什么也不做，继续看下一条！' },
          { line: 1, card: 1, state: 'inspect', msg: '第 2 轮循环：取出 records[1]（编号 2 · 小陈《三国演义》）。' },
          { line: 2, card: 1, state: 'hit', msg: '检查 2 == 2 → True！命中目标记录！' },
          { line: 3, card: 1, state: 'hit', msg: '执行 return record.title，顺利返回 "三国演义"！', result: '✅ 成功找到列表里第 2 条记录：三国演义', kind: 'ok' },
        ];
      }
      return [
        { line: 1, card: 0, state: 'inspect', msg: '第 1 轮循环：取出 records[0]（编号 1），1 == 99 → False，继续。' },
        { line: 1, card: 1, state: 'inspect', msg: '第 2 轮循环：取出 records[1]（编号 2），2 == 99 → False，继续。' },
        { line: 5, card: -1, state: '', msg: '列表全部看完了都没命中，跳出 for 循环，执行末尾兜底语句！', result: '✅ 查完所有记录才确认：找不到编号 99。', kind: 'ok' },
      ];
    }

    let mode = 'bug';
    let target = 2;
    let step = -1;

    function render() {
      const steps = buildSteps(mode, target);
      const cur = step >= 0 ? steps[step] : null;
      modeBtns.forEach(b => b.classList.toggle('active', b.dataset.trMode === mode));
      targetBtns.forEach(b => b.classList.toggle('active', Number(b.dataset.trTarget) === target));

      codeBox.innerHTML = CODE[mode].map((text, idx) => {
        const active = cur && cur.line === idx;
        const bugCls = active && cur.bug ? ' bug' : '';
        return `<span class="s13-tr-line${active ? ' on' + bugCls : ''}">${idx + 1}  ${text.replace(/</g, '&lt;')}</span>`;
      }).join('');

      cards.forEach((c, idx) => {
        c.className = 's13-tr-card' + (cur && cur.card === idx ? ' ' + cur.state : '');
      });

      if (!cur) {
        logBox.innerHTML = `<span class="step-tag">准备就绪</span><p>点击右上角「▶ 单步执行」，看程序找 <strong>编号 ${target}</strong> 时每一步怎么走。</p>`;
      } else {
        const resHtml = cur.result ? `<div class="s13-tr-result ${cur.kind}">${cur.result}</div>` : '';
        logBox.innerHTML = `<span class="step-tag">第 ${step + 1} / ${steps.length} 步</span><p>${cur.msg}</p>${resHtml}`;
      }
      nextBtn.disabled = step >= steps.length - 1;
    }

    modeBtns.forEach(b => b.addEventListener('click', () => { mode = b.dataset.trMode; step = -1; render(); }));
    targetBtns.forEach(b => b.addEventListener('click', () => { target = Number(b.dataset.trTarget); step = -1; render(); }));
    nextBtn.addEventListener('click', () => {
      const steps = buildSteps(mode, target);
      if (step < steps.length - 1) { step += 1; render(); }
    });
    resetBtn.addEventListener('click', () => { step = -1; render(); });
    render();
  });

  /* ===== 4. 实训页红色「关键行填空」切换 ===== */
  document.querySelectorAll('[data-fill-toggle]').forEach(btn => {
    const box = document.getElementById(btn.getAttribute('aria-controls'));
    const skeleton = document.getElementById(btn.dataset.hideTarget);
    btn.addEventListener('click', () => {
      const open = btn.getAttribute('aria-expanded') === 'true';
      btn.setAttribute('aria-expanded', String(!open));
      box.hidden = open;
      if (skeleton) skeleton.hidden = !open;
      btn.textContent = open ? '＋ 卡住了？点这里看关键行填空' : '⟵ 返回骨架与要求';
    });
  });
})();
