const running = new WeakSet();
const advanceDelay = 1100;
const advanceHint =
  "答对 " + advanceDelay / 1000 + " 秒后自动下一题，答错手动继续";

function cancelAdvance() {
  if (autoTimer == null) return;
  clearTimeout(autoTimer);
  autoTimer = null;
  $("footer .pendingNext")?.classList.remove("pendingNext");
}
function scheduleAdvance(s, result) {
  const canAdvance = () =>
    result.ok === true &&
    d.auto &&
    !s.exam &&
    !s.done &&
    session() === s &&
    slot().res === result &&
    !view &&
    !document.hidden &&
    !dlg.open &&
    !battle &&
    (s.i < s.ids.length - 1 || streaming());
  if (!canAdvance()) return;
  const next = $("footer .advance");
  next.style.setProperty("--advance-delay", advanceDelay + "ms");
  next.classList.add("pendingNext");
  autoTimer = setTimeout(() => {
    cancelAdvance();
    if (canAdvance()) move(1);
  }, advanceDelay);
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) cancelAdvance();
});

// Keep code, answers and the explanation in a single reading order. Wide
// labels get an entire row rather than a narrow column beside a diagnosis.
function answerLayout(options, source) {
  if (!options.length) return "fill";
  const width = (line) => line.replace(/[^\x00-\x7f]/g, "xx").length;
  const lines = options.flatMap((v) => v.split(/\r?\n/));
  const widest = Math.max(...lines.map(width));
  if (lines.length !== options.length) {
    // Short alternative programs can be compared in pairs on a wide screen.
    return options.length === 4 && widest <= 23 ? "compare" : "wide";
  }
  if (widest > (source ? 36 : 19) || options.length % 2) return "wide";
  const size = widest > 8 ? "paired" : "short";
  // In landscape, put short answers beside long listings so the student
  // can compare the options while following nested indentation.
  return source && options.length === 4 && source.split("\n").length >= 7
    ? size + " beside"
    : size;
}
function optionButton(q, a, value, i) {
  const k = letter(i),
    chosen = a.text.includes(k),
    yes = a.res && q.a.includes(k),
    no = a.res && chosen && !yes;
  const state = yes ? "good" : no ? "bad" : chosen ? "selected" : "";
  const tip = yes ? "正确选项" : no ? q.wrongTips?.[k] || "误选" : "";
  const mark = tip
    ? '<b title="' +
      esc(tip) +
      '">' +
      brush(yes) +
      '<span class="visuallyHidden">' +
      esc(tip) +
      "</span></b>"
    : chosen
      ? icon("check", 20)
      : "";
  return btn(
    '<span class="letter">' +
      k +
      '</span><span class="answer' +
      (/\n/.test(value) ? " multiline" : "") +
      '">' +
      highlightOption(value) +
      "</span>" +
      mark,
    "choose(" + i + ")",
    "choice " + state,
    a.res ? "disabled" : 'aria-pressed="' + chosen + '"',
  );
}
function objective(q, a) {
  const trace = a.res && q.anim?.type === "trace";
  const source = q.c
    ? '<div class="' +
      (trace ? "trace" : "source") +
      '">' +
      codeBlock(q) +
      "</div>"
    : "";
  const choices = q.o.length
    ? q.o.map((v, i) => optionButton(q, a, v, i)).join("")
    : '<input id="fill" placeholder="输入答案，按 Enter 提交" aria-label="填空答案" autocomplete="off" oninput="draft(this.value)" value="' +
      esc(a.text) +
      '" ' +
      (a.res ? "readonly" : "") +
      ">";
  return (
    '<div class="qStage">' +
    source +
    '<div id="explain" aria-live="polite" onclick="cancelAdvance()">' +
    (a.res ? correction(q, a) : "") +
    "</div></div>" +
    '<div id="dock" class="' +
    answerLayout(q.o, q.c) +
    '">' +
    choices +
    "</div>"
  );
}
function correction(q, a) {
  const ok = a.res.ok;
  const answer = q.o.length ? [...q.a].join("、") : q.a.split("|").join(" 或 ");
  const choice =
    !ok && q.o.length && a.text
      ? '<span class="pickedAnswer">你选 ' +
        esc([...a.text].join("、")) +
        "</span> "
      : "";
  const info =
    choice +
    '<span class="seal">' +
    (ok ? "解析" : q.o.length ? "正解" : "应填") +
    "</span> " +
    (ok ? "" : "<b>" + esc(answer) + "</b> ");
  // Most callouts repeat the whole prompt. Keep them available on demand.
  const folded = q.anim?.type === "callout";
  const more = folded
    ? btn(
        "展开演示",
        "toggleDemo(this)",
        "showDemo",
        'aria-expanded="false" aria-controls="visual"',
      )
    : "";
  const retryButton =
    session().exam || !ok
      ? ""
      : btn(
          icon("retry", 18),
          "retry()",
          "retry",
          'title="重练本题" aria-label="重练本题"',
        );
  const tips = [
    ...new Set(
      [...a.text]
        .map((k) => q.wrongTips?.[k])
        .filter((t) => t && !q.why.includes(t)),
    ),
  ];
  const extra =
    tips.length && !ok
      ? '<div class="mistake">' + esc(tips.join("。")) + "。</div>"
      : "";
  return (
    '<div class="feedback ' +
    (ok ? "good" : "bad") +
    '"><div>' +
    info +
    esc(q.why) +
    extra +
    "</div>" +
    more +
    retryButton +
    '</div><div id="visual"' +
    (folded ? " hidden" : "") +
    ">" +
    (folded ? "" : explain(q, a.res)) +
    "</div>"
  );
}
function toggleDemo(button) {
  cancelAdvance();
  const visual = $("#visual");
  visual.hidden = !visual.hidden;
  button.setAttribute("aria-expanded", String(!visual.hidden));
  button.textContent = visual.hidden ? "展开演示" : "收起演示";
  if (!visual.hidden) {
    visual.innerHTML = explain(current(), slot().res);
    visual.scrollIntoView({ block: "nearest" });
  }
}
function editor(q, a, s) {
  let locked = s.done || a.res?.ok,
    r = a.res || a.sample;
  return (
    "<small>输出格式 · " +
    esc(q.fmt) +
    "</small>" +
    row(
      `<strong>main.py ${a.res?.ok ? '<span class="seal">✓ 已通过</span>' : ""}</strong>${!s.exam && a.res?.ok ? btn("重写", "retry()", "retry") : ""}`,
      "between",
    ) +
    '<div class="editor"><div id="nums"></div><textarea id="code" aria-label="Python 程序" autocomplete="off" autocapitalize="off" spellcheck="false" oninput="draft(this.value);numbers()" onscroll="syncNums()" wrap="off" ' +
    (locked ? "readonly" : "") +
    ">" +
    esc(a.text) +
    "</textarea></div>" +
    row(
      (!s.exam
        ? btn(
            a.blank ? "恢复编辑" : "关键行填空",
            'assist("blank")',
            "",
            locked ? "disabled" : "",
          ) +
          btn("思路", 'assist("hint")') +
          btn("参考", 'assist("solution")')
        : "") +
        (!locked && !s.exam ? btn("试跑", "run(true)") : "") +
        btn("样例", "showSample()") +
        btn("结果", "showResult()", "resultTab", r ? "" : "disabled"),
      "editorTools",
    ) +
    '<div id="diag" role="status">' +
    (running.has(a)
      ? "正在离线运行…"
      : a.solution
        ? codeBlock(q)
        : a.hint
          ? esc(q.hint)
          : r
            ? diagnosis(q, r)
            : sampleHTML(q)) +
    "</div>"
  );
}
function sampleHTML(q) {
  return row(
    "<div>样例输入<pre>" +
      esc(q.cases[0][0] || "（空）") +
      "</pre></div><div>样例输出<pre>" +
      esc(q.cases[0][1]) +
      "</pre></div>",
    "samples",
  );
}
function showDiagnosis() {
  const reader = $("#reader");
  if (
    $("#diag") &&
    $("#diag").getBoundingClientRect().bottom >
      reader.getBoundingClientRect().bottom
  )
    reader.scrollTop = reader.scrollHeight;
}
function showSample() {
  slot().hint = slot().solution = false;
  $("#diag").scrollTop = 0;
  $("#diag").innerHTML = sampleHTML(current());
  showDiagnosis();
}
function showResult() {
  slot().hint = slot().solution = false;
  $("#diag").scrollTop = 0;
  $("#diag").innerHTML = diagnosis(current(), slot().res || slot().sample);
  showDiagnosis();
}
const symbols = ["    "];
function syncNums() {
  $("#nums").scrollTop = $("#code").scrollTop;
}
function numbers(line = 0) {
  let el = $("#code");
  $("#nums").innerHTML = list(
    el.value.split("\n").length,
    (i) =>
      '<div class="' +
      (i + 1 === line ? "errorLine" : "") +
      '">' +
      (i + 1) +
      "</div>",
  );
  if (line)
    el.scrollTop = (line - 3) * parseFloat(getComputedStyle(el).lineHeight);
  syncNums();
}
function insert(i) {
  let e = $("#code");
  if (!e || e.readOnly) return;
  e.setRangeText(symbols[i], e.selectionStart, e.selectionEnd, "end");
  e.focus();
  e.dispatchEvent(new Event("input"));
}
function draft(v) {
  let a = slot();
  const wasGraded = !!a.res;
  a.text = v;
  delete a.sample;
  delete a.res;
  if (wasGraded) studyFooter(current(), a, session());
  if ($("#diag")) {
    a.hint = a.solution = false;
    $(".resultTab").disabled = true;
    $("#diag").innerHTML = sampleHTML(current());
  }
  save();
}
function assist(k) {
  let a = slot(),
    s = session();
  if (s.exam) return;
  if (!a.help && !a.res?.ok) {
    a.help = true;
    if (k === "hint" && d.gear.includes(17) && !s.ruler) s.ruler = true;
    else d.combo = 0;
  }
  if (k === "blank") {
    a.hint = a.solution = false;
    [a.text, a.alt] = [a.alt ?? current().blank, a.text];
    a.blank = !a.blank;
    delete a.res;
    delete a.sample;
  } else {
    a[k] = !a[k];
    a[k === "hint" ? "solution" : "hint"] = false;
  }
  save();
  render();
  if (k !== "blank") return showDiagnosis();
  if (a.blank) {
    const reader = $("#reader");
    const top = reader.getBoundingClientRect().top;
    const editorTop = $(".editor").getBoundingClientRect().top;
    const end = $("#diag").getBoundingClientRect().bottom;
    // Keep the editable line in view on short phones. A taller screen
    // also fits the sample input and output below it.
    reader.scrollTop += Math.min(
      editorTop - top,
      Math.max(0, end - top - reader.clientHeight),
    );
    const code = $("#code");
    const blank = code.value.indexOf("____");
    if (blank >= 0) {
      code.focus({ preventScroll: true });
      code.setSelectionRange(blank, blank + 4);
      const line = code.value.slice(0, blank).split("\n").length;
      code.scrollTop =
        (line - 0.5) * parseFloat(getComputedStyle(code).lineHeight) -
        code.clientHeight / 2;
    }
  }
}
function choose(i) {
  let a = slot(),
    q = current();
  if (a.res || (!q.o?.[i] && q.o?.[i] !== "") || grading) return;
  let k = letter(i);
  a.text =
    q.kind === "多选"
      ? a.text.includes(k)
        ? a.text.replace(k, "")
        : [...a.text, k].sort().join("")
      : k;
  if (!session().exam && q.kind !== "多选") check();
  else {
    save();
    render();
  }
}
function finish(r) {
  let a = slot(),
    s = session(),
    q = current();
  a.res = r;
  const reward = award(q, r.ok, a.help, s);
  if (!q.kind && r.ok) r.reward = reward;
  save();
  render();
  if (q.kind) {
    if (!r.ok) {
      const bad = $("#dock .choice.bad");
      if (bad && !reduced.matches) bad.classList.add("shake");
    }
  } else showDiagnosis();
  scheduleAdvance(s, r);
}
function check() {
  let q = current(),
    a = slot(),
    s = session();
  // A repeated grading call cannot dismiss the result. Advancing is a
  // separate action, shared by the next button and keyboard shortcuts.
  if (s.done || a.res?.ok || (q.kind && a.res)) return;
  if (!q.kind) return run(s.exam);
  if (s.exam) return move(1);
  if (q.o.length && !a.text) return move(1);
  if (!a.text.trim()) return toast("请先作答");
  finish({ ok: judge(q, a.text) });
}
async function run(sample) {
  let a = slot(),
    q = current(),
    s = session(),
    code = a.text;
  if (grading || running.has(a) || s.done || a.res?.ok) return;
  if (!code.trim()) return toast("请先输入程序");
  a.hint = a.solution = false;
  const pos = code.indexOf("____");
  if (pos >= 0) {
    $("#diag").scrollTop = 0;
    const el = $("#code");
    $("#diag").textContent = "请先将 ____ 替换为代码";
    el.focus();
    el.setSelectionRange(pos, pos + 4);
    el.scrollTop =
      (code.slice(0, pos).split("\n").length - 3) *
      parseFloat(getComputedStyle(el).lineHeight);
    return;
  }
  running.add(a);
  $("#diag").textContent = "正在离线运行…";
  try {
    let r = await evaluate(q, code, sample);
    running.delete(a);
    if (
      a.text !== code ||
      s !== session() ||
      a !== slot() ||
      view ||
      grading ||
      s.done
    ) {
      if (!view && a === slot()) render();
      return;
    }
    if (!sample) finish(r);
    else {
      delete a.res;
      a.sample = r;
      if (r.ok) sound("sample");
      render();
      showDiagnosis();
    }
  } catch (e) {
    if (a === slot() && $("#diag")) $("#diag").textContent = e.message;
  } finally {
    running.delete(a);
  }
}
function retry() {
  let a = slot();
  delete a.res;
  delete a.sample;
  if (current().kind) a.text = "";
  else {
    a.help = false;
    a.hint = a.solution = a.blank = false;
    a.text = "";
    delete a.alt;
  }
  save();
  render();
  $("#reader").scrollTop = 0;
}
// Match the original text before escaping, so comparisons and quoted HTML stay literal.
const inlinePython =
  /(?:'[^'\n]*'|"[^"\n]*")\.format\([^()\n]*\)|(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*\((?:[^()\n]|\([^()\n]*\))*\)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|(?:[A-Za-z_]\w*)?\[[^\]\n]*\]|\d+(?:\.\d+)?(?: *(?:[-+*/%=<>!]+) *\d+(?:\.\d+)?)*|[A-Za-z_]\w*(?:\.\w+)*|\/\/|\*\*|==|!=|<=|>=|[-+*/%=<>!&^~|@]+/g;
