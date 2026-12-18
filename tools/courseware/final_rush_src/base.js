const { Q, P, papers } = JSON.parse(
  document.getElementById("bank").textContent,
);
function judge(q, a = "") {
  if (q.o.length) return a === q.a;
  const norm = (s) => {
    s = s.trim().replace(/[，]/g, ",").replace(/\s+/g, " ");
    if (q.id === "256") return s.replace(/\s/g, "");
    if (q.id === "364") return s.replace(/[\s,、；;]+/g, " ");
    if (["165", "264", "356"].includes(q.id)) return s.replace(/\(\)$/, "");
    return s.replace(/^(['"])(.*)\1$/, "$2");
  };
  return q.a.split("|").some((v) => norm(v) === norm(a));
}
async function python(code, inputs) {
  try {
    let raw = Uint8Array.from(atob(runtime[0]), (c) => c.charCodeAt(0));
    let js = await new Response(
      new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip")),
    ).blob();
    let url = URL.createObjectURL(new Blob([js], { type: "text/javascript" }));
    return await new Promise((resolve) => {
      let w = new Worker(url),
        timer;
      const close = (result) => {
        clearTimeout(timer);
        w.terminate();
        URL.revokeObjectURL(url);
        resolve(result);
      };
      timer = setTimeout(
        () => close({ error: "运行时加载超时，请重试。" }),
        25000,
      );
      w.onerror = (e) =>
        close({ error: e.message || "浏览器无法运行，请使用新版 Chrome。" });
      w.onmessage = (e) => {
        if (e.data.ready) {
          clearTimeout(timer);
          timer = setTimeout(
            () =>
              close({
                results: [{ err: "超时 · 请检查循环条件或递归出口。" }],
              }),
            4000,
          );
        } else close(e.data);
      };
      w.postMessage({ assets: runtime[1], inputs, code });
    });
  } catch (e) {
    return { error: String(e) };
  }
}
const $ = (s) => document.querySelector(s),
  main = $("main"),
  dlg = $("dialog"),
  esc = (s) =>
    String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
const bank = [
    ...Q,
    ...P.sort((a, b) => "EMH".indexOf(a.id[0]) - "EMH".indexOf(b.id[0])),
  ],
  byId = Object.fromEntries(bank.map((q) => [q.id, q]));
const topics = [
  "基础语法与输入输出",
  "数字与运算符",
  "字符串",
  "组合数据类型",
  "分支、循环与异常",
  "函数与递归",
  "文件与数据组织",
  "模块与标准库",
];
function shuffle(a, rng = Math.random) {
  a = a.slice();
  for (let i = a.length - 1; i > 0; i--) {
    let j = Math.floor(rng() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
function compose(seed) {
  let x = Number(seed) + 1;
  function rng() {
    x = (Math.imul(1664525, x) + 1013904223) >>> 0;
    return x / 4294967296;
  }
  let ids = [],
    counts = {};
  for (let [level, n] of [
    ["E", 4],
    ["M", 2],
    ["H", 1],
  ]) {
    for (let q of shuffle(
      P.filter((q) => q.id[0] === level),
      rng,
    )) {
      if (counts[q.tag] >= 2) continue;
      ids.push(q.id);
      counts[q.tag] = (counts[q.tag] || 0) + 1;
      if (!--n) break;
    }
    if (n) throw Error("组卷失败");
  }
  return ids;
}
const units = [
  [
    "输入与输出",
    "读入两个数，交换顺序输出",
    "控制两个数之间的分隔符",
    "108 157 E24 207 241 E28",
  ],
  [
    "整除与取余",
    "分别算出商和余数",
    "求一个数除以 3 的余数",
    "116 258 E12 270 175 E21",
  ],
  ["字符串", "用切片反转字符串", "取出第一个字符", "214 215 E37 245 313 E38"],
  [
    "列表与集合",
    "统计元素个数与总和",
    "去重后再计数",
    "117 261 E46 161 317 E49",
  ],
  [
    "分支与循环",
    "判断分数是否及格",
    "用循环完成累加",
    "122 249 E57 125 323 E61",
  ],
  [
    "函数",
    "定义加法函数并返回结果",
    "调用函数判断奇偶",
    "181 128 E67 106 150 E68",
  ],
  [
    "数据组织",
    "生成一列平方数",
    "按行读取矩阵并计算",
    "136 153 M39 332 352 M43",
  ],
  [
    "标准库",
    "用 math 计算并控制小数位",
    "从路径中提取文件名",
    "228 330 H14 165 238 H19",
  ],
].map(([title, a, b, ids]) => ({ title, goals: [a, b], ids: ids.split(" ") }));
const core = units.flatMap((u) => u.ids),
  ids = (a) => a.map((q) => q.id),
  high = ids(Q.filter((q) => q.highFreq)).sort(
    (a, b) => (b === "214") - (a === "214"),
  );
const btn = (label, fn, c = "", attr = "") =>
    `<button class="${c}" onclick="${esc(fn)}" ${attr}>${label}</button>`,
  row = (html, c = "") => '<div class="row ' + c + '">' + html + "</div>",
  list = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join(""),
  letter = (i) => "ABCDE"[i],
  score = (q) => q.points || (q.kind === "多选" ? 2 : 1);
const key = "rush-v2",
  fresh = (title, ids, exam = false, i = 0) => ({
    title,
    ids,
    i,
    exam,
    slots: {},
    start: Date.now(),
  }),
  defaults = () => ({
    version: 2,
    records: {},
    fav: {},
    notes: {},
    history: [],
    sessions: { high: fresh("高频必刷", high) },
    active: "high",
    cash: 0,
    xp: 0,
    rank: 0,
    stageSolved: 0,
    rest: Date.now(),
    combo: 0,
    pool: 0,
    fuel: 0,
    time: Date.now(),
    lv: Array(6).fill(0),
    inv: {},
    recalled: [],
    machineFloor: 0,
    gear: [],
    flow: [],
    imprints: {},
    victories: {},
    tickets: 0,
    gold: 0,
    small: 0,
    big: 0,
  });
let d = defaults(),
  view = 0,
  autoTimer,
  msgTimer,
  grading = false;
function validate(x) {
  if (
    x?.version !== 2 ||
    !x.sessions?.[x.active] ||
    !Array.isArray(x.history) ||
    x.lv?.length !== 6 ||
    !Array.isArray(x.gear) ||
    x.gear.some((i) => !Number.isInteger(i) || i < 0 || i >= relics.length)
  )
    throw Error();
  if (
    !Array.isArray(x.lv) ||
    Array.isArray(x.inv) ||
    Object.keys(x.inv).some(
      (k) => !Object.hasOwn(relics, k) || !/^\d+$/.test(k),
    ) ||
    [...x.lv, ...Object.values(x.inv), x.combo].some(
      (n) => !Number.isSafeInteger(n) || n < 0,
    ) ||
    Object.values(x.notes).some((t) => typeof t !== "string") ||
    x.gear.length > gearSlots.length
  )
    throw Error();
  for (const s of Object.values(x.sessions)) {
    if (typeof s.title !== "string" || (s.done && !Number.isFinite(s.points)))
      throw Error();
    if (
      !Array.isArray(s.ids) ||
      !s.ids.length ||
      s.ids.some((k) => !Object.hasOwn(byId, k)) ||
      !Number.isInteger(s.i) ||
      !s.ids[s.i] ||
      !s.slots ||
      (s.offset != null && (!Number.isSafeInteger(s.offset) || s.offset < 0))
    )
      throw Error();
    for (const a of Object.values(s.slots))
      if (
        !a ||
        typeof a !== "object" ||
        typeof a.text !== "string" ||
        (a.alt != null && typeof a.alt !== "string")
      )
        throw Error();
  }
  for (const k of ["inv", "records", "fav", "notes"])
    if (!x[k] || typeof x[k] !== "object") throw Error();
  for (const k of [
    "cash",
    "combo",
    "pool",
    "fuel",
    "time",
    "tickets",
    "gold",
    "small",
    "big",
  ])
    if (!Number.isFinite(x[k]) || x[k] < 0) throw Error();
  if (
    !Number.isSafeInteger(x.tickets) ||
    !Number.isSafeInteger(x.gold) ||
    x.cash > Number.MAX_SAFE_INTEGER
  )
    throw Error();
  // Retain the achieved realm of pre-combat saves. Large powers use decimal
  // strings in JSON so there is no loss of precision past 2^53.
  if (
    !(Number.isSafeInteger(x.xp) && x.xp >= 0) &&
    !(typeof x.xp === "string" && /^(0|[1-9]\d*)$/.test(x.xp))
  )
    throw Error();
  x.rank ??= legacyGates.filter((g) => BigInt(x.xp) >= g).length - 1;
  if (
    !Number.isSafeInteger(x.rank) ||
    x.rank < 0 ||
    x.rank > String(x.xp).length * 4 ||
    (x.look != null && (!Number.isInteger(x.look) || x.look < 0 || x.look > 6))
  )
    throw Error();
  if (x.sessions.program) x.sessions.program.title = "编程实修";
  x.recalled ??= [];
  if (
    !Array.isArray(x.recalled) ||
    new Set(x.recalled).size !== x.recalled.length ||
    x.recalled.some(
      (id) =>
        !Number.isInteger(id) ||
        id < 0 ||
        id >= relics.length ||
        !x.inv[id] ||
        relics[id][1] > 2,
    )
  )
    throw Error();
  // The former machine reached Lv.7 at 100. Migrate once, without adding
  // artificial pulls or taking unlocked qualities away from existing players.
  const draws = drawCount(x);
  if (!Number.isSafeInteger(draws) || draws < 0) throw Error();
  x.machineFloor ??= [0, 5, 12, 24, 40, 65, 100].findLastIndex(
    (n) => draws >= n,
  );
  if (
    !Number.isInteger(x.machineFloor) ||
    !machineTiers[x.machineFloor] ||
    ![x.tickets, x.gold, x.small, x.big].every(Number.isSafeInteger) ||
    x.small > 9 ||
    x.big > 39
  )
    throw Error();
  x.victories ??= oldVictories(x.rank);
  if (
    typeof x.victories !== "object" ||
    Array.isArray(x.victories) ||
    Object.entries(x.victories).some(
      ([id, bits]) =>
        String(Number(id)) !== id ||
        !bestiary[id] ||
        !Number.isInteger(bits) ||
        bits < 1 ||
        bits >= 1 << variants.length,
    )
  )
    throw Error();
  x.imprints ??= {};
  if (!validImprints(x.imprints, x.rank)) throw Error();
  x.flow ??= [];
  if (
    !Array.isArray(x.flow) ||
    x.flow.length > flowLimit ||
    x.flow.some((z) => !Number.isInteger(z) || z < 0 || z >= 8)
  )
    throw Error();
  // The old wardrobe used a free cosmetic look. Only keep acquired gear.
  // When two old items now share a slot, keep the most recently equipped one.
  x.gear = x.gear.filter(
    (id, i, all) =>
      x.inv[id] > 0 &&
      !all
        .slice(i + 1)
        .some((other) => x.inv[other] > 0 && gearKind(id) === gearKind(other)),
  );
  delete x.look;
  delete x.duel;
  if (x.rest == null) x.rest = Date.now();
  if (!Number.isSafeInteger(x.rest) || x.rest < 0) throw Error();
  x.stageSolved ??= 0;
  if (!Number.isSafeInteger(x.stageSolved) || x.stageSolved < 0) x.stageSolved = 0;
  return x;
}
function loadProgress() {
  try {
    const saved = localStorage.getItem(key);
    if (saved) d = validate(JSON.parse(saved));
    accrue();
    save();
  } catch {
    setTimeout(() => toast("无法读取本地记录，请检查浏览器存储"), 100);
  }
}
const session = () => d.sessions[d.active],
  current = () => byId[session().ids[session().i]],
  slot = (s = session(), i = s.i) => (s.slots[i] ??= { text: "" }),
  record = (q) => d.records[q.id] || {},
  statusOf = (q) =>
    record(q).wrong
      ? "待订正"
      : record(q).solo
        ? "独立通过"
        : record(q).help
          ? "辅助通过"
          : "未练";
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(d));
  } catch {
    toast("未能保存，请导出进度备份");
  }
}
function toast(t) {
  clearTimeout(msgTimer);
  $("#flash").textContent = t;
  msgTimer = setTimeout(() => ($("#flash").textContent = ""), 2200);
}
function popup(title, html) {
  cancelAdvance();
  dlg.innerHTML =
    row(
      "<h2>" +
        esc(title) +
        "</h2>" +
        btn(icon("close"), "dlg.close()", "close", 'aria-label="关闭"'),
      "between",
    ) + html;
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = 0;
}
dlg.onclick = (e) => {
  if (
    (e.target === dlg && e.clientX < dlg.getBoundingClientRect().left) ||
    (e.target === dlg && e.clientY < dlg.getBoundingClientRect().top)
  )
    dlg.close();
};
function download(name, text) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// Line icons share the same 24-unit grid across the reader and the cave.
const strokes = {
  play: "M6 4l13 8-13 8Z",
  snippet: "m7 6-5 6 5 6m10-12 5 6-5 6M14 3l-4 18",
  copy: "M8 9q0-1 1-1h11q1 0 1 1v11q0 1-1 1H9q-1 0-1-1ZM4 16H3V3h13v1",
  terminal: "M3 4l8 8-8 8m9-1h10",
  schools: "M12 6Q7 3 2 5v14q6-2 10 1 4-3 10-1V5Q17 3 12 6v14M5 9l4 1m6 0 4-1",
  chip: "M5 5h14v14H5ZM9 9h6v6H9ZM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
  shield: "M12 2 3 6v5q0 7 9 11 9-4 9-11V6ZM9 12l2 2 5-6",
  scroll:
    "M7 3h12a2 2 0 0 1 2 2v3h-4m0-3a2 2 0 0 1 2-2M17 5v13a3 3 0 0 1-3 3H5a3 3 0 0 1-3-3v-2h10v2a3 3 0 0 0 3 3M5 16V5a2 2 0 0 1 2-2M9 8h4m-4 4h3",
  down: "m6 9 6 6 6-6",
  sun: "M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0",
  moon: "M20.7 14.4A9 9 0 0 1 9.6 3.3a9.1 9.1 0 1 0 11.1 11.1Z",
  settings:
    "M9.7 2h4.6l.6 2.6 2.3 1.3 2.5-.7 2.2 4-2 1.9v2l2 1.9-2.2 4-2.5-.8-2.3 1.3-.6 2.5H9.7l-.6-2.5-2.3-1.3-2.5.8-2.2-4 2-1.9v-2l-2-1.9 2.2-4 2.5.7 2.3-1.3ZM8.5 12a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0",
  bolt: "M14 2 4 14h7l-1 8 10-12h-7Z",
  focus: "M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M8 12h8",
  note: "m4 15 12-12a2 2 0 0 1 3 0l2 2a2 2 0 0 1 0 3L9 20l-6 1 1-6ZM14 5l5 5M4 15l5 5m5 0h7",
  star: "m12 2 3 6.3 7 .9-5 5 .9 7-5.9-3.4-6 3.4 1-7-5-5 7-.9Z",
  infinity: "M12 12C8 5 2 6 2 12s6 7 10 0 10-6 10 0-6 7-10 0Z",
  plus: "M12 5v14M5 12h14",
  back: "M4 12h16M10 6l-6 6 6 6",
  next: "M4 12h16M14 6l6 6-6 6",
  retry: "M4 10a8 8 0 1 1 1 7M3 4v6h6",
  check: "m4 13 5 5L20 6",
  close: "m5 5 14 14M19 5 5 19",
  hills: "m1 18 7-11 4 6 3-4 8 12H1Zm15-15h.1",
};
function icon(name, size = 18) {
  return `<svg class="icon" aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="${strokes[name]}"/></svg>`;
}
