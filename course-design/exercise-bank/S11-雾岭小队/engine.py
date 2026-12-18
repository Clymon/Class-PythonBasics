"""雾岭小队的课堂战斗规则。每次模拟都从满生命开始，顺序固定。"""
from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from random import Random
from types import MappingProxyType
from typing import Callable


@dataclass(frozen=True)
class Role:
    hp: int
    attack: int
    skill: str
    kind: str
    damage_type: str
    physical_resist: int
    spell_resist: int
    unlock: int
    art: str
    effect: str

    @property
    def budget(self):
        return self.hp + 2 * self.attack


ROLES = {
    "牧师": Role(14,3,"治疗术","治疗","法术",0,0,1,"medic","治疗术给指定伤员最多回复 6 点，省略目标时选生命比例最低的伤员，不受物抗和法抗影响；无人受伤时使用惩击。"),
    "猎人": Role(12,7,"瞄准射击","远程","物理",0,0,1,"ranger","普攻受物抗减伤。课堂技能瞄准射击穿透目标物抗。"),
    "战士": Role(24,4,"重击","近战","物理",2,0,2,"guard","物抗 2，适合抵挡物理攻击。重击使本次攻击加 2。"),
    "法师": Role(12,5,"炎爆术","魔法","法术",0,0,3,"fire","火球与炎爆术都结算法抗。施放炎爆术时攻击加 2。"),
    "圣骑士": Role(15,5,"审判","近战","物理",0,3,4,"tide","法抗 3。普攻为物理，审判切换为法术并使本次攻击加 2。"),
    "盗贼": Role(17,5,"背刺","近战","物理",0,0,5,"vine","近身攻击结算物抗。背刺使本次攻击加 2。"),
    "炼金师": Role(16,6,"腐蚀瓶","远程","法术",0,1,7,"alchemist","可用腐蚀瓶远程攻击，也能用应急药雾为一名队员回血。"),
    "鼓手": Role(18,4,"振奋鼓","治疗","法术",1,0,8,"drummer","振奋鼓给一名伤员回血，战鼓齐鸣给所有伤员回血。"),
    "占星师": Role(15,7,"星落","魔法","法术",0,2,9,"astrologer","轮流用星落和星芒输出，冷却时用星光攻击。"),
}
CHARMS = ("铁徽", "磨刀石")
BOW = "短弓"
POTION = "治疗药水"
NORMAL_MOVES = {"战士":("普攻","melee"), "猎人":("射箭","arrow"), "牧师":("惩击","staff"),
                "法师":("火球","fire"), "圣骑士":("普攻","melee"), "盗贼":("普攻","melee"),
                "炼金师":("投瓶","potion"), "鼓手":("鼓击","drum"), "占星师":("星光","stars")}

@dataclass(frozen=True)
class Skill:
    role: str
    unlock: int
    cooldown: int
    automatic: bool
    description: str
    animation: str
    bonus: int = 0
    pierces: bool = False
    healing: int = 0
    group: bool = False


SKILLS = {
    "瞄准射击": Skill("猎人",3,1,False,"单体物理，穿透物抗","pierce",pierces=True),
    "治疗术": Skill("牧师",3,1,False,"指定一名伤员最多回复 6 点，省略目标时选择生命比例最低者","heal",healing=6),
    "重击": Skill("战士",3,1,False,"单体物理，攻击加 2","shield",2),
    "炎爆术": Skill("法师",3,1,False,"单体法术，攻击加 2","fire",2),
    "审判": Skill("圣骑士",4,1,False,"单体法术，攻击加 2","judgement",2),
    "背刺": Skill("盗贼",5,1,False,"单体物理，攻击加 2","backstab",2),
    "破甲斩": Skill("战士",4,2,True,"单体物理，穿透物抗","shield",pierces=True),
    "寒冰箭": Skill("法师",5,2,True,"单体法术，攻击加 1","ice",1),
    "群体治疗": Skill("牧师",6,2,True,"全部存活伤员各回复最多 4 点","heal",healing=4,group=True),
    "火焰波": Skill("火种侍卫",6,2,True,"法术攻击全体存活队员","fire",group=True),
    "腐蚀瓶": Skill("炼金师",7,1,False,"单体法术，攻击加 3","potion",3),
    "应急药雾": Skill("炼金师",7,2,False,"单体治疗，最多回复 7 点","rhythm",healing=7),
    "振奋鼓": Skill("鼓手",8,1,False,"单体治疗，最多回复 7 点","rhythm",healing=7),
    "战鼓齐鸣": Skill("鼓手",8,2,False,"全部存活伤员各回复最多 4 点","rhythm",healing=4,group=True),
    "星落": Skill("占星师",9,2,False,"单体法术，攻击加 4","stars",4),
    "星芒": Skill("占星师",9,1,False,"单体法术，攻击加 2","stars",2),
}


def equipment_kind(name):
    if type(name) is not str:
        return ""
    if name in SKILLS and SKILLS[name].role in ROLES:
        return "技能"
    if name in CHARMS:
        return "饰品"
    if name == BOW:
        return "武器"
    if name == POTION:
        return "物品"
    return ""