const focusWords = /错误的是|错误的|不正确|不能|不会|不是|不属于|不可能/g;
function paint(text, pattern, classify) {
  let html = "",
    pos = 0;
  for (const m of text.matchAll(pattern)) {
    html +=
      esc(text.slice(pos, m.index)) +
      classify(m[0], text.slice(m.index + m[0].length));
    pos = m.index + m[0].length;
  }
  return html + esc(text.slice(pos));
}
const stemTokens = new RegExp(
  focusWords.source + "|" + inlinePython.source,
  "g",
);
function highlightStem(text) {
  return paint(text, stemTokens, (v) => {
    if (/^(Python|_+|[0-9]+(?:\.[0-9]+)?)$/i.test(v)) return esc(v);
    if (!/^[一-龥]/.test(v)) return "<code>" + esc(v) + "</code>";
    return '<strong class="warn">' + v + "</strong>";
  });
}
const optionTokens =
  /"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|[A-Za-z_]\w*|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?|[()[\]{}.,:*/%+=<>!&^~|@#-]+/g;
function highlightOption(text) {
  return paint(text, optionTokens, (v, tail) => {
    const tone = /^['"]/.test(v)
      ? "literal"
      : /^(?:\d|\.\d)/.test(v)
        ? "number"
        : /(?:Error|Exception|StopIteration)$/.test(v)
          ? "warn"
          : /^(True|False|None|int|float|str|list|dict|tuple|set|bool|def|class|with|nonlocal|global|if|else|elif|while|for|in|is|not|and|or|return|yield|lambda|try|except|finally|as|break|continue|pass|import|from|raise|assert|del|async|await)$/.test(
                v,
              )
            ? "keyword"
            : /^[A-Za-z_]/.test(v) &&
                (/^\s*\(/.test(tail) ||
                  /^(print|range|input|len|sort|sorted|open|sum|max|min|abs|append|format)$/.test(
                    v,
                  ))
              ? "method"
              : "token";
    return '<code class="' + tone + '">' + esc(v) + "</code>";
  });
}
// Keep the provenance of replacement questions in the answer sheet.
const draftNote = "（替代练习，原图待核）";
function questionTitle(text) {
  if (text.endsWith(draftNote)) text = text.slice(0, -draftNote.length);
  return (
    (text.length > 23 ? '<h1 class="lengthy">' : "<h1>") +
    highlightStem(text) +
    "</h1>"
  );
}
function marks(q) {
  const s = session();
  const pos =
    streaming() && !d.pure
      ? "#" + String((s.offset || 0) + s.i + 1).padStart(3, "0")
      : s.i + 1 + "/" + s.ids.length;
  const pct = Math.min(100, (100 * (s.i + 1)) / Math.max(1, s.ids.length));
  const title = d.pure ? s.title.replace("错题悬赏", "错题重练") : s.title;
  const mult = [1, 1.3, 1.6, 2, 2.5, 3][Math.min(5, Math.max(0, d.combo - 1))];
  const combo =
    !d.pure && d.combo >= 2
      ? `<span class="comboPill ${d.combo >= 10 ? "mythic" : d.combo >= 5 ? "hot" : ""}">🔥 ${d.combo}连 ×${mult}</span>`
      : "";
  const copy =
    q.kind && q.c && !s.exam
      ? btn(
          icon("copy", 15),
          "copySnippet(this)",
          "quickAct copyCode",
          'title="复制代码" aria-label="复制代码"',
        )
      : "";
  return (
    `<i class="deckBar" style="width:${pct}%"></i>` +
    btn(
      `<span class="deckName">${esc(title)}</span><span class="kind">${q.kind || "编程"}</span>` +
        icon("down", 14),
      "sheet()",
      "kindMenu",
      'aria-haspopup="dialog" title="切换题组、功法或打开答题卡"',
    ) +
    combo +
    `<div class="navRight">` +
    btn(pos, "sheet()", "quickCounter", 'title="打开答题卡"') +
    btn(
      icon("star", 16),
      "favorite(this)",
      "quickAct fav",
      `aria-pressed="${!!d.fav[q.id]}" title="${d.fav[q.id] ? "取消收藏" : "收藏本题"}" aria-label="收藏"`,
    ) +
    btn(
      icon("note", 16),
      "note()",
      d.notes[q.id] ? "quickAct note marked" : "quickAct note",
      'title="笔记" aria-label="笔记"',
    ) +
    copy +
    `</div>`
  );
}
function questionTools(q, s) {
  const topic = topics[q.z];
  const position =
    streaming() && !d.pure
      ? "#" + String((s.offset || 0) + s.i + 1).padStart(3, "0")
      : s.i + 1 + "/" + s.ids.length;
  const gem =
    '<svg class="gem" width="10" height="10" aria-hidden="true" fill="' +
    (d.pure ? colors[q.z] : disciplines[q.z][0]) +
    '"><circle cx="5" cy="5" r="5"/></svg>';
  const star = q.highFreq ? '<span class="frequent">高频题</span>' : "";
  const info = row(
    '<span class="counter">' +
      position +
      "</span>" +
      gem +
      esc(topic) +
      star +
      (q.t.endsWith(draftNote) ? draftNote : ""),
    "questionDetails",
  );
  const copy =
    q.kind && q.c && !s.exam && !slot().res
      ? btn(
          icon("copy", 16) + "复制代码",
          "copySnippet(this)",
          "copyCode",
          'aria-live="polite"',
        )
      : "";
  return (
    info +
    row(
      btn(
        icon("star", 17) + (d.fav[q.id] ? "已收藏" : "收藏"),
        "favorite(this)",
        "fav",
        'aria-pressed="' + !!d.fav[q.id] + '"',
      ) +
        btn(
          icon("note", 17) + (d.notes[q.id] ? "查看笔记" : "写笔记"),
          "note()",
          d.notes[q.id] ? "note marked" : "note",
        ) +
        copy,
      "questionTools",
    )
  );
}
function study() {
  const s = session(),
    a = slot(),
    q = current();
  $("nav").innerHTML = marks(q);
  main.classList.toggle("program", !q.kind);
  main.innerHTML =
    questionTitle(q.t) + (q.kind ? objective(q, a) : editor(q, a, s));
  if (q.kind) playTrace(q);
  else numbers((a.res || a.sample)?.line);
  studyFooter(q, a, s);
}
function studyFooter(q, a, s) {
  const done = a.res,
    exam = s.exam && !s.done;
  const advance = (exam && q.kind) || s.done || (done && (done.ok || q.kind));
  const skip = !advance && q.o?.length && !a.text;
  const label = advance
    ? "下一题 →"
    : skip
      ? "跳过 →"
      : !q.kind
        ? exam
          ? "运行样例"
          : "运行"
        : "确认答案";
  const examAction = s.exam
    ? btn(
        s.done ? "成绩" : grading ? "批改中…" : "交卷",
        s.done ? "summary()" : "confirmGrade()",
        "submitExam",
      )
    : "";
  const review =
    !done || s.exam || done.ok
      ? ""
      : q.kind
        ? btn(icon("retry", 17) + "重答", "retry()", "retry tryAgain")
        : btn("下一题 →", "move(1)", "manualNext");
  $("footer").innerHTML =
    btn(
      label,
      advance ? "move(1)" : "check()",
      skip ? "skip" : advance ? "primary advance" : "primary",
      !q.kind && !advance ? 'title="Ctrl / ⌘ + Enter 运行"' : 'title="Enter"',
    ) +
    (done && !exam ? verdictStamp(done.ok) : "") +
    review +
    examAction;
}
function move(n) {
  let s = session();
  if (s.i + n < 0) return;
  if (s.i + n >= s.ids.length) return streaming() ? continueStream(s) : sheet();
  jump(s.i + n);
}
function jump(i) {
  if (grading) return;
  const changing = i !== session().i;
  // Dismiss transient input feedback from the previous question.
  if ($("#flash").textContent) toast("");
  session().i = i;
  dlg.close();
  save();
  render();
  $("#reader").scrollTo(0, 0);
  if (changing) {
    transitionRain();
    if (!reduced.matches) {
      main.classList.remove("turnIn");
      void main.offsetWidth;
      main.classList.add("turnIn");
    }
  }
}
function start(k, title, items, i = 0, exam = false, reset = false) {
  if (grading) return;
  if (!items.length) return toast("暂无符合条件的题目");
  if (!d.sessions[k] || reset) d.sessions[k] = fresh(title, items, exam, i);
  d.active = k;
  view = 0;
  jump(session().i);
}
function chapter(z) {
  start("z" + z, topics[z], ids(bank.filter((q) => q.z === z)));
}
function sheet() {
  let s = session(),
    left = s.ids.findIndex((_, i) =>
      s.exam ? !s.slots[i]?.text?.trim() : !s.slots[i]?.res,
    );
  popup(
    "答题卡 · " + (d.pure ? s.title.replace("错题悬赏", "错题重练") : s.title),
    questionTools(current(), s) +
      groupLinks() +
      row(
        btn(
          left < 0 ? (streaming() ? "接着练" : "全部完成") : "首个未完成",
          left < 0 && streaming()
            ? "continueStream(session())"
            : "jump(" + Math.max(0, left) + ")",
          "soft",
        ) +
          (s.exam
            ? btn(
                s.done ? "成绩概览" : "交卷",
                s.done ? "summary()" : "confirmGrade()",
                "primary",
              )
            : btn(streaming() ? "从头练习" : "重练本组", "restart()")),
      ) +
      '<div class="grid">' +
      s.ids
        .map((k, i) => {
          let a = s.slots[i];
          return btn(
            (s.offset || 0) + i + 1,
            "jump(" + i + ")",
            (i === s.i ? "here " : "") +
              (a?.res
                ? a.res.ok
                  ? "good"
                  : "bad"
                : a?.text
                  ? "selected"
                  : ""),
          );
        })
        .join("") +
      "</div>",
  );
}
function restart() {
  let s = session();
  if (streaming()) {
    const pool =
      d.active === "high"
        ? high
        : d.active === "program"
          ? ids(P)
          : ids(bank.filter((q) => q.z === Number(d.active[1])));
    return start(d.active, s.title, pool, 0, false, true);
  }
  start(d.active, s.title, s.ids, 0, s.exam, true);
}
function favorite(button) {
  const k = current().id;
  d.fav[k] = !d.fav[k];
  for (const el of document.querySelectorAll(".fav")) {
    el.setAttribute("aria-pressed", String(d.fav[k]));
    if (el.closest(".questionTools"))
      el.innerHTML = icon("star", 17) + (d.fav[k] ? "已收藏" : "收藏");
  }
  save();
}
function saveNote(value) {
  d.notes[current().id] = value;
  save();
}
function note() {
  popup(
    "个人笔记 · " + current().id,
    '<textarea aria-label="笔记" oninput="saveNote(this.value)">' +
      esc(d.notes[current().id]) +
      "</textarea><small>输入自动保存</small>" +
      btn("完成", "dlg.close()", "primary"),
  );
}
document.addEventListener("keydown", (e) => {
  if (
    ((battle || gardenOpen) && e.target.closest?.("#journey")) ||
    dlg.open ||
    view ||
    grading ||
    e.isComposing ||
    e.altKey
  )
    return;
  let k = e.key,
    t = e.target;
  if (e.ctrlKey || e.metaKey) {
    if (k === "Enter" && !current().kind) {
      e.preventDefault();
      run(session().exam);
    }
    return;
  }
  if (t.matches("textarea")) {
    if (k === "Tab") {
      e.preventDefault();
      insert(0);
    }
    return;
  }
  if (e.repeat || (t.matches("input,select") && k !== "Enter")) return;
  if (k === "Enter" && t.matches("button")) return;
  if (k === "Enter" || (k === " " && !t.matches("input,button,select"))) {
    e.preventDefault();
    $("footer button")?.click();
  } else if (k === "ArrowLeft" || k === "ArrowRight") {
    e.preventDefault();
    move(k === "ArrowLeft" ? -1 : 1);
  } else if (/^[a-e1-5]$/i.test(k) && current().o?.length) {
    e.preventDefault();
    choose(Number(k) ? +k - 1 : k.toUpperCase().charCodeAt(0) - 65);
  }
});

async function copySnippet(button) {
  const source = current().c;
  let copied = false;
  try {
    await navigator.clipboard.writeText(source);
    copied = true;
  } catch {
    // Some browsers disable the Clipboard API on file:// URLs.
    const text = document.createElement("textarea");
    text.value = source;
    text.style.cssText = "position:fixed;inset:0;opacity:0;pointer-events:none";
    (dlg.open ? dlg : document.body).append(text);
    text.select();
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    } finally {
      text.remove();
      button.focus({ preventScroll: true });
    }
  }
  const compact = button.classList.contains("quickAct");
  button.innerHTML = compact
    ? icon("check", 15)
    : copied
      ? icon("check", 15) + "已复制"
      : "请手动复制";
  if (compact) toast(copied ? "已复制代码" : "请手动复制");
  setTimeout(() => {
    button.innerHTML = compact ? icon("copy", 15) : icon("copy", 15) + "复制代码";
  }, 1600);
}
