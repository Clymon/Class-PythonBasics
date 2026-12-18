(() => {
  /* ===== 1. 跳转辅助 ===== */
  function jumpTo(oneBased) {
    if (typeof show === 'function') show(oneBased - 1);
  }
  document.querySelectorAll('[data-jump-slide]').forEach(btn => {
    btn.addEventListener('click', () => jumpTo(Number(btn.dataset.jumpSlide)));
  });

  /* ===== 2. 右下角浮标：目录抽屉 & 详解抽屉 ===== */
  const drawer = document.getElementById('sp-drawer');
  const backdrop = document.getElementById('sp-backdrop');
  const drawerTitle = document.getElementById('sp-drawer-title');
  const drawerBody = document.getElementById('sp-drawer-body');
  const drawerClose = document.getElementById('sp-drawer-close');
  const openNotesBtn = document.getElementById('sp-open-notes');
  const openTocBtn = document.getElementById('sp-open-toc');

  function closeDrawer() {
    if (!drawer) return;
    drawer.hidden = true;
    backdrop.hidden = true;
  }

  if (openNotesBtn) {
    openNotesBtn.addEventListener('click', () => {
      const slide = document.querySelector('.slide.active');
      const title = slide?.querySelector('h1')?.textContent || '本页详解';
      const dataEl = slide?.querySelector('.sp-drawer-data');
      drawerTitle.textContent = title;
      drawerBody.innerHTML = dataEl ? dataEl.innerHTML : '<p>本页无额外笔记。</p>';
      drawer.hidden = false;
      backdrop.hidden = false;
    });
  }

  if (openTocBtn) {
    openTocBtn.addEventListener('click', () => {
      const allSlides = [...document.querySelectorAll('.slide')];
      const activeIdx = allSlides.findIndex(s => s.classList.contains('active'));
      const groups = [
        { label: '00  全景概览', filter: ch => ch === '0' },
        { label: '01  异常捕获 · 防崩护甲', filter: ch => ch === '1' },
        { label: '02  文件读写 · 记忆硬盘', filter: ch => ch === '2' },
        { label: '03  模块与包 · 积木分工', filter: ch => ch === '3' },
        { label: '04  终极速查', filter: ch => ch === '4' },
      ];
      drawerTitle.textContent = '章节目录 · 点击直达';
      drawerBody.innerHTML = groups.map(g => {
        const items = allSlides
          .map((s, i) => ({ s, i }))
          .filter(({ s }) => g.filter(s.dataset.ch))
          .map(({ s, i }) => {
            const t = s.querySelector('h1')?.textContent || '';
            return `<button type="button" class="sp-toc-btn${i === activeIdx ? ' now' : ''}" data-toc-idx="${i + 1}"><div>${t}</div><span>${String(i + 1).padStart(2, '0')}</span></button>`;
          }).join('');
        return `<div class="sp-toc-group"><h3>${g.label}</h3>${items}</div>`;
      }).join('');
      drawerBody.querySelectorAll('[data-toc-idx]').forEach(b => {
        b.addEventListener('click', () => {
          jumpTo(Number(b.dataset.tocIdx));
          closeDrawer();
        });
      });
      drawer.hidden = false;
      backdrop.hidden = false;
    });
  }

  if (drawerClose) drawerClose.addEventListener('click', closeDrawer);
  if (backdrop) backdrop.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && drawer && !drawer.hidden) {
      e.stopPropagation();
      closeDrawer();
    }
  });

  /* ===== 3. P02 三痛点切换 ===== */
  document.querySelectorAll('[data-sp-why]').forEach(root => {
    const btns = [...root.querySelectorAll('.sp-seg-btn')];
    const panels = [...root.querySelectorAll('[data-why-panel]')];
    function pick(i) {
      btns.forEach((b, k) => b.classList.toggle('active', k === i));
      panels.forEach((p, k) => { p.hidden = k !== i; });
    }
    btns.forEach((b, i) => b.addEventListener('click', () => pick(i)));
    pick(0);
  });

  /* ===== 4. P04 Traceback 三步放大镜 ===== */
  document.querySelectorAll('[data-sp-tb]').forEach(root => {
    const lines = [...root.querySelectorAll('[data-tb-line]')];
    const btns = [...root.querySelectorAll('.sp-tb-btn')];
    function select(step) {
      btns.forEach(b => b.classList.toggle('active', b.dataset.tbStep === step));
      lines.forEach(l => l.classList.toggle('lit', l.dataset.tbLine === step));
    }
    btns.forEach(b => b.addEventListener('click', () => select(b.dataset.tbStep)));
    select('1');
  });

  /* ===== 5. P05 try/except 异常单步模拟器 ===== */
  document.querySelectorAll('[data-sp-tryflow]').forEach(root => {
    const codeBox = root.querySelector('[data-tf-code]');
    const stateBox = root.querySelector('[data-tf-state]');
    const outBox = root.querySelector('[data-tf-out]');
    const nextBtn = root.querySelector('[data-tf-next]');
    const resetBtn = root.querySelector('[data-tf-reset]');
    const inputBtns = [...root.querySelectorAll('[data-tf-input]')];

    const LINES = [
      'def safe_div(text):',
      '    try:',
      '        num = int(text)',
      '        print("每人分到：", 100 // num)',
      '    except ValueError:',
      '        print("请输入数字，不要输字母！")',
    ];
    const CASES = {
      '4': [
        { line: 1, cls: 'on', msg: '进入 try 保护区，准备把字符串 "4" 转为整数。', out: '运行中…', err: false },
        { line: 2, cls: 'on', msg: 'num = int("4") 转换成功，num = 4。', out: '运行中…', err: false },
        { line: 3, cls: 'on catch', msg: '算出 25 并打印。try 平安结束，直接跳过 except。', out: '每人分到： 25', err: false },
      ],
      'abc': [
        { line: 1, cls: 'on', msg: '进入 try 保护区，准备转换 "abc"。', out: '运行中…', err: false },
        { line: 2, cls: 'on boom', msg: 'int("abc") 触发 ValueError，立刻中断 try，第 4 行不再执行。', out: '抛出 ValueError，跳转寻找匹配的 except…', err: true },
        { line: 4, cls: 'on catch', msg: '命中 except ValueError，异常被精准接住。', out: '已接住异常，程序保持运行', err: false },
        { line: 5, cls: 'on catch', msg: '输出友好提示，函数安全结束。', out: '请输入数字，不要输字母！', err: false },
      ],
      '0': [
        { line: 1, cls: 'on', msg: '进入 try 保护区，传入字符串 "0"。', out: '运行中…', err: false },
        { line: 2, cls: 'on', msg: 'int("0") 转换成功，num = 0。', out: '运行中…', err: false },
        { line: 3, cls: 'on boom', msg: '100 // 0 触发 ZeroDivisionError！', out: '抛出 ZeroDivisionError…', err: true },
        { line: 4, cls: 'on boom', msg: '下方安全网只捕获 ValueError，接不住除零错误！必须再加一条 except ZeroDivisionError。', out: 'ZeroDivisionError: integer division or modulo by zero', err: true },
      ],
    };

    let currentVal = 'abc';
    let idx = -1;

    function render() {
      const steps = CASES[currentVal];
      const cur = idx >= 0 ? steps[idx] : null;
      inputBtns.forEach(b => b.classList.toggle('active', b.dataset.tfInput === currentVal));
      codeBox.innerHTML = LINES.map((t, i) => {
        const cls = cur && cur.line === i ? ' ' + cur.cls : '';
        return `<span class="sp-tr-line${cls}">${i + 1}  ${t.replace(/</g, '&lt;')}</span>`;
      }).join('');
      if (!cur) {
        stateBox.innerHTML = `<span class="badge">INPUT = "${currentVal}"</span><p>点击右侧「单步执行」，观察代码流向与异常跳转。</p>`;
        outBox.className = 'sp-out';
        outBox.innerHTML = '<h3>Console</h3><pre>等待执行…</pre>';
      } else {
        stateBox.innerHTML = `<span class="badge">STEP ${idx + 1} / ${steps.length} · INPUT = "${currentVal}"</span><p>${cur.msg}</p>`;
        outBox.className = 'sp-out' + (cur.err ? ' err' : '');
        outBox.innerHTML = `<h3>${cur.err ? 'Exception' : 'Console'}</h3><pre>${cur.out}</pre>`;
      }
      nextBtn.disabled = idx >= steps.length - 1;
    }

    inputBtns.forEach(b => b.addEventListener('click', () => { currentVal = b.dataset.tfInput; idx = -1; render(); }));
    nextBtn.addEventListener('click', () => { if (idx < CASES[currentVal].length - 1) { idx += 1; render(); } });
    resetBtn.addEventListener('click', () => { idx = -1; render(); });
    render();
  });

  /* ===== 6. P12 文件模式实验室 (r / w / a) ===== */
  document.querySelectorAll('[data-sp-fmode]').forEach(root => {
    const btns = [...root.querySelectorAll('.sp-fmode-btn')];
    const tag = root.querySelector('[data-fm-tag]');
    const body = root.querySelector('[data-fm-body]');
    const msg = root.querySelector('[data-fm-msg]');
    let lines = ['第 1 条：买牛奶'];
    let exists = true;

    function draw(statusText, statusCls, tip, highlightIdx = -1, errText = '') {
      tag.textContent = statusText;
      tag.className = 'sp-notepad-tag ' + statusCls;
      if (errText) {
        body.innerHTML = `<div class="sp-note-line err">${errText}</div>`;
      } else if (!exists) {
        body.innerHTML = '<div class="sp-note-line">（硬盘中当前不存在 笔记.txt）</div>';
      } else {
        body.innerHTML = lines.map((l, i) =>
          `<div class="sp-note-line${i === highlightIdx ? ' fresh' : ''}">${i + 1}. ${l}</div>`
        ).join('');
      }
      msg.textContent = tip;
    }

    btns.forEach(btn => btn.addEventListener('click', () => {
      btns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const act = btn.dataset.fmAct;
      if (act === 'w') {
        exists = true;
        lines = ['第 2 条：交 Python 实训作业'];
        draw('MODE "w" · 已覆盖', 'wiped', '原有「买牛奶」被整份清空覆盖——适合保存最新完整快照。', 0);
      } else if (act === 'a') {
        exists = true;
        lines = [...lines, `第 ${lines.length + 1} 条：交 Python 实训作业`];
        draw('MODE "a" · 已追加', 'appended', '旧内容完整保留，新记录续写在末尾——适合日志与流水账。', lines.length - 1);
      } else if (act === 'r') {
        if (!exists) {
          draw('ERROR · 找不到文件', 'wiped', '"r" 只读模式不会自动新建文件，缺文件直接抛 FileNotFoundError。', -1, 'FileNotFoundError: No such file: 笔记.txt');
        } else {
          draw('MODE "r" · 只读', '', `原样读出当前 ${lines.length} 行内容，文件未被改动。`);
        }
      } else if (act === 'del') {
        exists = false;
        lines = [];
        draw('文件已删除', 'wiped', '现在硬盘里没有 笔记.txt 了——再分别试试 "r" 和 "w" 对比行为。');
      } else {
        exists = true;
        lines = ['第 1 条：买牛奶'];
        draw('初始文件 · 1 行', '', '已恢复初始状态。');
      }
    }));
    draw('初始文件 · 1 行', '', '点击左侧任意模式，观察硬盘里 笔记.txt 的真实变化。');
  });

  /* ===== 7. P21 __name__ == "__main__" 切换器 ===== */
  document.querySelectorAll('[data-sp-main]').forEach(root => {
    const btns = [...root.querySelectorAll('[data-main-mode]')];
    const badge = root.querySelector('[data-main-badge]');
    const block = root.querySelector('[data-main-block]');
    const out = root.querySelector('[data-main-out]');
    const explain = root.querySelector('[data-main-explain]');

    function setMode(m) {
      btns.forEach(b => b.classList.toggle('active', b.dataset.mainMode === m));
      if (m === 'direct') {
        badge.textContent = '__name__ == "__main__"  →  True（执行自测）';
        badge.style.background = '#e7f4ee';
        badge.style.color = '#12714a';
        block.style.opacity = '1';
        out.innerHTML = '<h3>Console · python tools.py</h3><pre>模块自测：平均分 = 85.0</pre>';
        explain.textContent = '右键直接运行 tools.py 时，__name__ 自动等于 "__main__"，底部自测代码顺利执行。';
      } else {
        badge.textContent = '__name__ == "tools"  →  False（自动跳过）';
        badge.style.background = '#eef1fb';
        badge.style.color = '#2845b8';
        block.style.opacity = '0.32';
        out.innerHTML = '<h3>Console · python main.py</h3><pre>主程序结果：90.0</pre>';
        explain.textContent = '被 main.py 导入时，__name__ 变成模块名 "tools"，自测代码安静跳过，绝不污染主程序输出。';
      }
    }
    btns.forEach(b => b.addEventListener('click', () => setMode(b.dataset.mainMode)));
    setMode('direct');
  });

  /* ===== 8. P22 四题互动快检 ===== */
  document.querySelectorAll('[data-sp-quiz]').forEach(root => {
    root.querySelectorAll('.sp-q-card').forEach(card => {
      const opts = [...card.querySelectorAll('.sp-q-opt')];
      const msg = card.querySelector('.sp-q-msg');
      opts.forEach(opt => opt.addEventListener('click', () => {
        const right = opt.dataset.correct === '1';
        opts.forEach(o => o.classList.remove('ok', 'no'));
        opt.classList.add(right ? 'ok' : 'no');
        msg.textContent = (right ? '正确 · ' : '再想想 · ') + opt.dataset.tip;
        msg.className = 'sp-q-msg ' + (right ? 'ok' : 'no');
      }));
    });
  });

  /* ===== 9. 微练页关键行填空切换 ===== */
  document.querySelectorAll('[data-fill-toggle]').forEach(btn => {
    const box = document.getElementById(btn.getAttribute('aria-controls'));
    const def = document.getElementById(btn.dataset.hideTarget);
    btn.addEventListener('click', () => {
      const open = btn.getAttribute('aria-expanded') === 'true';
      btn.setAttribute('aria-expanded', String(!open));
      box.hidden = open;
      if (def) def.hidden = !open;
      btn.textContent = open ? '卡住了？看关键行填空' : '返回骨架与步骤';
    });
  });

  /* ===== 10. P24 口袋速查卡一键复制 ===== */
  document.querySelectorAll('[data-copy-code]').forEach(btn => {
    btn.addEventListener('click', () => {
      const card = btn.closest('.sp-cheat-card');
      const text = card.querySelector('script[type="text/plain"]').textContent;
      const done = () => {
        btn.textContent = '已复制';
        btn.classList.add('copied');
        setTimeout(() => { btn.textContent = '复制'; btn.classList.remove('copied'); }, 1500);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
      } else {
        fallbackCopy(text, done);
      }
    });
  });

  function fallbackCopy(text, cb) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); } catch (_) {}
    ta.remove();
    cb();
  }
})();