def hero_skills(hero, index):
    if hero.gear is not None:
        return tuple(name for name in hero.gear if equipment_kind(name) == "技能"
                     and SKILLS[name].role == hero.role and SKILLS[name].unlock <= index + 1)
    return tuple(name for name, skill in SKILLS.items()
                 if skill.role == hero.role and skill.unlock <= index + 1
                 and (skill.automatic or name == hero.skill))


@dataclass(frozen=True, slots=True)
class UnitState:
    """按阵位读取的本次行动快照。hp 是当前生命；max_hp 来自初始配点。"""
    name: str
    role: str
    hp: int
    max_hp: int
    slot: int
    attack: int
    gear: tuple
    cooldowns: MappingProxyType

    @property
    def row(self):
        return "前排" if self.slot < 3 else "后排"


def board_snapshot(units, lives, gear, clocks):
    slots = [None] * 6
    for unit, hp, equipped, clock in zip(units, lives, gear, clocks):
        slots[unit.slot] = UnitState(unit.name, unit.role, hp, unit.hp, unit.slot, unit.attack,
                                     equipped, MappingProxyType(clock.copy()))
    return tuple(slots)


def action_fields(intent):
    if type(intent) is not dict or "动作" not in intent:
        raise ValueError('请返回含“动作”的字典，例如 {"动作": "普攻"}。')
    for key in intent:
        if type(key) is not str or key not in ("动作", "目标"):
            raise ValueError(f'多出了键 {config_value(key)}。字典可写“动作”和“目标”，目标可省略。')
    move = intent["动作"]
    if type(move) is not str or not move.strip():
        raise ValueError('“动作”要填动作名称，例如“普攻”。')
    name = intent.get("目标")
    if "目标" in intent and (type(name) is not str or not name.strip()):
        raise ValueError('“目标”要填卡片上的角色名。想让游戏代选，请省略“目标”这一项。')
    return move, name


def select_targets(hero, move, name, state):
    skill = SKILLS.get(move)
    healing = move == POTION or (skill and skill.healing)
    side = "我方" if healing else "敌方"
    cards = [card for card in state[side] if card is not None]
    alive = [card for card in cards if card.hp > 0]
    legal = [card for card in alive if card.hp < card.max_hp] if healing else alive
    if skill and skill.group:
        if name is not None:
            raise ValueError(f"「{move}」会作用于全体伤员，请省略单个目标。")
        return tuple(card.slot for card in legal)
    melee = not healing and hero.kind == "近战" and move != "审判"
    if melee and any(card.slot < 3 for card in alive):
        legal = [card for card in alive if card.slot < 3]
    if name is None:
        if healing:
            return (min(legal, key=lambda card: Fraction(card.hp, card.max_hp)).slot,)
        return (legal[0].slot,)
    target = next((card for card in cards if card.name == name), None)
    if target is None:
        raise ValueError(f"{side}没有名为「{name}」的角色。请核对卡片上的名字，或省略目标让游戏代选。")
    if target.hp == 0:
        raise ValueError(f"「{name}」已经倒下，请选择存活的目标。")
    if healing and target.hp == target.max_hp:
        raise ValueError(f"「{name}」的生命已满，请选择受伤的队友。")
    if target not in legal:
        raise ValueError(f"「{name}」在后排，敌方前排仍有人。{hero.role}的{move}只能近身攻击。")
    return (target.slot,)


def resolve_action(hero, intent, state, index):
    if hero.gear is None and type(intent) is str:
        move, name = intent, None  # 保留旧版已保存作业的字符串动作。
    else:
        move, name = action_fields(intent)
    if move == POTION:
        if move not in state["可用物品"]:
            raise ValueError("治疗药水无法使用。请检查是否在出战前装备、本场是否已经用过、我方是否有伤员。")
    elif move != "普攻" and move not in state["可用技能"]:
        skill = SKILLS.get(move)
        if skill is None:
            raise ValueError(f"无法识别动作 {config_value(move)}。请填写普攻、可用技能或可用物品的名称。")
        if skill.role != hero.role:
            raise ValueError(f"「{move}」属于{skill.role}，当前是{hero.role}。")
        if skill.unlock > index + 1:
            raise ValueError(f"「{move}」在第 {skill.unlock} 关解锁，当前是第 {index+1} 关。")
        if move not in state["技能冷却"]:
            if hero.gear is None:
                raise ValueError(f"该角色还未学习「{move}」。请在旧版编队中调用 learn。")
            raise ValueError(f"当前角色没有装备「{move}」。请在编队中调用 equip。")
        if state["技能冷却"][move]:
            raise ValueError(f"「{move}」冷却中，还须等待 {state['技能冷却'][move]} 回合。")
        raise ValueError(f"「{move}」需要治疗目标，当前没有存活伤员。")
    return move, select_targets(hero, move, name, state)


def invalid_intent(hero, intent, state, index):
    try:
        resolve_action(hero, intent, state, index)
    except ValueError as error:
        return str(error)
    return ""


