// Endless practice keeps only a short look-back window across refills.
const streaming = () =>
  !session().exam && /^(high|program|z[0-7])$/.test(d.active);
function continueStream(s) {
  const pool =
    d.active === "high"
      ? high
      : d.active === "program"
        ? ids(P)
        : ids(bank.filter((q) => q.z === Number(d.active[1])));
  const sorted = shuffle(pool).sort((a, b) => {
    const weight = (k) =>
      record(byId[k]).wrong ? 0 : record(byId[k]).solo ? 2 : 1;
    return weight(a) - weight(b);
  });
  const retained = Math.min(24, s.ids.length);
  const start = s.ids.length - retained;
  const previous = s.ids.slice(start);
  const recent = new Set(previous);
  const slots = {};
  for (let i = 0; i < retained; i++)
    if (s.slots[start + i]) slots[i] = s.slots[start + i];
  s.offset = (s.offset || 0) + start;
  s.slots = slots;
  s.ids = previous.concat(
    sorted.filter((k) => !recent.has(k)),
    sorted.filter((k) => recent.has(k)),
  );
  s.i = retained - 1;
  s.ruler = s.shield = false;
  jump(retained);
}
// Stat-only combat. Snapshot once, leave the editor and answer sheet untouched.
const clash = $("#clash");
// Percent bonuses stay useful as the absolute numbers grow. Slot determines
// the primary attribute, the particular piece determines the secondary one.
const statNames = ["道心", "神识", "法障"];
const stars = (id) => Math.min(21, d.inv[id] || 1);
function itemStats(id) {
  const primary = [0, 0, 2, 1, 2][gearKind(id)];
  const secondary = (primary + (id % 2 ? 1 : 2)) % 3;
  const bonus = [6, 10, 15, 21, 28, 37, 48][relics[id][1]] + stars(id) - 1;
  return statNames.map((_, i) =>
    i === primary ? bonus : i === secondary ? Math.ceil(bonus / 3) : 0,
  );
}
function statText(id) {
  return itemStats(id)
    .map((n, i) => (n ? statNames[i] + " +" + n + "%" : ""))
    .filter(Boolean)
    .join(" · ");
}
function attributes(unit, percent) {
  const values = [unit * 6n, unit, unit / 2n];
  return values.map((n, i) => (n * BigInt(percent[i])) / 100n);
}
function playerStats(xp = BigInt(d.xp), gear = d.gear) {
  const buffs = [...gear.map(itemStats), setBenefits(gear)];
  return attributes(
    xp + 20n,
    statNames.map((_, i) => buffs.reduce((sum, b) => sum + b[i], 100)),
  );
}
function foePercents(foe, grade) {
  const boost = variants[grade][2];
  return foe.stats.map((n) => Math.round((n * (100 + boost)) / 100));
}
function monsterStats(r) {
  const tierScale = 100 + formIndex(r) * 14 + (r % 3) * 4;
  const pcts = foePercents(modelAt(r), variantIndex(r)).map((p) =>
    Math.round((p * tierScale) / 100),
  );
  return attributes(gate(r + 1) + 40n, pcts);
}
function divineHit(attack, barrier) {
  return (attack * attack) / (attack + barrier) || 1n;
}
// The player invokes first. Resolve analytically so large values never
// require long loops. Both combat and the preview use this same snapshot.
function forecast(r = d.rank, hero = playerStats(), enemy = monsterStats(r)) {
  const hit = divineHit(hero[1], enemy[2]),
    counter = divineHit(enemy[1], hero[2]);
  const kill = (enemy[0] + hit - 1n) / hit,
    fall = (hero[0] + counter - 1n) / counter;
  const win = kill <= fall;
  const rounds = Number(win ? kill : fall);
  const rest = (hp, damage) => (hp > damage ? hp - damage : 0n);
  const remaining = (turn) => [
    rest(hero[0], counter * BigInt(turn - (win && turn === rounds ? 1 : 0))),
    rest(enemy[0], hit * BigInt(turn)),
  ];
  return { r, hero, enemy, hit, counter, win, rounds, remaining };
}
const healthPercent = (current, max) => Number((current * 1000n) / max) / 10;
function halo(r) {
  return creatureHalo(variantIndex(r));
}
function creatureHalo(v) {
  return `<svg class="beastHalo" viewBox="-100 -100 200 200" fill="none" stroke="currentColor" aria-hidden="true">
  <circle r="82" stroke-dasharray="1 5" stroke-width="${v + 1}"/>
  ${v >= 1 ? '<circle r="88" stroke-width=".8"/><circle r="77" stroke-width=".4"/>' : ""}
  ${v >= 2 ? list(6 + 2 * v, (i) => `<path transform="rotate(${(360 * i) / (6 + v * 2)})" d="M-9 -82L0 -97L9 -82L0 -87Z" fill="currentColor" fill-opacity=".22"/>`) : ""}
  ${v >= 3 ? list(4, (i) => `<rect x="-62" y="-62" width="124" height="124" transform="rotate(${i * 22.5})" stroke-width=".6"/>`) : ""}
  ${v === 4 ? '<circle r="98" stroke-dasharray="9 3 1 3" stroke-width="2"/>' : ""}
  </svg>`;
}
// A different motif for each form. The same marks appear around the still
// portrait, on the seal, and in the opposing model's domain.
function petals(r, radius = 102) {
  const motif = [
    "M-8 -11 0 -25 8 -11 0 10Z M0 -18V-6",
    "M-11 -6 0 -28 11 -6 0 -11Z M-8 0 0 -5 8 0",
    "M0 8C-30 -8 -18 -31 4 -27Q-17 -15 0 -10Q17 -15 13 -27Q27 -8 0 8Z",
    "M0 8V-31M-14 -15 0 -4 14 -15 10 0H-10Z M-4 -19 0 -24 4 -19 0 -14Z",
    "M0 9Q-9 0 -16 0V-22Q0 -18 0 -8Q0 -18 16 -22V0Q9 0 0 9Z M0 -8V9",
    "M0 9Q-24 -7 0 -32Q24 -7 0 9Z M0 8Q-9 -3 0 -19Q9 -3 0 8Z",
  ][formIndex(r)];
  const count = 8 + 4 * (r % 3);
  return list(
    count,
    (i) =>
      `<path transform="rotate(${(360 * i) / count} 150 150) translate(150 ${150 - radius})" d="${motif}"/>`,
  );
}
function divinity(r) {
  return `<svg class="mandala" viewBox="0 0 300 300" fill="none" stroke="currentColor" aria-hidden="true">
 <g class="scriptRing">
 <circle cx="150" cy="150" r="141" stroke-dasharray="1 4 8 4"/><circle cx="150" cy="150" r="135" stroke-width="2"/>
 <circle cx="150" cy="150" r="97" stroke-width="5" stroke-dasharray="1 6"/>
 ${petals(r)}
 </g>
 <g class="innerRing">
 ${list(3 + (r % 3), (i) => `<rect x="85" y="85" width="130" height="130" transform="rotate(${(i * 90) / (3 + (r % 3))} 150 150)" />`)}
 <circle cx="150" cy="150" r="66"/><circle cx="150" cy="150" r="60" stroke-width="2"/>
 </g>
 <text x="150" y="178" text-anchor="middle" fill="currentColor" stroke="none" font-size="83" font-weight="bold" font-family="STKaiti, KaiTi, serif">${artAt(r)[1]}</text>
 </svg>`;
}
// Each invocation leaves an emblem around the model, independent of the
// floating text so the effects remain legible at phone width.
function decree(r) {
  const n = 6 + 3 * (r % 3);
  const f = formIndex(r);
  const ring = [
    "M-10 0L-17 8L-10 16M10 0L17 8L10 16M4 -3L-4 19",
    "M-12 -6H12V18H-12Z M-7 0H7V12H-7Z M0 -6V18",
    "M0 20Q-10 6 -23 0Q-8 -5 0 7Q8 -5 23 0Q10 6 0 20Z",
    "M0 -13L4 1L17 6L4 11L0 24L-4 11L-17 6L-4 1Z",
    "M0 16Q-5 10 -18 10V-8Q-4 -8 0 -1Q4 -8 18 -8V10Q5 10 0 16V-1",
    "M0 19Q-18 7 0 -12Q18 7 0 19ZM-2 15Q-19 14 -19 -3Q-8 0 -2 15ZM2 15Q19 14 19 -3Q8 0 2 15Z",
  ][f];
  return `<svg class="blessing" viewBox="0 0 300 300" stroke="currentColor" stroke-width="2" fill="none" stroke-linejoin="round">
 ${list(n, (i) => `<path transform="rotate(${(360 * i) / n} 150 150) translate(150 21)" d="${ring}"/>`)}
 </svg>`;
}
let battle = null,
  beatTimer,
  duelCooldown = 0;
