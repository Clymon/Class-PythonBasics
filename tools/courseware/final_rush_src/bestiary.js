// Each appearance owns its artwork, invocation and base percentages
// (resolve, insight, barrier). Difficulty is applied separately.
const families = [
  {
    tag: "羊驼",
    name: "邪恶羊驼",
    code: "Llama",
    entries: [
      [
        "血月羊驼",
        "无限复读",
        "它在月下吟诵你的最后一句话，直到整座山谷学会复读。",
        [100, 100, 100],
      ],
      [
        "矩阵羊驼",
        "万象重载",
        "护目镜里滚过一行绿字，整片天地便从上一秒重新开始。",
        [93, 109, 94],
      ],
      [
        "帝印羊驼",
        "一印定乾坤",
        "玉玺一落，天下所有变量都得改姓梁。",
        [115, 94, 92],
      ],
      [
        "百戏羊驼",
        "洗牌天命",
        "它把命数藏进三张牌里，每次开牌前都要再洗一次。",
        [92, 106, 105],
      ],
      [
        "霜冠羊驼",
        "永冻结界",
        "它把整座灵池冻成冰镜，连倒影都忘了眨眼。",
        [96, 96, 123],
      ],
      [
        "禅云羊驼",
        "万念皆空",
        "它参禅三千年，终于分清了零、空串和空列表。",
        [107, 95, 115],
      ],
    ],
  },
  {
    tag: "夜枭",
    name: "千问夜枭",
    code: "Qwen",
    entries: [
      [
        "千问夜枭",
        "十万反问",
        "书里只写了一道题，翻到背面却多了十万个为什么。",
        [96, 102, 104],
      ],
      [
        "铜轮夜枭",
        "命轮回拨",
        "齿轮每转一格，就有一段刚写好的代码回到草稿。",
        [110, 93, 111],
      ],
      [
        "望舒夜枭",
        "双灯照影",
        "左灯照见输入，右灯照见输出。它偏把中间那行藏了。",
        [99, 95, 122],
      ],
      [
        "秘药夜枭",
        "沸鼎千变",
        "药方上写着加一勺。它往锅里倒进了字符一。",
        [91, 108, 100],
      ],
      [
        "丹枫夜枭",
        "焚天秋令",
        "一枚火枫落地，千树同时执行最后一条指令。",
        [102, 105, 85],
      ],
      [
        "隐扇夜枭",
        "无声分身",
        "扇面展开，百道分身共享同一个影子。",
        [94, 104, 113],
      ],
    ],
  },
  {
    tag: "星龙",
    name: "双子星龙",
    code: "Gemini",
    entries: [
      [
        "双子星龙",
        "虚实双生",
        "两颗脑袋同时开口，一颗把梦说成真，一颗把真说成梦。",
        [108, 94, 110],
      ],
      [
        "玄铁双龙",
        "镜像天机",
        "银首读入，墨首写出。双目之间只有一线微光。",
        [114, 95, 99],
      ],
      [
        "冰火双龙",
        "两仪逆转",
        "冰与火共用一颗龙珠，呼吸之间，寒暑对调。",
        [95, 110, 87],
      ],
      [
        "蝶梦双龙",
        "千蝶幻境",
        "它们做了同一个梦，醒来时各自坚信对方是蝴蝶。",
        [104, 102, 90],
      ],
      [
        "莲生双龙",
        "一念花开",
        "一朵莲里藏着一片春天，每片花瓣又开出一朵莲。",
        [120, 91, 92],
      ],
      [
        "日月双龙",
        "昼夜同辉",
        "日首不肯落山，月首只好把漫天星宿一并点亮。",
        [98, 99, 119],
      ],
    ],
  },
  {
    tag: "章鱼",
    name: "万言章鱼",
    code: "GPT",
    entries: [
      [
        "万言章鱼",
        "万言幻境",
        "它答应只说一句，八只触手却各写一篇长文。",
        [110, 97, 92],
      ],
      [
        "电音章鱼",
        "八轨共鸣",
        "每条触手掌管一段旋律，地脉随节拍一齐震颤。",
        [92, 110, 91],
      ],
      [
        "丹炉章鱼",
        "太虚炼字",
        "它把一卷经文炼成一枚丹药，只留下最要紧的三个字。",
        [108, 96, 107],
      ],
      [
        "礼帽章鱼",
        "无中生有",
        "空帽里变出的每一颗星，都附带一条编出来的传说。",
        [95, 105, 106],
      ],
      [
        "深渊章鱼",
        "沧海封珠",
        "它把一整片海的记忆收进珍珠，只给来客看一滴水。",
        [97, 94, 127],
      ],
      [
        "财神章鱼",
        "珠算万金",
        "一只手收香火，七只手同时拨算盘。小数点去了哪里？",
        [116, 96, 89],
      ],
    ],
  },
  {
    tag: "判蟹",
    name: "朱笔判蟹",
    code: "Claude",
    entries: [
      [
        "朱笔判蟹",
        "一字封卷",
        "它盯着最后一行看了半天，朱笔圈出一个多余的空格。",
        [91, 106, 104],
      ],
      [
        "潜渊判蟹",
        "万钧水幕",
        "潜到海沟尽头，它还在检查最后一对括号。",
        [95, 95, 128],
      ],
      [
        "雷鼓判蟹",
        "九霄雷诏",
        "两面雷鼓一问一答，雷声沿着调用栈层层传回。",
        [96, 109, 88],
      ],
      [
        "时漏判蟹",
        "光阴倒转",
        "沙漏翻转的瞬间，所有超时的法术又多了一息。",
        [111, 96, 101],
      ],
      [
        "熔岩判蟹",
        "地脉熔断",
        "它的岩壳里还封着上一个没能结束的循环。",
        [119, 93, 95],
      ],
      [
        "藏金判蟹",
        "秘匣万重",
        "宝箱里锁着下一只宝箱，最后一把钥匙就在它眼罩底下。",
        [103, 97, 118],
      ],
    ],
  },
  {
    tag: "玄鸦",
    name: "黑洞玄鸦",
    code: "Grok",
    entries: [
      [
        "黑洞玄鸦",
        "吞星黑域",
        "星光飞进它胸前的漩涡，连一句回音都没留下。",
        [97, 101, 112],
      ],
      [
        "密钥玄鸦",
        "万锁归一",
        "它收齐了所有天门的钥匙，却把自己的锁藏进了云层。",
        [94, 98, 121],
      ],
      [
        "金乌玄鸦",
        "三足巡天",
        "它走过天空三次，大地便有了三个正午。",
        [95, 111, 83],
      ],
      [
        "天仪玄鸦",
        "星轨改写",
        "它轻轻拨动星盘，昨日的北辰就成了明日的南星。",
        [104, 100, 104],
      ],
      [
        "霜羽玄鸦",
        "极夜凝霜",
        "白羽掠过夜空，沿途的流星都凝成了冰晶。",
        [113, 95, 103],
      ],
      [
        "信使玄鸦",
        "千里传音",
        "它含着一封急信盘旋三日，原来收件人写的是自己。",
        [91, 107, 103],
      ],
    ],
  },
  {
    tag: "算力卡",
    name: "算力神兽",
    code: "NVIDIA",
    entries: [
      [
        "电翅灵螳",
        "并行万念",
        "双翼展开，万道心念在同一刹那完成推演。",
        [94, 110, 88],
        "V100",
      ],
      [
        "风扇玄武",
        "千层风障",
        "背甲上两轮法阵逆向旋转，将热浪织成密不透风的结界。",
        [99, 93, 129],
        "A100",
      ],
      [
        "张量天蜂",
        "蜂群共识",
        "胸前晶核一闪，整座蜂巢便算出了同一个答案。",
        [90, 112, 90],
        "H100",
      ],
      [
        "液冷灵蛇",
        "寒流封域",
        "两道冷泉绕身而行，能把沸腾的算海凝成一滴露珠。",
        [104, 95, 117],
        "H200",
      ],
      [
        "双芯神猿",
        "双心合道",
        "两颗晶心各自推演半部天书，合在一起才显出真言。",
        [121, 94, 86],
        "B200",
      ],
      [
        "万卡天凰",
        "万卡朝宗",
        "一声清鸣，漫山沉睡的机房次第亮起，汇成金色羽翼。",
        [103, 106, 84],
        "B300",
      ],
    ],
  },
];
const bestiary = families.flatMap(({ code, entries }, family) =>
  entries.map(([name, spell, story, stats, card], form) => ({
    id: family * 6 + form,
    family,
    form,
    name,
    spell,
    story,
    stats,
    card,
    code: card ? code + " " + card : code,
    sheet: card ? 6 : form,
    sprite: card ? form : family,
  })),
);
const variants = [
  ["原型", "#90ecbd", 0],
  ["精英", "#64dfff", 3],
  ["异化", "#ce91ff", 7],
  ["领主", "#ff946b", 12],
  ["天灾", "#ffd258", 18],
];
// Every seven fights visit each family once. Within 42 wins every form
// appears once. Subsequent passes change both order and difficulty.
const familyOrders = [
  [0, 1, 6, 2, 3, 4, 5],
  [0, 4, 2, 5, 6, 1, 3],
  [6, 3, 0, 1, 5, 2, 4],
  [1, 5, 3, 4, 0, 6, 2],
  [6, 2, 4, 0, 3, 5, 1],
  [5, 0, 4, 3, 1, 2, 6],
];
const formOrders = [
  [0, 1, 2, 3, 4, 5],
  [0, 3, 5, 1, 2, 4],
  [0, 2, 4, 5, 3, 1],
  [0, 5, 1, 3, 4, 2],
  [0, 4, 2, 5, 1, 3],
  [0, 2, 3, 4, 5, 1],
  [1, 2, 0, 3, 4, 5],
];
function modelAt(r) {
  const pass = Math.floor(r / bestiary.length);
  const pack = Math.floor(r / families.length) % familyOrders.length;
  const family =
    familyOrders[(pack + pass) % familyOrders.length][r % families.length];
  const form = formOrders[family][(pack + pass * 5) % 6];
  return bestiary[family * 6 + form];
}
function variantIndex(r) {
  const { family, form } = modelAt(r);
  const base = [0, 1, 2, 1, 2, 3, 0][family] + [0, 2, 1, 3, 4, 1][form];
  return (base + Math.floor(r / bestiary.length)) % variants.length;
}
const variantAt = (r) => variants[variantIndex(r)];
const foeName = (r) => variantAt(r)[0] + " · " + modelAt(r).name;
function recordFoe(wins, foe, grade) {
  wins[foe.id] = (wins[foe.id] || 0) | (1 << grade);
}
// The old roster's first six fights had custom tiers. Its next 30 cover
// all five tiers of every original creature, irrespective of later wins.
function oldVictories(rank) {
  const wins = {};
  for (let r = 0; r < Math.min(rank, 36); r++) {
    const grade =
      r < 6 ? [0, 1, 2, 1, 2, 3][r] : (Math.floor(r / 6) + (r % 3) + 1) % 5;
    recordFoe(wins, bestiary[(r % 6) * 6], grade);
  }
  return wins;
}
function spriteOf(foe, v) {
  return `<span aria-hidden="true" class="beast" data-foe="${foe.id}" data-sheet="${foe.sheet}" data-variant="${v}" style="--variant:${variants[v][1]};--size:${67 + v * 6}%;${cell(foe.sprite)}"></span>`;
}
const beast = (r) => spriteOf(modelAt(r), variantIndex(r));