def advance_cooldowns(clock, selected):
    for name in clock:
        clock[name] = SKILLS[name].cooldown if name == selected else max(0, clock[name] - 1)


# 已保存的旧编队在读入边界转换，新工程始终展示 MT 职业和技能名。
LEGACY_ROLES = {"医师":"牧师","游侠":"猎人","盾卫":"战士","焰术师":"法师","潮术师":"圣骑士","藤术师":"盗贼"}
LEGACY_SKILLS = {"包扎":"治疗术","穿甲箭":"瞄准射击","盾击":"重击","炎爆":"炎爆术","潮涌":"审判","缠藤":"背刺"}


def attack_type(role, skill=""):
    if role == "圣骑士" and skill == "审判":
        return "法术"
    return ROLES[role].damage_type


def mitigation(damage_type, target):
    if damage_type == "物理":
        return target.physical_resist, f"物抗 {target.physical_resist}"
    return target.spell_resist, f"法抗 {target.spell_resist}"


@dataclass(frozen=True)
class Fighter:
    """保存学生实例的本场初始数值。回合中的受伤和治疗单独记录。"""
    name: str
    role: str
    hp: int
    attack: int
    skill: str = ""
    charm: str = ""
    slot: int | None = None
    gear: tuple | None = None

    def __post_init__(self):
        if type(self.gear) is tuple:
            charm = next((n for n in self.gear if type(n) is str and n in CHARMS), "")
            skill = next((n for n in self.gear if equipment_kind(n) == "技能" and not SKILLS[n].automatic), "")
            object.__setattr__(self, "charm", charm)
            object.__setattr__(self, "skill", skill)

    def choose_action(self, state):
        ready = state["可用技能"]
        if state["受伤人数"] >= 2 and "群体治疗" in ready:
            return {"动作": "群体治疗"}
        return {"动作": next((name for name in ready if name != "群体治疗"), "普攻")}

    @property
    def kind(self):
        return ROLES[self.role].kind

    @property
    def damage_type(self):
        return attack_type(self.role,self.skill)


@dataclass(frozen=True)
class Opponent:
    slot: int
    name: str
    hp: int
    attack: int
    physical_resist: int
    spell_resist: int = 0
    role: str = "战士"
    art: str = "enemy"
    animation: str = "slam"
    group_skill: str = ""
    pattern: tuple[str, ...] = ()
    target_row: str = "前排"
    boss: bool = False
    heal_amount: int = 0
    normal_move: str = ""

    @property
    def kind(self):
        return ROLES[self.role].kind if self.role in ROLES else "近战"

    @property
    def damage_type(self):
        if self.role not in ROLES:
            return "物理"
        skill = "审判" if self.animation==SKILLS["审判"].animation else ""
        return attack_type(self.role,skill)


def action_order(team, enemies):
    """每回合先我方后敌方，各方按阵位顺序行动。"""
    allies = sorted(range(len(team)), key=lambda index: team[index].slot)
    foes = sorted(range(len(enemies)), key=lambda index: enemies[index].slot)
    return tuple(allies) + tuple(-1-index for index in foes)


def enemy_intent(foe, round, clock=None, *, wounded=False):
    """公开的敌方行动预告，与正式结算使用同一规则。"""
    if foe.pattern:
        return foe.pattern[(round-1) % len(foe.pattern)]
    if foe.group_skill and not (clock or {}).get(foe.group_skill, 0):
        return foe.group_skill
    if foe.heal_amount and wounded:
        return "愈合孢粉"
    if foe.normal_move:
        return foe.normal_move
    return "火球" if foe.animation == "fire" else "普攻"


@dataclass(frozen=True)
class Stage:
    title: str
    enemies: tuple
    rounds: int
    slots: int
    goal: str
    hint: str
    seed: int = 12

    def __post_init__(self):
        slots = [enemy.slot for enemy in self.enemies]
        if not slots or len(set(slots)) != len(slots) or any(type(s) is not int or not 0 <= s < 6 for s in slots):
            raise ValueError("敌方需在 0 至 5 号阵位分别放置 1 至 6 名敌人。")
        object.__setattr__(self, "enemies", tuple(sorted(self.enemies, key=lambda enemy: enemy.slot)))

    @property
    def hp(self):
        return sum(enemy.hp for enemy in self.enemies)

    @property
    def enemy(self):
        return self.enemies[0].name

    @property
    def attack(self):
        return self.enemies[0].attack


