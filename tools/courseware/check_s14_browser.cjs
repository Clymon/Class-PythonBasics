// Run from the repository root with Playwright and Chrome available.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const out = process.env.COURSE_AUDIT_DIR || path.resolve('.tmp/s14');
const work = process.env.COURSE_DECK_DIR || path.resolve('courseware/working');
fs.mkdirSync(out, {recursive:true});
const deck = pathToFileURL(path.join(work,'课堂展示_第14课_AI编程入门与期末大作业.html')).href;

(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  const errors = [];
  try {
    const page = await browser.newPage({offline:true});
    page.setDefaultTimeout(7000);
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => {if (/^http/.test(r.url())) errors.push(r.url());});
    const shot = name => page.screenshot({timeout:20000,path:path.join(out,name+'.png')});
    const text = selector => page.locator(selector).innerText();
    const click = selector => page.locator(selector).click();
    const jump = n => page.evaluate(n => show(n-1), n);
    async function check(tag) {
      const issues = await page.evaluate(() => {
        const result = [];
        const slide = document.querySelector('.slide.active');
        const navTop = document.querySelector('nav').getBoundingClientRect().top;
        const blocks = slide.querySelectorAll('h1, .sp-lead, header, .focus, .route, td, th, button');
        const visible = [...blocks].filter(el => el.getBoundingClientRect().width);
        for (let i=0;i<visible.length;i++) {
          const ref = visible[i], a = ref.getBoundingClientRect();
          for (const other of visible.slice(i+1)) {
            if (ref.contains(other) || other.contains(ref)) continue;
            const b = other.getBoundingClientRect();
            if (Math.min(a.right,b.right)-Math.max(a.left,b.left)>3 &&
                Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>3)
              result.push(['overlap',ref.tagName,other.tagName]);
          }
        }
        const fill = slide.querySelector('[data-fill-toggle]');
        if (fill) {
          const box = fill.getBoundingClientRect();
          const bar = slide.querySelector('[data-panel]:not([hidden]) .bar');
          if (bar.querySelector('b').getBoundingClientRect().right + 6 > box.left ||
              bar.querySelector('button').getBoundingClientRect().left - 6 < box.right)
            result.push(['filename/toggle overlap',slide.id]);
        }
        for (const node of slide.querySelectorAll('.sp-stage, .sp-code, .sp-code-line, table, .coding, button, .model, .grade, .check, .grade b, .grade label, .writing, .writing aside, .score-meter, .itinerary, .rail, .pairs, .pair-case, .blueprint, .criterion, .tips, .solution, .pit, .chat, .flow, .contrast, .task-line, .grade-rule, .directions, .branches, .toolstrip, .sample, .sp-lead, h1, pre, .bar')) {
          const box = node.getBoundingClientRect();
          if (!box.width) continue;
          if (node.scrollWidth > node.clientWidth + 2 || node.scrollHeight > node.clientHeight + 2 ||
              box.bottom > navTop - 4 || box.right > innerWidth + 1 || box.top < 0 || box.left < -1)
            result.push([node.tagName, node.className, node.scrollWidth-node.clientWidth,
              node.scrollHeight-node.clientHeight, Math.round(navTop-box.bottom)]);
        }
        return result;
      });
      if (issues.length) errors.push([tag,issues]);
    }
    for (const [width,height] of [[1280,720],[1024,768]]) {
      await page.setViewportSize({width,height});
      await page.goto(deck+'?slide=6');
      assert.equal(await text('#counter'),'6 / 28');
      assert.equal(await page.locator('h1').count(),28);
      assert.equal(await page.locator('#s14_open .itinerary h2').textContent(),'三个阶段');
      assert.equal(await page.locator('.slide template, #explain, .sp-prompt').count(),0);
      assert.doesNotMatch(await page.locator('.deck').textContent(),/三次交付|详解|注解|2–3 人|两人组|复制 [AB] 题|校园实用工具|社团|已录取|报名系统/);
      assert.equal(await page.locator('#s14_choice .directions article').count(),2);
      for(const example of ['interview','tower']) {
        assert.match(await page.locator('#s14_'+example+' .sp-lead').textContent(),/借鉴/);
      }
      const stages=['明确需求','拆分任务','测试与复核'];
      const headings = await page.locator('#s14_open .itinerary b').allTextContents();
      for(const [i,n] of [2,10,17].entries()) {
        assert(headings[i].includes(stages[i]));
        assert((await page.locator('.slide header').nth(n-1).textContent()).includes(stages[i]));
      }
      const ids = await page.locator('.slide').evaluateAll(nodes=>nodes.map(el=>el.id.slice(4)));
      assert.deepEqual(ids, ('open crash choice interview tower grill spec write_spec review_spec ' +
        'work slice deps ticket pair write_tasks handoff implement test red green repeat fix cases check review write_test grade submit').split(' '));
      assert.doesNotMatch(await page.locator('.deck').textContent(),/\p{Emoji_Presentation}|\uFE0F|现场变更|关闭 AI|个人 65|小组 35/u);
      assert.equal(await page.locator('.pair-case').count(),19);
      assert.equal(await page.locator('[data-mask]').count(),7);
      assert.equal(await page.locator('[data-fill-toggle]').count(),3);
      await page.keyboard.press('Home');
      await page.keyboard.press('ArrowRight');
      await page.keyboard.press('ArrowLeft');
      await page.keyboard.press('Space');
      assert.equal(await text('#counter'),'2 / 28');
      await page.keyboard.press('End');
      await click('#toc');
      await page.locator('#notes button').first().click();
      for (let i=1; i<=28; i++) {
        const key = width+'-'+String(i).padStart(2,'0');
        assert.equal(await text('#counter'),i+' / 28');
        await check(key);
        await shot(key);
        if([6,7,11,17,23,25].includes(i)) {
          const prompt = await page.locator('.active [data-copy]').getAttribute('data-copy');
          assert(prompt.length > 30);
        }
        if(i===1) {
          for(const n of [2,10,17]){
            await click('[data-jump="'+n+'"]');
            assert.equal(await text('#counter'),n+' / 28');
            await jump(1);
          }
        }
        if([6,7,11,17,23,25].includes(i)) {
          await click('.active [data-prompt]');
          assert.equal(await text('#notes .instruction'),await page.locator('.active [data-copy]').getAttribute('data-copy'));
          await page.keyboard.press('Escape');
        }
        if([6,7,8,15,16,25,26].includes(i)) {
          const available=page.locator('.active [data-pick]:visible');
          assert.equal(await available.count(),2);
          for(let k=await available.count()-1;k>=0;k--){
            await available.nth(k).click();
            await check(key+'-example'+k);
            if (i===26 && k===1) await shot(key+'-game');
            assert.equal(await page.locator('.active [data-view]:visible').getAttribute('data-view'),String(k));
          }
        }
        if(i===9){
          for(const btn of await page.locator('.active [data-uncover]').all()) await btn.click();
          await check(key+'-revealed');
          await shot(key+'-revealed');
          await click('[data-hide-results]');
          assert.equal(await page.locator('[data-uncover]:visible').count(),3);
        }
        if(i===18){
          await click('[data-predict]');
          assert.equal(await page.locator('.answer .person:visible').count(),3);
          await check(key+'-answer');
          await shot(key+'-answer');
          await click('[data-predict]');
        }
        if(i===2) {
          assert.match(await text('.blueprint'),/AI 聊天框/);
          await click('[data-skills]');
          assert.equal(await page.locator('#notes .instruction:visible').count(),6);
          assert.deepEqual(await page.locator('#notes .instruction').allTextContents(),
            await page.locator('.tools [data-copy]').evaluateAll(nodes=>nodes.map(n=>n.dataset.copy)));
          await page.keyboard.press('Escape');
        }
        if(i===3) {
          const products = page.locator('.active .directions article:last-child .topic-desc p');
          assert.equal(await products.count(),3);
          const weights = await products.evaluateAll(nodes=>nodes.map(n=>getComputedStyle(n).fontWeight));
          assert.deepEqual(weights,['400','400','400']);
          const requirements = page.locator('.active .topic-desc strong');
          assert.equal(await requirements.count(),2);
          assert.match(await requirements.last().innerText(),/同一情境.*求职难题/);
          assert.equal((await requirements.first().boundingBox()).y,(await requirements.last().boundingBox()).y);
          const briefs=page.locator('.active [data-copy]');
          assert.equal(await briefs.count(),2);
          for(const k of [0,1]) {
            const value=await briefs.nth(k).getAttribute('data-copy');
            assert(value.includes(await requirements.nth(k).innerText()));
            assert.match(value,k===0?/经典游戏玩法创新[\s\S]*只换皮/:/校招求职场景方案创新[\s\S]*飞书招聘[\s\S]*Boss 直聘[\s\S]*牛客网/);
            assert.match(value,/3–4 人一组[\s\S]*自拟题目[\s\S]*不得照抄[\s\S]*小组 60 分.*效果展示 20\n个人 40 分.*测试与修复 20.*个人理解与互测 20/);
            const link = new URL(value.match(/https:\/\/\S+/)[0]);
            assert.equal(link.host,k===0?'play.tetris.com':'www.feishu.cn');
          }
        }
        if(i===6) assert.match(await text('.active .pairs'),/没说清翻面规则，AI 只能自己瞎猜按钮效果。/);
        if(i===8) assert.match(await page.locator('.active textarea').inputValue(),/参考产品与出处[\s\S]*原规则痛点[\s\S]*改进理由/);
        if(i===15) assert.match(await page.locator('.active textarea').inputValue(),/负责人 → 检查人[\s\S]*可并行项/);
        if(i===17) assert.equal(await page.locator('.active .chat').count(),3);
        if(i===21) assert.match(await text('.active .result pre'),/True\nFalse\n\['乙', '丙', '丁'\] \[\]/);
        if(i===26) {
          assert(await page.locator('.active textarea').isVisible());
          assert.match(await page.locator('.active textarea').inputValue(),/模块[\s\S]*例外[\s\S]*修复[\s\S]*AI 建议[\s\S]*互测/);
        }
        if(i===27) assert.equal(await page.locator('.criterion:has(input)').count(),5);
        if(i===28) {
          assert.equal(await page.locator('.tips span').count(),3);
          assert.match(await text('.active .check'),/check_cancel.py[\s\S]*运行步骤[\s\S]*互测反馈/);
        }
        if(i===14) {
          for(const btn of await page.locator('.members button').all()){
            await btn.click();
            assert(await page.locator('td.mine').count());
            assert(await page.locator('td.reviewing').count());
            await check(key+'-role');
            if (await btn.getAttribute('data-owner')==='小林') await shot(key+'-team');
            await btn.click();
          }
          for(const team of [3,4]) {
            const cells=await page.locator('.active tbody td:nth-child('+(team-1)+')').allTextContents();
            const pairs=cells.map(t => t.split(' → '));
            assert(pairs.every(([owner,reviewer]) => owner && reviewer && owner!==reviewer));
            const owners=new Set(pairs.map(p=>p[0]));
            assert.equal(owners.size,team);
            assert.deepEqual(owners,new Set(pairs.map(p=>p[1])));
          }
        }
        if(await page.locator('.active [data-mask]').count()) {
          const count = i===17 ? 1 : [11,23].includes(i) ? 3 : 2;
          assert.equal(await page.locator('.active .pair-case:visible').count(),count);
          for (const row of await page.locator('.active .pair-case').all()) {
            assert.match(await row.textContent(),/翻车后果.*效果/);
          }
          const sample = page.locator('.active .pairs .solution span').first();
          const before = await page.locator('.active .pairs').boundingBox();
          await click('.active [data-mask]');
          assert(await sample.isHidden());
          assert.deepEqual(await page.locator('.active .pairs').boundingBox(),before);
          await check(key+'-mask');
          if(i===11)await shot(key+'-mask');
          await click('.active [data-mask]');
          assert(await sample.isVisible());
        }
        const fill = '.active [data-fill-toggle]';
        if (await page.locator(fill).count()) {
          await click(fill);
          await check(key+'-fill');
          assert.match(await text('.active [data-panel]:visible pre.sp-code'), /______/);
          await shot(key+'-fill');
          await click(fill);
        }
        if (i<28) await click('#next');
      }
      for(const box of await page.locator('.check input').all()) await box.check();
      assert.match(await text('#collected'),/全部核对完成/);
      const lastPageDownload = page.waitForEvent('download');
      await click('[data-save]');
      assert.equal((await lastPageDownload).suggestedFilename(),'我的项目工作单.txt');
      await check('chest-open');
      await shot(width+'-chest-open');
      await jump(5);
      const play = n => click('[data-place="'+n+'"]');
      for (const n of [0,0,0]) await play(n);
      assert.match(await text('#turn'), /4 回合/);
      assert.match(await text('#s14_tower .response'), /放不下/);
      assert.equal(await text('[data-place="0"] .level'),'3 / 4');
      assert.match(await text('#turn'), /得分 0/);
      await play(1);
      assert.equal(await text('[data-place="1"] .level'),'2 / 4');
      assert.match(await text('#turn'), /3 回合.*得分 0/);
      assert(await page.locator('#flip').isEnabled());
      await shot(width+'-swap');
      await click('#replay');
      assert.equal(await text('[data-place="0"] .level'),'3 / 4');
      assert.equal(await text('[data-place="1"] .level'),'0 / 4');
      assert.match(await text('#turn'), /4 回合.*得分 0/);
      assert.equal(await text('#pieces .now'),'2');
      await check('replay');
      await shot(width+'-replay');
      await click('#flip');
      assert(await page.locator('#flip').isDisabled());
      await play(0);
      assert.equal(await text('[data-place="0"] .level'),'0 / 4');
      assert.match(await text('#turn'), /3 回合.*得分 1/);
      await shot(width+'-flipped');
      for (const n of [0,1,0]) await play(n);
      assert.match(await text('#turn'), /得分 2/);
      assert.match(await text('#s14_tower .response'), /通关/);
      await check('win');
      await click('#restart');
      for (const n of [0,1,0,1,2,2]) await play(n);
      assert.match(await text('#s14_tower .response'), /未达/);
      assert.match(await text('#turn'), /得分 1/);
      await click('#restart');
      assert.match(await text('#turn'), /6 回合.*得分 0/);
      await jump(4);
      const slot = role => '[data-slot="'+role+'"]';
      assert.equal(await page.locator(slot('开发岗')).getAttribute('aria-pressed'),'true');
      for (const who of '甲乙丙丁') await click('[data-person="'+who+'"]');
      await shot(width+'-full');
      await click(slot('测试岗'));
      assert.equal(await text('#original'),'空');
      assert.equal(await text('#waiting'),'空');
      await click('[data-person="丁"]');
      assert.equal(await text('#active'),'丁');
      await click(slot('开发岗'));
      assert.equal(await text('#active'),'甲、乙');
      await click('[data-person="丙"]');
      assert.match(await text('#s14_interview .response'),/重复/);
      assert.equal(await text('#original'),'甲、乙');
      assert.equal(await text('#waiting'),'丙、丁');
      await check('before cancel');
      await shot(width+'-before-cancel');
      for (let i=0;i<2;i++) {
        await click('#cancel');
        assert.equal(await text('#original'),'乙');
        assert.equal(await text('#open-before'),'1');
        assert.equal(await text('#open-after'),'0');
        await check('compare cancellation '+i);
        if(!i) await shot(width+'-after-cancel');
        assert.equal(await text('#active'),'乙、丙');
        assert.equal(await text('#waiting'),'丁');
      }
      await click('[data-person="丙"]');
      assert.equal(await text('#original'),'乙、丙');
      assert.equal(await text('#active'),'乙、丙');
      assert.equal(await text('#waiting'),'丁');
      await page.fill('#name',' ');
      await click('#join');
      assert.equal(await text('#waiting'),'丁');
      assert.match(await text('#s14_interview .response'),/不能为空/);
      await check('blank');
      await click('#clear');
      assert.equal(await text('#active'),'空');
      assert.equal(await text('#original'),'空');
      assert.equal(await text('#open-before'),'2');
      assert.equal(await text('#open-after'),'2');
      await click(slot('测试岗'));
      assert.equal(await text('#active'),'丁');
      assert.equal(await text('#original'),'丁');
      await check('independent interview slots');
      await click(slot('开发岗'));
      for(const who of '甲乙') await click('[data-person="'+who+'"]');
      await click('#cancel');
      assert.equal(await text('#active'),'乙');
      assert.equal(await text('#waiting'),'空');
      await click('#clear');
      for(const who of '甲乙丙丁') await click('[data-person="'+who+'"]');
      await page.fill('#name','丁');
      await click('#cancel');
      assert.equal(await text('#active'),'甲、乙');
      assert.equal(await text('#waiting'),'丙');
      await jump(12);
      const item = n => '.board [data-topic]:not([hidden]) .node[data-id="0'+n+'"] button';
      assert(await page.locator(item(2)).isDisabled());
      await click(item(1));
      await click(item(2));
      assert.match(await text('#ready'),/03、04/);
      await click('[data-topic-select="游戏"]');
      assert.match(await text('#ready'),/01$/);
      for (const n of [1,2,4]) await click(item(n));
      assert.match(await text('#ready'),/03$/);
      await check('game-board');
      await shot(width+'-game-board');
      await click(item(3));
      assert.match(await text('#ready'),/全部通过/);
      await click('#rewind');
      await click('[data-topic-select="面试"]');
      assert.match(await text('#ready'),/03、04/);
      await shot(width+'-ready');
      await click(item(4));
      assert.match(await text('#ready'),/03$/);
      await click(item(3));
      assert.match(await text('#ready'),/全部通过/);
      await check('board');
      await click(item(2));
      assert(await page.locator(item(4)).isDisabled());
      assert.equal(await page.locator('.passed').count(),1);
      await click('#rewind');
      assert.equal(await page.locator('.passed').count(),0);
      await jump(27);
      assert.equal(await page.locator('.meter-cubes i').count(),10);
      const boxes = await page.locator('.active [data-grade]').all();
      assert.equal(boxes.length,10);
      for(const [i,box] of boxes.entries()) {
        assert.equal(await box.getAttribute('data-grade'),i<6?'小组':'个人');
        await box.check();
        assert.equal(await text('.active output'), `自查覆盖　小组 ${Math.min(i+1,6)*10} / 60　＋　个人 ${Math.max(i-5,0)*10} / 40　＝ ${(i+1)*10} 分`);
        assert.equal(await page.locator('.earned').count(),i+1);
      }
      await check('grade-full');
      await shot(width+'-score');
      await boxes[0].uncheck();
      assert.equal(await text('.active output'), '自查覆盖　小组 50 / 60　＋　个人 40 / 40　＝ 90 分');
      assert.equal(await page.locator('.earned').count(),9);
      await click('#skills');
      assert.equal(await page.locator('#notes button').count(),6);
      await shot(width+'-skills');
      await page.keyboard.press('Escape');
      for(const n of [8,15,26]) {
        await jump(n);
        await page.locator('.active textarea').fill('第'+n+'页：测试 & <甲>\n换行');
        await page.keyboard.press('ArrowLeft');
        assert.equal(await text('#counter'),n+' / 28');
      }
      await click('#sheet');
      await shot(width+'-sheet');
      assert.equal(await page.locator('#notes pre').count(),3);
      assert.match(await page.locator('#notes pre').first().innerText(),/<甲>/);
      const downloading = page.waitForEvent('download');
      await page.getByRole('button',{name:'保存工作单为 TXT'}).click();
      const download = await downloading;
      assert.equal(download.suggestedFilename(),'我的项目工作单.txt');
      const body = fs.readFileSync(await download.path(),'utf8');
      for (const n of [8,15,26]) assert(body.includes('第'+n+'页：测试 & <甲>\n换行'));
      await page.locator('#notes .jump').nth(1).click();
      assert.equal(await text('#counter'),'15 / 28');
      assert((await page.locator('.active textarea').inputValue()).includes('第15页'));
      console.log(width,height,'navigation, prompts, tasks, scoring, both models and work sheet verified');
    }
    // A simulated fallback checks the supplied text without changing the system clipboard.
    await page.evaluate(() => {
      Object.defineProperty(navigator,'clipboard',{value:undefined});
      document.execCommand = cmd => {
        window.captured = document.activeElement.value;
        return cmd === 'copy';
      };
    });
    await jump(3);
    for (const k of [0,1]) {
      await page.locator('.active [data-copy]').nth(k).click();
      const copied = await page.evaluate(() => window.captured);
      assert.match(copied,k===0 ? /经典游戏玩法创新/ : /校招求职场景方案创新/);
      assert.match(copied,/参考资料[\s\S]*https:\/\//);
      assert.match(copied,/3–4 人一组[\s\S]*评分标准\n小组 60 分[\s\S]*个人 40 分/);
    }
    await jump(6);
    await click('.active [data-copy]');
    assert.match(await page.evaluate(() => window.captured),/每轮只问/);
    await click('#skills');
    await page.locator('#notes button').nth(2).click();
    assert.match(await page.evaluate(() => window.captured), /3–4 人小组/);
    await page.keyboard.press('Escape');
    await click('#sheet');
    await page.locator('#notes button').first().click();
    assert.match(await page.evaluate(() => window.captured), /第26页/);
    await page.locator('#notes .jump').nth(2).click();
    await click('.active [data-copy-field]');
    assert.match(await page.evaluate(() => window.captured), /【个人测试与复核】\n第26页/);
    await page.goto(deck);
    await page.emulateMedia({media:'print'});
    assert.equal(await page.locator('.slide:visible').count(),28);
    assert.equal(await page.locator('nav:visible').count(),0);
    const pdf=await page.pdf({preferCSSPageSize:true,printBackground:true});
    assert.equal((pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)||[]).length,28);
    if (errors.length) throw new Error(JSON.stringify(errors.slice(0,32)));
    console.log('S14 browser audit passed');
  } finally {await browser.close();}
})().catch(error => {console.error(error);process.exitCode=1;});