// Counterspells manifest as a family-specific ring of divine glyphs.
// The caster's form controls the number of echoes around the perimeter.
function counterSeal(foe) {
  const sigil = [
    "M-11 -10L-6 -5L0 -12L6 -5L11 -10L6 5L0 12L-6 5ZM-6 -1L0 4L6 -1",
    "M-15 -6L0 -1L15 -6L11 6L6 8L0 4L-6 8L-11 6ZM-8 1h2M6 1h2M-2 7L0 11L2 7",
    "M-14 0Q-6 -17 0 0T14 0Q6 17 0 0T-14 0Z",
    "M-7 0Q-10 -12 0 -12T7 0M-10 10Q-15 3 0 0Q15 3 10 10M-3 11L0 0L3 11",
    "M-12 -11L-12 2L0 11L12 2L12 -11L6 -6L6 1L0 5L-6 1L-6 -6ZM0 -12V0",
    "M-15 0Q-3 -10 15 0Q3 10 -15 0ZM0 -12L3 0L0 12L-3 0Z",
    "M-8 -8H8V8H-8ZM-3 -3H3V3H-3ZM-13 0H-8M8 0H13M0 -13V-8M0 8V13",
  ][foe.family];
  const count = 7 + foe.form;
  return `<svg class="counterSeal" viewBox="-150 -150 300 300" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round">
  ${list(count, (i) => `<path transform="rotate(${(360 * i) / count}) translate(0 -132)" d="${sigil}"/>`)}
  </svg>`;
}