STAGES = (
    Stage("雾口报到", (Opponent(1, "试炼木偶", 12, 2, 0, role="训练木偶", art="dummy"),), 3, 1,
          "派 1 名队员，在 3 回合内击倒试炼木偶。", "先争取三回合通关，再试试能否用两箭击倒 12 血木偶。"),
    Stage("石桥列阵", (Opponent(1, "石桥哨兵", 29, 14, 0),), 3, 2,
          "派 2 名不同职业的队员分站前后排，在 3 回合内击倒哨兵，后排队员存活。", "敌人先打编号最小的存活角色。观察谁在第 1 回合倒下。"),
    Stage("裂甲石门", (Opponent(1, "石甲卫", 18, 7, 4),
                         Opponent(4, "石门弩手", 4, 2, 0, role="猎人", art="ranger", animation="arrow")), 4, 2,
          "用攻击技能命中敌人至少 1 次，并在 4 回合内击倒两名敌人。", "比较猎人普攻和瞄准射击命中同一目标的伤害。"),
    Stage("风口守线", (Opponent(1, "风口石像", 29, 15, 1),
                         Opponent(4, "风口斥候", 4, 2, 0, role="猎人", art="ranger", animation="arrow", target_row="后排")), 4, 2,
          "让饰品至少增加一次伤害或抵挡一次伤害，并在 4 回合内击倒两名敌人。", "石像攻击前排，斥候优先射后排。比较铁徽给前排战士佩戴后的变化。"),
    Stage("钟楼竞速", (Opponent(1, "钟楼守卫", 25, 6, 5, 0),
                         Opponent(4, "符文法师", 8, 3, 0, 4, "法师", "fire", "fire")), 4, 6,
          "在 4 回合内击倒钟楼守卫和符文法师。", "钟楼守卫物抗 5、法抗 0。后排符文法师物抗 0、法抗 4。根据抗性分配攻击目标。"),
    Stage("山巅决战", (Opponent(1, "山巅领主", 42, 8, 1, 0, pattern=("蓄力", "雷震", "普攻"), boss=True),
                       Opponent(4, "火种侍卫", 13, 4, 0, 3, "法师", "fire", "fire", "火焰波")), 6, 6,
          "至少派 3 名队员，在 6 回合内击倒两名敌人，获胜时全员存活。", "领主依次蓄力、雷震全队、普攻前排，三回合循环。远程可优先击倒后排火种侍卫，治疗需应对全队受伤。"),
    Stage("营地清剿", (
        Opponent(1, "苔甲卫", 44, 8, 4, art="moss_guard"),
        Opponent(4, "荧灯蛾", 15, 4, 0, 1, role="法师", art="lantern_moth",
                 animation="potion", heal_amount=7, normal_move="孢粉弹"),
    ), 6, 6, "在 6 回合内击倒苔甲卫和荧灯蛾。",
          "荧灯蛾给存活伤员回复最多 7 点。让能施法或远程攻击的队员点名后排。"),
    Stage("雷鼓岗", (
        Opponent(1, "雷鼓兽", 48, 9, 1, art="drum_beast", pattern=("蓄力", "震鼓", "撞击")),
        Opponent(4, "石翼鸦", 17, 4, 1, role="猎人", art="stone_raven", animation="dive",
                 target_row="后排", normal_move="俯冲"),
    ), 6, 6, "在 6 回合内击倒雷鼓兽和石翼鸦。",
          "雷鼓兽蓄力后用震鼓打全队，石翼鸦优先攻击后排。观察行动预告，安排群疗。"),
    Stage("星陨塔", (
        Opponent(1, "铜面护卫", 28, 7, 3, 1, art="bronze_guard"),
        Opponent(4, "引雷术士", 50, 9, 0, 1, role="法师", art="storm_mage", animation="lightning",
                 pattern=("引雷",), target_row="随机", boss=True),
    ), 7, 6, "在 7 回合内击倒引雷术士和铜面护卫。",
          "引雷术士从存活队员中随机选一名目标。同一阵容与行动每次可以复现，按实际伤势治疗。"),
)


@dataclass(frozen=True)
class Event:
    round: int
    actor: int
    target: int
    text: str
    hp: tuple
    enemy_hp: int
    animation: str
    damage_type: str
    relation: str
    enemy_lives: tuple
    move: str
    targets: tuple
    cooldowns: tuple
    enemy_cooldowns: tuple
    items: tuple = ()


@dataclass
class Result:
    won: bool
    reason: str
    events: list
    stars: int = 0
    star_details: tuple = ()


@dataclass(frozen=True)
class StarGoal:
    text: str
    measure: Callable[[list[Fighter], Result], tuple[bool, str]]


def finish_in(limit):
    def check(team, result):
        turn = result.events[-1].round
        return turn <= limit, f"本场用时 {turn} 回合"
    return StarGoal(f"在 {limit} 回合内获胜", check)


def point_limit(limit):
    def check(team, result):
        spent = sum(hero.hp + 2 * hero.attack for hero in team)
        return spent <= limit, f"实际配点 {spent} 点，上限 {limit} 点"
    return StarGoal(f"全队配点不超过 {limit} 点并获胜", check)


def survivors(team, result):
    count = sum(hp > 0 for hp in result.events[-1].hp)
    return count == len(team), f"存活 {count}/{len(team)} 人"


def without_role(role):
    def check(team, result):
        count = sum(hero.role == role for hero in team)
        return count == 0, f"上场{role} {count} 人"
    return StarGoal(f"在没有{role}的情况下获胜", check)


