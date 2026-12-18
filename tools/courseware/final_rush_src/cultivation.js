// A breakthrough changes the portrait and the draw weights. It never selects
// clothing or allocates practice to a school.
const forms = [
  { name: "小难梁", color: "#80edb8", idle: "一行开天" },
  { name: "牢梁", color: "#88dfed", idle: "破除死循环" },
  { name: "梁子", color: "#a0c4ff", idle: "万错归零" },
  { name: "梁圣", color: "#fff1b3", idle: "言出法随" },
  { name: "梁神", color: "#67deff", idle: "鲸鸣九霄" },
  { name: "梁祖", color: "#ffd073", idle: "万印归宗" },
];
const formIndex = (r) => Math.min(Math.floor(r / 3), forms.length - 1);
const formAt = (r) => forms[formIndex(r)];
const stageName = (r) =>
  (r < 18 ? ["一", "二", "三"][r % 3] : String(r - 14)) + "重";
const realmName = (r) => formAt(r).name + " · " + stageName(r);

// Each independent answer is one sample, regardless of score, equipment or
// combo. Keep the last 40 in order, including corrections and repeated practice.
const flowLimit = 40;
const disciplines = [
  [
    "#67ffac",
    "元",
    "输入一念，万象皆有回应。",
    ["一行开天", "回声引", "真言初现", "言出法随", "万象回响", "太初归元"],
  ],
  [
    "#ffbe55",
    "数",
    "天地为筹，星河自有定数。",
    ["心算诀", "余数归位", "四则合一", "一念降千金", "星轨推演", "算尽天机"],
  ],
  [
    "#d8a2ff",
    "字",
    "以字为经，以切片为纬。",
    ["拈字诀", "穿针引线", "一字千面", "天书无字", "万字成海", "经纬织天"],
  ],
  [
    "#54dfff",
    "象",
    "万物各归其位，诸象合一。",
    ["拾遗诀", "聚散有序", "一键万象", "万象归藏", "万模共鸣", "一叶藏海"],
  ],
  [
    "#ff8875",
    "流",
    "分岔处择路，循环中悟道。",
    ["转流诀", "破除死循环", "回环引", "乾坤易位", "逆流观海", "轮回无尽"],
  ],
  [
    "#eeed74",
    "一",
    "千次调用，皆循本心。",
    ["起式诀", "返本还原", "百川归一", "化繁为简", "一念千身", "万法归一"],
  ],
  [
    "#ff9bc8",
    "卷",
    "落笔成卷，前尘可溯。",
    ["落笔诀", "重开旧卷", "万卷入藏", "源火不熄", "天书传世", "万世留痕"],
  ],
  [
    "#85a5ff",
    "工",
    "引四方之力，成一门神通。",
    ["借力诀", "天工开物", "诸法相通", "权重普渡", "一鲸生万物", "大道无墙"],
  ],
];
function rememberPractice(z) {
  d.flow.push(z);
  if (d.flow.length > flowLimit) d.flow.shift();
}
function practiceProfile(imprint) {
  const counts = imprint?.counts ?? Array(8).fill(0);
  const priority = imprint?.priority ?? d.flow;
  if (!imprint) for (const z of d.flow) counts[z]++;
  // Earlier saves retain independent solutions but no trustworthy time order.
  // Show those proportions until the first new independent answer.
  if (!imprint && !d.flow.length)
    for (const q of bank) if (record(q).solo) counts[q.z]++;
  const total = counts.reduce((a, b) => a + b, 0);
  const sorted = counts
    .map((_, i) => i)
    .filter((i) => counts[i])
    .sort(
      (a, b) =>
        counts[b] - counts[a] ||
        priority.lastIndexOf(b) - priority.lastIndexOf(a),
    );
  return { counts, total, sorted, main: sorted[0] };
}
// Save the player's actual loadout and distribution, not a template for a
// particular stage. Only the original eighteen small realms have archive slots.
function keepImprint(r, profile = practiceProfile(), gear = d.gear) {
  if (r >= forms.length * 3) return;
  const { counts, sorted } = profile;
  d.imprints[r] = {
    gear: gear.slice(),
    counts,
    priority: [...sorted].reverse(),
  };
}
function validImprints(book, rank) {
  return (
    book &&
    typeof book === "object" &&
    !Array.isArray(book) &&
    Object.entries(book).every(
      ([key, v]) =>
        /^(?:[0-9]|1[0-7])$/.test(key) &&
        +key < rank &&
        v &&
        Array.isArray(v.gear) &&
        v.gear.length <= gearSlots.length &&
        v.gear.every(
          (i) => Number.isInteger(i) && i >= 0 && i < relics.length,
        ) &&
        Array.isArray(v.counts) &&
        v.counts.length === 8 &&
        v.counts.every(
          (count) =>
            Number.isInteger(count) && count >= 0 && count <= bank.length,
        ) &&
        Array.isArray(v.priority) &&
        v.priority.length <= 8 &&
        v.priority.every((z) => Number.isInteger(z) && z >= 0 && z < 8),
    )
  );
}
function artAt(r, mix = practiceProfile()) {
  const line = disciplines[mix.main];
  if (!line) return ["静修", "静", formAt(r).idle, "静心入定，万籁归寂。"];
  return [schools[mix.main], line[1], line[3][formIndex(r)], line[2]];
}
function auraColor(mix = practiceProfile()) {
  return disciplines[mix.main]?.[0] ?? "#83e7ff";
}
const outfits = {
  2: 1,
  5: 2,
  13: 3,
  19: 4,
  23: 5,
  24: 6,
  25: 7,
  29: 8,
  30: 9,
  31: 10,
  32: 11,
  33: 12,
};
const gems = [0, 1, 4, 6, 11, 15, 17, 18, 22];
const ranks = ["凡品", "灵品", "玄品", "地品", "天品", "仙品", "圣品"];
// Inventory keys stay stable across versions, including buffs and star counts.
const relics = [
  ["通讯银羽", 0, "0", 12],
  ["浮点芯坠", 0, "1", 12],
  ["玄色立领", 0, "2", 12],
  ["源码灵剑", 0, "3", 12],
  ["分支金钥", 0, "4", 12],
  ["鲸海玄袍", 1, "5", 18],
  ["读写玉珏", 1, "6", 18],
  ["传音银毫", 1, "7", 18],
  ["解密天书", 1, "池", 15],
  ["星轨轮", 2, "4", 25],
  ["天机秘匣", 2, "3", 25],
  ["踏云佩", 2, "5", 25],
  ["概率骰子", 2, "暴", 5],
  ["祖龙冕服", 3, "67", 35],
  ["递归玉玺", 3, "5", 35],
  ["运算星盘", 3, "1", 35],
  ["深潜鲸珠", 3, "池", 40],
  ["明鉴灵眼", 4, "提示", 0],
  ["两仪环佩", 4, "04", 40],
  ["云鹤道袍", 4, "编", 30],
  ["切片玉简", 5, "23", 45],
  ["霜华权杖", 5, "全", 28],
  ["不灭龙心", 6, "护", 0],
  ["金莲天衣", 6, "全", 35],
  ["星河云衫", 2, "14", 24],
  ["紫霄鹤氅", 5, "编", 48],
  ["霜华仙珏", 5, "05", 46],
  ["焚天神羽", 4, "67", 42],
  ["鸿蒙道莲", 6, "全", 36],
  ["赤羽凤衣", 5, "34", 48],
  ["银翎短褂", 0, "07", 12],
  ["秘钥风衣", 1, "4", 18],
  ["天机道服", 2, "3", 24],
  ["九尾灵袍", 3, "暴", 8],
  ["涅槃羽心", 5, "46", 46],
  ["莲华玉心", 6, "全", 32],
];
// Set pieces are in the same order as the visible sockets. Items 0..23
// keep their historical save keys and training effects.
const gearSlots = ["衣服", "靴子", "披风", "武器", "饰品"];
const sets = [
  ["零号协议", 2, 3, 1, 0, 1, 2, "夜行短靴", "矩阵斗篷", "源码重构"],
  ["风隼传音", 30, 7, 0, 0, 0, 1, "银隼轻履", "飞羽披肩", "长空回响"],
  ["鲸海潮生", 5, 16, 6, 1, 2, 0, "沧浪靴", "鲸落披风", "四海听潮"],
  ["千机密钥", 31, 8, 4, 1, 1, 0, "铜锁行靴", "秘钥披风", "天门洞开"],
  ["周天星轨", 24, 9, 15, 2, 0, 2, "逐月履", "银河星幕", "斗转星移"],
  ["天工造化", 32, 10, 11, 2, 2, 1, "机巧战靴", "铜轮披风", "天工重铸"],
  ["龙御九霄", 13, 14, 22, 3, 0, 1, "游龙皂靴", "逆鳞龙氅", "真龙敕令"],
  ["九尾幻境", 33, 12, 17, 3, 1, 2, "幻影狐靴", "夜狐披风", "万象归虚"],
  ["云中白鹤", 19, 20, 18, 4, 2, 0, "鹤羽云履", "鹤舞披风", "鹤唳九天"],
  ["霜华紫霄", 25, 21, 26, 5, 2, 1, "踏雪仙靴", "霜雪仙氅", "玄冰封界"],
  ["朱雀焚天", 29, 27, 34, 5, 1, 0, "流火靴", "赤焰凤披", "凤凰涅槃"],
  ["鸿蒙金莲", 23, 28, 35, 6, 0, 2, "步莲圣履", "金莲圣披", "莲开万界"],
].map(
  ([name, gown, weapon, pin, level, main, second, boot, cape, art], index) => {
    const value = [12, 18, 25, 35, 40, 46, 35][level];
    return {
      name,
      main,
      second,
      level,
      art,
      boot,
      cape,
      value,
      pieces: [gown, 36 + index, 48 + index, weapon, pin],
    };
  },
);
for (const [i, set] of sets.entries())
  relics.push([
    set.boot,
    set.level,
    set.level === 6 ? "全" : String(i % 8),
    set.value,
  ]);
