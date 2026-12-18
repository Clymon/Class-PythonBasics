const strip = $("#strip"),
  journey = $("#journey"),
  garden = $("#garden"),
  work = $("#inside"),
  vault = $("#vault");
let loot = [],
  lastBill = "",
  pulseValue = 0,
  gardenOpen = false,
  tab = 2,
  selectedRelic = null,
  openTraySlot = -1,
  showLockedGear = false;
const panels = [
  [2, "奖池"],
  [3, "装备"],
  [1, "修炼"],
  [4, "法相"],
  [5, "异兽"],
];
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
for (const [i, title] of panels) {
  $("#dockbar").insertAdjacentHTML(
    "beforeend",
    `<button id="tab${i}" aria-controls="garden" onclick="switchTab(${i})">${title}</button>`,
  );
}
function curtain(open, target = tab) {
  if (battle || d.pure) return;
  closeSlotTray();
  cancelAdvance();
  $(".notice")?.remove();
  if (!open || target !== 2) lastRise = null;
  gardenOpen = open;
  tab = target;
  stage();
  work.scrollTop = 0;
  $(open ? "#handle" : "#tab" + tab).focus({ preventScroll: true });
}
function switchTab(i) {
  curtain(true, i);
}
function piecePower(id, gear = d.gear) {
  const stats = itemStats(id);
  const sum = stats[0] + stats[1] + stats[2];
  const grade = relics[id][1];
  const st = stars(id);
  const others = gear.filter((x) => gearKind(x) !== gearKind(id));
  const setBonus = setCount(setOf(id), [...others, id]) >= 2 ? 12 : 0;
  return grade * 10000 + st * 200 + sum * 10 + setBonus;
}
function ownedInSlot(k) {
  return sets
    .map((s) => s.pieces[k])
    .filter((id) => d.inv[id] > 0)
    .sort((a, b) => piecePower(b) - piecePower(a));
}
function hasEquippableReminder() {
  for (let k = 0; k < 5; k++) {
    const own = ownedInSlot(k);
    if (!own.length) continue;
    const worn = wornAt(k);
    if (worn == null || piecePower(own[0]) > piecePower(worn)) return true;
  }
  return false;
}
function closeSlotTray() {
  if (openTraySlot < 0) return;
  openTraySlot = -1;
  $("#slotTray")?.remove();
  for (const el of document.querySelectorAll("#strip .badges button"))
    el.setAttribute("aria-expanded", "false");
}
function renderSlotTray(k) {
  $("#slotTray")?.remove();
  const altar = $("#strip .altar");
  if (!altar || k < 0) return;
  const trigger = altar.querySelector(`.badges button[data-slot="${k}"]`);
  if (!trigger) return;
  const isLeft = [0, 2, 1].includes(k);
  const listIds = ownedInSlot(k);
  const worn = wornAt(k);
  const tray = document.createElement("div");
  tray.id = "slotTray";
  tray.className = "slotTray " + (isLeft ? "dir-right" : "dir-left");
  tray.setAttribute("role", "region");
  tray.setAttribute("aria-label", gearSlots[k] + "快速换装");
  const topPct =
    ((trigger.offsetTop + trigger.offsetHeight / 2) / Math.max(1, altar.clientHeight)) *
    100;
  tray.style.top = Math.max(12, Math.min(88, topPct)) + "%";
  const cards = listIds.length
    ? listIds
        .map((id, idx) => {
          const [name, grade] = relics[id];
          const isWorn = worn === id;
          const topTag = idx === 0 && !isWorn && worn == null ? '<em class="rec">推荐</em>' : "";
          const stats = itemStats(id);
          const mainIdx = [0, 0, 2, 1, 2][k];
          return btn(
            `${isWorn ? '<i class="wornTag">已穿</i>' : topTag}` +
              `${treasure(id)}` +
              `<span class="tName">${name}</span>` +
              `<small class="tStat">${statNames[mainIdx]} +${stats[mainIdx]}%</small>` +
              `<b class="tStar">${ranks[grade][0]} · ★${stars(id)}</b>`,
            `quickEquip(${id},${k})`,
            `trayCard rarity${grade}${isWorn ? " active" : ""}`,
            `title="${setOf(id).name} · ${name} · ${statText(id)} · ${describe(id)}"`,
          );
        })
        .join("")
    : `<div class="trayEmpty">暂未获得${gearSlots[k]}，开箱可得</div>`;
  tray.innerHTML =
    `<div class="trayHead"><b>${gearSlots[k]}</b><small>${listIds.length ? "已有 " + listIds.length + " 件 · 强→弱" : "空"}</small>` +
    `<button class="trayClose" onclick="closeSlotTray()" aria-label="关闭">×</button></div>` +
    `<div class="trayList">${cards}</div>`;
  altar.append(tray);
  for (const el of altar.querySelectorAll(".badges button"))
    el.setAttribute("aria-expanded", String(Number(el.dataset.slot) === k));
}
function quickEquip(id, k) {
  if (!d.inv[id]) return;
  tick();
  const worn = d.gear.includes(id);
  d.gear = d.gear.filter((x) => gearKind(x) !== gearKind(id));
  if (!worn) d.gear.push(id);
  selectedRelic = id;
  save();
  // Update avatar, slot badges, stats, and tray IN PLACE — zero page jump!
  const altar = $("#strip .altar");
  const r = realm();
  if (altar) {
    const av = altar.querySelector(".avatar");
    if (av) av.outerHTML = avatar(formIndex(r));
    const badges = altar.querySelector(".badges");
    if (badges) badges.outerHTML = slots();
  }
  updateMeters();
  renderSlotTray(k);
  sound("collect");
  notice((worn ? "已卸下 " : "已穿戴 ") + relics[id][0]);
}
function openSlot(i) {
  if (i < 0) {
    closeSlotTray();
    gearFilter = -1;
    selectedRelic = null;
    switchTab(3);
    return;
  }
  if (gardenOpen) {
    gearFilter = i;
    selectedRelic = wornAt(i);
    switchTab(3);
    return;
  }
  if (openTraySlot === i) return closeSlotTray();
  openTraySlot = i;
  renderSlotTray(i);
}
document.addEventListener("click", (e) => {
  if (openTraySlot < 0) return;
  if (e.target.closest("#slotTray") || e.target.closest("#strip .badges")) return;
  closeSlotTray();
});
function showRates() {
  switchTab(2);
  $(".probability").open = true;
  work.scrollTop = $(".machine").offsetTop;
}
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || dlg.open || e.defaultPrevented || e.repeat) return;
  if (openTraySlot >= 0) closeSlotTray();
  else if (battle) battle.complete ? leaveDuel() : settleBattle();
  else if (gardenOpen) curtain(false);
});
function shimmer() {
  if (d.pure || reduced.matches) return;
  $(".portrait .field")?.animate(
    [{ opacity: 0.32 }, { opacity: 1 }, { opacity: 0.6 }],
    700,
  );
}
// Static portrait, garment, brooch and held object are separate sheets.
function cell(i, cols = 3, rows = 2) {
  return `--x:${(100 * (i % cols)) / (cols - 1)}%;--y:${(100 * Math.floor(i / cols)) / (rows - 1)}%`;
}
function treasure(i) {
  const kind = gearKind(i);
  let cls, pos;
  if (kind === 3) {
    cls = "arm";
    pos = cell(sets.indexOf(setOf(i)), 4, 3);
  } else if (i >= 30) {
    cls = i >= 48 ? "cape" : i >= 36 ? "boot" : "brocade";
    pos = cell(i >= 36 ? i % 12 : i - 26, 4, 3);
  } else if (i >= 24) {
    cls = "cosmic";
    pos = cell(i === 29 ? 5 : i === 26 ? 6 : i - 21, 3, 3);
  } else if (kind === 0) {
    cls = "garment";
    pos = cell(outfits[i] - 1);
  } else {
    cls = "jewel";
    pos = cell(gems.indexOf(i), 4, 3);
  }
  return `<span aria-hidden="true" class="treasure ${cls}" data-relic="${i}" style="${pos}"></span>`;
}
function avatar(i, gear = d.gear) {
  const suit = shownLook(gear),
    boot = wornAt(1, gear),
    cape = wornAt(2, gear),
    pin = wornAt(4, gear),
    focus = wornAt(3, gear);
  const labels = [
    forms[i].name,
    gearSlots
      .map(
        (_, k) => relics[wornAt(k, gear)]?.[0] ?? (k === 0 ? "深蓝西装" : ""),
      )
      .filter(Boolean)
      .join("，"),
  ];
  return `<span class="avatar" data-form="${i}" data-suit="${suit}" role="img" aria-label="梁文锋 · ${labels.join("，")}">
  ${cape == null ? "" : `<span class="mantle">${treasure(cape)}</span>`}
  <span class="collar"></span><span class="costume ${suit >= 9 ? "brocade" : suit >= 6 ? "cosmic" : ""}" style="${suit >= 9 ? cell(suit - 9, 4, 3) : suit >= 6 ? cell(suit - 6, 3, 3) : cell(suit)}"></span>
  ${boot == null ? "" : `<span class="foot leftBoot">${treasure(boot)}</span><span class="foot rightBoot">${treasure(boot)}</span>`}
  <span class="likeness" style="${cell(i)}"></span>
  ${pin == null ? "" : `<span class="wornJewel">${treasure(pin)}</span>`}
  ${focus == null ? "" : `<span class="held">${treasure(focus)}</span>`}
 </span>`;
}
function updateMeters() {
  const { rank: r, xp } = d,
    fight = forecast();
  const pct = healthPercent(
    fight.enemy[0] - fight.remaining(fight.rounds)[1],
    fight.enemy[0],
  );
  const label = magnitude(xp);
  for (const el of document.querySelectorAll(".xp .forecastLabel"))
    el.textContent = "破域 " + Math.floor(pct) + "%";
  previewBattle(fight);
  for (const el of document.querySelectorAll(".xp b")) {
    el.parentElement.classList.toggle("large", label.length > 13);
    el.textContent = label;
    el.title =
      "修为 " + xp + "，预计削减对手道心 " + Number(pct.toFixed(1)) + "%";
  }
  const inner = $(".powerArc");
  if (inner) inner.setAttribute("stroke-dasharray", pct + " 100");
  strip.setAttribute(
    "aria-label",
    `${realmName(r)}，修为 ${label}，灵力 ${d.cash}`,
  );
  const action = $(".challenge");
  const stats = playerStats();
  const statEls = document.querySelectorAll(".heroStats b");
  if (statEls.length === 3) {
    stats.forEach((v, i) => {
      statEls[i].textContent = magnitude(v);
      statEls[i].parentElement.title = statNames[i] + " " + v;
    });
  }
  if (action) {
    const ready = trialsMet() && fight.win;
    const pctText = Math.floor(pct) + "%";
    const solved = d.stageSolved || 0;
    const need = needTrials(r);
    const keyState = `${ready}|${r}|${pctText}|${solved}/${need}`;
    if (action.dataset.keyState !== keyState) {
      action.dataset.keyState = keyState;
      action.dataset.rank = String(r);
      action.dataset.pct = pctText;
      action.style.setProperty("--aura", variantAt(r)[1]);
      action.dataset.ready = String(ready);
      action.classList.toggle("ready", ready);
      const foe = modelAt(r);
      const label =
        (ready ? "✦ 立即突破" : "挑战") +
        " · " +
        (foe.card ? foe.card + " " + foe.name : foe.name);
      const sub = !trialsMet()
        ? `试炼 ${solved}/${need}`
        : ready
          ? variantAt(r)[0]
          : `破域 ${pctText}`;
      action.innerHTML =
        beast(r) + "<span>" + label + "</span><small>" + sub + "</small>";
    }
    action.title =
      modelAt(r).code +
      " · " +
      modelAt(r).name +
      "，" +
      variantAt(r)[0] +
      "，试炼 " +
      solved +
      "/" +
      need +
      "，预计 " +
      fight.rounds +
      " 回合" +
      (fight.win ? "可胜" : "落败") +
      "，胜后突破至" +
      realmName(r + 1);
  }
  $(".portrait")?.style.setProperty(
    "--intensity",
    (0.72 + (0.24 * pct) / 100).toFixed(2),
  );
}
function traceMarks(r) {
  return `<span class="traceMarks" aria-hidden="true">${list(3, (i) => `<i class="${i <= Math.min(2, r - 3 * formIndex(r)) ? "lit" : ""}"></i>`)}</span>`;
}
const motifs = [
  "M-9 -15L1 -5 -9 5M2 5H11",
  "M0 -18V2M-10 -8H10M-6 8H6",
  "M-10 -15H-3V-7L-10 0M2 -15H9V-7L2 0",
  "M-4 -14H-10V4H-4M4 -14H10V4H4",
  "M-13 -11Q-7 -24 6 -15L12 -9M12 -17V-9H4M13 0Q7 13 -6 4L-12 -2M-12 6V-2H-4",
  "M-12 -11C3 -30 20 11 6 4S-5 -20 -12 -11ZM-12 -11C-22 0 -8 17 10 -14",
  "M0 6Q-5 -2 -15 0V-17Q-6 -17 0 -12Q6 -17 15 -17V0Q5 -2 0 6ZM0 5V-12",
  "M-10 -16H10V4H-10ZM-4 -10H4V-2H-4ZM0 -21V-16M0 4V9M-15 -6H-10M10 -6H15",
];
function schoolMark(z) {
  return `<svg class="schoolMark" aria-hidden="true" viewBox="-24 -30 48 48" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">
    <circle cy="-6" r="22" stroke-width="1.4" stroke-dasharray="15 3 2 3" opacity=".72"/>
    <path d="${motifs[z]}"/>
  </svg>`;
}
// The two sides mirror the same distribution so no part is buried behind
// the seated figure. Arc lengths reflect raw counts, not rounded UI values.
function meditationField(mix) {
  const { counts, total, sorted, main } = mix;
  let cursor = 0;
  const parts = sorted
    .map((z) => {
      const start = cursor,
        share = counts[z] / total,
        degrees = share * 112;
      cursor += degrees;
      const color = disciplines[z][0];
      const arc = (radius, width, opacity) =>
        `<circle cx="150" cy="150" r="${radius}" pathLength="360" stroke="${color}" stroke-width="${width}" stroke-opacity="${opacity}" stroke-dasharray="${degrees} ${360 - degrees}" transform="rotate(${start - 66} 150 150)"/>`;
      return `<g data-zone="${z}">${arc(126, 14, 0.15)}${arc(126, 4.2, 1)}${arc(113, 1.6, 0.7)}
   <path stroke="${color}" d="M265 150H288" transform="rotate(${start - 66} 150 150)"/></g>`;
    })
    .join("");
  const marks =
    main === undefined
      ? ""
      : list(
          12,
          (i) =>
            `<path d="${motifs[main]}" transform="rotate(${15 + i * 30} 150 150) translate(150 53) scale(.77)"/>`,
        );
  return `<svg class="field ${total ? "attuned" : ""}" viewBox="0 0 300 300" fill="none" stroke="currentColor" aria-hidden="true">
 <circle cx="150" cy="150" r="137" stroke-width=".8" opacity=".6"/>
 <circle cx="150" cy="150" r="131" stroke-dasharray="1 5" stroke-width="3"/>
 <circle cx="150" cy="150" r="115" stroke-dasharray="52 5 1 6"/>
 <circle cx="150" cy="150" r="86" stroke-width=".7" opacity=".72"/>
 <g stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${marks}</g>
 ${parts}<g transform="translate(300 0) scale(-1 1)">${parts}</g>
 </svg>`;
}
function formPreview(r, mix) {
  const form = formAt(r),
    [school, , spell, lore] = artAt(r, mix),
    imprint = d.imprints[r];
  return `<div class="illustration" style="--divine:${auraColor(mix)}" aria-live="polite">
 <strong>${form.name}<em>${stageName(r)}${d.rank === r ? "" : imprint ? " · 留影" : " · 预览"}</em></strong>
 <div class="annotation"><b>${school} · ${spell}</b><p>${lore}</p></div></div>`;
}
const selectedRank = (i) => (i === formIndex(d.rank) ? d.rank : i * 3);
const pctText = (x) => Number((x * 100).toFixed(1)) + "%";
function schoolLegend(mix, archived) {
  const { total, main, counts } = mix;
  const sample = archived
    ? "突破时的穿戴与功法"
    : !total
      ? "独立答对后点亮光环"
      : d.flow.length
        ? `最近 ${total} 次独立答对`
        : "旧存档 · 独立通过的题目";
  return `<div class="flowHeading"><strong>功法配比</strong><small>${sample}</small></div>
 <div class="palette">${schools
   .map(
     (
       name,
       z,
     ) => `<div class="share ${main === z ? "dominant" : ""}" style="--tint:${disciplines[z][0]}" title="${topics[z]} · ${counts[z]} 次">
 <i></i><span>${name}</span><b>${pctText(total ? counts[z] / total : 0)}</b></div>`,
   )
   .join("")}</div>`;
}
function formInfo(r) {
  const imprint = d.imprints[r],
    i = formIndex(r);
  const choices = [i * 3, i * 3 + 1, i * 3 + 2];
  if (i === 5 && d.rank >= 18) choices.push(d.rank);
  return `<div class="codexHead">
 <div class="phases" role="group" aria-label="选择小境，实心点代表突破留影">
 ${choices.map((k) => btn(k >= 18 ? "当前" : stageName(k), `inspectPhase(${k})`, d.imprints[k] ? "recorded" : "", `aria-pressed="${k === r}" title="${realmName(k)} · ${d.imprints[k] ? "突破留影" : d.rank === k ? "正在修行" : "当前穿戴预览"}"`)).join("")}</div>
 <small>${imprint ? "突破留影" : "机台 " + (machineLevel() + 1) + " 级 · " + ranks[boostedGrade(machineLevel())] + " " + pctText(drawRates(r)[boostedGrade(machineLevel())])}</small></div>
 ${schoolLegend(imprint ? practiceProfile(imprint) : practiceProfile(), !!imprint)}
 <div class="loadout">${btn(imprint ? "看当前" : "换装", imprint ? "inspectPhase(d.rank)" : "switchTab(3)", "soft")}${gearSlots
   .map((_, k) => {
     const id = wornAt(k, imprint?.gear ?? d.gear);
     return `<span>${id == null ? "" : treasure(id)}${relics[id]?.[0] ?? ["西装", "靴子", "披风", "武器", "饰品"][k]}</span>`;
   })
   .join("")}</div>`;
}
function inspectPhase(r) {
  const restore = document.activeElement?.closest(".phases");
  const imprint = d.imprints[r];
  $(".formInfo").innerHTML = formInfo(r);
  const mix = practiceProfile(imprint);
  const gear = imprint?.gear ?? d.gear;
  $(".illustration").outerHTML = formPreview(r, mix);
  $(".portrait").innerHTML = meditationField(mix) + avatar(formIndex(r), gear);
  strip.style.setProperty("--divine", auraColor(mix));
  $(".badges").outerHTML = slots(gear);
  for (const [n, el] of document.querySelectorAll(".looks button").entries())
    el.setAttribute("aria-pressed", formIndex(r) === n);
  if (restore)
    $('.phases [aria-pressed="true"]').focus({ preventScroll: true });
}
function previewLook(i) {
  inspectPhase(selectedRank(i));
}
function wardrobe() {
  const current = formIndex(d.rank);
  return `
 ${formPreview(d.rank, practiceProfile())}
 <div class="looks">${forms
   .map((form, i) => {
     const state =
       i === formIndex(d.rank)
         ? "当前境界"
         : i < formIndex(d.rank)
           ? "已突破"
           : "再胜 " + (3 * i - d.rank) + " 场";
     return btn(
       `<span class="bust">${avatar(i)}</span><b>${form.name}</b><small>${state}</small>`,
       `previewLook(${i})`,
       "",
       `aria-pressed="${current === i}" style="--divine:${form.color}" aria-label="${form.name}，${state}，预览"`,
     );
   })
   .join("")}</div>
 <div class="formInfo">${formInfo(d.rank)}</div>`;
}
// Each button opens the corresponding equipment list without changing a loadout.
const slotPaths = [
  "M9 4 6 5 2 10l4 3 2-3v10h8V10l2 3 4-3-4-5-3-1Q12 9 9 4ZM8 15h8M14 6l-5 6",
  "M6 3h10v10l5 4v3H4v-6l3-5ZM6 6h10M4 17h17M7 11l6 2",
  "M9 3h6l3 4 3 13-7-2-2 3-2-3-7 2L6 7ZM6 7l6 3 6-3M12 10l-2 8m2-8 2 8",
  "M9 13 17 4l4-1-1 4-9 8M5 11l8 8M8 16l-5 5M4 17l3 3M12 12l6-6",
  "M3 3q1 8 9 10 8-2 9-10M7 3q1 4 5 6 4-2 5-6M12 12l4 5-4 5-4-5ZM12 16v2",
  "M8 7V5a4 3 0 0 1 8 0v2M4 7h16l1 13H3ZM4 10l6 3m4 0 6-3M10 12h4v4h-4Z",
];
function slotGlyph(k) {
  return `<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" fill="none" aria-hidden="true"><path d="${slotPaths[k]}"/></svg>`;
}
function slots(gear = d.gear) {
  return `<div class="badges">${[0, 2, 1, 3, 4, 5]
    .map((k) => {
      if (k === 5)
        return btn(
          slotGlyph(k) + "<span>套装</span>",
          "openSlot(-1)",
          "kitLink",
          `title="装备库 · 已收集 ${owned()} / ${relics.length}"`,
        );
      const id = wornAt(k, gear),
        label = gearSlots[k],
        has = id != null,
        own = ownedInSlot(k),
        canEquipEmpty = !has && own.length > 0,
        canUpgrade = has && own.length > 0 && piecePower(own[0], gear) > piecePower(id, gear);
      const name = has
        ? gradeName(id) + " · " + relics[id][0] + " · " + stars(id) + " 星"
        : canEquipEmpty
          ? "有 " + own.length + " 件可穿戴"
          : "未穿戴";
      const badge = canEquipEmpty
        ? '<i class="slotDot" aria-hidden="true"></i>'
        : canUpgrade
          ? '<i class="slotUp" aria-hidden="true">↑</i>'
          : "";
      return btn(
        (has ? treasure(id) : slotGlyph(k)) + `<span>${label}</span>` + badge,
        `openSlot(${k})`,
        "sigil " +
          (has ? "rarity" + relics[id][1] : "empty") +
          (canEquipEmpty ? " notify" : canUpgrade ? " upgradeable" : ""),
        `data-slot="${k}" aria-expanded="${openTraySlot === k}" title="${label} · ${name}" aria-label="${label}，${name}，选择装备"`,
      );
    })
    .join("")}</div>`;
}
const owned = () => relics.filter((_, i) => d.inv[i]).length;
function stage() {
  if (d.pure) {
    if (battle) leaveDuel();
    gardenOpen = false;
    for (const el of [strip, $("#mobileBar"), $("#shortcuts"), vault, work])
      el.replaceChildren();
    pulseValue = 0;
    startRain();
    return;
  }
  const previousChest = !vault.hidden && !battle ? $(".unseal") : null;
  const active = journey.contains(document.activeElement)
    ? document.activeElement
    : null;
  const command = active?.getAttribute("onclick");
  const scroll = work.scrollTop;
  const showTable = $(".probability")?.open;
  const pane = gardenOpen ? tab : 0;
  journey.dataset.panel = pane;
  journey.classList.toggle("quiet", !!d.skip);
  $("#handle").hidden = !gardenOpen;
  for (const [i] of panels)
    $("#tab" + i).setAttribute("aria-pressed", i === pane);
  garden.hidden = !gardenOpen;
  strip.hidden = pane === 2 || pane === 5;
  $("#shortcuts").hidden = gardenOpen;
  vault.hidden = gardenOpen && pane !== 2;
  startRain();
  accrue();
  const r = realm(),
    mix = practiceProfile(),
    art = artAt(r, mix);
  strip.style.setProperty("--divine", auraColor(mix));
  strip.innerHTML = `
    <span class="rank">
      <span class="identity ${formAt(r).name.length > 2 ? "long" : ""}"><b>${formAt(r).name}</b><em>${stageName(r)}</em></span>
      <span class="meditation">${traceMarks(r)}<span>${art[0]} · ${art[2]}</span><small>打坐 +1/s</small></span>
    </span>
    <div class="altar">
    <button class="portrait" aria-label="查看六境法相与功法配比" onclick="switchTab(4)">${meditationField(mix)}${avatar(formIndex(r))}
      ${d.combo >= 2 ? `<span class="combo"><b>×${d.combo}</b> 连击</span>` : ""}
    </button>
    ${slots()}</div>
    <div class="heroStats" aria-label="人物属性">
      <span class="st-hp"><i>道心</i><b></b></span>
      <span class="st-atk"><i>神识</i><b></b></span>
      <span class="st-def"><i>法障</i><b></b></span>
    </div>`;
  if (openTraySlot >= 0 && !gardenOpen) renderSlotTray(openTraySlot);
  $("#shortcuts").innerHTML =
    view === 0 && !session().exam
      ? btn("", "beginDuel()", "challenge")
      : btn("查看修炼进度", "switchTab(1)", "mission");
  vault.innerHTML = vaultControls();
  const availPulls = drawQuote(Infinity, d.cash).pulls;
  const readyNow = canBreak();
  const gearAlert = hasEquippableReminder();
  $("#mobileBar").innerHTML =
    `<button class="mHero" onclick="switchTab(4)" title="查看法相与属性">` +
    `<span class="mFace">${avatar(formIndex(r))}</span>` +
    `<span class="mMeta"><b>${formAt(r).name}<em>${stageName(r)}</em></b>` +
    `<small>灵力 <i>${fmt(d.cash)}</i>${d.combo >= 2 ? ` · 🔥${d.combo}连` : ""}</small></span></button>` +
    `<button class="mobileChest${availPulls ? " claim" : ""}" onclick="${availPulls ? "draw(1)" : "switchTab(2)"}" title="${availPulls ? "点击开箱 (" + availPulls + "次)" : "查看奖池"}">` +
    `<span class="treasure brocade closedLid" style="${cell(10, 4, 3)}"></span>` +
    `<b class="mBadge">${availPulls ? "抽 " + availPulls : "奖池"}</b></button>` +
    `<button class="mDuel${readyNow ? " ready" : ""}" onclick="beginDuel()" title="${readyNow ? "可突破" : "挑战异兽"}">${readyNow ? "突破" : "斗法"}</button>` +
    `<button class="mMore${gearAlert ? " hasAlert" : ""}" onclick="switchTab(3)" title="${gearAlert ? "有可穿戴的装备" : "展开装备与洞府"}">洞府 ⌄</button>`;
  tryingOn = false;
  if (gardenOpen) {
    work.innerHTML =
      (tab === 5
        ? '<div class="beastPortrait" aria-live="polite"></div>'
        : "") +
      `<div id="panel${tab}" aria-labelledby="tab${tab}">${workshop(tab)}</div>`;
    if (tab === 5) browseFoe();
    if (showTable && tab === 2) $(".probability").open = true;
    work.scrollTop = scroll;
  } else work.replaceChildren();
  updateMeters();
  poolText();
  if (previousChest && !vault.hidden && !d.skip && !reduced.matches)
    animateCharge(previousChest);
  if (pulseValue && !reduced.matches && !battle && !gardenOpen) {
    $(".portrait").insertAdjacentHTML(
      "beforeend",
      `<b class="gain">+${pulseValue}</b>`,
    );
    shimmer();
  }
  pulseValue = 0;
  if (command && !active.isConnected) {
    const target = [...journey.querySelectorAll("button")].find(
      (el) =>
        el.getAttribute("onclick") === command &&
        el.offsetWidth &&
        !el.disabled,
    );
    target?.focus({ preventScroll: true });
  }
}
function describe(j) {
  const k = relics[j][2];
  if (k === "护" || k === "提示")
    return (
      (k === "护" ? "每次修炼抵挡一次断连" : "每次修炼首次提示不断连") +
      (bonus(j) ? "，灵力 +" + bonus(j) + "%" : "")
    );
  return (
    ({ 池: "聚灵速度", 暴: "暴击率", 编: "编程奖励", 全: "全局灵力" }[k] ||
      [...k].map((x) => chap[x]).join("、") + "灵力") +
    " +" +
    bonus(j) +
    "%" +
    (j === 23 ? "，暴击率 +10%" : "")
  );
}
const gradeName = (j) => ranks[relics[j][1]];
const wearText = (j) =>
  d.gear.includes(j) ? "卸下" : wornAt(gearKind(j)) != null ? "替换" : "穿戴";