def roster_limit(limit, *, exact=False):
    def check(team, result):
        count = len(team)
        return (count == limit if exact else count <= limit), f"实际上场 {count} 人"
    label = "恰好" if exact else "最多"
    return StarGoal(f"{label}派 {limit} 名队员获胜", check)


def defeat_ember_by_two(team, result):
    enemy_index = next((i for i, enemy in enumerate(STAGES[5].enemies) if enemy.name == "火种侍卫"), None)
    if enemy_index is None:
        return False, "本场未遇到火种侍卫"
    turn = next((event.round for event in result.events if event.enemy_lives[enemy_index] == 0), None)
    actual = "火种侍卫仍存活" if turn is None else f"第 {turn} 回合击倒火种侍卫"
    return turn is not None and turn <= 2, actual


def heal_with_drums(team, result):
    count = max((len(event.targets) for event in result.events if event.move == "战鼓齐鸣"), default=0)
    return count >= 2, f"战鼓齐鸣最多一次治疗 {count} 人"


def three_or_fewer_alive(team, result):
    all_alive, detail = survivors(team, result)
    return len(team) <= 3 and all_alive, f"实际上场 {len(team)} 人，{detail}"


ALL_ALIVE = StarGoal("获胜时，所有上场队员都存活", survivors)
BONUS_GOALS = (
    (finish_in(2), point_limit(20)),
    (ALL_ALIVE, point_limit(47)),
    (finish_in(3), without_role("战士")),
    (ALL_ALIVE, without_role("猎人")),
    (finish_in(3), roster_limit(2)),
    (StarGoal("在前 2 回合击倒火种侍卫并获胜", defeat_ember_by_two), roster_limit(3, exact=True)),
    (finish_in(4), roster_limit(3)),
    (StarGoal("用一次战鼓齐鸣给至少 2 名队员回血并获胜", heal_with_drums),
     StarGoal("最多派 3 名队员获胜，且全员存活", three_or_fewer_alive)),
    (ALL_ALIVE, roster_limit(3)),
)


def star_goals(index):
    return (STAGES[index].goal, *(goal.text for goal in BONUS_GOALS[index]))


def score_battle(index, team, result):
    last = result.events[-1]
    stars = int(result.won)
    first = "已完成通关目标" if result.won else f"未通关，敌方剩 {last.enemy_hp} 血"
    details = [first]
    for required, goal in enumerate(BONUS_GOALS[index], start=1):
        met, actual = goal.measure(team, result)
        details.append(actual)
        if stars == required and met:
            stars += 1
    return stars, tuple(details)


def occupied_slots(entries):
    """新名单按格编号；旧工程的紧凑短名单仍用原来的前/后/后站位。"""
    if not isinstance(entries, list) or len(entries) > 6:
        raise ValueError("编队需要一份最多六格的列表，前排 [0–2]、后排 [3–5]，空格写 None。")
    slots = (0, 3, 4) if len(entries) <= 3 and all(item is not None for item in entries) else range(len(entries))
    occupied = [(slot, item) for slot, item in zip(slots, entries) if item is not None]
    if not occupied:
        raise ValueError("阵位全空。请把至少一个 Hero 实例放进名单，其余阵位可以保留 None。")
    return occupied


def positioned_team(team):
    occupied = occupied_slots(team)
    heroes = [hero for slot, hero in occupied]
    if any(not isinstance(hero, Fighter) for hero in heroes):
        raise ValueError("阵位只能放置 Hero 创建的角色或 None。")
    if len({id(hero) for hero in heroes}) != len(heroes):
        raise ValueError("同一对象出现了两次。请分别调用 Hero(...) 创建队员。")
    positioned = [replace(hero, slot=slot) if hero.slot is None else hero for slot, hero in occupied]
    slots = [hero.slot for hero in positioned]
    if any(type(slot) is not int or not 0 <= slot < 6 for slot in slots) or len(set(slots)) != len(slots):
        raise ValueError("角色必须分占 0 至 5 号的不同阵位。")
    return sorted(positioned, key=lambda hero: hero.slot)


@dataclass(frozen=True)
class RuleIssue:
    slots: tuple
    field: str
    message: str
    short: str = ""
    gear_index: int | None = None


def config_value(value):
    if type(value) is str:
        return repr(value[:24]) + ('…' if len(value) > 24 else '')
    if value is None or type(value) in (bool, float) or (type(value) is int and value.bit_length() < 128):
        return repr(value)
    return f'〈{type(value).__name__}〉'