for (const [i, set] of sets.entries())
  relics.push([
    set.cape,
    set.level,
    set.level === 6 ? "全" : String((i + 3) % 8),
    set.value,
  ]);
const setOf = (id) => sets.find((s) => s.pieces.includes(id));
const gearKind = (id) => setOf(id).pieces.indexOf(id);
const wornAt = (slot, gear = d.gear) =>
  gear.find((id) => gearKind(id) === slot);
const shownLook = (gear = d.gear) => outfits[wornAt(0, gear)] ?? 0;
const setCount = (set, gear = d.gear) =>
  gear.filter((i) => set.pieces.includes(i)).length;
const setLevels = [2, 3, 5];
function setPerks(set) {
  return [
    [set.main, 8 + set.level],
    [set.second, 12 + 2 * set.level],
    [-1, 10 + set.level * 2],
  ];
}
function setBenefits(gear = d.gear) {
  const bonus = [0, 0, 0];
  for (const set of sets) {
    const n = setCount(set, gear);
    if (n < 2) continue;
    setPerks(set).forEach(([attr, value], i) => {
      if (n >= setLevels[i])
        for (let k = 0; k < 3; k++)
          if (k === attr || attr === -1) bonus[k] += value;
    });
  }
  return bonus;
}
// One row sets the cumulative requirement, unit price and base rates per
// thousand. The pull that completes a tier still uses its price and odds.
const machineTiers = [
  { at: 0, price: 100, weights: [580, 320, 100, 0, 0, 0, 0] },
  { at: 20, price: 180, weights: [350, 380, 220, 50, 0, 0, 0] },
  { at: 70, price: 300, weights: [200, 310, 330, 130, 30, 0, 0] },
  { at: 180, price: 480, weights: [80, 230, 350, 230, 90, 20, 0] },
  { at: 450, price: 720, weights: [0, 140, 320, 300, 170, 65, 5] },
  { at: 1000, price: 1000, weights: [0, 0, 250, 350, 250, 135, 15] },
  { at: 2000, price: 1400, weights: [0, 0, 0, 350, 370, 250, 30] },
];
const gradePool = ranks.map((_, grade) =>
  relics.flatMap(([, g], i) => (g === grade ? [i] : [])),
);
// Every draw, including duplicates and tickets, leaves one permanent copy.
// Reclaimed items are the only copies that did not come from the machine.
const drawCount = (state = d) =>
  relics.reduce((n, _, i) => n + (state.inv[i] || 0), 0) -
  state.recalled.length;
