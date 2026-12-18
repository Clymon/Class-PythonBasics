const colors = [
    "#4c8c82",
    "#b98b52",
    "#346d7e",
    "#b84434",
    "#628e98",
    "#866098",
    "#65854b",
    "#42687c",
  ],
  chap = ["基础", "运算", "字符串", "组合", "流程", "函数", "文件", "模块"],
  limits = [1, 3, 6, 10, 16, 24, 36, 52],
  schools = [
    "归元宗",
    "算机阁",
    "织字门",
    "万象宗",
    "御流派",
    "归一门",
    "藏卷阁",
    "天工门",
  ],
  legacyGates = [0, 100, 400, 1200, 3000, 7000, 14000];
const upgrades = [
  "灵力增幅器 · 答题收益 +20%",
  "并行计算 · 灵池每秒 +0.5",
  "扩容缓存 · 容量 +30",
  "超频核心 · 暴击率 +2%",
  "纠错协议 · 订正倍率 +0.3",
  "编程引擎 · 编程 +25%",
];
const fmt = (n) =>
    n >= 10000
      ? (n / 10000).toFixed(1) + "W"
      : n >= 1000
        ? (n / 1000).toFixed(1) + "K"
        : Math.floor(n),
  cost = (i) => Math.ceil((i + 1) * 1.65 ** d.lv[i]),
  capacity = () => 30 + 30 * d.lv[2],
  bonus = (i) => relics[i][3] + Math.min(20, (d.inv[i] || 1) - 1) * 2;