// Browsing never changes the actual opponent, the victory record or the save.
function browseFoe(id = modelAt(d.rank).id, grade) {
  const foe = bestiary[id],
    current = modelAt(d.rank);
  const family = families[foe.family],
    isCurrent = foe === current;
  const rank = grade ?? (isCurrent ? variantIndex(d.rank) : 0);
  const [tier, color, boost] = variants[rank];
  const mask = d.victories[id] || 0;
  const caught = Object.keys(d.victories).length;
  const seals = Object.values(d.victories).reduce(
    (sum, bits) => sum + variants.filter((_, i) => bits & (1 << i)).length,
    0,
  );
  const owned = (v) => !!(mask & (1 << v));
  const preview = $(".beastPortrait"),
    panel = $("#panel5");
  const previous = panel.contains(document.activeElement)
    ? document.activeElement.getAttribute("data-key")
    : null;
  const active = (key, value) => `data-key="${key}" aria-pressed="${value}"`;
  const isLive = isCurrent && rank === variantIndex(d.rank);
  const percents = foePercents(foe, rank);
  preview.style.setProperty("--aura", color);
  preview.innerHTML = `
    <div class="specimen fullBeast" data-variant="${rank}">
      <i class="orbit"></i>${creatureHalo(rank)}${spriteOf(foe, rank)}
    </div>
    <div class="foeBio">
      <small>${foe.code} · ${tier}${isLive ? " · 当前对手" : owned(rank) ? " · 已降伏" : " · 预览"}</small>
      <h2>${foe.name}</h2>
      <b>神通　${foe.spell}</b>
      <p>${foe.story}</p>
    </div>`;
  const filters = families
    .map((f, k) => {
      const first = k === current.family ? current.id : k * 6;
      return btn(
        f.tag,
        `browseFoe(${first})`,
        "",
        active("family" + k, k === foe.family) +
          ` title="${f.code} · ${f.name}"`,
      );
    })
    .join("");
  const looks = bestiary
    .filter((m) => m.family === foe.family)
    .map((m) => {
      const wins = d.victories[m.id];
      const status = m === current ? "当前对手" : wins ? "已降伏" : "待降伏";
      return btn(
        spriteOf(m, 0) +
          `<strong>${m.name}</strong><small>${m.card || m.spell}</small>` +
          (m === current ? '<i class="nowFoe">当前</i>' : "") +
          (wins ? '<i class="foeWon">' + icon("check", 15) + "</i>" : ""),
        `browseFoe(${m.id})`,
        "foeCard",
        active("foe" + m.id, m === foe) +
          ` aria-label="${m.name}，${m.code}，${m.spell}，${status}"`,
      );
    })
    .join("");
  const tiers = variants
    .map(([name, color], v) =>
      btn(
        `<i class="sealDot"></i>${name}`,
        `browseFoe(${id},${v})`,
        "",
        active("tier" + v, v === rank) +
          ` data-lit="${owned(v)}" style="--tone:${color}" aria-label="${name}，${owned(v) ? "已降伏" : "待降伏"}"`,
      ),
    )
    .join("");
  panel.innerHTML = `
   <div class="codexHeading"><h3>${family.name} <small>${family.code}</small></h3><div class="foeProgress"><span>降伏 <b>${caught}</b>/${bestiary.length}</span><span>印记 <b>${seals}</b>/${bestiary.length * variants.length}</span></div></div>
   <div class="familyList" role="group" aria-label="异兽家族">${filters}</div>
   <div class="foeGrid" role="group" aria-label="${family.name}的六种形态">${looks}</div>
   <div class="tierStrip" role="group" aria-label="预览难度，实战获胜点亮印记">${tiers}</div>
   <div class="profileStats" aria-label="相对同等基础属性的倍率，已含难度加成">
   ${percents.map((p, i) => `<span>${statNames[i]} <b>${p}%</b></span>`).join("")}</div>
   <div class="codexHelp"><small>已含${tier} +${boost}% · 获胜点亮印记</small>
   ${btn("当前对手", "browseFoe()", "backToFoe", isLive ? "disabled" : 'data-key="current"')}</div>`;
  if (previous) {
    const key = previous === "current" ? "foe" + current.id : previous;
    panel.querySelector(`[data-key="${key}"]`)?.focus({ preventScroll: true });
  }
}