const machineLevel = (count = drawCount()) =>
  Math.max(
    d.machineFloor,
    machineTiers.findLastIndex((tier) => count >= tier.at),
  );

// With a fixed batch, quote the entire order before charging anything.
// With a fixed budget, count affordable pulls in at most seven price bands.
// Ordinary tickets pay for the first positions, including any tier crossings.
function drawQuote(requested, budget = Infinity) {
  const start = drawCount(),
    tickets = Math.min(d.tickets, requested),
    portions = [];
  let pulls = tickets,
    cash = 0;
  while (pulls < requested) {
    const index = machineLevel(start + pulls);
    const price = machineTiers[index].price;
    const available = (machineTiers[index + 1]?.at ?? Infinity) - start - pulls;
    const count = Math.min(
      requested - pulls,
      available,
      Math.floor((budget - cash) / price),
    );
    if (!count) break;
    portions.push({ count, price });
    cash += count * price;
    pulls += count;
  }
  return {
    tickets,
    cash,
    pulls,
    portions,
    crosses:
      machineLevel(start) !== machineLevel(start + Math.max(0, pulls - 1)),
  };
}
const goldUnlocked = () => machineLevel() >= 3;
const boostedGrade = (level) =>
  Math.min(5, machineTiers[level].weights.findLastIndex(Boolean));