function buff(k) {
  return (
    d.gear.reduce(
      (v, i) =>
        v +
        (["护", "提示"].includes(relics[i][2]) && k === "全" ? bonus(i) : 0) +
        (relics[i][2].includes(k) ? bonus(i) : 0) +
        (i === 23 && k === "暴" ? 10 : 0),
      0,
    ) / 100
  );
}
function tick() {
  let now = Date.now(),
    a = Math.max(
      0,
      Math.min(
        d.fuel,
        capacity() - d.pool,
        ((now - d.time) / 1000) * (1 + 0.5 * d.lv[1]) * (1 + buff("池")),
      ),
    );
  d.pool += a;
  d.fuel -= a;
  d.time = now;
}
let audio;
function sound(kind) {
  if (d.pure || d.mute || !window.AudioContext) return;
  try {
    audio ??= new AudioContext();
    audio.resume();
    const pentatonic = [523.25, 587.33, 659.25, 783.99, 880, 1046.5, 1174.66];
    const note = pentatonic[Math.min(pentatonic.length - 1, Math.max(0, d.combo - 1))];
    let tones = {
      right: [note, note * 1.5],
      crit: [note, note * 1.25, note * 1.5, note * 2],
      sample: [783.99, 1046.5],
      wrong: [175, 146],
      glass: [659.25, 880, 1318.5],
      rare: [523.25, 659.25, 783.99, 1046.5, 1318.5],
      collect: [880, 1174.66, 1567.98],
    }[kind];
    if (!tones) return;
    tones.forEach((f, i) => {
      let o = audio.createOscillator(),
        g = audio.createGain(),
        t = audio.currentTime + i * (kind === "right" ? 0.032 : 0.055);
      o.frequency.value = f;
      o.type = kind === "wrong" ? "triangle" : "sine";
      const peak = kind === "right" && i === 1 ? 0.032 : 0.068;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(peak, t + 0.008);
      g.gain.exponentialRampToValueAtTime(
        0.0001,
        t + (tones.length > 2 ? 0.52 : 0.24),
      );
      o.connect(g).connect(audio.destination);
      o.start(t);
      o.stop(t + 0.58);
    });
  } catch {}
}
const soloCount = () => bank.reduce((n, q) => n + Number(!!record(q).solo), 0);
function scene() {
  const n = soloCount();
  return (
    limits.filter((x) => n >= x).length +
    Math.floor(Math.max(0, n - limits.at(-1)) / 20)
  );
}
const realm = () => d.rank;
// Each realm doubles enemy pressure and requires actual practice trials
// before challenging, preventing passive or streak stage-skipping.
const gate = (r) => (r ? 360n << BigInt(r - 1) : 0n);
const needTrials = (r = d.rank) => (r === 0 ? 5 : Math.min(12, 5 + r));
const trialsMet = (r = d.rank) => (d.stageSolved || 0) >= needTrials(r);
const canBreak = () => trialsMet() && forecast().win;
function magnitude(n) {
  const digits = String(n);
  if (digits.length <= 5) return digits;
  if (digits.length <= 12) {
    const unit = digits.length >= 9 ? 8 : 4;
    return (
      Number((Number(digits) / 10 ** unit).toFixed(1)) +
      (unit === 8 ? "亿" : "万")
    );
  }
  return digits[0] + "." + digits.slice(1, 3) + "e" + (digits.length - 1);
}
function gainPower(n) {
  const xp = BigInt(d.xp) + n;
  d.xp = xp <= Number.MAX_SAFE_INTEGER ? Number(xp) : String(xp);
}
function accrue(now = Date.now()) {
  const secs = Math.floor((now - d.rest) / 1000);
  if (secs <= 0) return false;
  gainPower(BigInt(secs));
  d.rest += secs * 1000;
  return true;
}
function practiceGain(value) {
  // Moderate power curve so every boss requires real grinding + gear upgrades.
  const base = d.rank === 0 ? 18 : Math.max(9, 15 - Math.floor(d.rank / 2));
  return (
    BigInt(Math.round((base * value) / 10)) << BigInt(Math.max(0, d.rank - 1))
  );
}
function refreshPower() {
  if (!accrue() || d.pure) return;
  updateMeters();
}
function poolText() {
  tick();
  const pool = $(".pool"),
    pond = $(".pond"),
    charge = $(".charge");
  if (!pond) return;
  const n = Math.floor(d.pool);
  const text = (el, t) => {
    if (el.textContent !== t) el.textContent = t;
  };
  text(pond, n ? "收取 +" + n : "灵池 0 / " + capacity());
  pond.classList.toggle("charged", n > 0);
  if (!pool || !charge) return;
  text(pool, "收取灵力 " + n + " / " + capacity());
  text(
    charge,
    n >= capacity()
      ? "灵池已满，收取后继续聚灵"
      : d.fuel > 0
        ? "正在聚灵 · 还可聚 " + Math.ceil(d.fuel)
        : "答对题目为灵池充能",
  );
}
setInterval(() => {
  refreshPower();
  if (!d.pure) poolText();
}, 500);
function collect() {
  tick();
  let n = Math.floor(d.pool);
  if (!n) {
    return notice(d.fuel ? "正在聚灵" : "答对题目，为灵池充能");
  }
  d.pool -= n;

  d.cash += n;
  sound("collect");
  sync();
  notice("灵力 +" + n);
}
function notice(t) {
  if (d.pure) return;
  document.querySelectorAll(".notice").forEach((e) => e.remove());
  let e = document.createElement("div");
  e.className = "notice";
  e.setAttribute("role", "status");
  e.textContent = t;
  (dlg.open ? dlg : $("#journey")).append(e);
  setTimeout(() => e.remove(), 1900);
}
function sync() {
  save();
  topbar();
  stage();
}
function launchQiOrbs(crit = false, count = 4) {
  if (d.pure || reduced.matches) return;
  const originEl =
    $("#dock .choice.good") || $("#desk footer button") || $("#desk");
  const targetEl =
    $(".mobileChest")?.offsetWidth
      ? $(".mobileChest")
      : $(".strongbox")?.offsetWidth
        ? $(".strongbox")
        : $(".portrait");
  if (!originEl || !targetEl) return;
  const from = originEl.getBoundingClientRect();
  const to = targetEl.getBoundingClientRect();
  if (!from.width || !to.width) return;
  const sx = from.left + from.width * 0.5;
  const sy = from.top + from.height * 0.45;
  const tx = to.left + to.width * 0.5;
  const ty = to.top + to.height * 0.5;
  const n = Math.min(8, crit ? count + 3 : count);
  for (let i = 0; i < n; i++) {
    const orb = document.createElement("span");
    orb.className = "qiOrb" + (crit ? " crit" : "");
    const spreadX = (Math.random() - 0.5) * 44;
    const spreadY = (Math.random() - 0.5) * 24;
    const midX = (sx + tx) / 2 + (Math.random() - 0.5) * 80;
    const midY = Math.min(sy, ty) - 40 - Math.random() * 65;
    orb.style.left = sx + spreadX + "px";
    orb.style.top = sy + spreadY + "px";
    document.body.append(orb);
    const anim = orb.animate(
      [
        {
          transform: "translate(0,0) scale(0.5)",
          opacity: 0.95,
        },
        {
          transform: `translate(${midX - sx}px, ${midY - sy}px) scale(${crit ? 1.35 : 1.1})`,
          opacity: 1,
          offset: 0.48,
        },
        {
          transform: `translate(${tx - sx}px, ${ty - sy}px) scale(0.35)`,
          opacity: 0.15,
        },
      ],
      {
        duration: 460 + i * 48,
        delay: i * 32,
        easing: "cubic-bezier(.22,.68,.32,1)",
        fill: "forwards",
      },
    );
    anim.onfinish = () => {
      orb.remove();
      if (i === n - 1 && targetEl.isConnected) {
        targetEl.animate(
          [
            { transform: "scale(1)", filter: "brightness(1)" },
            {
              transform: "scale(1.07)",
              filter: "brightness(1.38)",
              offset: 0.4,
            },
            { transform: "scale(1)", filter: "brightness(1)" },
          ],
          { duration: 280, easing: "ease-out" },
        );
      }
    };
  }
}
function burstBanner(text, tone = "good") {
  if (d.pure) return;
  const host = $("#desk");
  if (!host) return;
  host.querySelectorAll(".burst").forEach((el) => el.remove());
  const el = document.createElement("div");
  el.className = "burst " + tone;
  el.setAttribute("role", "status");
  el.textContent = text;
  host.append(el);
  setTimeout(() => el.remove(), 1150);
}
function award(q, ok, help, s, quiet = false) {
  let now = Date.now(),
    r = (d.records[q.id] ??= {}),
    z = q.z,
    prev = scene();
  if (!ok) {
    r.wrong = true;
    if (!quiet && now - d.miss < 1200) {
      d.combo = 0;
      // Rate-limit the reminder, never the grading of a submitted answer.
      if (!(now < d.cool)) {
        d.cool = now + 2000;
        notice("慢半拍，看清题干再选");
      }
      d.miss = 0;
    } else {
      if (!quiet) d.miss = now;
      if (!s.shield && d.gear.includes(22)) s.shield = true;
      else d.combo = 0;
    }
    if (!quiet) sound("wrong");
    return;
  }
  if (help) {
    if (!quiet) shimmer();
    r.help = true;
    if (!quiet) sound(q.kind ? "right" : "glass");
    return;
  }
  accrue();
  const ready = canBreak();
  let repeat = r.solo,
    fix = r.wrong;
  rememberPractice(z);
  r.solo = true;
  r.wrong = false;
  d.stageSolved = (d.stageSolved || 0) + 1;
  d.combo++;
  let mult = [1, 1.3, 1.6, 2, 2.5, 3][Math.min(5, d.combo - 1)],
    crit =
      [5, 10, 20].includes(d.combo) ||
      Math.random() < 0.02 * d.lv[3] + buff("暴");
  let value = Math.round(
    10 *
      mult *
      (crit ? 2 : 1) *
      (repeat ? 0.15 : 1) *
      (fix ? 2 + 0.3 * d.lv[4] : 1) *
      (q.kind ? 1 : 8 * (1 + 0.25 * d.lv[5] + buff("编"))) *
      (1 + 0.2 * d.lv[0] + buff("全") + buff(String(z))),
  );
  const freeDraw = !repeat && (!q.kind || !prev);
  if (freeDraw) d.tickets++;
  d.cash += value;
  const power = practiceGain(value);
  gainPower(power);
  tick();
  let charge = Math.min(capacity() - d.pool, repeat ? 2 : q.kind ? 12 : 50);
  d.pool += charge * 0.4;
  d.fuel = Math.min(capacity() - d.pool, d.fuel + charge * 0.6);
  let n = scene();
  if (n > prev) d.gold++;
  if (!quiet) {
    pulseValue = magnitude(power);
    const level = !ready && canBreak() ? "✦ 可突破!" : "";
    const comboTag =
      d.combo >= 2
        ? `${crit ? "暴击 · " : ""}${d.combo}连 ×${mult}`
        : crit
          ? "暴击!"
          : fix
            ? "订正翻倍"
            : "";
    const ticketTag =
      n > prev
        ? (freeDraw ? "聚灵券+1 · " : "") + "仙品券+1"
        : freeDraw
          ? "聚灵券+1 · 可开箱"
          : "";
    const summary = [
      level,
      comboTag,
      `修为 +${magnitude(power)}`,
      `灵力 +${value}`,
      ticketTag,
    ]
      .filter(Boolean)
      .join(" · ");
    burstBanner(summary, crit || level || ticketTag ? "gold" : "good");
    setTimeout(() => launchQiOrbs(crit || !q.kind, q.kind ? 4 : 7), 40);
    sound(crit ? "crit" : q.kind ? "right" : "glass");
    if (q.kind && (n > prev || level)) {
      sound("glass");
    }
  }
  return `${d.pure ? "" : "+" + magnitude(power) + " 修为 · "}+${value} 灵力${freeDraw ? " · 聚灵券 +1" : ""}${n > prev ? " · 仙品保底券 +1" : ""}`;
}
function upgrade(i) {
  if (soloCount() >= cost(i)) {
    tick();
    d.lv[i]++;
    sync();
    notice(upgrades[i].split(" · ")[0] + " 已升至 " + d.lv[i] + " 级");
  }
}
function equip(i) {
  if (!d.inv[i]) return;
  tick();
  const worn = d.gear.includes(i);
  d.gear = d.gear.filter((id) => gearKind(id) !== gearKind(i));
  if (!worn) d.gear.push(i);
  selectedRelic = i;
  sync();
  notice((worn ? "已卸下 " : "已穿戴 ") + relics[i][0]);
}
function draw(n, gold = false) {
  if (battle || d.pure || ![1, 10, 100, "max"].includes(n) || (gold && n !== 1))
    return;
  if (gold && !goldUnlocked()) return notice("抽奖机 4 级开放仙品券，券已保留");
  const before = machineLevel();
  const quote = gold
    ? null
    : n === "max"
      ? drawQuote(Infinity, d.cash)
      : drawQuote(n);
  if (n === "max") {
    if (!quote.pulls) return draw(1);
    n = quote.pulls;
  }
  if (gold && !d.gold) return notice("还没有仙品券");
  if (!gold && d.cash < quote.cash) {
    const gap = quote.cash - d.cash;
    return notice(
      "还差 " +
        gap +
        " 灵力" +
        (Math.floor(d.pool) >= gap ? "，可从灵池收取" : "，答题可获得"),
    );
  }
  cancelAdvance();
  if (gold) d.gold--;
  else {
    d.cash -= quote.cash;
    d.tickets -= quote.tickets;
  }
  loot = Array.from({ length: n }, () => drawOne(gold));
  gearFilter = -1;
  selectedRelic = loot[0].id;
  sound(loot.some(({ id }) => relics[id][1] >= 5) ? "rare" : "glass");
  lastRise = machineLevel() > before ? before + 1 : null;
  lastBill = gold ? "仙品券 ×1" : drawCost(quote);
  gardenOpen = true;
  tab = 2;
  sync();
  work.scrollTop = 0;
  if (!d.skip && !reduced.matches) revealLoot(n);
  $("#handle").focus({ preventScroll: true });
}

// A retired item can still complete a collection without appearing in a
// published 0% pool. Only the first copy can be reclaimed this way.
const retired = (id) => relics[id][1] < baseWeights(d.rank).findIndex(Boolean);
const recoveries = () =>
  Math.max(0, Math.floor(soloCount() / 5) - d.recalled.length);
function reclaim(id) {
  if (d.inv[id] || !retired(id) || !recoveries()) return;
  d.recalled.push(id);
  d.inv[id] = 1;
  selectedRelic = id;
  sync();
  notice("旧藏补领 · " + relics[id][0]);
}
function equipSet(index) {
  const set = sets[index];
  if (!set || !set.pieces.some((id) => d.inv[id])) return;
  tick();
  for (const id of set.pieces) {
    if (!d.inv[id]) continue;
    d.gear = d.gear.filter((k) => gearKind(k) !== gearKind(id));
    d.gear.push(id);
  }
  sync();
  notice(set.name + " · 已穿戴 " + setCount(set) + " 件");
}
