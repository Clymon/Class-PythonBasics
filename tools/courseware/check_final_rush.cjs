// Run with Playwright installed. Set CHROME_BIN for a local headless shell.
const { chromium } = require("playwright");
const path = require("node:path"),
  fs = require("node:fs");
const dir = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "rush-"));
console.log("Screenshots", dir);
(async () => {
  const b = await chromium.launch(
    process.env.CHROME_BIN
      ? {
          executablePath: process.env.CHROME_BIN,
          args: process.env.RUSH_SINGLE_PROCESS
            ? ["--single-process", "--disable-gpu", "--no-zygote"]
            : [],
        }
      : { channel: "chrome" },
  );
  try {
    const errors = [];
    let p = await b.newPage({ offline: true }),
      ev = (f, a) => p.evaluate(f, a),
      shot = async (n) => {
        await p.waitForTimeout(300);
        await p.screenshot({ path: path.join(dir, String(n)) + ".png" });
      },
      size = (width, height) => p.setViewportSize({ width, height });
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("console", (m) => {
      if (m.type() === "error") console.log(m.text().slice(0, 230));
    });
    p.on("request", (r) => {
      if (/^http/.test(r.url())) errors.push(r.url());
    });
    await p.goto(
      require("url").pathToFileURL(
        path.resolve(__dirname, "../..") +
          "/courseware/working/Python期末爽刷_琉璃问道.html",
      ).href,
    );
    await shot("home");
    await size(1440, 900);

    await ev(() => {
      const fragment = document.createElement("div");
      for (const expr of [
        "print(input())",
        "range(1, 5)",
        "'{:.2f}'.format(3.14159)",
        "0.1 + 0.2 == 0.3",
        "//",
        "lst.sort()",
        "__name__",
        "'<标签>'",
      ]) {
        fragment.innerHTML = questionTitle("计算" + expr + "的结果");
        if (fragment.querySelector("code")?.textContent !== expr)
          throw Error("行内代码 " + expr);
      }
      if (
        $("nav").children.length !== 1 ||
        $("nav").textContent.trim() !== "单选题" ||
        !$("nav > button.kindMenu") ||
        $(
          "#desk .counter,#desk .picker,#desk .group,#desk .progress,#desk .copyCode,#desk .fav,#desk .note,#desk .submitExam",
        ) ||
        new Set(colors.slice(0, 8)).size !== 8
      )
        throw Error("题头未精简");
    });
    const assert = require("node:assert/strict");
    await p.click(".kindMenu");
    await ev(() => {
      if (
        !dlg.open ||
        $(".counter").textContent !== "#001" ||
        !$(".questionDetails").textContent.includes(topics[current().z]) ||
        !$(".groupLinks").textContent.includes("高频必刷") ||
        !$(".questionTools .copyCode")
      )
        throw Error("题目详情");
    });
    // Exercise the copy handler without writing to the host clipboard.
    await ev(async () => {
      let copied;
      Object.defineProperty(navigator, "clipboard", {
        configurable: true,
        value: {
          writeText: async (text) => {
            copied = text;
          },
        },
      });
      try {
        $(".copyCode").click();
        await Promise.resolve();
        if (
          !copied ||
          copied !== current().c ||
          $(".copyCode").textContent !== "已复制"
        )
          throw Error("代码复制混入了行号或标注");
      } finally {
        delete navigator.clipboard;
      }
    });
    await ev(() => {
      d.mute = true;
      save();
    });
    await p.click("dialog .close");
    await p.keyboard.press("b");
    assert([10, 20].includes(await ev(() => d.cash)));
    await p.keyboard.press("Enter");
    await p.click(".mode");
    await p.reload();
    assert(await ev(() => d.pure && session().i === 1));
    await ev(() => choose(0));
    await p.click(".mode");
    assert(
      await ev(() => scene() === 1 && d.gold === 1 && !!$("#strip .avatar")),
    );
    await ev(() => {
      d.cash = 5000;
      d.inv = { 0: 219 };
      d.big = 39;
      d.small = 9;
      draw(10);
    });
    await shot("loot");
    await p.click("#handle");
    console.log(await ev(() => [d.big, d.small, d.inv]));
    await ev(() => {
      dlg.close();
      go(1);
      paper(4);
      if ($(".submitExam").textContent !== "交卷") throw Error("交卷入口");
      if ($(".verdict")) throw Error("模考提前显示判定");
      session().ids.forEach(
        (k, i) => (slot(session(), i).text = byId[k].a.split("|")[0]),
      );
      return grade();
    });
    assert.equal(await ev(() => session().points), 100);
    await ev(() => {
      dlg.close();
      go(1);
      $("#seed").value = "123456";
      paper(0);
      session().ids.forEach(
        (k, i) => (slot(session(), i).text = byId[k].solution),
      );
      return grade();
    });
    assert.equal(await ev(() => session().points), 100);
    await ev(() => {
      dlg.close();
      start("prog", "编程实修", ids(P));
      assist("blank");
    });
    await size(390, 844);
    await shot("prog");
    const editorBox = () =>
      ev(() => [
        main.offsetHeight,
        $("#diag").offsetTop,
        $("#diag").offsetHeight,
      ]);
    const initialBox = await editorBox();
    for (const action of ["hint", "solution", "blank", "blank"]) {
      await ev((action) => assist(action), action);
      assert.deepEqual(await editorBox(), initialBox);
    }
    await p.fill("#code", await ev(() => current().solution));
    await ev(() => run(true));
    assert(await ev(() => slot().sample.ok && !$(".verdict")));
    assert.deepEqual(await editorBox(), initialBox);
    await p.fill("#code", "x=0\nprint(1/x)");
    await p.keyboard.press("Control+Enter");
    await p.waitForSelector(".errorLine");
    assert(
      await ev(
        () =>
          slot().res.line === 2 &&
          slot().res.type === "ZeroDivisionError" &&
          !!$(".verdict.incorrect") &&
          !!$("footer .manualNext") &&
          !autoTimer,
      ),
    );
    assert.deepEqual(await editorBox(), initialBox);
    await shot("err");
    await p.fill("#code", 'print("x y")');
    assert(await ev(() => !$(".verdict,.manualNext")));
    await p.click("footer .primary");
    await p.waitForSelector("del");
    assert(
      await ev(() => {
        const data = [...document.querySelectorAll(".difference pre")];
        return (
          data.length === 3 &&
          data.every(
            (el) =>
              el.getBoundingClientRect().bottom <=
              $("#diag").getBoundingClientRect().bottom + 1,
          )
        );
      }),
    );
    assert.deepEqual(await editorBox(), initialBox);
    await shot("diff");
    await ev(() => {
      for (const kind of ["多选", "填空", "判断", "单选"]) {
        const q = Q.find((x) => x.kind === kind);
        start("controls", "练习", [q.id, high[0]], 0, false, true);
        const label = () => $("footer button").textContent;
        if (label() !== (q.o.length ? "跳过 →" : "确认答案"))
          throw Error("button " + kind);
        if (q.o.length) for (const c of q.a) choose(c.charCodeAt(0) - 65);
        else draft(q.a.split("|")[0]);
        if (kind === "多选" && label() !== "确认答案") throw Error(kind);
        if (!slot().res) check();
        if (
          !slot().res?.ok ||
          label() !== "下一题 →" ||
          $(".verdict.correct text")?.textContent !== "答对" ||
          autoTimer
        )
          throw Error(kind);
      }
    });
    await ev(() => {
      toggle("dark");
      go(2);
    });
    await shot("search");
    await ev(() => {
      go(0);
    });
    await shot("cave");
    await size(1280, 720);
    p.setDefaultTimeout(3500);
    await ev(() => {
      d = defaults();
      d.mute = true;
      go(0);
    });
    await p.click(".kindMenu");
    assert.equal(await p.locator(".groupLinks button").count(), 7);
    await p.getByText("八门功法").click();
    await p.click("dialog .line:nth-of-type(2)");
    await p.click(".kindMenu");
    await p.click(".questionTools .fav");
    assert.equal(await p.getAttribute(".fav", "aria-pressed"), "true");
    await p.click(".questionTools .note");
    await p.fill("dialog textarea", "笔记 & <测试>");
    await p.click("dialog .primary");
    await p.click(".kindMenu");
    assert.equal(await p.locator(".questionTools .note.marked").count(), 1);
    await p.click("dialog .close");
    await p.click(".tools button:last-child");
    const [file] = await Promise.all([
      p.waitForEvent("download"),
      p.getByText("导出 JSON").click(),
    ]);
    await ev(() => {
      d.notes = {};
      save();
    });
    await p.setInputFiles("#file", await file.path());
    await p.getByText("确认恢复").click();
    assert.equal(await ev(() => d.notes[current().id]), "笔记 & <测试>");
    await p.click(".tabs button:last-child");
    await p.getByText("个人笔记").click();
    assert.equal(await p.locator("#list button.line").count(), 1);
    await p.click(".tabs button:nth-child(4)");
    await p.selectOption("select:nth-of-type(3)", { index: 1 });
    assert.equal(await ev(() => results.length), 457);
    await p.selectOption("select:nth-of-type(3)", { index: 0 });
    assert.equal(await ev(() => results.length), 1177);
    await ev(() => {
      d = defaults();
      d.mute = true;
      go(0);
    });
    await p.keyboard.press("1");
    await p.keyboard.press("ArrowRight");
    await p.keyboard.press("2");
    assert(await ev(() => d.cool > Date.now() && d.combo === 0));
    await p.keyboard.press("ArrowLeft");
    await p.click(".retry");
    await p.keyboard.press("2");
    assert(await ev(() => record(current()).solo && !record(current()).wrong));
    await p.click(".fast");
    assert(await ev(() => d.auto));
    await p.keyboard.press("ArrowRight");
    await p.click(".retry");
    await p.keyboard.press("a");
    await p.waitForTimeout(1020);
    assert(
      await ev(
        () =>
          session().i === 1 &&
          !!$(".verdict.correct") &&
          !!$(".pendingNext") &&
          advanceDelay === 2500,
      ),
    );
    await p.waitForFunction(() => session().i === 2, null, { timeout: 4000 });
    assert(await ev(() => !$(".verdict") && !autoTimer));
    // Leave a correct answer early. Neither the old countdown nor a repeated
    // submission may advance the next (incorrect) answer.
    await ev(() => {
      start("stamp", "练习", ["214", "214", "101"], 0, false, true);
      choose(1);
      if (!autoTimer) throw Error("连刷未启动");
    });
    await p.click("footer .advance");
    await p.click("#dock .choice:first-child");
    await ev(() => check());
    await p.waitForTimeout(2900);
    assert(
      await ev(
        () =>
          d.auto &&
          session().i === 1 &&
          slot().res.ok === false &&
          !autoTimer &&
          !$(".pendingNext") &&
          !!$("footer .tryAgain") &&
          $(".verdict.incorrect text")?.textContent === "答错" &&
          !!$(".pickedAnswer"),
      ),
    );
    await shot("wrong-paused");
    await p.click("footer .tryAgain");
    assert(
      await ev(
        () =>
          !slot().text && !slot().res && !$(".verdict") && session().i === 1,
      ),
    );
    await p.click("#dock .choice:first-child");
    await p.click("footer .advance");
    assert(await ev(() => session().i === 2 && !$(".verdict")));
    await ev(() => {
      for (const kind of ["单选", "多选", "填空", "判断"]) {
        const q = Q.find((q) => q.kind === kind);
        start("hold", "练习", [q.id, "214"], 0, false, true);
        if (q.o.length) choose(q.a === "A" ? 1 : 0);
        else draft("无效回答");
        if (!slot().res) check();
        if (
          slot().res?.ok !== false ||
          autoTimer ||
          !$(".verdict.incorrect") ||
          session().i !== 0
        )
          throw Error("错题未停留 " + kind);
      }
      start("read", "练习", ["214", "101"], 0, false, true);
      choose(1);
      $(".replay").click();
      if (autoTimer || $(".pendingNext")) throw Error("讲解重播没有暂停连刷");
    });
    console.log("盖章、连刷等待、错题停留、手动继续、重答、重播 OK");
    console.log(
      await ev(async () => {
        d = defaults();
        d.mute = true;
        let s = session();
        const check = (cond, msg) => {
          if (!cond) throw Error(msg);
        };
        for (let q of Q.filter((q) => q.z === 1).slice(0, 32))
          award(q, true, false, s, true);
        check(d.gold === 6 && scene() === 6, "独立作答奖励");
        d.cash = 10000;
        d.small = 9;
        d.inv = { 0: 219 };
        d.big = 39;
        draw(1);
        check(
          d.small === 0 && d.big === 0 && relics[loot[0].id][1] >= 5,
          "pity",
        );
        draw(1, true);
        check(d.gold === 5, "voucher");
        curtain(false);
        const cashBefore = d.cash;
        for (let i = 0; i < 6; i++) upgrade(i);
        check(cashBefore === d.cash, "灵力只用于抽取");
        check(
          d.lv.every((x) => x === 1),
          "upgrade",
        );
        d.pool = 0;
        d.fuel = 8;
        d.time -= 60000;
        tick();
        check(d.pool === 8 && !d.fuel, "charge");
        collect();
        d.time -= 60000;
        tick();
        check(!d.pool, "idle");
        dlg.close();
        for (let n = 1; n <= 20; n++) {
          paper(n);
          let s = session();
          s.ids.forEach((k, i) => (slot(s, i).text = byId[k].a.split("|")[0]));
          await grade();
          check(s.points === 100, "exam " + n);
          dlg.close();
        }
        return "20 客观卷、收藏、笔记、筛选、备份恢复、快捷键、连击冷却、独立作答奖励、保底与灵脉 OK";
      }),
    );

    const capture = async (name) => {
      await p.waitForTimeout(2100);
      await p.screenshot({ path: path.join(dir, name + ".png") });
    };
    await size(1440, 900);
    await ev(() => {
      d = defaults();
      Object.assign(d, { auto: false, mute: true });
      start("pass", "编程实修", ids(P), 0, false, true);
      assist("blank");
    });
    for (const sample of [true, false]) {
      await ev((sample) => run(sample), sample);
      assert(
        await ev(() => {
          const el = $("#code");
          return (
            $("#diag").textContent === "请先将 ____ 替换为代码" &&
            el.selectionStart === el.value.indexOf("____") &&
            el.selectionEnd === el.selectionStart + 4 &&
            !slot().res &&
            !slot().sample
          );
        }),
      );
    }
    await ev(() => retry());
    assert(
      await ev(
        () =>
          clean("  a \t\r\nb \n\n") === "  a\nb" && clean(" a") !== clean("a"),
      ),
    );
    await p.fill(
      "#code",
      await ev(() => current().solution + '\nprint("  \\t")'),
    );
    const beforeRun = await editorBox();
    await ev(() => run(true));
    assert(
      await ev(
        () =>
          $("#diag").textContent.includes("样例通过（未计分）") &&
          $("#diag").textContent.includes(current().cases[0][1]) &&
          !slot().res &&
          !d.cash,
      ),
    );
    await p.fill(
      "#code",
      await ev(() => current().solution.replace('")', '  ")')),
    );
    await ev(() => run(false));
    assert(
      await ev(
        () =>
          slot().res.ok &&
          $("#diag").textContent.includes("全部通过 · 2 / 2 组测试一致") &&
          slot().res.reward.includes("+" + d.cash + " 灵力 · 聚灵券 +1") &&
          !/灵力|聚灵券/.test($("#diag").textContent) &&
          $("main strong .seal").textContent.includes("已通过") &&
          !!$(".verdict.correct") &&
          $("footer button").textContent === "下一题 →",
      ),
    );
    assert.deepEqual(await editorBox(), beforeRun);
    await capture("1440_prog");
    await p.click(".retry");
    assert(
      await ev(() => !$("#code").readOnly && !$("#code").value && !slot().res),
    );
    for (const [w, h, name, id, index] of [
      [1440, 900, "right", "214", 1],
      [1440, 900, "wrong", "106", 0],
      [1280, 720, "trace", "106", 2],
      [1440, 900, "dark", "106", 0],
      [390, 844, "mobile", "214", 0],
    ]) {
      await size(w, h);
      await ev(
        ({ id, index, name }) => {
          d = defaults();
          Object.assign(d, { dark: name === "dark", mute: true, auto: false });
          start(
            "brush",
            "高频必刷",
            [id, ...high.filter((k) => k !== id)],
            0,
            false,
            true,
          );
          const boxes = () =>
            Array.from(document.querySelectorAll(".choice"), (el) => [
              el.offsetTop,
              el.offsetHeight,
            ]);
          const before = boxes();
          if ($("#explain").clientHeight) throw Error("作答前占位");
          choose(index);
          if (
            !$("#explain").clientHeight ||
            JSON.stringify(before) !== JSON.stringify(boxes())
          )
            throw Error("批注偏移");
          const ok = slot().res.ok;
          if (
            $(".verdict text")?.textContent !== (ok ? "答对" : "答错") ||
            !$(".verdict.stamping") ||
            !$(".choice.good b svg.brush path") ||
            !$(".feedback .seal") ||
            (!ok &&
              (!$(".choice.bad b svg.brush path") ||
                !$(".choice.bad b").textContent.includes(
                  current().wrongTips[letter(index)],
                )))
          )
            throw Error("批注缺失");
          for (const b of document.querySelectorAll(".choice b")) {
            if (
              (b.getBoundingClientRect().top <
                b.previousElementSibling.getBoundingClientRect().bottom &&
                b.getBoundingClientRect().left <
                  b.previousElementSibling.getBoundingClientRect().right) ||
              b.offsetHeight > b.parentElement.offsetHeight
            )
              throw Error("批语遮字");
          }
        },
        { id, index, name },
      );
      if (name === "mobile") await capture("390_quiz");
      if (name === "mobile")
        assert(
          await ev(
            () => $("#explain").scrollHeight <= $("#explain").clientHeight,
          ),
        );
      await p.click("footer button");
      assert(
        await ev(
          () => !!$(".digitalTurn") && main.getAnimations().length === 1,
        ),
      );
      await p.keyboard.press("ArrowLeft");
      await p.keyboard.press("Enter");
      await p.keyboard.press("ArrowRight");
      assert(
        await ev(async () => {
          const height = main.offsetHeight;
          if (
            session().i !== 2 ||
            document.querySelectorAll(".digitalTurn").length !== 1
          )
            return false;
          const start = performance.now();
          while (performance.now() - start < 330) {
            await new Promise(requestAnimationFrame);
            if (
              document.documentElement.scrollWidth > innerWidth ||
              $("#reader").scrollWidth > innerWidth ||
              main.offsetHeight !== height
            )
              return false;
          }
          return !$(".digitalTurn") && !turn;
        }),
      );
    }
    await p.emulateMedia({ reducedMotion: "reduce" });
    await p.keyboard.press("ArrowLeft");
    assert(await ev(() => session().i === 1 && !turn && !$(".digitalTurn")));
    await p.emulateMedia({ reducedMotion: "no-preference" });
    console.log("编程反馈、批注、连续翻页及减少动态效果 OK");
    await ev(() => {
      d = defaults();
      go(0);
    });
    for (let [w, h] of [
      [390, 844],
      [1280, 720],
      [1024, 768],
      [1440, 900],
    ]) {
      await size(w, h);
      const audit = await ev(() => {
        let bad = [],
          types = {},
          tips = 0;
        d.pure = false;
        d.dark = innerWidth === 1440;
        d.mute = true;
        render();
        const examples = schools.map((_, z) =>
          Q.find(
            (q) => q.z === z && !q.c && q.t.length < 40 && q.o.length <= 4,
          ),
        );
        for (const q of examples) {
          start("school-layout", "高频必刷", [q.id], 0, false, true);
          if (
            $(
              "#desk .inscription,#desk .schoolMark,#desk .subtitle,#desk .frequent,#desk .counter",
            ) ||
            $("nav").textContent.trim() !== q.kind + "题" ||
            $("#reader").scrollWidth > $("#reader").clientWidth + 1
          )
            throw Error("门派信息侵入题面 " + q.id);
        }
        start("school-layout", "高频必刷", high, 0, false, true);
        if (
          $("#desk .copyCode") ||
          $("#reader").scrollHeight > $("#reader").clientHeight + 1
        )
          throw Error("首题代码视口 " + innerWidth);
        let checks = (q) => {
          for (let e of document.querySelectorAll(
            "main,main *,header,#dock,#dock *,.sigil,#garden,.catalog,nav",
          ))
            if (
              e.clientWidth > 0 &&
              e.scrollWidth > e.clientWidth + 2 &&
              !e.matches("textarea,.visuallyHidden")
            ) {
              bad.push([
                q.id,
                e.tagName,
                e.className,
                e.scrollWidth - e.clientWidth,
              ]);
              break;
            }
        };
        function checkQuestion(q) {
          $("nav").innerHTML = marks(q);
          const info = document.createElement("div");
          info.innerHTML = questionTools(q, session());
          const gem = info.querySelector(".gem");
          if (
            $("h1").textContent !==
              q.t.replace(/（替代练习，原图待核）$/, "") ||
            info.textContent.includes("原图待核") !==
              q.t.endsWith("（替代练习，原图待核）") ||
            $("nav").children.length !== 1 ||
            $("nav").textContent.trim() !== (q.kind || "编程") + "题" ||
            $(
              "#desk .gem,#desk .frequent,#desk .copyCode,#desk .questionTools,#desk .questionDetails",
            ) ||
            gem.getAttribute("fill") !== disciplines[q.z][0] ||
            !info
              .querySelector(".questionDetails")
              .textContent.includes(topics[q.z]) ||
            !!info.querySelector(".frequent") !== !!q.highFreq ||
            /高频考点|卷[0-9]+-/.test($("#explain")?.textContent || "")
          )
            throw Error("题干或标记错误 " + q.id);
          checks(q);
        }
        for (let q of Q) {
          let a = {
            text: q.wrongTips ? Object.keys(q.wrongTips)[0] : "A",
            res: { ok: false },
          };
          main.innerHTML = questionTitle(q.t) + objective(q, a);
          if (q.o.length) {
            const buttons = [...document.querySelectorAll("#dock .choice")];
            const beside =
              matchMedia("(min-width:920px) and (orientation:landscape)")
                .matches && $("#dock").matches(".beside");
            const compare =
              $("#dock").matches(".compare") &&
              matchMedia("(min-width:1024px) and (orientation:landscape)")
                .matches;
            const wide =
              beside ||
              ($("#dock").matches(".wide,.compare") && !compare) ||
              (innerWidth <= 760 && $("#dock").matches(".paired"));
            if (
              beside &&
              $(".source,.trace").getBoundingClientRect().right >
                $("#dock").getBoundingClientRect().left
            )
              throw Error("长代码与选项重叠 " + q.id);
            if (
              (q.o.some((v) => v.length > 36 || /[\r\n]/.test(v)) &&
                !$("#dock").matches(".wide,.compare")) ||
              buttons.length !== q.o.length ||
              buttons.some(
                (el, i) => el.querySelector(".answer").textContent !== q.o[i],
              ) ||
              (q.o.length === 4 &&
                (buttons[0].offsetTop === buttons[1].offsetTop) === wide)
            )
              throw Error("选项排版 " + q.id);
          }
          if (q.anim) {
            types[q.anim.type] = (types[q.anim.type] || 0) + 1;
            if (q.anim.type === "callout") {
              if (!$("#visual").hidden || !$(".showDemo"))
                throw Error("未折叠重复题干 " + q.id);
              $("#visual").innerHTML = explain(q, a.res);
              $("#visual").hidden = false;
            }
            playTrace(q);
          }
          if (
            q.wrongTips &&
            $("#dock").textContent.includes(q.wrongTips[a.text])
          )
            tips++;
          checkQuestion(q);
        }
        for (let q of P) {
          main.innerHTML =
            questionTitle(q.t) +
            editor(
              q,
              { text: q.blank, blank: true, solution: true },
              session(),
            );
          numbers();
          checkQuestion(q);
        }
        return [
          types,
          tips,
          bad.length,
          bad.slice(0, 5),
          document.documentElement.scrollWidth,
        ];
      });
      console.log(w, audit);
      assert.deepEqual(audit.slice(1), [121, 0, [], w]);
      assert.equal(
        Object.values(audit[0]).reduce((sum, v) => sum + v),
        685,
      );
      for (const pure of [false, true])
        for (const dark of [false, true]) {
          await ev(
            ({ pure, dark }) => {
              d = defaults();
              loot = [];
              Object.assign(d, {
                pure,
                dark,
                mute: true,
                auto: false,
                cool: 0,
              });
              start("layout", "高频必刷", high, 0, false, true);
              choose(1);
            },
            { pure, dark },
          );
          const issues = await ev(() => {
            const issues = [],
              rect = (e) => e.getBoundingClientRect();
            const order = (selector) => {
              const nodes = Array.from(
                document.querySelectorAll(selector),
              ).filter((e) => rect(e).height);
              nodes.forEach((e, i) => {
                const b = rect(e);
                if (
                  b.left < -0.5 ||
                  b.right > innerWidth + 0.5 ||
                  (i && rect(nodes[i - 1]).bottom > b.top + 0.5)
                )
                  issues.push(selector + ":" + i);
              });
            };
            order("header,nav,#reader,footer");
            const left = rect($("#desk")),
              right = rect($("#journey"));
            if (
              !d.pure &&
              ((right.bottom > left.top + 0.5 &&
                left.right > right.left + 0.5) ||
                rect($("#strip")).bottom > rect($("#shortcuts")).top + 0.5 ||
                right.right > innerWidth ||
                right.bottom > innerHeight)
            )
              issues.push("修行区遮挡");
            const [a, b, c, f] = Array.from(
              document.querySelectorAll(".choice"),
              rect,
            );
            if (
              a.right > b.left ||
              c.right > f.left ||
              a.bottom > c.top ||
              b.bottom > f.top ||
              rect($("#dock")).bottom > rect($("#reader")).bottom + 1 ||
              $("#reader").scrollTop !== 0 ||
              rect($("footer")).bottom > rect($("#desk")).bottom + 0.5 ||
              document.documentElement.scrollHeight > innerHeight
            )
              issues.push("作答区遮挡");
            for (const selector of [
              "header > *",
              ".tabs button",
              ".tools button",
              "nav > *",
            ]) {
              let right = 0;
              for (const el of document.querySelectorAll(selector)) {
                const box = rect(el);
                if (!box.width) continue;
                if (
                  box.left < right ||
                  box.right > innerWidth ||
                  el.scrollWidth > el.clientWidth + 1
                )
                  issues.push("横向遮挡 " + selector);
                right = box.right;
              }
            }
            order("h1,.source,.trace,#dock,#explain");

            if (
              document.documentElement.scrollWidth > innerWidth ||
              Math.abs(rect($("#upper")).height - innerHeight) > 1
            )
              issues.push("viewport");
            if (
              !!rect($("#garden")).height ||
              !!rect($("#strip")).height === d.pure ||
              $("#rain").hidden !== !!d.pure ||
              $(".rose,.pane")
            )
              issues.push("mode");
            if (
              !d.pure &&
              (!$("#strip .portrait .avatar") ||
                document.querySelectorAll("#strip button.sigil").length !== 5 ||
                !$(".vaultRing") ||
                $("#strip .xp") ||
                $(".unseal").dataset.available !==
                  String(drawQuote(Infinity, d.cash).pulls) ||
                !$("#vault .tenfold") ||
                !$("#vault .hundredfold") ||
                $("#upper").inert ||
                rect($("#garden")).bottom > 1)
            )
              issues.push("garden");
            if (
              $("#reader details,#reader dialog") ||
              Array.from(document.querySelectorAll("#upper button")).some((b) =>
                /上一题|上题|核对/.test(b.textContent),
              ) ||
              document.querySelectorAll("footer button").length !== 1
            )
              issues.push("controls");
            return issues;
          });
          assert.deepEqual(issues, [], String([w, pure, dark, issues]));
          if (!pure && !dark && [1024, 1280].includes(w))
            await shot("quiz-" + w);
          if (!pure && !dark) {
            await ev(() => {
              d.cash = 2000;
              d.inv = { 0: 219 };
              d.big = 39;
              draw(1);
              $("#loot button").click();
              if (!$(".sigil .treasure") || !d.gear.length)
                throw Error("equip");
              curtain(false);
            });
          }
        }
      console.log(w, "四模式布局 OK");
      if (w === 1280 || w === 390)
        for (const t of [
          "trace",
          "alias",
          "numline",
          "slice",
          "loop",
          "callout",
        ]) {
          const delta = await ev(async (t) => {
            Object.assign(d, { pure: false, dark: false, cool: 0 });
            const q =
              t === "trace"
                ? byId["106"]
                : t === "slice"
                  ? byId["214"]
                  : Q.find((x) => x.anim?.type === t && x.o.length);
            start("anim", "高频必刷", [q.id, ...high], 0, false, true);
            const measure = () => [
              $("#reader").getBoundingClientRect().height,
              $("#dock").getBoundingClientRect().height,
              document.documentElement.scrollHeight,
              ...Array.from(document.querySelectorAll(".choice"), (e) => {
                const { top, left, height, width } = e.getBoundingClientRect();
                return [top, left, height, width];
              }).flat(),
            ];
            let before = measure(),
              max = 0;
            if (q.anim.type !== t || before.length < 11)
              throw Error("fixture " + t);
            for (const c of q.a) choose(c.charCodeAt(0) - 65);
            if (!slot().res) check();
            if (
              !slot().res?.ok ||
              (t === "callout" ? !$(".showDemo") : !$("#visual .demo")) ||
              $("#reader details,#reader dialog")
            )
              throw Error("judge " + t);
            for (let i = 0; i < 19; i++) {
              let after = measure();
              if (after.length !== before.length) throw Error("choices");
              max = Math.max(
                max,
                ...after.map((v, j) => Math.abs(v - before[j])),
              );
              await new Promise((resolve) => setTimeout(resolve, 100));
            }
            if (t === "callout") {
              $(".showDemo").click();
              if ($("#visual").hidden || !$("#visual .demo"))
                throw Error("展开");
              $(".showDemo").click();
              if (!$("#visual").hidden) throw Error("收起");
            }
            return max;
          }, t);
          console.log(w, t, "偏移 px", delta);
          assert.equal(delta, 0);
        }
    }
    // Exercise actual view changes, input gestures and cumulative solo rewards offline.
    for (const [w, h] of [
      [1440, 900],
      [1280, 720],
      [390, 844],
    ]) {
      await size(w, h);
      await ev(() => {
        d = defaults();
        d.mute = true;
        loot = [];
        tab = 2;
        start(
          "scenes",
          "修行",
          ["202", "214", ...high.filter((k) => !["202", "214"].includes(k))],
          0,
          false,
          true,
        );
        const rect = (e) => e.getBoundingClientRect();
        const [a, b, c, f] = Array.from(
          document.querySelectorAll(".choice"),
          rect,
        );
        if (
          a.top !== b.top ||
          c.top !== f.top ||
          a.left !== c.left ||
          b.left !== f.left ||
          b.left - a.right !== (innerWidth <= 760 ? 8 : 10) ||
          c.top - a.bottom !== (innerWidth <= 760 ? 8 : 10) ||
          a.top < rect($("h1")).bottom ||
          f.bottom > rect($("#reader")).bottom + 1 ||
          rect($("footer")).bottom > rect($("#desk")).bottom + 0.5
        )
          throw Error("2×2 grid");
        if (
          parseFloat(getComputedStyle($("h1")).fontSize) <=
            parseFloat(getComputedStyle($(".choice")).fontSize) ||
          getComputedStyle($("h1 code")).fontFamily ===
            getComputedStyle($("h1")).fontFamily ||
          getComputedStyle($("h1 .warn")).color !== "rgb(255, 203, 132)" ||
          getComputedStyle($("h1 code")).color !== "rgb(183, 225, 255)" ||
          !$(".choice .keyword") ||
          !$(".choice .number") ||
          !highlightStem("错误的是").includes('class="warn"')
        )
          throw Error("字体或词元");
        const tones = highlightOption("print('hi', 2, True, ValueError)");
        for (const k of ["method", "literal", "number", "keyword", "warn"])
          if (!tones.includes('class="' + k + '"')) throw Error(k);
        if (
          rect(strip).height < 70 ||
          rect(strip).height > innerHeight ||
          !$("#strip svg") ||
          $("#rain").hidden ||
          $("#rain").width !== innerWidth ||
          scene() !== 0 ||
          $(".rose,.pane,#descent,#land .lit")
        )
          throw Error("初始修行");
        const items = Q.filter(
          (q) =>
            !["202", "214"].includes(q.id) &&
            q.o.length === 4 &&
            q.kind === "单选",
        ).slice(0, 51);
        start(
          "advance",
          "进阶",
          items.map((q) => q.id),
          0,
          false,
          true,
        );
        items.forEach((q, i) => {
          session().i = i;
          choose(q.a.charCodeAt(0) - 65);
          let level = [1, 3, 6, 10, 16, 24, 36, 52].filter(
            (x) => x <= i + 1,
          ).length;
          if (
            scene() !== level ||
            d.gold !== level ||
            !$("#strip .avatar") ||
            !$(".unseal.claim") ||
            canBreak() !== $(".challenge").classList.contains("ready")
          )
            throw Error("解锁 " + i);
          if (i === 5) {
            award(items[0], true, false, session(), true);
            award(byId["202"], true, true, session(), true);
            if (scene() !== 3 || soloCount() !== 6 || d.gold !== 3)
              throw Error("重复或辅助通关");
          }
        });
        d.gear = [0, 2, 7];
        d.inv = { 0: 1, 2: 1, 7: 1 };
        start("scenes", "修行", ["202", "214"]);
      });
      if (w === 1440) {
        await ev(() => {
          // Show an early wash on a separate practice profile.
          window.savedScene = d;
          d = defaults();
          d.mute = true;
          for (const q of Q.slice(-3)) award(q, true, false, session(), true);
          start(
            "early",
            "练习",
            ["202", ...high.filter((k) => k !== "202")],
            0,
            false,
            true,
          );
        });
        await capture("1440_quiz");
        await ev(() => {
          d = window.savedScene;
          delete window.savedScene;
          render();
        });
      }
      await ev(() => {
        jump(1);
        choose(1);
        if (
          d.gold !== 8 ||
          scene() !== 8 ||
          !$(".portrait .gain") ||
          !$(".challenge.ready")
        )
          throw Error("大成");
      });
      if (w === 1440) {
        await capture("1440_lit");
        await ev(() => toggle("dark"));
        await capture("1440_dark");
        await ev(() => toggle("dark"));
      }
      await p.click(".kitLink");
      await ev(() => {
        const r = garden.getBoundingClientRect(),
          right = journey.getBoundingClientRect();
        if (
          !gardenOpen ||
          garden.hidden ||
          !journey.contains(garden) ||
          r.left < right.left - 1 ||
          r.right > right.right + 1 ||
          r.top < right.top - 1 ||
          r.bottom > right.bottom + 1 ||
          $("#upper").inert ||
          $("dialog[open]") ||
          !$(".portrait .avatar") ||
          $(".catalog").children.length !== 60 ||
          document.querySelectorAll("#strip .sigil .treasure").length !== 3 ||
          work.scrollWidth > work.clientWidth + 1
        )
          throw Error(
            "侧栏装备库 " +
              JSON.stringify([r, right, work.scrollWidth, work.clientWidth]),
          );
      });
      if (w !== 1280)
        await p.screenshot({ path: path.join(dir, w + "_equipment.png") });
      await p.click("#tab1");
      assert(
        await ev(
          () =>
            !$("#panel2") &&
            $("#panel1").querySelectorAll(".line").length === 6,
        ),
      );
      await p.click("#tab4");
      assert(
        await ev(
          () =>
            $(".looks").children.length === 6 &&
            $("#strip .avatar").offsetWidth > 0,
        ),
      );
      await p.click("#tab2");
      await p.keyboard.press("Escape");
      await ev(() => {
        if (gardenOpen || !garden.hidden || window.scrollY) throw Error("收起");
        strip.dispatchEvent(new WheelEvent("wheel", { deltaY: -18 }));
        if (gardenOpen || $("#veil")) throw Error("滚轮不应唤起遮罩");
        for (const button of [...strip.querySelectorAll(".sigil")].map(
          (el) => el.dataset.slot,
        )) {
          strip.querySelector('[data-slot="' + button + '"]').click();
          if (
            !gardenOpen ||
            gearFilter !== Number(button) ||
            $(".catalog").children.length !== 12
          )
            throw Error("点选部位 " + button);
          $("#handle").click();
        }
        toggle("pure");
        if (strip.offsetHeight || garden.offsetHeight || !$("#rain").hidden)
          throw Error("纯净");
        toggle("pure");
        for (const q of [
          Q.find((q) => q.o.length === 2),
          Q.find(
            (q) =>
              q.o.length === 4 &&
              q.o.some((x) => x.split("\n").some((l) => l.length > 36)),
          ),
          Q.find((q) => !q.o.length),
        ]) {
          start("form", "练习", [q.id], 0, false, true);
          const dock = $("#dock");
          if (
            (q.o.length === 2 &&
              dock.children[0].offsetTop !== dock.children[1].offsetTop) ||
            (q.o.length === 4 &&
              (!dock.classList.contains("wide") ||
                dock.children[1].offsetTop <= dock.children[0].offsetTop)) ||
            (!q.o.length && !$("#dock #fill")) ||
            $("footer").getBoundingClientRect().bottom > innerHeight + 1
          )
            throw Error("作答锚区");
        }
      });
      console.log(w, "2×2、分色、奖励、五处换装和同屏修行 OK");
    }
    const refs = await ev(async () => {
      let errors = [],
        cases = 0;
      for (let i = 0; i < P.length; i += 8) {
        let tasks = P.slice(i, i + 8).flatMap((q) =>
          q.cases.map(([stdin, y]) => [q.id, q.solution, stdin, y]),
        );
        let batch = await python(
          'import io,sys,json\nk,code,t,y=json.loads(input())\nsys.stdin=io.StringIO(t+"\\n")\nexec(compile(code,"main.py","exec"),{"__name__":"__main__"})',
          tasks.map((x) => JSON.stringify(x)),
        );
        if (batch.error) throw Error(batch.error);
        batch.results.forEach(({ err, out }, j) => {
          let [k, , , y] = tasks[j];
          if (err || clean(out) !== clean(y))
            errors.push([k, err, out?.slice(0, 40)]);
          cases++;
        });
      }
      return { errors, cases, programs: P.length };
    });

    assert.deepEqual(refs, { errors: [], cases: 319, programs: 159 });
    assert.deepEqual(errors, []);
    require("node:child_process").execFileSync(
      "python3",
      [path.join(__dirname, "build_final_rush.py"), "--check"],
      { stdio: "inherit" },
    );
    console.log("PASS", refs);
  } finally {
    await b.close();
  }
})();