function baseWeights(r, level = machineLevel()) {
  const weights = machineTiers[level].weights.slice();
  const shift = 4 * Math.min(17, r);
  weights[weights.findIndex(Boolean)] -= shift;
  weights[boostedGrade(level)] += shift;
  return weights;
}
const drawFloor = (gold = false) =>
  gold ? 5 : d.big >= 39 ? boostedGrade(machineLevel()) : d.small >= 9 ? 2 : 0;
// Guarantees lift only the mass below the promised quality. Locked qualities
// stay locked and the chance of a saint stays exactly the published rate.
function drawRates(rank, floor = 0, level = machineLevel()) {
  const weights = baseWeights(rank, level);
  if (weights[floor]) {
    for (let g = 0; g < floor; g++) {
      weights[floor] += weights[g];
      weights[g] = 0;
    }
  }
  return weights.map((w) => w / 1000);
}
function pickGrade(rates, sample = Math.random()) {
  const roll = Math.min(999, Math.floor(sample * 1000));
  let cumulative = 0;
  for (const [g, p] of rates.entries()) {
    cumulative += Math.round(p * 1000);
    if (roll < cumulative) return g;
  }
  throw Error("抽取概率总和错误");
}
function drawOne(gold = false) {
  if (gold && !goldUnlocked()) return null;
  const level = machineLevel();
  const grade = pickGrade(drawRates(d.rank, drawFloor(gold), level));
  d.small = grade >= 2 ? 0 : d.small + 1;
  d.big = grade >= boostedGrade(level) ? 0 : d.big + 1;
  const pool = gradePool[grade];
  const id = pool[Math.floor(Math.random() * pool.length)];
  d.inv[id] = (d.inv[id] || 0) + 1;
  return { id, count: d.inv[id], level };
}
