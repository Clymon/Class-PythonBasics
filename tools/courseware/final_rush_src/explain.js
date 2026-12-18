function codeBlock(q) {
  let html = q.highlight || esc(q.c);
  return (
    '<div class="code">' +
    html
      .split("\n")
      .map(
        (l, i) =>
          `<div class="codeLine"><small>${i + 1}</small><code>${l}</code></div>`,
      )
      .join("") +
    "</div>"
  );
}
function explain(q, show) {
  let a = show && q.anim,
    trace = a?.type === "trace";
  if (!a) return "";
  let replay = btn(
      icon("play", 16),
      "replay()",
      "replay",
      'title="重播讲解" aria-label="重播讲解"',
    ),
    h = "",
    step = (i, n) =>
      'style="animation-delay:' + (n === 1 ? 1 : (i * 1.6) / (n - 1)) + 's"';
  if (trace)
    return (
      '<div class="demo path">' +
      replay +
      esc(a.steps.map((x) => x.line + " · " + x.note).join(" → ")) +
      "</div>"
    );
  if (a.type === "slice")
    h = row(
      a.seq
        .map(
          (v, i) =>
            `<div class="cell ${a.picked.includes(i) ? "light" : ""}" ${step(a.picked.indexOf(i), a.picked.length)}><small>${i}</small><b>${esc(v)}</b><small>${i - a.seq.length}</small></div>`,
        )
        .join(""),
    );
  if (a.type === "loop")
    h = row(
      a.items
        .map(
          ({ val, out }, i) =>
            `<div class="cell light" ${step(i, a.items.length + 1)}>${esc(val)}<small>${esc(out)}</small></div>`,
        )
        .join("") +
        '<div class="cell stop reveal" style="animation-delay:1.6s">× ' +
        esc(a.stop) +
        "</div>",
    );
  if (a.type === "alias") {
    h =
      '<div class="alias"><div>' +
      a.vars.map(esc).join("<br>") +
      '</div><svg viewBox="0 0 60 80" stroke="currentColor" fill="none">' +
      [20, 60]
        .map(
          (y) => `<path d="M0 ${y}L55 ${a.shared ? 40 : y}l-8 -6m8 6l-8 6"/>`,
        )
        .join("") +
      "</svg><div>" +
      (!a.shared ? "<div>" + esc(a.before) + "</div>" : "") +
      '<div class="swap"><span>' +
      esc(a.before) +
      "</span><b>" +
      esc(a.after) +
      "</b></div></div></div>";
  }
  if (a.type === "numline") {
    let x = 32 + 216 * (a.val - a.floor);
    h = `<svg viewBox="0 0 280 80" class="axis"><path d="M10 47H270M32 40v14M248 40v14" stroke="currentColor"/><text x="32" y="72">${a.floor}</text><text x="248" y="72">${a.ceil}</text><text x="${x}" y="17">${+a.val.toFixed(3)}</text><circle cx="32" cy="47" r="6" style="--dx:${x - 32}px"/></svg>`;
  }
  if (a.type === "callout") {
    let code = a.code || q.c || q.t,
      ranges = [],
      labels = "";
    a.parts.forEach(({ token, label }, i) => {
      let start = code.indexOf(token),
        end = start + token.length;
      if (start >= 0 && !ranges.some((r) => r.start < end && r.end > start))
        ranges.push({ start, end, i });
      labels +=
        '<span class="tag reveal" ' +
        step(i, a.parts.length + 1) +
        ">" +
        esc(token) +
        " → " +
        esc(label) +
        "</span>";
    });
    let pos = 0,
      marked = "";
    for (let { start, end, i } of ranges.sort((a, b) => a.start - b.start)) {
      marked +=
        esc(code.slice(pos, start)) +
        '<mark class="light" ' +
        step(i, a.parts.length + 1) +
        ">" +
        esc(code.slice(start, end)) +
        "</mark>";
      pos = end;
    }
    h =
      "<code>" +
      marked +
      esc(code.slice(pos)) +
      "</code>" +
      row(labels) +
      '<b class="reveal" style="animation-delay:1.55s">→ ' +
      esc(a.result) +
      "</b>";
  }
  return (
    '<div class="demo' +
    (a.type === "slice" || a.type === "loop" ? " sequence" : "") +
    '">' +
    replay +
    (a.expr && !q.c.includes(a.expr) && !q.t.includes(a.expr)
      ? "<b>" + esc(a.expr) + "</b>"
      : "") +
    h +
    (a.caption ? "<small>" + esc(a.caption) + "</small>" : "") +
    "</div>"
  );
}
function playTrace(q) {
  let block = $(".trace");
  if (!block) return;
  let lines = block.querySelectorAll(".codeLine"),
    steps = q.anim.steps;
  steps.forEach(({ line, state }, i) =>
    setTimeout(
      () => {
        if (!block.isConnected) return;
        let l = lines[line - 1];
        l.className = "codeLine";
        void l.offsetWidth;
        l.classList.add("active", state);
      },
      (i * 1600) / Math.max(1, steps.length - 1),
    ),
  );
}
function replay() {
  cancelAdvance();
  $("#visual").innerHTML = explain(current(), true);
  if ($(".trace"))
    $(".trace").outerHTML =
      '<div class="trace">' + codeBlock(current()) + "</div>";
  playTrace(current());
}
function diff(expected, actual) {
  let a = [...expected],
    b = [...actual],
    i = 0,
    j = 0,
    l = "",
    r = "",
    same = (c) =>
      esc(c).replaceAll(" ", "·").replaceAll("\n", "↵\n").replaceAll("\t", "⇥");
  let grid =
    a.length * b.length < 1500000
      ? Array.from(
          { length: a.length + 1 },
          () => new Uint16Array(b.length + 1),
        )
      : null;
  if (grid)
    for (let x = a.length - 1; x >= 0; x--)
      for (let y = b.length - 1; y >= 0; y--)
        grid[x][y] =
          a[x] === b[y]
            ? 1 + grid[x + 1][y + 1]
            : Math.max(grid[x + 1][y], grid[x][y + 1]);
  while (i < a.length || j < b.length) {
    if (a[i] === b[j]) {
      l += same(a[i++]);
      r += same(b[j++]);
    } else if (
      j === b.length ||
      (i < a.length && (!grid ? i <= j : grid[i + 1][j] >= grid[i][j + 1]))
    )
      l += "<ins>" + same(a[i++]) + "</ins>";
    else r += "<del>" + same(b[j++]) + "</del>";
  }
  return (
    `<div>预期<pre>${l || "（空）"}</pre></div>` +
    `<div>实际<pre>${r || "（空）"}</pre></div>` +
    "<small>· 空格　↵ 换行　⇥ 制表符</small>"
  );
}
const clean = (s) =>
  String(s ?? "")
    .replace(/\r\n/g, "\n")
    .replace(/[ \t]+$/gm, "")
    .replace(/\n+$/, "");

