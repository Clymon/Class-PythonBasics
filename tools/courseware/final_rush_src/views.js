function toTop() {
  window.scrollTo(0, 0);
  $("#reader").scrollTo(0, 0);
}
const navItems = ["刷题", "模考", "题库", "复习本"];
function topbar() {
  document.body.classList.toggle("pure", !!d.pure);
  document.body.classList.toggle("night", !!d.dark);
  const mode = d.pure ? "仙城" : "纯净";
  const theme = d.dark ? "日间" : "夜间";
  $("header").innerHTML =
    '<div class="brand">' +
    icon("terminal", 26) +
    "<b class='wordmark'>琉璃问道</b><span>PYTHON</span></div>" +
    row(
      navItems
        .map((t, i) =>
          btn(
            t,
            "go(" + i + ")",
            view === i ? "on" : "",
            view === i ? 'aria-current="page"' : "",
          ),
        )
        .join(""),
      "tabs",
    ) +
    row(
      btn(
        icon("bolt", 16) + "<span>连刷</span>",
        'toggle("auto")',
        "fast",
        `title="${advanceHint}" aria-label="连刷" aria-pressed="${!!d.auto}"`,
      ) +
        btn(
          icon(d.pure ? "terminal" : "focus", 16) + "<span>" + mode + "</span>",
          'toggle("pure")',
          "mode",
          `title="切换到${mode}模式" aria-label="切换到${mode}模式"`,
        ) +
        (d.pure
          ? btn(
              icon(d.dark ? "sun" : "moon", 16),
              'toggle("dark")',
              "theme",
              `title="${theme}模式" aria-label="${theme}模式"`,
            )
          : "") +
        btn(
          icon("settings", 16),
          "settings()",
          "",
          'aria-label="设置" title="设置"',
        ),
      "tools",
    );
}
function render() {
  stopTurn();
  cancelAdvance();
  topbar();
  stage();
  main.classList.remove("program");
  $("nav").innerHTML = $("footer").innerHTML = "";
  [study, exams, browse, book][view]();
}
function go(i) {
  if (grading) return;
  dlg.close();
  view = i;
  render();
  toTop();
}
function toggle(k) {
  if (k === "pure" && battle) leaveDuel();
  d[k] = !d[k];

  if (d.pure || d.mute) {
    audio?.close();
    audio = null;
    document.querySelectorAll(".notice,.spark").forEach((e) => e.remove());
  }
  save();
  render();
  if (dlg.open) settings();
}
function settings() {
  popup(
    "设置",
    ["夜间模式（纯净）", "纯净模式", "关闭音效", advanceHint, "关闭数字雨"]
      .map((t, i) => {
        let k = ["dark", "pure", "mute", "auto", "noRain"][i];
        return btn(
          t + "　" + (d[k] ? "开" : "关"),
          'toggle("' + k + '")',
          "line",
        );
      })
      .join("") +
      (d.pure
        ? ""
        : "<h3>打坐与突破</h3><p>每秒打坐增加 1 修为，离线也累积。独立答对、连击、订正和编程都会加快修行。修为提高道心、神识和法障。灵力只用于抽装备。</p><p>点挑战或突破自动斗法，战斗期间无需答题。异兽录可预览六大模型和 NVIDIA 算力卡家族，每族六种形态。每种形态有五档难度，获胜后点亮对应的印记。预览不会更换对手。我方先手，神识决定神通威力，法障抵消一部分伤害，道心先耗尽的一方落败。修为下方的进度条表示预计能削减的敌方道心比例。获胜进一重，三胜进一境。梁祖后仍可继续突破。失败不扣修为。</p><h3>法相与装备</h3><p>点主角查看六境法相。每次突破留存功法与穿戴，点金点小境回看。光环按最近 40 次独立答对的功法配比分色，主修决定神通，同占比取最近修习的一门。</p><p>衣服和靴子主加道心，披风和饰品主加法障，武器主加神识。每个位置穿一件，同套穿齐 2、3、5 件逐档叠加，跨套可混搭。每独立答对 5 道新题可补领一件退池旧藏，补领不计抽数。抽奖机按累计抽数升级，单价和概率在抽装备页公示。聚灵券优先抵扣，十连跨级按每抽所在等级计价。十抽保底玄品，四十抽保底为已开放的最高非圣品，四级起为仙品。首题独立答对、首次独立通过编程题可得聚灵券。仙品券在抽奖机 4 级后可用。</p>") +
      "<h3>本地记录</h3><p>进度只保存在当前浏览器。换设备、移动文件或清理缓存前，请先导出备份。</p>" +
      row(
        btn(
          "导出 JSON",
          'download("期末爽刷进度.json",JSON.stringify(d))',
          "primary",
        ) + btn("导入恢复", 'document.getElementById("file").click()', "soft"),
      ) +
      '<input hidden id="file" type="file" accept=".json" onchange="restore(this.files[0])"><p id="importMsg"></p><small>离线 Python · Pyodide 0.27.7（MPL-2.0）<br>单选、判断即选即判，多选需确认。模考交卷后统一批改。填空多空用空格分隔。编程按测试输出判分。</small>',
  );
}
let backup;
async function restore(file) {
  if (!file || grading) return;
  try {
    backup = validate(JSON.parse(await file.text()));
    $("#importMsg").innerHTML =
      "将覆盖当前进度。" + btn("确认恢复", "applyBackup()", "soft");
  } catch {
    $("#importMsg").textContent = "文件格式不正确，原记录已保留。";
  }
}
function applyBackup() {
  if (grading) return;
  let old = d;
  try {
    if (battle) leaveDuel();
    gardenOpen = false;
    d = backup;
    loot = [];
    fullPower = false;
    lastRise = null;
    selectedRelic = null;
    gearFilter = -1;
    go(0);
    save();
  } catch {
    d = old;
    go(0);
    toast("无法恢复，原进度已保留");
  }
}
function wrong() {
  return ids(bank.filter((q) => record(q).wrong));
}
function mistakes() {
  start("wrong", d.pure ? "错题重练" : "错题悬赏", wrong(), 0, false, true);
  if (!wrong().length && dlg.open) popup("错题本", "暂无待订正题目");
}
function groupLinks() {
  return row(
    btn("高频必刷　457 题", 'start("high","高频必刷",high)') +
      btn(d.pure ? "八章定向冲刺" : "八门功法", "chapters()") +
      btn(
        (d.pure ? "错题重练" : "错题悬赏") + "　" + wrong().length + " 题",
        "mistakes()",
      ) +
      btn("编程实修　159 题", 'start("program","编程实修",ids(P))') +
      btn(
        "随机 15 题",
        'start("random","随机 15 题",shuffle(ids(Q)).slice(0,15),0,false,true)',
      ) +
      btn("学习路线　48 核心题", "route()") +
      btn("模考", "go(1)"),
    "groupLinks",
  );
}
function chapters() {
  popup(
    d.pure ? "八章定向冲刺" : "八门功法",
    '<p class="schoolIntro">' +
      (d.pure
        ? "按章节连续练习"
        : "随时换修，自动续题。独立答对后记入对应功法。") +
      "</p>" +
      topics
        .map((t, z) => {
          const pool = bank.filter((q) => q.z === z);
          return btn(
            `${d.pure ? "" : schoolMark(z)}<span>${d.pure ? "" : "<b>" + schools[z] + "</b>"}${t}</span>
        <small>独立答对 ${pool.filter((q) => record(q).solo).length} / ${pool.length}${d.active === "z" + z ? "　当前" : ""}</small>`,
            "chapter(" + z + ")",
            "line skillLine",
            d.pure ? "" : `style="--tint:${disciplines[z][0]}"`,
          );
        })
        .join("") +
      btn("高频合修 · 全部类目", 'start("high","高频必刷",high)', "line") +
      btn("编程实修 · 全部类目", 'start("program","编程实修",ids(P))', "line"),
  );
}
function route() {
  popup(
    "学习路线 · 48 核心题",
    btn("继续练习", 'start("route","学习路线",core)', "primary") +
      units
        .map((u, i) =>
          btn(
            "0" +
              (i + 1) +
              "　" +
              u.title +
              "<small>" +
              u.goals.join(" → ") +
              "</small>",
            'start("route","学习路线",core);jump(' + 6 * i + ")",
            "line",
          ),
        )
        .join(""),
  );
}
function exams() {
  d.seed ??= String(Math.floor(100000 + 900000 * Math.random()));
  main.innerHTML =
    "<h2>模考</h2><p>交卷后统一批改，自动保存作答进度。相同卷号可继续作答或复盘。</p><h3>编程模拟卷</h3><small>4 道容易 · 2 道中等 · 1 道稍难，共 100 分</small>" +
    row(
      '<input id="seed" aria-label="六位卷号" inputmode="numeric" maxlength="6" value="' +
        esc(d.seed) +
        '">' +
        btn("换一套", "d.seed=null;exams()", "soft") +
        btn("进入编程卷", "paper(0)", "primary"),
    ) +
    '<h3>客观题样卷</h3><small>每卷 85 题 · 多选每题 2 分，其他每题 1 分。按原卷顺序，使用修订题面与答案。</small><div class="papers">' +
    list(20, (i) =>
      btn(
        "第 " + (i + 1) + " 卷<small>" + examState("p" + (i + 1)) + "</small>",
        "paper(" + (i + 1) + ")",
        "soft",
      ),
    ) +
    "</div>";
}
function examState(k) {
  let s = d.sessions[k];
  return !s ? "未开始" : s.done ? s.points + " 分" : "继续作答";
}
function paper(n) {
  if (!n) {
    let v = $("#seed").value;
    if (!/^\d{6}$/.test(v)) return toast("请输入 6 位数字");
    d.seed = v;
  }
  let k = "p" + (n || d.seed);
  start(
    k,
    n ? "客观卷 " + n : "编程卷 " + d.seed,
    n ? papers[n] : compose(d.seed),
    0,
    true,
  );
}
function confirmGrade() {
  let s = session();
  if (grading || s.done) return;
  popup(
    "确认交卷",
    "<p>剩余 " +
      s.ids.filter((k, i) => !s.slots[i]?.text?.trim()).length +
      " 题未作答，交卷后将冻结本次答案。</p>" +
      btn("确认交卷", "grade()", "primary"),
  );
}
async function grade() {
  let s = session();
  if (grading || s.done) return;
  grading = true;
  dlg.close();
  cancelAdvance();
  document.body.inert = true;
  try {
    let results = [];
    for (let [i, k] of s.ids.entries()) {
      let q = byId[k],
        a = slot(s, i);
      if (!q.kind) toast("离线批改中 · " + (i + 1) + " / 7");
      results.push(
        q.kind ? { ok: judge(q, a.text) } : await evaluate(q, a.text),
      );
    }
    s.points = 0;
    s.done = true;
    results.forEach((r, i) => {
      let q = byId[s.ids[i]],
        a = slot(s, i);
      a.res = r;
      if (r.ok) s.points += score(q);
      if (a.text.trim()) award(q, r.ok, false, s, true);
      else (d.records[q.id] ??= {}).wrong = true;
    });
    d.history.unshift({
      title: s.title,
      points: s.points,
      time: new Date().toLocaleString(),
      key: d.active,
    });
    save();
    toast("");
    render();
    summary();
  } catch (e) {
    toast("批改中断，答案已保留。" + e.message);
  } finally {
    grading = false;
    document.body.inert = false;
  }
}
function summary() {
  let s = session();
  popup(
    s.title + " · " + s.points + " / 100 分",
    "<p>答对 " +
      s.ids.filter((_, i) => s.slots[i].res.ok).length +
      " / " +
      s.ids.length +
      " 题，点击题号查看原题与解析。</p>" +
      row(
        btn("逐题复盘", "sheet()", "primary") +
          btn("重考本卷", "restart()", "soft"),
      ),
  );
}
let filter = {},
  results = [],
  offset = 0;