let gearFilter = -1,
  tryingOn = false;
function showRelic(j) {
  selectedRelic = j;
  $(".detail").innerHTML = relicInfo(j);
  for (const el of document.querySelectorAll(".catalog button"))
    el.setAttribute("aria-pressed", Number(el.dataset.id) === j);
  if (tryingOn) previewSet(true);
  work.scrollTop = 0;
  updateMeters();
}
function previewSet(on) {
  tryingOn = on;
  const set = setOf(selectedRelic);
  const el = $(".altar .avatar");
  el.outerHTML = avatar(formIndex(d.rank), on ? set.pieces : d.gear);
  $(".altar").classList.toggle("simulated", on);
  $(".badges").outerHTML = slots(on ? set.pieces : d.gear);
  $(".trial").textContent = on ? "还原" : "试穿";
  $(".trial").setAttribute("aria-pressed", String(on));
}
function setDetails(set) {
  const n = setCount(set);
  const acquired = set.pieces.filter((id) => d.inv[id]).length;
  return `<div class="setBlock">
    <div class="setTitle"><strong>${set.name}　${n}/5${n === 5 ? '<span class="setArt"> · ' + set.art + "</span>" : ""}</strong>
    ${btn(tryingOn ? "还原" : "试穿", "previewSet(!tryingOn)", "trial soft", `aria-pressed="${tryingOn}"`)}
    ${btn(n === 5 ? "已集齐" : acquired === 0 ? "未获得" : n === acquired ? "已穿戴" : "穿上 " + acquired + " 件", `equipSet(${sets.indexOf(set)})`, "soft", acquired > n ? "" : "disabled")}</div>
    <div class="perks">${setPerks(set)
      .map(
        ([stat, value], i) =>
          `<span class="${n >= setLevels[i] ? "active" : ""}" title="${n >= setLevels[i] ? "已激活" : "未激活"}${i === 2 ? " · " + set.art : ""}">${setLevels[i]}件 ${statNames[stat] ?? "全属性"} +${value}%</span>`,
      )
      .join("")}</div></div>`;
}
function relicInfo(j) {
  const [name, grade] = relics[j];
  const chance =
    drawRates(d.rank, drawFloor())[grade] / gradePool[grade].length;
  const set = setOf(j);
  const old = !d.inv[j] && retired(j);
  const action = d.inv[j]
    ? btn(wearText(j), `equip(${j})`, "primary")
    : old
      ? btn("补领", `reclaim(${j})`, "soft", recoveries() ? "" : "disabled")
      : "<small>未获得</small>";
  const chanceText = old
    ? "已退池 · 可补领 " + recoveries() + " 件"
    : "下一抽 " + Number((100 * chance).toFixed(2)) + "%";
  return `<div class="pieceInfo"><span class="framed rarity${grade}">${treasure(j)}</span><div class="grow">
    <strong class="rarity${grade}">${name}　${gradeName(j)}${d.inv[j] ? " · " + stars(j) + " 星" : ""}</strong>
    <small>${statText(j)}</small>
    <small>${gearSlots[gearKind(j)]} · ${describe(j)} · ${chanceText}</small>
    ${d.inv[j] ? '<small class="compare"></small>' : old ? "<small>每独立答对 5 道新题，可补领一件退池旧藏</small>" : ""}</div>
    ${action}</div>${setDetails(set)}`;
}
function filterGear(k) {
  gearFilter = k;
  selectedRelic =
    k < 0
      ? null
      : (wornAt(k) ??
        relics.findIndex((_, i) => gearKind(i) === k && d.inv[i]));
  $("#panel3").innerHTML = collection();
  $(".work").scrollTop = 0;
  if (tryingOn) previewSet(true);
  updateMeters();
}
function toggleLockedGear() {
  showLockedGear = !showLockedGear;
  $("#panel3").innerHTML = collection();
  updateMeters();
}
function collection() {
  // Show ONLY owned items by default, sorted strongest first.
  const allPieces =
    gearFilter < 0
      ? relics.map((_, i) => i).sort((a, b) => piecePower(b) - piecePower(a))
      : sets
          .map((set) => set.pieces[gearFilter])
          .sort((a, b) => piecePower(b) - piecePower(a));
  const ownedPieces = allPieces.filter((i) => d.inv[i] > 0);
  const pieces = showLockedGear ? allPieces : ownedPieces;
  const focus = pieces.includes(selectedRelic)
    ? selectedRelic
    : (pieces[0] ?? null);
  selectedRelic = focus;
  const menu = `<div class="loadoutMenu">${["全部", ...gearSlots].map((name, i) => btn(name, `filterGear(${i - 1})`, "", `aria-pressed="${gearFilter === i - 1}"`)).join("")}${btn(showLockedGear ? "仅看已有" : "看图鉴", "toggleLockedGear()", "soft")}<small>${owned()} / ${relics.length}</small></div>`;
  if (!pieces.length) {
    return (
      menu +
      `<div class="emptyGear">暂未获得${gearFilter < 0 ? "装备" : gearSlots[gearFilter]}，答对题目开启绿金宝箱即可获取强力法宝！</div>`
    );
  }
  return (
    menu +
    `<div class="detail">${relicInfo(focus)}</div>
    <div class="catalog">${pieces
      .map((i) => {
        const [name, r] = relics[i];
        const worn = d.gear.includes(i);
        return btn(
          treasure(i) +
            `<span>${name}</span><small>${ranks[r]} · ${gearSlots[gearKind(i)]}</small>` +
            (d.inv[i]
              ? `<b class="stars">★ ${stars(i)}</b>`
              : retired(i)
                ? '<b class="stars">旧藏</b>'
                : "") +
            (worn ? '<i class="worn">' + icon("check", 14) + "</i>" : ""),
          `showRelic(${i})`,
          `item rarity${r} ${d.inv[i] ? "" : "unseen"}`,
          `data-id="${i}" aria-pressed="${focus === i}" title="${setOf(i).name} · ${name} · ${statText(i)} · ${describe(i)}" aria-label="${name}，${ranks[r]}，${gearSlots[gearKind(i)]}，${worn ? "已穿戴" : d.inv[i] ? "已收集" : "未获得"}"`,
        );
      })
      .join("")}</div>`
  );
}
function duelStats(r) {
  return `<div class="statBlock" style="--aura:${variantAt(r)[1]}">
    <div class="versus"><b>斗法预演</b><span class="prediction"></span></div>
    <div class="statRow"><b>属性</b>${statNames.map((n) => `<span>${n}</span>`).join("")}</div>
    <div class="statRow allies"><strong>${formAt(r).name}</strong><b></b><b></b><b></b></div>
    <div class="statRow enemies"><strong>${modelAt(r).name}</strong><b></b><b></b><b></b></div>
    <div class="enemyLine"><div class="specimen" data-variant="${variantIndex(r)}">${halo(r)}${beast(r)}</div><div><b>${variantAt(r)[0]} · ${modelAt(r).code}</b><small>${modelAt(r).spell} · 三属性 +${variantAt(r)[2]}%</small></div>${btn("异兽录 ›", "switchTab(5)", "openCodex")}</div>
  </div>`;
}
function previewBattle(fight) {
  if (!gardenOpen) return;
  const { hero, enemy } = fight;
  const verdict = (f) => f.rounds + " 回合" + (f.win ? "可胜" : "落败");
  for (const block of document.querySelectorAll(".statBlock")) {
    block.querySelector(".prediction").textContent = verdict(fight);
    for (const [i, row] of [hero, enemy].entries()) {
      const digits = block.querySelectorAll(i ? ".enemies b" : ".allies b");
      row.forEach((n, k) => {
        digits[k].textContent = magnitude(n);
        digits[k].title = String(n);
      });
    }
  }
  const comparison = $(".detail .compare"),
    j = selectedRelic;
  if (!comparison || j == null) return;
  const gear = d.gear.filter((k) => gearKind(j) !== gearKind(k));
  const worn = d.gear.includes(j);
  if (!worn) gear.push(j);
  const next = playerStats(BigInt(d.xp), gear);
  const delta = next
    .map((n, i) =>
      n === hero[i]
        ? ""
        : statNames[i] +
          (n > hero[i] ? "+" : "−") +
          magnitude(n > hero[i] ? n - hero[i] : hero[i] - n),
    )
    .filter(Boolean)
    .join("　");
  comparison.textContent =
    (worn ? "卸下" : "换上") +
    "后 " +
    (delta || "属性相同") +
    " · " +
    verdict(forecast(d.rank, next));
}
const machinePrice = () => machineTiers[machineLevel()].price;
function drawCost(quote) {
  const { tickets, cash } = quote;
  return [tickets ? tickets + " 聚灵券" : "", cash ? cash + " 灵力" : ""]
    .filter(Boolean)
    .join(" + ");
}
function priceBreakdown({ tickets, portions }) {
  return [
    tickets ? tickets + " 张聚灵券" : "",
    ...portions.map(({ count, price }) => count + " × " + price),
  ]
    .filter(Boolean)
    .join(" ＋ ");
}
function probabilityPanel() {
  const count = drawCount(),
    lv = machineLevel(count),
    current = machineTiers[lv],
    next = machineTiers[lv + 1];
  const normal = drawRates(d.rank),
    floor = drawFloor(),
    actual = drawRates(d.rank, floor),
    top = boostedGrade(lv);
  const numbers = (arr) =>
    arr.map((p) => `<td>${Number((100 * p).toFixed(1))}</td>`).join("");
  const progress = next ? `再抽 ${next.at - count} 次升级` : "已满级";
  return `<div class="machine">
  <div class="machineHead"><b>抽奖机 <em>Lv.${lv + 1}</em></b>
  <span class="unitPrice">${current.price} 灵力 / 抽</span>
  <small>累计 ${count} 抽 · ${progress}</small></div>
  <div class="rateBar" aria-hidden="true">${normal.map((p, i) => `<i class="rarity${i}" style="flex:${p}"></i>`).join("")}</div>
  <div class="distribution" aria-label="当前常规概率">${ranks.map((grade, i) => `<span class="rarity${i}${normal[i] ? "" : " locked"}">${grade}<b>${pctText(normal[i])}</b></span>`).join("")}</div>
  </div>
  <details class="probability">
  <summary>${floor ? "下一抽 · " + ranks[floor] + "保底" : "下一抽 · 常规概率"}<span>各级价格与概率</span></summary>
  <small>累计抽数达到门槛，下一抽使用新价格和新概率。单价单位为灵力，概率单位为 %。</small>
  <table><thead><tr><th>级</th><th>累计</th><th>单价</th>${ranks.map((l, i) => `<th class="rarity${i}">${l}</th>`).join("")}</tr></thead>
  <tbody>${machineTiers.map(({ at, price }, k) => `<tr class="${k === lv ? "current" : ""}"><th>${k + 1}</th><td>${at}</td><td>${price}</td>${numbers(drawRates(d.rank, 0, k))}</tr>`).join("")}</tbody>
  <tfoot><tr><th colspan="2">下一抽</th><td>${d.tickets ? "1券" : current.price}</td>${numbers(actual)}</tr>
  <tr><th colspan="2">仙品券</th><td>1券</td>${goldUnlocked() ? numbers(drawRates(d.rank, 5)) : '<td colspan="7">4 级解锁，已获得的券会保留</td>'}</tr>
  <tr><th colspan="2">突破后</th><td>${current.price}</td>${numbers(drawRates(d.rank + 1))}</tr></tfoot></table>
  <small>${count < current.at ? "旧存档已保留原机台等级。" : ""}10 连和 100 连按顺序用券，再逐抽计价。两种券都累计抽数。每突破一重，最低开放品级让出 0.4 个百分点给${ranks[top]}，梁祖三重封顶。保底只把低品补到指定品级，同品级内每件等概率。</small>
  </details>`;
}
function guaranteeText() {
  const lv = machineLevel(),
    top = boostedGrade(lv);
  const small =
    lv >= 5
      ? "每抽至少" + ranks[baseWeights(d.rank).findIndex(Boolean)]
      : `最多 <b>${10 - d.small}</b> 抽得玄品及以上`;
  const big =
    top === 2 ? "" : `，最多 <b>${40 - d.big}</b> 抽得${ranks[top]}及以上`;
  return small + big + "。优先使用聚灵券。";
}
// The outer band counts complete orders, including voucher-funded positions.
// Each lap paints the base for the next. The inner band follows combat strength.
const lapColors = [
  "#62e5ff",
  "#76f5b9",
  "#839aff",
  "#c695ff",
  "#ff91be",
  "#ffa45c",
  "#ffe16a",
];
let fullPower = false,
  lastRise = null;