async function evaluate(q, code, sample = false) {
  if (!code.trim()) return { ok: false, msg: "尚未填写程序" };
  let cases = sample ? q.cases.slice(0, 1) : q.cases,
    { results, error } = await python(
      code,
      cases.map((v) => v[0]),
    );
  if (error || !results) throw Error(error || "离线运行时未启动");
  for (let i = 0; i < cases.length; i++) {
    let { err, out } = results[i],
      expected = cases[i][1];
    if (err) {
      let type = err.split(" ")[0],
        line = Number(err.match(/第 (\d+) 行/)?.[1]) || 0;
      let advice = {
        SyntaxError: "检查冒号、括号和引号",
        IndentationError: "检查语句块的缩进",
        NameError: "核对变量拼写和定义顺序",
        ValueError: "核对输入与转换格式",
        IndexError: "检查下标是否越界",
        ZeroDivisionError: "先排除除数为零的情况",
        EOFError: "核对 input() 调用次数",
        TypeError: "检查运算两侧的数据类型",
        KeyError: "检查字典中有没有这个键",
        超时: "检查循环条件或递归出口",
      };
      return {
        ok: false,
        type,
        line,
        msg: advice[type] || "核对该行的变量、参数和输入",
        err,
      };
    }
    if (clean(out) !== clean(expected))
      return { ok: false, index: i, out: clean(out) };
  }
  return { ok: true, sample, actual: clean(results[0].out) };
}
function brush(ok) {
  const strokes = ok
    ? ["M3 16 Q8 17 12 25 Q20 12 33 4"]
    : ["M5 6 Q15 13 28 28", "M29 4 Q21 17 5 28"];
  return `<svg class="brush" aria-hidden="true" viewBox="0 0 36 32">${strokes
    .map((path) => `<path d="${path}" pathLength="1"/>`)
    .join("")}</svg>`;
}
// A single ink impression moves from the answer to its permanent place in
// the action row. Reopening a graded question only restores the imprint.
function verdictStamp(ok) {
  const label = ok ? "答对" : "答错";
  const glyph = ok
    ? "M12 26 Q17 26 22 31 Q32 17 42 13 L39 18 Q31 27 24 40 L21 39 Q18 31 11 28Z"
    : "M14 14 Q20 16 27 23 Q33 16 40 13 L39 18 L31 27 Q37 32 40 39 L35 38 L27 31 Q21 36 14 40 L13 37 L23 27 L13 17Z";
  return `<span class="verdict ${ok ? "correct" : "incorrect"}" role="status" aria-atomic="true">
    <svg viewBox="0 0 140 54" focusable="false" aria-label="${label}" role="img">
      <path fill="var(--stamp-paper)" stroke="currentColor" stroke-width="3" stroke-linejoin="round"
        d="M8 2L57 2.6 61 2 128 2Q138 1 138 8L137.4 44Q139 52 131 52L89 51.5 84 52 9 52Q1 52 2 45L2.6 24 2 9Q2 2 8 2Z"/>
      <path fill="none" stroke="currentColor" stroke-width="1.4"
        d="M51 6H88M91 6H132L133 17M133 20V47H119M115 47H53M50 47V6"/>
      <path fill="currentColor" d="M7 7L46 6V47L6 46Z"/>
      <path fill="var(--stamp-paper)" d="${glyph}"/>
      <text x="91" y="39" text-anchor="middle" fill="currentColor" stroke="currentColor" stroke-width="1.1">${label}</text>
      <path fill="var(--stamp-paper)" d="M19 0h4l-3 5h-1ZM110 1h3l-1 3h-3ZM45 54h3l-1-4h-3ZM29 7l2 4-5-4ZM6 37l4-2-4 5ZM97 52l3-3 1 4h-4Z"/>
    </svg>
  </span>`;
}
function strikeStamp() {
  const stamp = $("footer .verdict");
  if (!stamp || reduced.matches) return;
  const base = stamp.getBoundingClientRect();
  const pane = $("#reader").getBoundingClientRect();
  const answers = ($("#dock") || $(".editor")).getBoundingClientRect();
  const y =
    (Math.max(pane.top, answers.top) + Math.min(pane.bottom, answers.bottom)) /
    2;
  const center = Math.max(pane.top + 55, Math.min(pane.bottom - 55, y));
  stamp.style.setProperty(
    "--stamp-x",
    pane.left + pane.width / 2 - base.left - base.width / 2 + "px",
  );
  stamp.style.setProperty(
    "--stamp-y",
    center - base.top - base.height / 2 + "px",
  );
  stamp.style.setProperty(
    "--stamp-scale",
    Math.min(218, pane.width * 0.54) / stamp.offsetWidth,
  );
  stamp.classList.add("stamping");
}
function passed(q, r) {
  const n = q.cases.length;
  const summary = (value) => {
    const text = String(value).replace(/\n/g, " ↵ ") || "（空）";
    return esc(text.length > 70 ? text.slice(0, 69) + "…" : text);
  };
  if (r.sample) {
    const prompt = session().exam
      ? "交卷后批改全部测试"
      : `点下方【运行】提交全部 ${n} 组测试`;
    return `<div class="passed"><strong>✓ 样例通过（未计分）</strong>
      <b>${prompt}</b><div class="match">输出 ${esc(r.actual ?? q.cases[0][1])}</div></div>`;
  }
  const title = `全部通过 · ${n} / ${n} 组测试一致`;
  return `<div class="passed">
    <strong>${brush(true)}<span class="seal">通</span>${title}</strong>
    <div class="match">输入 ${summary(q.cases[0][0])} → 输出 ${summary(r.actual ?? q.cases[0][1])}</div>
  </div>`;
}
function diagnosis(q, r) {
  if (!r) return "";
  if (r.ok) return passed(q, r);
  let info = r.type
    ? "<b>" +
      esc(r.type) +
      " → " +
      (r.line ? "第 " + Number(r.line) + " 行" : "行号未知") +
      " → " +
      esc(r.msg) +
      "</b><small>" +
      esc(r.err) +
      "</small>"
    : r.out != null
      ? '<div class="difference"><div>输入<pre>' +
        esc(q.cases[r.index][0] || "（空）") +
        "</pre></div>" +
        diff(clean(q.cases[r.index][1]), r.out) +
        "</div>"
      : esc(r.msg);
  return '<div class="feedback bad">' + info + "</div>";
}