function select(k, labels) {
  return (
    '<select aria-label="' +
    labels[0] +
    '" onchange="filter.' +
    k +
    '=this.selectedIndex;listing()">' +
    labels
      .map(
        (v, i) =>
          "<option " +
          (i === filter[k] ? "selected" : "") +
          ">" +
          esc(v) +
          "</option>",
      )
      .join("") +
    "</select>"
  );
}
const kinds = ["全部题型", "单选", "多选", "判断", "填空", "编程"],
  states = ["全部状态", "未练", "待订正", "辅助通过", "独立通过"];
function browse() {
  main.innerHTML =
    '<h2>题库</h2><input placeholder="搜索题干、代码、选项或题号" aria-label="搜索题库" value="' +
    esc(filter.text) +
    '" oninput="filter.text=this.value;listing()">' +
    row(
      select("kind", kinds) +
        select("z", ["全部章节", ...topics]) +
        select("src", [
          "全部来源",
          "高频考点",
          "编程题",
          ...Object.keys(papers).map((n) => "卷" + n),
        ]) +
        select("state", states) +
        btn("重置", "filter={};browse()"),
      "filters",
    ) +
    '<div id="list"></div>';
  listing();
}
function listing() {
  let f = filter;
  results = bank.filter(
    (q) =>
      (!f.kind || kinds[f.kind] === (q.kind || "编程")) &&
      (!f.z || q.z === f.z - 1) &&
      (!f.src ||
        (f.src === 1
          ? q.highFreq
          : f.src === 2
            ? !q.kind
            : q.sources?.some((t) =>
                t.startsWith("卷" + (f.src - 2) + "-"),
              ))) &&
      (!f.state || states[f.state] === statusOf(q)) &&
      [q.id, q.t, q.c, q.tag, ...(q.o || [])]
        .join(" ")
        .toLowerCase()
        .includes((f.text || "").trim().toLowerCase()),
  );
  pageList(0);
}
function pageList(n) {
  offset = n;
  $("#list").innerHTML =
    row(
      "<strong>" +
        results.length +
        " 题</strong>" +
        (n ? btn("上一页", "pageList(" + (n - 20) + ");toTop()") : "") +
        (n + 20 < results.length
          ? btn("下一页", "pageList(" + (n + 20) + ");toTop()")
          : "") +
        "<small>" +
        (results.length ? n + 1 : 0) +
        " – " +
        Math.min(n + 20, results.length) +
        "</small>",
    ) +
    results
      .slice(n, n + 20)
      .map((q, i) =>
        btn(
          "<small>" +
            q.id +
            "　" +
            (q.kind || "编程") +
            " · " +
            topics[q.z] +
            " · " +
            statusOf(q) +
            "</small>" +
            esc(q.t) +
            (view === 3 && d.notes[q.id]
              ? "<p>" + esc(d.notes[q.id]) + "</p>"
              : ""),
          'start("list","题库练习",ids(results),' + (n + i) + ",false,true)",
          "line",
        ),
      )
      .join("");
}
let section = 0;
function book() {
  main.innerHTML =
    "<h2>复习本</h2>" +
    row(
      ["错题本", "收藏夹", "个人笔记", "成绩历史"]
        .map((t, i) =>
          btn(t, "section=" + i + ";book()", i === section ? "primary" : ""),
        )
        .join(""),
    ) +
    '<div id="list"></div>';
  if (section === 3) {
    $("#list").innerHTML =
      d.history
        .map(
          (h) =>
            "<p>" +
            esc(h.title) +
            "　" +
            esc(h.points) +
            " 分<small>" +
            esc(h.time) +
            "</small></p>",
        )
        .join("") || "暂无模考成绩";
    return;
  }
  results = bank.filter(
    (q) => [record(q).wrong, d.fav[q.id], d.notes[q.id]?.trim()][section],
  );
  pageList(0);
}
loadProgress();
render();
