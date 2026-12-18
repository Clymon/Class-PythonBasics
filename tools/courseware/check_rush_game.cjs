// Standalone game audit with a temporary browser profile. No real progress is touched.
const { chromium } = require("playwright"),
  path = require("node:path"),
  fs = require("node:fs"),
  assert = require("node:assert/strict");
const dir =
  process.env.RUSH_SHOTS ||
  fs.mkdtempSync(path.join(require("node:os").tmpdir(), "rush-combat-"));

// Optional balance study. Run in the game's own JS context so that rewards,
// pity, equipment bonuses and tier prices are those of the published HTML.
function simulatePractice({ seed, mistakes, rounds }) {
  const random = Math.random,
    now = Date.now,
    original = d;
  let clock = now(),
    answered = 0,
    maxAt = null;
  try {
    Math.random = () =>
      (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
    Date.now = () => clock;
    d = defaults();
    d.mute = true;
    const order = shuffle(bank),
      progress = [];
    for (let lap = 0; lap < rounds; lap++) {
      const before = drawCount();
      for (const q of order) {
        if (mistakes && Math.random() < mistakes)
          award(q, false, false, session(), true);
        award(q, true, false, session(), true);
        answered++;
        clock += 60000;
        tick();
        const collectable = Math.floor(d.pool);
        d.pool -= collectable;
        d.cash += collectable;
        if (!lap) {
          for (let i = 0; i < d.lv.length; i++)
            while (answered >= cost(i)) d.lv[i]++;
        }
        if (canBreak()) d.rank++;
        while (true) {
          const gold = d.gold > 0 && goldUnlocked();
          if (gold) d.gold--;
          else {
            const quote = drawQuote(1);
            if (d.cash < quote.cash) break;
            d.tickets -= quote.tickets;
            d.cash -= quote.cash;
          }
          const { id } = drawOne(gold),
            slot = gearKind(id),
            old = wornAt(slot);
          if (old === undefined || relics[id][1] > relics[old][1])
            d.gear = d.gear.filter((i) => gearKind(i) !== slot).concat(id);
          if (machineLevel() === machineTiers.length - 1) maxAt ??= answered;
        }
      }
      progress.push(drawCount() - before);
    }
    return { maxAt, progress };
  } finally {
    d = original;
    Date.now = now;
    Math.random = random;
  }
}

(async () => {
  const b = await chromium.launch(
    process.env.CHROME_BIN
      ? { executablePath: process.env.CHROME_BIN }
      : { channel: "chrome" },
  );
  try {
    const p = await b.newPage({
      offline: true,
      viewport: { width: 1280, height: 720 },
    });
    const errors = [],
      ev = (fn, arg) => p.evaluate(fn, arg);
    const size = (width, height) => p.setViewportSize({ width, height });
    const shot = async (name) =>
      p.screenshot({ path: path.join(dir, name + ".png") });
    p.setDefaultTimeout(12000);
    p.on("pageerror", (e) => {
      console.error(e.stack);
      errors.push(e.message);
    });
    p.on("request", (r) => {
      if (/^http/.test(r.url())) errors.push(r.url());
    });
    await p.goto(
      require("node:url").pathToFileURL(
        path.resolve(
          __dirname,
          "../../courseware/working/Python期末爽刷_琉璃问道.html",
        ),
      ).href,
    );
    console.log(dir);
    if (process.argv.includes("--economy")) {
      const data = [];
      for (const mistakes of [0, 0.15]) {
        for (const seed of [1, 2, 3, 4, 5]) {
          const { maxAt, progress } = await ev(simulatePractice, {
            seed,
            mistakes,
            rounds: 6,
          });
          data.push({
            seed,
            mistakes,
            maxAt,
            drawsPerPass: progress.join(" / "),
          });
        }
      }
      console.table(data);
      assert.deepEqual(errors, []);
      return;
    }
    await ev(() => {
      d.mute = true;
      save();
    });
    await p.waitForTimeout(1100);
    assert(await ev(() => Number(d.xp) >= 1 && d.rank === 0 && !d.cash));
    await shot("打坐");
    await p.click("#strip .avatar");
    await p.waitForTimeout(320);
    await p.click(".looks button:nth-child(6)");
    await p.click(".phases button:nth-child(3)");
    assert(
      await ev(
        () =>
          !d.rank &&
          !d.look &&
          !$(".phases .recorded") &&
          $(".illustration strong").textContent.includes("梁祖") &&
          $(".annotation b").textContent.includes("万印归宗"),
      ),
    );
    await p.mouse.move(10, 10);
    await p.waitForTimeout(190);
    await shot("法相预览");
    await p.keyboard.press("Escape");
    await p.waitForTimeout(340);
    await p.click(".challenge");
    assert(
      await ev(
        () =>
          !clash.hidden &&
          !clash.matches("dialog") &&
          journey.contains(clash) &&
          !$("#upper").inert &&
          !battle.win &&
          !$("#clash .choice"),
      ),
    );
    await p.click(".skipFight");
    assert(
      await ev(
        () =>
          !d.rank &&
          !Object.keys(d.victories).length &&
          $("#result").textContent.includes("保留"),
      ),
    );
    await p.click("#clash .primary");
    await ev(() => {
      d = defaults();
      d.mute = true;
      render();
      choose(1);
    });
    assert(await ev(() => d.xp === 30 && d.rank === 0 && d.gold === 1));
    await ev(() => {
      d.rest -= 60000;
      save();
    });
    await p.reload();
    await p.waitForSelector(".challenge.ready");
    assert(await ev(() => d.xp >= 90 && d.rank === 0 && slot().res.ok));
    const before = await ev(() =>
      JSON.stringify([session(), d.records, d.cash, d.gold]),
    );
    await p.click(".challenge");
    // Advance to the first invocation synchronously to capture the short effect
    // even when timer scheduling is throttled by other browser windows.
    await ev(() => {
      clearTimeout(beatTimer);
      beat(1);
      clearTimeout(beatTimer);
      if ($(".arena").dataset.action !== "edict") throw Error("神通演出");
      for (const a of $(".arena").getAnimations({ subtree: true })) {
        a.pause();
        a.currentTime = 364;
      }
    });
    assert(
      await ev(
        () =>
          $(".edict text").textContent === artAt(0)[1] &&
          $(".duelHero .avatar .likeness") &&
          $(".duelHero .avatar").offsetWidth > 0 &&
          !$(".duelHero").getAnimations({ subtree: true }).length &&
          $(".domain .beast") &&
          $(".foe span").textContent.includes("血月羊驼") &&
          $(".foeCode").textContent === "Llama" &&
          $("#result").textContent === artAt(0)[2],
      ),
    );
    await shot("神谕");
    await ev(() => {
      for (const a of $(".arena").getAnimations({ subtree: true })) a.play();
      beat(2);
    });
    await p.waitForSelector('[data-action="won"]');
    await shot("突破");
    assert(
      await ev(
        () =>
          d.rank === 1 &&
          shownLook() === 0 &&
          $(".identity b").textContent === "小难梁" &&
          $(".identity em").textContent === "二重" &&
          d.imprints[0].counts[current().z] === 1 &&
          d.victories[0] === 1,
      ),
    );
    await p.click("#clash .primary");
    assert.equal(
      await ev(() => JSON.stringify([session(), d.records, d.cash, d.gold])),
      before,
    );
    await p.reload();
    assert(
      await ev(
        () => d.rank === 1 && slot().res.ok && !battle && d.victories[0] === 1,
      ),
    );
    await p.click(".schools");
    await p.waitForTimeout(270);
    await shot("功法");
    assert.equal(await p.locator(".skillLine").count(), 8);
    await p.keyboard.press("Escape");
    await ev(() => {
      const check = (x, m) => {
        if (!x) throw Error(m);
      };
      for (let i = 0; i < 8; i++) {
        chapter(i);
        const s = session(),
          n = s.ids.length;
        const last = s.ids.at(-1);
        s.i = n - 1;
        slot().text = "T";
        move(1);
        check(
          s.offset + s.i === n &&
            current().id !== last &&
            current().z === i &&
            !dlg.open,
          "换题 " + i,
        );
        move(-1);
        check(slot().text === "T" && current().id === last, "回看");
        move(1);
        s.i = s.ids.length - 1;
        move(1);
        check(s.offset + s.i === 2 * n && s.ids.length === n + 24, "循环 " + i);
      }
      d = defaults();
      d.mute = true;
      d.inv = { 13: 1 };
      equip(13);
      check(!d.rank && shownLook() === 3, "换装");
      const legacy = defaults();
      delete legacy.rank;
      delete legacy.rest;
      legacy.xp = 7000;
      check(validate(legacy).rank === 5, "旧存档");
      d = defaults();
      d.mute = true;
      d.xp = 90;
      start("program", "编程实修", ids(P));
    });
    for (const [w, h] of [
      [1280, 720],
      [1024, 768],
    ]) {
      await size(w, h);
      await ev(() => assist("blank"));
      await shot("编程填空-" + w);
      assert(
        await ev(() => {
          const bounds = (q) => $(q).getBoundingClientRect();
          return (
            $("#code").value.includes("____") &&
            bounds("#diag").bottom <= bounds("#reader").bottom + 1 &&
            bounds("#reader").bottom <= bounds("footer").top &&
            bounds("#desk").right <= bounds("#journey").left &&
            $("#reader").scrollWidth <= $("#reader").clientWidth + 1
          );
        }),
      );
      await ev(() => retry());
    }
    await p.fill("#code", "print(123)");
    await p.emulateMedia({ reducedMotion: "reduce" });
    await p.click(".challenge");
    await p.click("#clash .primary");
    assert(
      await ev(
        () =>
          d.rank === 1 &&
          $("#code").value === "print(123)" &&
          slot().text === "print(123)",
      ),
    );
    await ev(() => {
      if (new Set(disciplines.flatMap((line) => line[3])).size !== 48)
        throw Error("八门六境神通");
      d.gear = [5, 17, 16];
      d.inv = { 5: 1, 17: 1, 16: 1 };
      d.flow = [0, 1, 2, 3, 4, 5, 6, 7];
      if (
        families.length !== 7 ||
        bestiary.length !== 42 ||
        bestiary
          .filter((m) => m.card)
          .map((m) => m.card)
          .join() !== "V100,A100,H100,H200,B200,B300"
      )
        throw Error("七族六形");
      for (const values of [
        bestiary.map((m) => m.name),
        bestiary.map((m) => m.spell),
        bestiary.map((m) => m.sheet + "-" + m.sprite),
        bestiary.map((m) => m.stats.join()),
      ])
        if (new Set(values).size !== 42)
          throw Error("图、属性、神通或名字重复");
      const wins = {};
      for (let pass = 0; pass < 5; pass++) {
        const ids = new Set();
        for (let pos = 0; pos < 42; pos++) {
          const r = pass * 42 + pos,
            m = modelAt(r),
            grade = variantIndex(r);
          if (ids.has(m.id) || (r > 0 && m.family === modelAt(r - 1).family))
            throw Error("出场重复 " + r);
          ids.add(m.id);
          if (
            m.stats.some(
              (n, j) =>
                foePercents(m, grade)[j] !==
                Math.round((n * (100 + variants[grade][2])) / 100),
            )
          )
            throw Error("属性倍率");
          recordFoe(wins, m, grade);
        }
      }
      if (
        Object.keys(wins).length !== 42 ||
        Object.values(wins).some((mask) => mask !== 31)
      )
        throw Error("210种难度组合");
      if (modelAt(2).card !== "A100" || modelAt(7).name !== "矩阵羊驼")
        throw Error("早期变体");
      const oldArchive = defaults();
      delete oldArchive.victories;
      oldArchive.rank = 36;
      oldArchive.xp = String(gate(36));
      const recovered = validate(oldArchive).victories;
      if (
        Object.keys(recovered).join() !== "0,6,12,18,24,30" ||
        Object.values(recovered).some((n) => n !== 31)
      )
        throw Error("旧档只补原六兽");
      const invalid = defaults();
      invalid.victories = { 42: 1 };
      let caught = false;
      try {
        validate(invalid);
      } catch {
        caught = true;
      }
      if (!caught) throw Error("非法印记");
      for (let r = 1; r <= 72; r++) {
        if (gate(r + 1) !== gate(r) * 2n) throw Error("指数");
        d.xp = String((gate(r + 1) * 6n) / 5n);
        d.rest = Date.now();
        beginDuel();
        settleBattle();
        if (d.rank !== r + 1 || !battle.complete || !battle.win)
          throw Error("突破 " + r);
        if (
          shownLook() !== 2 ||
          d.gear.join(",") !== "5,17,16" ||
          +$("#strip .avatar").dataset.form !==
            Math.min(5, Math.floor((r + 1) / 3)) ||
          document.querySelectorAll(".traceMarks .lit").length !==
            Math.min(2, r + 1 - 3 * formIndex(r + 1)) + 1 ||
          !$("#clash .foe").textContent.includes(modelAt(r).name) ||
          $(".foeCode").textContent !== modelAt(r).code ||
          +$(".domain .beast").dataset.foe !== modelAt(r).id ||
          !$(".domain .counterSeal path") ||
          !(d.victories[modelAt(r).id] & (1 << variantIndex(r))) ||
          $(".ascension text").textContent !== artAt(r + 1)[1] ||
          !$(".arena .avatar") ||
          +$(".arena .avatar").dataset.form !== formIndex(r + 1) ||
          +$(".arena .avatar").dataset.suit !== shownLook() ||
          !$(".duelHero .held [data-relic='16']") ||
          !$("#result").textContent.includes(realmName(r + 1))
        )
          throw Error("境界/法印 " + r);
        leaveDuel();
      }
      if (Object.keys(d.victories).length !== 42) throw Error("实战降伏记录");
      if (Object.keys(d.imprints).length !== 18) throw Error("十八个真实留影");
      validate(JSON.parse(JSON.stringify(d)));
      const old = BigInt(d.xp);
      accrue(d.rest + 63000);
      if (BigInt(d.xp) - old !== 63n) throw Error("高境界打坐");
      if (practiceGain(10) < gate(d.rank + 1) / 20n) throw Error("高境界练习");
      toggle("noRain");
      move(1);
      if (!rain.hidden || turn) throw Error("禁用雨");
      toggle("noRain");
      start("high", "高频必刷", high);
      d.inv[13] = 1;
      d.cash = 99999;
      d.gold = 3;
      d.combo = 12;
      render();
    });
    await p.emulateMedia({ reducedMotion: "no-preference" });
    for (const [w, h] of [
      [1280, 720],
      [1024, 768],
      [390, 844],
      [375, 667],
      [320, 568],
    ]) {
      await size(w, h);
      await p.waitForTimeout(150);
      await ev(() => {
        const zone = journey.getBoundingClientRect();
        const controls = journey.querySelectorAll(
          ".sigil,.kitLink,.challenge,.xp,.tenfold,.hundredfold,.unseal,.fullPower,.wallet,#dockbar",
        );
        const boxes = [];
        for (const el of controls) {
          const box = el.getBoundingClientRect();
          if (
            box.width < 1 ||
            box.height < 1 ||
            box.left < zone.left - 1 ||
            box.right > zone.right + 1 ||
            box.top < zone.top - 1 ||
            box.bottom > zone.bottom + 1
          )
            throw Error("修行区边界 " + (el.id || el.className));
          for (const other of boxes)
            if (
              Math.min(other.right, box.right) >
                Math.max(other.left, box.left) + 1 &&
              Math.min(other.bottom, box.bottom) >
                Math.max(other.top, box.top) + 1
            )
              throw Error("修行控件重叠 " + (el.id || el.className));
          boxes.push(box);
        }
        if (
          controls.length !== 14 ||
          $("#strip .rank .xp") ||
          !$("#vault .xp b").textContent
        )
          throw Error("人物或修为位置");
      });
      if (w === 1280 || w === 390 || w === 1024) await shot("高境界-" + w);
      await ev(() => curtain(true, 4));
      await p.waitForTimeout(330);
      if (w === 1280 || w === 390 || w === 1024 || w === 320)
        await shot("法相-" + w);
      await ev(() => {
        for (let i = 0; i < 6; i++) {
          document.querySelectorAll(".looks button")[i].click();
          for (let j = 0; j < 3; j++) {
            document.querySelectorAll(".phases button")[j].click();
            if (
              +$(".portrait .avatar").dataset.form !== i ||
              +$(".portrait .avatar").dataset.suit !== (i + j === 0 ? 0 : 2) ||
              !$(".illustration strong").textContent.includes(forms[i].name) ||
              $(".palette").children.length !== 8 ||
              d.rank !== 73 ||
              shownLook() !== 2
            )
              throw Error("三境预览");
          }
        }
      });
      const issues = await ev(() => {
        const issues = [];
        work.scrollTop = work.scrollHeight;
        if (
          $(".palette").getBoundingClientRect().bottom >
          $(".work").getBoundingClientRect().bottom + 1
        )
          issues.push(["功法配比不可达"]);
        work.scrollTop = 0;
        for (const q of [
          "#strip",
          ".rank",
          ".xp",
          ".badges",
          ".identity",
          "header",
          "#inside",
          ".altar",
          ".harvest",
          ".work",
          ".looks",
          ".phases",
          ".palette",
          ".loadout",
          ".illustration",
          ".annotation",
          ".codexHead",
          ".challenge",
          ".meditation",
          "#dockbar",
          ".kindMenu",
          "#dock",
          "footer",
        ]) {
          for (const el of document.querySelectorAll(q)) {
            const rect = el.getBoundingClientRect();
            if (
              el.scrollWidth > el.clientWidth + 2 ||
              rect.right > innerWidth + 1 ||
              rect.left < -0.5
            )
              issues.push([
                q,
                el.clientWidth,
                el.scrollWidth,
                rect.x,
                rect.right,
              ]);
          }
        }
        return issues;
      });
      await p.click("#tab5");
      const inspectFoes = await ev(() => {
        const errors = [],
          before = JSON.stringify([d.rank, d.victories, d.cash, d.gear]);
        if (
          [...document.querySelectorAll(".foeProgress b")]
            .map((b) => b.textContent)
            .join() !== "42,73"
        )
          errors.push("降伏与印记独立计数");
        if (+$(".fullBeast .beast").dataset.foe !== modelAt(d.rank).id)
          errors.push("当前对手");
        for (let f = 0; f < 7; f++) {
          $(".familyList").children[f].click();
          for (let j = 0; j < 6; j++) {
            $(".foeGrid").children[j].click();
            const m = bestiary[f * 6 + j];
            if (
              $(".foeBio h2").textContent !== m.name ||
              !$(".foeBio b").textContent.includes(m.spell) ||
              +$(".fullBeast .beast").dataset.foe !== m.id ||
              !$(".foeGrid").children[j].querySelector(".foeWon")
            )
              errors.push("预览 " + m.name);
          }
          const grade = f % 5;
          $(".tierStrip").children[grade].click();
          if (+$(".fullBeast .beast").dataset.variant !== grade)
            errors.push("预览难度");
          for (const sel of [
            "#dockbar",
            ".familyList",
            ".codexHeading",
            ".foeGrid",
            ".foeBio",
            ".beastPortrait",
            ".tierStrip",
            ".profileStats",
            ".codexHelp",
          ]) {
            const el = $(sel),
              rect = el.getBoundingClientRect();
            if (
              el.scrollWidth > el.clientWidth + 2 ||
              rect.right > innerWidth + 1 ||
              rect.left < 0 ||
              (sel !== "#dockbar" &&
                (rect.top < work.getBoundingClientRect().top - 1 ||
                  rect.bottom >
                    work.getBoundingClientRect().top + work.scrollHeight + 1))
            )
              errors.push([sel, rect.bottom, el.clientWidth, el.scrollWidth]);
          }
        }
        $(".backToFoe").click();
        if (
          +$(".fullBeast .beast").dataset.foe !== modelAt(d.rank).id ||
          before !== JSON.stringify([d.rank, d.victories, d.cash, d.gear])
        )
          errors.push("图鉴影响实战");
        return errors;
      });
      issues.push(...inspectFoes);
      console.log(w, JSON.stringify(issues));
      if (issues.length) errors.push(w + " " + JSON.stringify(issues));
      await p.keyboard.press("Escape");
      await p.waitForTimeout(320);
    }
    await size(1280, 720);
    // Switching modes mid-duel must settle at most once, never over a new save.
    await ev(() => {
      d = defaults();
      d.xp = 200;
      d.mute = true;
      render();
      beginDuel();
      toggle("pure");
      if (d.rank !== 1 || battle || !clash.hidden || !d.pure)
        throw Error("纯净模式结算");
      toggle("pure");
      settleBattle();
      if (d.rank !== 1 || battle || !$(".challenge").offsetWidth)
        throw Error("重返修行");
    });
    // One lap per affordable position. Orders settle at each actual tier.
    await ev(() => {
      d = defaults();
      d.mute = true;
      for (const amount of [0, 25, 100, 150, 200, 1999, 2000, 2179, 2180]) {
        d.cash = amount;
        stage();
        const max = drawQuote(Infinity, d.cash);
        if (
          Number($(".unseal").dataset.available) !== max.pulls ||
          Math.abs(
            parseFloat($(".moneyArc").getAttribute("stroke-dasharray")) -
              ((amount - max.cash) * 100) / (amount < 2000 ? 100 : 180),
          ) > 0.001 ||
          $(".moneyArc").getAttribute("stroke") !==
            lapColors[max.pulls % lapColors.length] ||
          $("#strip .xp") ||
          !$(".strongbox .powerArc")
        )
          throw Error("宝箱环进度 " + amount);
      }
      d.cash = 20000;
      d.gold = 2;
      d.xp = 89;
      d.rest = Date.now();
      stage();
    });
    await p.click(".hundredfold");
    assert(
      await ev(
        () =>
          drawCount() === 100 &&
          d.cash === 0 &&
          d.gold === 2 &&
          loot.length === 100 &&
          loot.filter((x) => x.level === 0).length === 20 &&
          loot.filter((x) => x.level === 1).length === 50 &&
          loot.filter((x) => x.level === 2).length === 30 &&
          d.xp >= 89 &&
          $(".levelRise svg") &&
          [...document.querySelectorAll("#loot .prize")].reduce(
            (s, x) => s + Number(x.dataset.qty),
            0,
          ) === 100,
      ),
    );
    await p.click("#handle");
    await ev(() => {
      d.inv = { 0: 65 };
      d.cash = 29339;
      d.tickets = 2;
      stage();
    });
    await p.click(".fullPower");
    assert(
      await ev(
        () =>
          fullPower &&
          d.cash === 29339 &&
          d.tickets === 2 &&
          $(".unseal").dataset.available === "100",
      ),
    );
    await p.click(".closedLid");
    assert(
      await ev(
        () =>
          drawCount() === 165 &&
          d.cash === 299 &&
          !d.tickets &&
          d.gold === 2 &&
          loot.length === 100 &&
          !+$(".unseal").dataset.available,
      ),
    );
    await p.click("#handle");
    await ev(() => {
      d = defaults();
      d.mute = true;
      d.cash = 1569600 + 3 * 1400 + 131;
      stage();
    });
    await p.click(".unseal");
    assert(
      await ev(
        () =>
          drawCount() === 2003 &&
          loot.length === 2003 &&
          machineLevel() === 6 &&
          d.cash === 131 &&
          $(".levelRise").textContent.includes("Lv.7"),
      ),
    );
    await p.click(".fullPower");
    await p.click("#handle");
    await ev(() => {
      d = defaults();
      d.mute = true;
      d.tickets = 2;
      stage();
    });
    await p.click(".unseal");
    assert(
      await ev(
        () =>
          !fullPower &&
          loot.length === 1 &&
          d.tickets === 1 &&
          !d.cash &&
          !$(".levelRise"),
      ),
    );
    await p.click("#handle");
    // Exercise the independent sources of appearance, including archive
    // persistence and the exact grade distribution used by multi-draws.
    await ev(() => {
      const check = (condition, text) => {
        if (!condition) throw Error(text);
      };
      check(
        forms.map((x) => x.name).join("/") ===
          "小难梁/牢梁/梁子/梁圣/梁神/梁祖",
        "六境名称",
      );
      const legacy = defaults();
      legacy.gear = [2, 13, 17];
      legacy.inv = { 2: 2, 13: 4, 17: 1 };
      legacy.look = 5;
      delete legacy.flow;
      delete legacy.imprints;
      const migrated = validate(JSON.parse(JSON.stringify(legacy)));
      check(
        migrated.gear.join(",") === "13,17" &&
          migrated.inv[2] === 2 &&
          !("look" in migrated),
        "旧装备保留",
      );
      const old = defaults();
      old.imprints = { 1: { gear: [], counts: [], priority: [] } };
      let rejected = false;
      try {
        validate(old);
      } catch {
        rejected = true;
      }
      check(rejected, "无效留影");
      check(
        relics.length === 60 &&
          sets.length === 12 &&
          new Set(sets.flatMap((s) => s.pieces)).size === 60,
        "12套60件",
      );
      for (let k = 0; k < 5; k++)
        check(
          new Set(relics.filter((_, i) => gearKind(i) === k).map((a) => a[1]))
            .size === 7,
          "五位置齐七品 " + k,
        );
      for (let level = 0; level < 7; level++) {
        for (let rank = 0; rank < 19; rank++) {
          const weights = baseWeights(rank, level);
          check(
            weights.reduce((a, b) => a + b, 0) === 1000 &&
              weights.every(
                (n, g) => n >= 0 && !!n === !!machineTiers[level].weights[g],
              ),
            "公开分布",
          );
          if (rank < 17)
            check(
              weights[boostedGrade(level)] + 4 ===
                baseWeights(rank + 1, level)[boostedGrade(level)],
              "逐重提升",
            );
          if (level > 0) {
            const prev = baseWeights(rank, level - 1);
            let delta = 0;
            for (let g = 0; g < 7; g++) {
              delta += weights[g] - prev[g];
              check(delta <= 0, "升级向高品移动");
            }
          }
          for (const floor of [0, 2, 5]) {
            if (floor === 5 && level < 3) continue;
            const rates = drawRates(rank, floor, level),
              actual = Array(7).fill(0);
            for (let j = 0; j < 1000; j++)
              actual[pickGrade(rates, (j + 0.5) / 1000)]++;
            check(
              rates.every(
                (n, g) =>
                  Math.round(n * 1000) === actual[g] &&
                  (!n || (g >= floor && weights[g] > 0)),
              ) &&
                rates[6] <= 0.03 &&
                rates[6] === weights[6] / 1000,
              "实际概率与锁定 " + level + " " + rank + " " + floor,
            );
          }
        }
      }
      check(
        baseWeights(0, 0).join() === "580,320,100,0,0,0,0" &&
          baseWeights(99, 6).join() === "0,0,0,282,370,318,30",
        "首尾概率",
      );
      d = defaults();
      d.mute = true;
      d.gold = 1;
      draw(1, true);
      check(d.gold === 1 && !drawCount() && !drawOne(true), "未解锁保留券");
      const random = Math.random;
      try {
        Math.random = () => 0;
        const prices = [100, 180, 300, 480, 720, 1000, 1400];
        const thresholds = [0, 20, 70, 180, 450, 1000, 2000];
        check(drawQuote(2000).cash === 1569600, "无券累计满级消耗");
        const bigGuarantees = { 60: 3, 100: 4, 140: 4, 180: 4, 220: 5 };
        for (let i = 1; i <= 220; i++) {
          const expected = bigGuarantees[i] ?? (i % 10 === 0 ? 2 : 0);
          check(
            relics[drawOne().id][1] === expected,
            "按已开放品级保底，第" + i + "抽",
          );
        }
        check(!d.small && !d.big, "仙品保底重置");
        draw(1, true);
        check(
          relics[loot[0].id][1] === 5 &&
            drawCount() === 221 &&
            !d.gold &&
            !d.cash,
          "仙品券计数且不扣灵力",
        );
        for (let level = 1; level < thresholds.length; level++) {
          for (let before = 1; before <= 10; before++) {
            for (const coupons of [0, 2, 7, 10]) {
              d = defaults();
              d.inv = { 0: thresholds[level] - before };
              d.tickets = coupons;
              const amount =
                Math.max(0, before - coupons) * prices[level - 1] +
                (10 - Math.max(before, coupons)) * prices[level];
              const q = drawQuote(10);
              const crosses = before < 10;
              check(
                q.cash === amount &&
                  q.tickets === coupons &&
                  q.crosses === crosses &&
                  drawQuote(Infinity, amount).pulls === 10 &&
                  (!amount || drawQuote(Infinity, amount - 1).pulls === 9),
                "十连逐抽计价与可抽次数 " + [level, before, coupons],
              );
            }
          }
        }
        d = defaults();
        d.mute = true;
        d.inv = { 0: 65 };
        d.tickets = 2;
        d.cash = 2039;
        d.small = 3;
        d.big = 17;
        draw(10);
        check(
          drawCount() === 65 &&
            d.cash === 2039 &&
            d.tickets === 2 &&
            d.small === 3 &&
            d.big === 17,
          "差一灵力不扣款、不扣券、不改保底",
        );
        d.cash = 2040;
        draw(10);
        check(
          loot.map((x) => x.level).join() === "1,1,1,1,1,2,2,2,2,2" &&
            drawCount() === 75 &&
            !d.cash &&
            !d.tickets,
          "十连先用券，跨级实时计费和升级",
        );
        d = validate(JSON.parse(JSON.stringify(d)));
        check(drawCount() === 75 && machineLevel() === 2, "新版读档不提前升级");
        const prior = defaults();
        delete prior.machineFloor;
        prior.inv = { 0: 100 };
        prior.cash = 1500;
        d = validate(prior);
        check(
          drawCount() === 100 &&
            machineLevel() === 6 &&
            d.cash === 1500 &&
            drawQuote(1).cash === 1400,
          "旧版保留等级、实抽次数和灵力",
        );
        d = defaults();
        d.mute = true;
        d.inv = { 0: 2000 };
        Math.random = () => 0.96999;
        check(relics[drawOne().id][1] === 5, "圣品下界前");
        Math.random = () => 0.97;
        check(relics[drawOne(true).id][1] === 6, "最高3%");
        Math.random = () => 0;
        check(relics[drawOne().id][1] === 3, "退池");
        const saveDrawCount = drawCount();
        for (const q of bank.slice(0, 5)) d.records[q.id] = { solo: true };
        reclaim(2);
        reclaim(1);
        check(
          d.inv[2] === 1 && !d.inv[1] && drawCount() === saveDrawCount,
          "补领独立计数",
        );
      } finally {
        Math.random = random;
      }
      d = defaults();
      d.mute = true;
      d.xp = 65;
      check(!canBreak(), "无装备战败");
      d.cash = 9999999;
      check(!canBreak(), "灵力不参战");
      d.inv = Object.fromEntries(relics.map((_, i) => [i, 1]));
      for (const s of sets) {
        for (let k = 1; k <= 5; k++) {
          const b = setBenefits(s.pieces.slice(0, k)),
            prev = setBenefits(s.pieces.slice(0, k - 1));
          check(
            b.some((v, i) => v > prev[i]) === [2, 3, 5].includes(k),
            "套装触发 " + k,
          );
        }
      }
      const mixed = [
        ...sets[1].pieces.slice(0, 2),
        ...sets[2].pieces.slice(2, 4),
      ];
      check(setBenefits(mixed).filter((n) => n > 0).length === 2, "跨套");
      equipSet(11);
      check(d.gear.length === 5 && canBreak(), "同修为换装可胜");
      const outfitted = forecast(),
        hp = outfitted.remaining(outfitted.rounds);
      check(hp[0] > 0n && hp[1] === 0n, "道心结算");
      check(
        new Set(Array.from({ length: 42 }, (_, i) => modelAt(i).id)).size ===
          42,
        "四十二种形态",
      );
      check(
        divineHit(100n, 50n) > divineHit(100n, 80n) &&
          divineHit(100n, 50n) < divineHit(110n, 50n),
        "减伤和增伤",
      );
      openSlot(-1);
      for (let i = 0; i < 12; i++) {
        showRelic(sets[i].pieces[0]);
        previewSet(true);
        check(
          +$(".altar .avatar").dataset.suit === shownLook(sets[i].pieces) &&
            d.gear.join() === sets[11].pieces.join(),
          "试穿不改存档",
        );
      }
      previewSet(false);
      curtain(false);
      loot = [];
      selectedRelic = null;
      d = defaults();
      d.mute = true;
      const s = session(),
        a = bank.find((q) => q.z === 2 && q.kind),
        b = bank.find((q) => q.z === 4 && q.kind);
      award(a, false, false, s, true);
      award(a, true, true, s, true);
      check(!d.flow.length, "错误或辅助不入光环");
      for (let i = 0; i < 24; i++) award(a, true, false, s, true);
      for (let i = 0; i < 16; i++) award(b, true, false, s, true);
      check(
        practiceProfile().main === 2 && practiceProfile().counts[4] === 16,
        "24:16",
      );
      render();
      const band = $('#strip [data-zone="2"] circle');
      check(
        Math.abs(parseFloat(band.getAttribute("stroke-dasharray")) - 67.2) <
          0.01,
        "弧长",
      );
      for (let i = 0; i < 4; i++) award(b, true, false, s, true);
      check(
        d.flow.length === 40 &&
          practiceProfile().main === 4 &&
          practiceProfile().counts[2] === 20,
        "最近40和同分",
      );
      d = defaults();
      d.mute = true;
      d.xp = 71000;
      d.rank = 9;
      d.cash = 1800;
      d.gold = 2;
      d.inv = Object.fromEntries(relics.map((_, i) => [i, 1]));
      d.flow = [...Array(24).fill(2), ...Array(16).fill(4)];
      render();
      const field = $("#strip .field").outerHTML;
      equip(5);
      equip(17);
      equip(16);
      check(
        d.gear.join(",") === "5,17,16" &&
          $("#strip .wornJewel [data-relic='17']") &&
          $("#strip .held [data-relic='16']"),
        "服装佩饰法器",
      );
      equip(13);
      check(
        d.gear.length === 3 &&
          shownLook() === 3 &&
          d.inv[5] === 1 &&
          formIndex(d.rank) === 3 &&
          $("#strip .field").outerHTML === field,
        "换衣独立",
      );
      equip(13);
      check(shownLook() === 0 && d.gear.length === 2, "卸下还原");
      equip(5);
      save();
    });
    await p.reload();
    assert(
      await ev(
        () =>
          d.rank === 9 &&
          d.flow.length === 40 &&
          shownLook() === 2 &&
          $("#strip .avatar").dataset.form === "3",
      ),
    );
    await p.waitForTimeout(330);
    await shot("梁圣打坐");
    await p.click("#strip .avatar");
    await p.waitForTimeout(350);
    await shot("梁圣图鉴");
    await p.click(".looks button:first-child");
    assert(
      await ev(
        () =>
          $(".portrait .avatar").dataset.suit === "2" &&
          $(".portrait .avatar").dataset.form === "0" &&
          d.rank === 9 &&
          $(".dominant b").textContent === "60%",
      ),
    );
    await p.keyboard.press("Escape");
    await p.waitForTimeout(310);
    await p.emulateMedia({ reducedMotion: "reduce" });
    await p.click(".challenge");
    await p.click("#clash .primary");
    assert(
      await ev(
        () =>
          d.rank === 10 && d.imprints[9].counts[2] === 24 && shownLook() === 2,
      ),
    );
    await ev(() => {
      const face = $("#strip .likeness").outerHTML,
        field = $("#strip .field").outerHTML;
      d.flow = Array(40).fill(1);
      equip(19);
      equip(0);
      equip(14);
      if (
        $("#strip .likeness").outerHTML !== face ||
        $("#strip .field").outerHTML === field
      )
        throw Error("同一境界两种搭配");
      save();
    });
    await p.reload();
    await p.click("#strip .avatar");
    await p.click(".phases .recorded");
    assert(
      await ev(
        () =>
          $(".portrait .avatar").dataset.suit === "2" &&
          $(".dominant b").textContent === "60%" &&
          $(".portrait .held [data-relic='16']") &&
          shownLook() === 4 &&
          d.rank === 10,
      ),
    );
    await p.mouse.move(14, 12);
    await shot("一重留影");
    await p.click(".loadout button");
    assert(
      await ev(
        () =>
          $(".portrait .avatar").dataset.suit === "4" &&
          $(".dominant b").textContent === "100%" &&
          $(".portrait .held [data-relic='14']"),
      ),
    );
    await shot("二重穿戴");
    await p.click("#tab2");
    await p.click(".probability summary");
    assert.equal(await p.locator(".probability tbody tr").count(), 7);
    await shot("抽取概率");
    await ev(() => {
      d.rank = 10;
      d.xp = 79000;
      d.inv = Object.fromEntries(relics.map((_, i) => [i, i % 2 ? 2 : 3]));
      d.inv[0] += 1850;
      d.gear = sets[2].pieces.slice();
      d.flow = [...Array(24).fill(2), ...Array(16).fill(4)];
      selectedRelic = 5;
      render();
      curtain(true, 3);
    });
    for (const [w, h] of [
      [1280, 720],
      [1024, 768],
      [390, 844],
      [320, 568],
    ]) {
      await size(w, h);
      await ev(() => {
        loot = [];
        render();
        switchTab(3);
      });
      await shot("套装-" + w);
      const errors = await ev(() => {
        const errors = [];
        const bounds = (q) => $(q).getBoundingClientRect();
        const inspect = (...names) => {
          for (const name of names) {
            const els = document.querySelectorAll(name);
            for (const el of els) {
              if (
                el.offsetWidth &&
                (el.scrollWidth > el.clientWidth + 2 ||
                  el.getBoundingClientRect().right > innerWidth + 1)
              )
                errors.push([name, el.clientWidth, el.scrollWidth]);
            }
          }
        };
        if (
          bounds(".catalog .item").top < bounds(".detail").bottom - 1 ||
          bounds(".catalog .item").bottom >
            bounds("#inside").top + work.scrollHeight + 1 ||
          bounds(".setBlock").top < bounds(".pieceInfo").bottom - 1
        )
          errors.push("装备纵向重叠");
        inspect(
          "#inside",
          ".altar",
          ".work",
          ".gearStats",
          ".statRow",
          ".loadoutMenu",
          ".pieceInfo",
          ".perks",
          ".setTitle",
          ".catalog",
          ".catalog .item",
          ".sigil",
        );
        for (let slot = 0; slot < 5; slot++) {
          filterGear(slot);
          if ($(".catalog").children.length !== 12) errors.push("槽位过滤");
        }
        filterGear(-1);
        switchTab(2);
        // The final price jump produces the longest two-tier bill on mobile.
        const { tickets, cash } = d;
        d.inv[0] -= 5;
        d.tickets = 2;
        d.cash = 9999;
        stage();
        const ten = () => $(".tenfold");
        const before = JSON.stringify([
          d.inv,
          d.cash,
          d.tickets,
          d.big,
          d.small,
        ]);
        ten().click();
        if (
          ten().classList.contains("claim") ||
          before !== JSON.stringify([d.inv, d.cash, d.tickets, d.big, d.small])
        )
          errors.push("差一灵力时十连仍可用");
        d.cash++;
        stage();
        inspect(
          ".machineHead",
          ".batchNote",
          ".wallet",
          ".priceTag b",
          ".draws small",
        );
        if (
          !ten().classList.contains("claim") ||
          !ten().textContent.includes("10000 灵力") ||
          !$(".batchNote")?.textContent.includes("3 × 1000 ＋ 5 × 1400") ||
          bounds(".draws").bottom > bounds("#inside").top + 1
        )
          errors.push("跨级价格与按钮布局");
        d.inv[0] += 5;
        d.tickets = tickets;
        d.cash = cash;
        stage();
        inspect(
          ".tokens",
          ".machine",
          ".distribution",
          ".odds",
          ".priceTag small",
        );
        if (bounds(".draws").bottom > bounds("#inside").top + 1)
          errors.push("抽取按钮");
        $(".probability").open = true;
        inspect(".probability", ".probability table");
        if (
          $(".distribution b:last-child") === null ||
          $(".distribution span:last-child b").textContent !== "3%"
        )
          errors.push("概率");
        return errors;
      });
      assert.deepEqual(
        errors,
        [],
        "装备和概率 " + w + " " + JSON.stringify(errors),
      );
      if (w === 1024) await shot("七级概率");
    }
    await size(1280, 720);
    await p.click("#handle");
    await p.emulateMedia({ reducedMotion: "no-preference" });
    await ev(() => {
      d = defaults();
      d.mute = true;
      d.cash = 3000;
      d.gold = 1;
      d.inv = { 2: 1, 5: 1, 13: 1, 17: 1, 23: 1 };
      d.gear = [13, 17];
      render();
      curtain(true, 3);
    });
    await p.waitForTimeout(370);
    await shot("装备库");
    await ev(() => curtain(false));
    await p.waitForTimeout(300);
    await size(390, 844);
    await ev(() => {
      d = defaults();
      d.mute = true;
      d.xp = 210;
      render();
    });
    await p.click(".challenge");
    await p.waitForTimeout(250);
    await shot("手机交战");
    await p.click(".skipFight");
    await p.click(".fightControls .soft");
    await p.click(".skipFight");
    await p.click("#clash .primary");
    assert(await ev(() => d.rank === 2 && !canBreak()));
    assert.deepEqual(errors, []);
    console.log(
      "六境留影、混修光环、五件套、跨套混搭、属性斗法、七级机台计价、单抽/十连/百连、全力抽、换色与升级箭头、跨级用券、旧档继承、概率与保底、挂机、七族42形、210种难度组合、实战、73次突破、八门续题和编程草稿 OK",
    );
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