function beginDuel() {
  if (
    grading ||
    d.pure ||
    gardenOpen ||
    dlg.open ||
    battle ||
    session().exam ||
    view ||
    Date.now() < duelCooldown
  )
    return;
  if (!trialsMet()) {
    const left = needTrials() - (d.stageSolved || 0);
    notice(`本境试炼还需独立答对 ${left} 题，方能挑战 ${modelAt(d.rank).name}`);
    return;
  }
  closeSlotTray();
  cancelAdvance();
  accrue();
  const full = sets.find((set) => setCount(set) === 5);
  battle = {
    ...forecast(),
    complete: false,
    art: full?.art,
    mix: practiceProfile(),
    gear: d.gear.slice(),
  };
  const { r, hero, enemy, mix, gear } = battle;
  const model = modelAt(r);
  $(".notice")?.remove();
  stopTurn();

  const side = (
    cls,
    label,
    stats,
  ) => `<div class="side ${cls}"><span>${label}</span>
   <strong>道心 <b>${magnitude(stats[0])}</b></strong><div aria-hidden="true"><i></i></div>
   <small><span>神识 ${magnitude(stats[1])}</span><span>法障 ${magnitude(stats[2])}</span></small></div>`;
  clash.style.cssText = `--divine:${auraColor()};--aura:${variantAt(r)[1]}`;
  clash.innerHTML = `
 <div class="matchup">${side("player", `梁文锋<br><span class="heroForm">${formAt(r).name}</span>`, hero)}
 ${side("foe", `<span class="foeCode">${model.code}</span>${model.name}`, enemy)}</div>
 <div class="arena" data-form="${formIndex(r)}">
 <canvas aria-hidden="true"></canvas>
 <div class="duelHero">${meditationField(mix)}${avatar(formIndex(r), gear)}</div>
 <svg class="currentSpell" viewBox="0 0 300 300" preserveAspectRatio="none" aria-hidden="true" fill="none" stroke="currentColor">
   <path d="M100 215Q196 175 200 85M100 215Q119 124 200 85"/>
   <path d="M100 215Q127 141 200 85M100 215Q170 172 200 85"/>
   <path d="M100 215L200 85" stroke-width="3"/>
 </svg>
 <div class="edict" aria-hidden="true">${divinity(r)}</div>
 <div class="domain" data-family="${modelAt(r).family}" data-variant="${variantIndex(r)}">
 <i class="orbit"></i>${halo(r)}${beast(r)}${counterSeal(modelAt(r))}
 ${decree(r)}<div class="heavens">${list(9, (i) => `<i style="--i:${Math.abs(i - 4)}"></i>`)}</div>
 </div>
 <div class="ascension"></div>
 </div>
 <div class="duelReport" aria-live="polite">
 <h2 id="result">${artAt(r)[2]}</h2><p>神通显化</p>
 </div>${btn("跳过演出", "settleBattle()", "skipFight")}`;
  journey.classList.add("fighting");
  clash.hidden = false;
  $(".skipFight").focus({ preventScroll: true });
  startRain();
  const canvas = $("#clash canvas"),
    pen = canvas.getContext("2d");
  canvas.width = canvas.clientWidth;
  canvas.height = canvas.clientHeight;
  if (!d.noRain) {
    pen.font = "13px Menlo,monospace";
    for (let x = 2; x < canvas.width; x += 16)
      writeColumn(pen, x, Math.random() * (canvas.height + 90), 14, x, 15, 0.4);
  }
  sound("glass");
  if (reduced.matches) return settleBattle();
  beat(0);
}
function showHealth(turn) {
  const { hero, enemy, remaining } = battle;
  const hp = remaining(turn);
  for (const [i, cls] of ["player", "foe"].entries()) {
    $("#clash ." + cls + " strong b").textContent = magnitude(hp[i]);
    $("#clash ." + cls + " i").style.width =
      healthPercent(hp[i], i ? enemy[0] : hero[0]) + "%";
  }
}
function beat(n) {
  if (!battle || battle.complete) return;
  const { r, win, rounds, hit, counter } = battle;
  const [, , spell, lore] = artAt(r, battle.mix);
  const { name, spell: defense } = modelAt(r);
  const last = n === rounds;
  if (n > rounds) return settleBattle();
  const resist = last ? !win : n % 2 === 0;
  $(".arena").dataset.action =
    n === 0
      ? "invoke"
      : last
        ? win
          ? "reveal"
          : "rebut"
        : resist
          ? "resist"
          : "edict";
  showHealth(n);
  $("#result").textContent = n && resist ? defense : spell;
  $(".duelReport p").textContent =
    n === 0
      ? battle.art
        ? battle.art + " · " + lore
        : lore
      : "第 " +
        n +
        " 回合 · " +
        name +
        " −" +
        magnitude(hit) +
        (last && win ? " · 领域消散" : "　我方 −" + magnitude(counter));
  if (n === 1 || n === 2 || last) sound(resist ? "wrong" : "sample");
  beatTimer = setTimeout(
    () => beat(n + 1),
    n === 0 ? 540 : last ? 760 : Math.round(2350 / rounds),
  );
}
function settleBattle() {
  if (!battle || battle.complete) return;
  clearTimeout(beatTimer);
  battle.complete = true;
  const { r, win, rounds, remaining } = battle;
  accrue();
  if (win && d.rank === r) {
    recordFoe(d.victories, modelAt(r), variantIndex(r));
    keepImprint(r, battle.mix, battle.gear);
    d.rank = r + 1;
    d.stageSolved = 0;
    duelCooldown = Date.now() + 800;
    sound("rare");
  }
  const arena = $(".arena");
  arena.dataset.action = win ? "won" : "lost";
  if (win) {
    clash.style.setProperty("--divine", auraColor());
    $(".ascension").innerHTML = divinity(r + 1);
    if (formIndex(r + 1) !== formIndex(r)) {
      $(".heroForm").textContent = formAt(r + 1).name;
      $(".duelHero .avatar").outerHTML = avatar(formIndex(r + 1), battle.gear);
    }
  }
  showHealth(rounds);
  $("#result").textContent = win
    ? (formIndex(r + 1) > formIndex(r) ? "法相觉醒 · " : "突破成功 · ") +
      realmName(r + 1)
    : modelAt(r).name + " 守住领域 · 修为保留";
  $(".duelReport p").textContent =
    rounds +
    " 回合 · " +
    (win
      ? "下一战　" +
        foeName(r + 1) +
        " · 道心 " +
        magnitude(monsterStats(r + 1)[0])
      : "敌方剩余道心 " +
        magnitude(remaining(rounds)[1]) +
        "，可换装或继续修行");
  const returnFocus = clash.contains(document.activeElement);
  $(".skipFight").outerHTML = row(
    btn(win ? "返回继续修行" : "返回修行换装", "leaveDuel()", "primary"),
    "fightControls",
  );
  if (returnFocus) $("#clash .primary").focus({ preventScroll: true });
  save();
  if (!d.pure) stage();
}
function rematch() {
  leaveDuel();
}
function leaveDuel() {
  if (!battle) return;
  settleBattle();
  const win = battle.win;
  battle = null;
  clash.hidden = true;
  clash.replaceChildren();
  journey.classList.remove("fighting");
  startRain();
  if (win) shimmer();
  $(".challenge")?.focus({ preventScroll: true });
}