def gear_issues(hero, index):
    slots = (hero.slot,)
    if type(hero.gear) is not tuple:
        yield RuleIssue(slots, "gear", "装备清单格式错误，请在每名角色自己的列表里保存装备名。")
        return
    occupied = set()
    for i, name in enumerate(hero.gear):
        kind = equipment_kind(name)
        if not kind:
            yield RuleIssue(slots, "gear", f"无法识别装备 {config_value(name)}，请核对名称。", gear_index=i)
            continue
        position = name if kind == "技能" else kind
        if position in occupied:
            message = f"同一个技能「{name}」只能装一次。" if kind == "技能" else f"每名角色只有一个{kind}位置，又装了「{name}」。"
            yield RuleIssue(slots, "gear", message, gear_index=i)
        occupied.add(position)
        skill = SKILLS[name] if kind == "技能" else None
        role = skill.role if skill else ("猎人" if name == BOW else "")
        unlock = skill.unlock if skill else (4 if kind == "饰品" else 2)
        if role and hero.role != role:
            yield RuleIssue(slots, "gear", f"「{name}」需要{role}，{hero.name}的职业是{hero.role}。", gear_index=i)
        if index is not None and index+1 < unlock:
            yield RuleIssue(slots, "gear", f"「{name}」第 {unlock} 关开放，当前是第 {index+1} 关。", gear_index=i)


def role_issues(hero, index):
    """每个问题指向实际阵位。单项非法时继续检查其余独立字段。"""
    slots = (hero.slot,)
    role = ROLES.get(hero.role) if type(hero.role) is str else None
    if type(hero.name) is not str or not 1 <= len(hero.name.strip()) <= 8 or not hero.name.isprintable():
        yield RuleIssue(slots, "name", f"角色名是 {config_value(hero.name)}。请填写 1 至 8 个可显示字符，至少包含一个非空格字符。")
    if role is None:
        choices = "、".join(name for name,r in ROLES.items() if index is None or r.unlock <= index + 1)
        yield RuleIssue(slots, "role", f"职业名 {config_value(hero.role)} 无法识别。当前可用职业有{choices}。")
    elif index is not None and role.unlock > index + 1:
        yield RuleIssue(slots, "role", f"{hero.role}在第 {role.unlock} 关开放，当前是第 {index+1} 关。请在编队图鉴选择本关可用职业。")
    for field in ("hp", "attack"):
        number = getattr(hero, field)
        if type(number) is not int or number <= 0:
            yield RuleIssue(slots, field, f"{field} 收到 {config_value(number)}（{type(number).__name__}），应为正整数。例如 5。")
    if (role and type(hero.hp) is int and hero.hp>0 and
            type(hero.attack) is int and hero.attack>0):
        cost = hero.hp + 2 * hero.attack
        extra = cost - role.budget
        if cost.bit_length()>512:
            yield RuleIssue(slots, "hp", f"配点超出职业预算 {role.budget} 点，请调低生命和攻击。")
        elif extra > 0:
            options = []
            if hero.hp > extra:
                options.append(f"将生命减少 {extra}")
            less_attack = (extra + 1) // 2
            if hero.attack > less_attack:
                options.append(f"将攻击减少 {less_attack}")
            change = "或".join(options) if options else "同时调低生命和攻击"
            yield RuleIssue(slots, "hp",
                            f"配点 {hero.hp} + 2 × {hero.attack} = {cost}，上限 {role.budget}，超出 {extra} 点。请{change}，再保存。",
                            f"配点超出 {extra} 点（{cost}/{role.budget}），请{change}。")
    if hero.gear is not None:
        yield from gear_issues(hero, index)
        return
    if type(hero.skill) is not str or (role and hero.skill not in ("",role.skill)):
        expected = f"本职业可学习「{role.skill}」。" if role else "技能名应为文字。"
        selected = SKILLS.get(hero.skill) if type(hero.skill) is str else None
        if selected and selected.automatic and selected.role == hero.role:
            expected = f"「{hero.skill}」第 {selected.unlock} 关自动解锁。移除这次 learn，在 choose_action 中判断是否可用。"
        yield RuleIssue(slots, "skill", f"技能填了 {config_value(hero.skill)}。{expected}")
    if type(hero.charm) is not str or hero.charm not in ("", *CHARMS):
        yield RuleIssue(slots, "charm", f"饰品填了 {config_value(hero.charm)}。可装备铁徽或磨刀石。")
    if index is not None and index < 2 and type(hero.skill) is str and hero.skill:
        yield RuleIssue(slots, "skill", "第 3 关开放技能。请删除本关的 learn 调用，使用职业普攻。")
    if index is not None and index < 3 and type(hero.charm) is str and hero.charm:
        yield RuleIssue(slots, "charm", "第 4 关开放饰品。请删除本关的 equip 调用，再次加载队伍。")


def team_issues(team, index=None):
    """输入为已定位的队员，只收集角色与编队规则的错误。"""
    if index is not None and (type(index) is not int or not 0 <= index < len(STAGES)):
        raise ValueError("没有这个关卡，请从关卡目录选择。")
    if index is not None and len(team)>STAGES[index].slots:
        limit = STAGES[index].slots
        yield RuleIssue(tuple(h.slot for h in team[limit:]), "",
                        f"本关最多派 {limit} 名队员，目前 {len(team)} 名。请从返回列表移除多出的角色。")
    for hero in team:
        yield from role_issues(hero, index)
    for field, message in (("name","请给不同队员取不同的名字，方便从战报里认出他们。"),
                           ("role","每个职业最多派一名队员。")):
        groups = {}
        for hero in team:
            value = getattr(hero,field)
            if type(value) is str and value:
                groups.setdefault(value,[]).append(hero.slot)
        for slots in groups.values():
            if len(slots)>1:
                yield RuleIssue(tuple(slots), "", message)
    equipped = tuple(hero.slot for hero in team if type(hero.charm) is str and hero.charm)
    if len(equipped)>1:
        yield RuleIssue(equipped,"","全队只有一个饰品位置。请保留一件铁徽或磨刀石，移除其余饰品。")