function setFullPower() {
  fullPower = !fullPower;
  vault.innerHTML = vaultControls();
  updateMeters();
  poolText();
  $(".fullPower").focus({ preventScroll: true });
}
// Only animate earned progress. Opening the box has its own feedback.
function animateCharge(previous) {
  const laps =
    Number($(".unseal").dataset.available) - Number(previous.dataset.available);
  const arc = $(".moneyArc");
  const start = previous
    .querySelector(".moneyArc")
    .getAttribute("stroke-dasharray");
  const end = arc.getAttribute("stroke-dasharray");
  if (laps < 0 || (!laps && parseFloat(start) >= parseFloat(end))) return;
  const frames = [{ strokeDasharray: start }];
  if (laps) {
    // Cover the previous track until the old lap completes, then reveal the new one.
    const track = arc.previousElementSibling;
    const oldTrack = previous.querySelector(".moneyArc").previousElementSibling;
    const finish = track.getAttribute("stroke");
    track.animate(
      [
        { stroke: oldTrack.getAttribute("stroke") },
        { stroke: oldTrack.getAttribute("stroke"), offset: 0.6 },
        { stroke: finish, offset: 0.61 },
        { stroke: finish },
      ],
      600,
    );
    frames[0].stroke = finish;
    frames.push(
      { strokeDasharray: "100 100", stroke: finish, offset: 0.6 },
      {
        strokeDasharray: "0 100",
        stroke: arc.getAttribute("stroke"),
        offset: 0.61,
      },
    );
    $(".available").animate(
      [
        { filter: "brightness(1)" },
        { filter: "brightness(1.7)", transform: "scale(1.12)" },
        { filter: "brightness(1)" },
      ],
      600,
    );
  }
  frames.push({ strokeDasharray: end });
  arc.animate(frames, laps ? 600 : 380);
}
function vaultControls() {
  const max = drawQuote(Infinity, d.cash),
    available = max.pulls;
  const nextPrice = machineTiers[machineLevel(drawCount() + available)].price;
  const part = (d.cash - max.cash) / nextPrice;
  const base = available
    ? lapColors[(available - 1) % lapColors.length]
    : "#405177";
  const next = lapColors[available % lapColors.length];
  const bill = fullPower && available ? max : drawQuote(1);
  const costText = (quote) => drawCost(quote).replace(" 聚灵券 + ", "券 + ");
  const hint = (quote) =>
    (quote.crosses ? "跨级 · " : "") +
    priceBreakdown(quote) +
    (quote.cash ? " 灵力" : "");
  const label = fullPower ? "全力抽" : "开宝箱";
  const wallet = `<div class="wallet"><span class="cash" title="灵力 ${d.cash}">${icon("bolt", 16)}灵力 <b>${d.cash.toLocaleString("zh-CN")}</b></span>
    ${btn("", "collect()", "pond", 'title="收取灵池中的灵力"')}
    ${btn("概率 · Lv." + (machineLevel() + 1), "showRates()", "oddsLink")}</div>`;
  const ring = `<svg class="vaultRing" viewBox="0 0 120 120" fill="none" stroke-width="4" aria-hidden="true">
    <circle cx="60" cy="60" r="56" stroke="${base}"/>
    <circle class="moneyArc" cx="60" cy="60" r="56" pathLength="100" stroke="${next}" stroke-dasharray="${100 * part} 100" transform="rotate(-90 60 60)"/>
    <circle cx="60" cy="60" r="49" stroke="#4c637e" stroke-width="1"/>
    <circle class="powerArc" cx="60" cy="60" r="49" pathLength="100" stroke="#ffe39d" stroke-width="2.4" transform="rotate(-90 60 60)"/>
  </svg>`;
  const chest = `<span class="strongbox">
      <i class="radiance"></i>${ring}
      <span class="treasure brocade closedLid" style="${cell(10, 4, 3)}"></span>
      <span class="treasure brocade openLid" style="${cell(11, 4, 3)}"></span>
      ${list(7, (i) => `<i class="chestSpark" style="--i:${i}"></i>`)}
      <span class="available">可抽 <b>${available}</b> 次</span>
    </span>
    <span class="bill">${costText(bill)}</span>`;
  const single = btn(
    chest,
    "draw(fullPower ? 'max' : 1)",
    "unseal" + (available ? " claim" : ""),
    `data-available="${available}" title="${label} · ${hint(bill)}，外环每满一圈多抽一次，内环为破域进度" aria-label="${label}，本次 ${bill.pulls} 抽，${drawCost(bill)}，可抽 ${available} 次"`,
  );
  const batch = (n, kind) => {
    const quote = drawQuote(n);
    const affordable = quote.cash <= d.cash;
    return btn(
      `<span class="priceTag"><b>${n} 连</b><small>${costText(quote)}</small></span>`,
      `draw(${n})`,
      kind + (affordable ? " claim" : ""),
      `data-pulls="${n}" title="${hint(quote)}" aria-label="${n} 连，${drawCost(quote)}${affordable ? "" : "，还差 " + (quote.cash - d.cash) + " 灵力"}"`,
    );
  };
  const toggle = btn(
    "<i></i>全力抽",
    "setFullPower()",
    "fullPower",
    `role="switch" aria-checked="${fullPower}" title="开启后，点击宝箱一次用尽当前可抽次数。保留仙品券。"`,
  );
  const rise =
    lastRise === null
      ? ""
      : `<span class="levelRise" role="status" aria-label="宝箱机从 ${lastRise} 级自动升至 ${machineLevel() + 1} 级">
    <svg viewBox="0 0 44 44" aria-hidden="true"><path d="M3 37Q22 36 22 18H13L28 2 42 18H34Q34 43 3 37Z" fill="#ffbe31" stroke="#fff6af" stroke-width="2" stroke-linejoin="round"/><path d="M11 37Q28 33 28 16" stroke="#fff7b2" fill="none" stroke-width="2"/></svg>
    <b>Lv.${machineLevel() + 1}</b></span>`;
  return (
    wallet +
    `<div class="draws">
    ${single}
    <span class="xp"><span>修为</span><b></b><span class="forecastLabel"></span></span>
    ${toggle}
    ${batch(10, "tenfold")}${batch(100, "hundredfold")}${rise}
    </div>`
  );
}
function revealLoot(n) {
  const box = $(".strongbox");
  box.dataset.opening = n;
  const span = n >= 100 ? 1150 : n >= 10 ? 900 : 650;
  const glint = box.animate(
    [
      { transform: "scale(.94)" },
      { transform: "scale(1.08)", filter: "brightness(1.75)", offset: 0.24 },
      { transform: "scale(1)" },
    ],
    { duration: span, easing: "ease-out" },
  );
  glint.onfinish = () => delete box.dataset.opening;
  for (const [i, prize] of document
    .querySelectorAll("#loot .prize")
    .entries()) {
    prize.animate(
      [
        {
          transform: "translateY(12px) scale(.94)",
          filter: "brightness(1.9)",
          opacity: 0.1,
        },
        { transform: "none", filter: "none", opacity: 1 },
      ],
      {
        duration: 330,
        delay: Math.min(10, i) * 42 + 90,
        fill: "backwards",
        easing: "cubic-bezier(.2,.7,.3,1)",
      },
    );
  }
}
function spoils() {
  if (!loot.length) return "";
  // A hundred pulls stay a hundred independent rolls. Group only the receipt.
  const bundles = new Map();
  for (const { id, count } of loot) {
    if (!bundles.has(id)) bundles.set(id, { id, newItem: count === 1, qty: 0 });
    bundles.get(id).qty++;
  }
  const sorted = [...bundles.values()].sort(
    (a, b) =>
      relics[b.id][1] - relics[a.id][1] ||
      Number(b.newItem) - Number(a.newItem),
  );
  const fresh = sorted.filter((x) => x.newItem).length;
  const items = sorted
    .map(({ id, qty, newItem }) => {
      const [name, grade] = relics[id];
      return btn(
        `<span class="origin">${newItem ? "新" : stars(id) + "星"}</span>
      ${treasure(id)}
      <span class="prizeName">${name}${qty > 1 ? ` ×${qty}` : ""}</span>
      <span class="grade">${gradeName(id)} · ${gearSlots[gearKind(id)]}</span>
      ${loot.length === 1 ? `<small>${setOf(id).name} · ${statText(id)}</small>` : ""}
      <span class="wear">${wearText(id)}</span>`,
        `equip(${id})`,
        `prize rarity${grade}`,
        `data-qty="${qty}" title="${setOf(id).name} · ${statText(id)} · ${describe(id)}"`,
      );
    })
    .join("");
  return `<div class="receipt" role="status"><strong>${loot.length} 件 · 新获 ${fresh} 款</strong><small>消耗 ${lastBill}</small></div>
  <div id="loot" class="${loot.length > 1 ? "multi" : ""}">${items}</div>`;
}
function lottery() {
  const notes = [10, 100]
    .map((n) => {
      const quote = drawQuote(n);
      return quote.crosses
        ? `<small class="batchNote">${n} 连跨级 · ${priceBreakdown(quote)}${quote.cash ? " 灵力" : ""}</small>`
        : "";
    })
    .join("");
  const n = scene(),
    threshold = limits[n] ?? limits.at(-1) + 20 * (n - limits.length + 1);
  const goal =
    threshold <= bank.length
      ? `再独立答对 ${threshold - soloCount()} 道新题，送仙品券`
      : `已独立答对 ${soloCount()} 道新题`;
  return (
    spoils() +
    `<div class="tokens">
    <span>聚灵券 <b>${d.tickets}</b>　仙品券 <b>${d.gold}</b></span>
    <label><input type="checkbox" onchange="d.skip=this.checked;journey.classList.toggle('quiet',d.skip);save()" ${d.skip ? "checked" : ""}> 跳过动画</label>
    ${btn(goldUnlocked() ? "用仙品券 · 仙品及以上" : "仙品券 · 4 级可用", "draw(1,true)", "golden", d.gold && goldUnlocked() ? "" : "disabled")}
  </div>
  <small class="odds">${guaranteeText()}</small>
  <small class="ringKey">宝箱外环每满一圈多抽一次。金色内环显示破域进度。开启全力抽后点宝箱，可一次用完可抽次数。</small>
  ${probabilityPanel()}
  ${notes}
  <p class="missionText">${goal}。首题独立答对、首次独立通过每道编程题均送聚灵券。</p>`
  );
}
function workshop(i) {
  if (i === 2) return lottery();
  if (i === 3) return collection();
  if (i === 4) return wardrobe();
  if (i === 5) return "";
  const answers = soloCount();
  return (
    `<div class="harvest"><strong>灵力 ${d.cash}</strong><button class="pool" onclick="collect()"></button><small class="charge"></small></div>` +
    duelStats(d.rank) +
    `<small class="manual">道心耗尽即落败。我方先手，神识越强伤害越高，法障越高受伤越少。打坐每秒 +1 修为，修为提高三项基础属性。灵力只用于抽装备。</small>
    <h3>修炼升级</h3><p>已独立答对 ${answers} 道新题，达到题数即可领悟。</p>` +
    upgrades
      .map((t, j) => {
        const [name, effect] = t.split(" · ");
        return row(
          treasure([15, 1, 16, 18, 6, 7][j]) +
            `<div class="grow"><b>${name}</b>　${d.lv[j]} 级<small>每级${effect}</small></div>` +
            btn(
              answers >= cost(j) ? "领悟" : "需 " + cost(j) + " 题",
              `upgrade(${j})`,
              "soft",
              answers < cost(j) ? "disabled" : "",
            ),
          "line",
        );
      })
      .join("") +
    "<small>编程题首次独立通过奖励八倍灵力，重复答对收益为 15%，订正翻倍。连对 5、10、20 题触发暴击。</small>"
  );
}