// The live columns are drawn behind the reader, never over the question.
const glyphs =
  "01ABCDEF0123456789{}[]<>+-/*アイウエオカキクケコクサスシトネハマワ";
const rain = $("#rain"),
  ctx = rain.getContext("2d");
let rainTimer,
  streams = [],
  lastStep = 0;
function writeColumn(c, x, y, step, seed, length, alpha) {
  for (let j = 0; j < length; j++) {
    c.fillStyle = j === 0 ? "#e3fcff" : seed % 5 ? "#72dfff" : "#9ba4ff";
    c.globalAlpha = alpha * (1 - j / length);
    c.fillText(
      glyphs[
        (seed + Math.floor(y / step) * 37 - j * 37 + glyphs.length * 1000) %
          glyphs.length
      ],
      x,
      y - j * step,
    );
  }
}
// Cache glyph runs at resize time so a page left meditating only blits
// one bitmap per column, even with the Python interpreter running.
function rainStrip(s) {
  const strip = document.createElement("canvas");
  strip.width = 16;
  strip.height = (s.len + 1) * s.size;
  const c = strip.getContext("2d");
  c.font = s.size + "px Menlo,Consolas,monospace";
  writeColumn(c, 0, strip.height - 3, s.size, s.seed, s.len, s.alpha);
  return strip;
}
function paintRain(t = 0) {
  const elapsed = Math.min(100, Math.max(0, t - lastStep));
  lastStep = t;
  ctx.clearRect(0, 0, rain.width, rain.height);
  const mobile = innerWidth < 920 || innerHeight >= innerWidth;
  for (const s of streams) {
    s.y += elapsed * s.speed;
    if (s.y - s.size * s.len > rain.height) s.y = 0;
    ctx.globalAlpha = mobile ? 0.75 : 1;
    ctx.drawImage(s.strip, s.x, Math.round(s.y) - s.strip.height);
  }
}
function startRain(resize = false) {
  const off = d.pure || d.noRain;
  rain.hidden = !!off;
  if (off || document.hidden || gardenOpen || battle) {
    clearInterval(rainTimer);
    rainTimer = null;
    return;
  }
  if (
    resize ||
    !streams.length ||
    rain.width !== innerWidth ||
    rain.height !== innerHeight
  ) {
    rain.width = innerWidth;
    rain.height = innerHeight;
    streams = Array.from({ length: Math.ceil(innerWidth / 16) }, (_, i) => ({
      x: i * 16,
      y: Math.random() * (innerHeight + 170),
      size: 10 + Math.floor(Math.random() * 6),
      alpha: 0.28 + Math.random() * 0.54,
      speed: 0.024 + Math.random() * 0.076,
      seed: i * 11,
      len: 15 + Math.floor(Math.random() * 22),
    }));
    for (const s of streams) s.strip = rainStrip(s);
    paintRain();
  }
  if (reduced.matches) {
    clearInterval(rainTimer);
    rainTimer = null;
  } else if (!rainTimer)
    rainTimer = setInterval(() => paintRain(performance.now()), 65);
}
addEventListener("resize", () => startRain(true));
matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", () =>
  startRain(),
);
document.addEventListener("visibilitychange", () => startRain());
let turn;
function stopTurn() {
  if (!turn) return;
  turn.enter.cancel();
  turn.layer.remove();
  turn = null;
}
function transitionRain() {
  stopTurn();
  if (d.pure || reduced.matches || d.noRain) return;
  const box = $("#reader").getBoundingClientRect();
  const layer = document.createElement("canvas");
  layer.inert = true;
  layer.className = "digitalTurn";
  layer.width = Math.ceil(box.width);
  layer.height = Math.ceil(box.height);
  const c = layer.getContext("2d");
  c.font = "14px Menlo,Consolas,monospace";
  for (let x = 0; x < layer.width; x += 15) {
    writeColumn(
      c,
      x,
      layer.height * (0.6 + 0.4 * Math.random()),
      15,
      Math.floor(x + Math.random() * 160),
      20,
      0.9,
    );
  }
  layer.style.cssText = `top:${box.top}px;left:${box.left}px;width:${box.width}px;height:${box.height}px`;
  document.body.append(layer);
  const enter = main.animate([{ opacity: 0.28 }, { opacity: 1 }], {
    duration: 245,
    easing: "ease-out",
  });
  turn = { enter, layer };
  enter.onfinish = () => {
    if (turn?.enter === enter) stopTurn();
  };
}