def validate_team(team, index=None):
    team = positioned_team(team)
    first = next(team_issues(team, index), None)
    if first:
        raise ValueError(first.message)
    return team

def load_team(path, index=None):
    """读相邻的类定义和本关编队，使用学生保存的源文件。"""
    from class_loader import load_party
    return load_party(Path(path), index)


def simulate(index, team, perform_action=None):
    """生命快照按实占槽位升序排列。敌方事件编号为 -1-敌方下标。"""
    if index is None:
        raise ValueError("请选择关卡。")
    team = validate_team(team, index)
    result = _fight(index, team, perform_action)
    result.stars, result.star_details = score_battle(index, team, result)
    return result


def _fight(index, team, perform_action):
    stage = STAGES[index]
    random = Random(stage.seed)
    hp = [hero.hp for hero in team]
    enemy_lives = [enemy.hp for enemy in stage.enemies]
    events = []
    used_attack_skill = used_charm = False

    clocks = [dict.fromkeys(hero_skills(hero, index), 0) for hero in team]
    enemy_clocks = [{enemy.group_skill: 0} if enemy.group_skill else {} for enemy in stage.enemies]

    equipped = []
    for hero in team:
        gear = hero.gear
        if gear is None:
            gear = hero_skills(hero, index) + ((hero.charm,) if hero.charm else ())
        equipped.append(gear)
    enemy_gear = [(enemy.group_skill,) if enemy.group_skill else () for enemy in stage.enemies]
    items = [POTION if POTION in entries else "" for entries in equipped]
    ally_by_slot = {hero.slot: i for i, hero in enumerate(team)}
    foe_by_slot = {foe.slot: i for i, foe in enumerate(stage.enemies)}

    def record(actor, targets, move, text, animation, damage_type, relation=""):
        if relation:
            text += f"（{relation}）"
        events.append(Event(turn, actor, targets[0], text, tuple(hp), sum(enemy_lives), animation,
                            damage_type, relation, tuple(enemy_lives), move, tuple(targets),
                            tuple(clock.copy() for clock in clocks), tuple(clock.copy() for clock in enemy_clocks),
                            tuple(items)))

    for turn in range(1, stage.rounds + 1):
        for actor, hero in enumerate(team):
            if hp[actor] <= 0:
                continue
            wounded = [i for i, ally in enumerate(team) if 0 < hp[i] < ally.hp]
            clock = clocks[actor]
            ready = tuple(name for name, cd in clock.items() if cd == 0 and (wounded or not SKILLS[name].healing))
            state = {
                "回合": turn, "受伤人数": len(wounded), "技能冷却": clock.copy(), "可用技能": ready,
                "我方": board_snapshot(team, hp, equipped, clocks),
                "敌方": board_snapshot(stage.enemies, enemy_lives, enemy_gear, enemy_clocks),
                "可用物品": (items[actor],) if wounded and items[actor] else (),
            }
            action = perform_action(hero, state) if perform_action else hero.choose_action(state)
            try:
                intent, selected_slots = resolve_action(hero, action, state, index)
            except ValueError as error:
                raise ValueError(f"第 {turn} 回合，{hero.name}：{error}") from error
            advance_cooldowns(clock, intent)
            skill = SKILLS.get(intent)
            named = type(action) is dict and "目标" in action
            decision = f"choose_action 返回「{intent}」，" + ("按指定目标行动。" if named else "由游戏选择目标。")
            if intent == POTION or (skill and skill.healing):
                amount_limit = 6 if intent == POTION else skill.healing
                if intent == POTION:
                    items[actor] = ""
                    equipped[actor] = tuple(entry for entry in equipped[actor] if entry != POTION)
                targets = [ally_by_slot[slot] for slot in selected_slots]
                restored = []
                for target in targets:
                    amount = min(amount_limit, team[target].hp - hp[target])
                    hp[target] += amount
                    restored.append(f"{team[target].name} +{amount}")
                record(actor,targets,intent,f"{hero.name} 使用{intent}，{'、'.join(restored)}。\n{decision}",
                       skill.animation if skill else "heal","治疗")
                continue
            foe_index = foe_by_slot[selected_slots[0]]
            foe = stage.enemies[foe_index]
            damage_type = attack_type(hero.role, intent)
            resistance, relation = mitigation(damage_type, foe)
            if skill and skill.pierces:
                relation = f"穿透物抗 {resistance}"
                resistance = 0
            power = hero.attack + (skill.bonus if skill else 0)
            power += 1 if BOW in equipped[actor] else 0
            power += 2 if hero.charm == "磨刀石" else 0
            damage = max(1, power - resistance)
            if skill:
                used_attack_skill = True
            if hero.charm == "磨刀石" and damage > max(1, power - 2 - resistance):
                used_charm = True
            enemy_lives[foe_index] = max(0, enemy_lives[foe_index] - damage)
            move, animation = (intent, skill.animation) if skill else NORMAL_MOVES[hero.role]
            record(actor,(-1-foe_index,),move,f"{hero.name} 使用{move}攻击{foe.name}，造成 {damage} 点{damage_type}伤害。\n{decision}",
                   animation,damage_type,relation)
            if not any(enemy_lives):
                if index == 1 and (len(team) != 2 or team[0].slot >= 3 or team[1].slot < 3 or hp[1] <= 0):
                    return Result(False, "已击倒哨兵；请让两个职业分站前、后排，并让后排活到最后。", events)
                if index == 2 and not used_attack_skill:
                    return Result(False, "石甲卫已倒下；还须由一名上阵角色用已装备的攻击技能实际命中。", events)
                if index == 5 and (len(team) < 3 or not all(hp)):
                    return Result(False, "已击倒领主与侍卫；本关要求至少三名不同职业的队员上场且全部存活。", events)
                if index == 3 and not used_charm:
                    return Result(False, "石像已倒下；还须让铁徽佩戴者实际减伤，或让磨刀石佩戴者出手增伤。", events)
                defeated = "、".join(enemy.name for enemy in stage.enemies)
                return Result(True, f"第 {turn} 回合击倒{defeated}。", events)

        for foe_index, foe in enumerate(stage.enemies):
            if enemy_lives[foe_index] <= 0:
                continue
            enemy_clock = enemy_clocks[foe_index]
            wounded_enemies = [i for i, ally in enumerate(stage.enemies)
                               if foe.heal_amount and i != foe_index and 0 < enemy_lives[i] < ally.hp]
            move = enemy_intent(foe, turn, enemy_clock, wounded=bool(wounded_enemies))
            wave = move in ("雷震", "震鼓") or bool(foe.group_skill and move == foe.group_skill)
            advance_cooldowns(enemy_clock, move)
            if move == "蓄力":
                following = enemy_intent(foe, turn + 1, enemy_clock)
                record(-1-foe_index, (-1-foe_index,), move,
                       f"{foe.name} 正在蓄力，本次没有造成伤害。下回合将施放{following}攻击全队。",
                       "charge", "法术")
                continue
            if move == "愈合孢粉":
                target = min(wounded_enemies, key=lambda i: Fraction(enemy_lives[i], stage.enemies[i].hp))
                ally = stage.enemies[target]
                amount = min(foe.heal_amount, ally.hp - enemy_lives[target])
                enemy_lives[target] += amount
                record(-1-foe_index, (-1-target,), move,
                       f"{foe.name} 使用{move}，{ally.name} 回复 {amount} 点生命。", "spores", "治疗")
                continue
            damage_type = "法术" if move == "雷震" else foe.damage_type
            living = [i for i, life in enumerate(hp) if life > 0]
            targets = living if wave else living[:1]
            if not wave and foe.target_row == "后排":
                back = [i for i in living if team[i].slot >= 3]
                targets = (back or living)[:1]
            elif not wave and foe.target_row == "随机":
                targets = [random.choice(living)]
            losses = []
            for target in targets:
                defender = team[target]
                resistance, relation = mitigation(damage_type, ROLES[defender.role])
                blocked = defender.charm == "铁徽"
                damage = max(1, foe.attack - resistance - (3 if blocked else 0))
                if blocked and damage < max(1, foe.attack - resistance):
                    used_charm = True
                hp[target] = max(0, hp[target] - damage)
                note = "，铁徽减伤 3 点" if blocked else ""
                defeat = "，队员倒下" if not hp[target] else ""
                losses.append(f"{defender.name}{note}，受到 {damage} 点{damage_type}伤害{defeat}（{relation}）")
            animation = {"雷震": "fire", "震鼓": "drum"}.get(move, foe.animation)
            record(-1-foe_index,targets,move,f"{foe.name} 使用{move}。{'；'.join(losses)}。",
                   animation, damage_type)
            if not any(hp):
                if index == 0:
                    return Result(False, f"{team[0].name}第 {turn} 回合倒下，敌余 {sum(enemy_lives)}。比较初始生命 {team[0].hp} 与木偶每击 {foe.attack}，考虑能否活到下次出手。", events)
                return Result(False, f"第 {turn} 回合全队倒下，敌方还剩 {sum(enemy_lives)} 点生命。", events)
    if index == 0:
        return Result(False, f"{stage.rounds} 回合结束，木偶还剩 {sum(enemy_lives)} 点生命。查看猎人每次普攻的伤害，再核对角色配点。", events)
    return Result(False, f"{stage.rounds} 回合结束，敌方还剩 {sum(enemy_lives)} 点生命。", events)
