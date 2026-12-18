"""第 9 关 · 星陨塔。根据战况点名治疗，并让占星师轮用两种法术。"""
from heroes import Hero


class TowerHero(Hero):
    def choose_action(self, state):
        available = state["可用技能"]
        if "振奋鼓" in available:
            wounded = [ally for ally in state["我方"] if ally and 0 < ally.hp < ally.max_hp]
            target = min(wounded, key=lambda ally: ally.hp / ally.max_hp)
            return {"动作": "振奋鼓", "目标": target.name}
        if state["受伤人数"] >= 2 and "战鼓齐鸣" in available:
            return {"动作": "战鼓齐鸣"}
        for skill in ("星落", "星芒", "重击", "破甲斩"):
            if skill in available:
                return {"动作": skill}
        return {"动作": "普攻"}


def build_team():
    guard = TowerHero("岩青", "战士", 20, 6)
    drummer = TowerHero("铜铃", "鼓手", 22, 2)
    astrologer = TowerHero("望舒", "占星师", 13, 8)
    guard.equip("铁徽")
    guard.equip("重击")
    guard.equip("破甲斩")
    drummer.equip("振奋鼓")
    drummer.equip("战鼓齐鸣")
    astrologer.equip("星落")
    astrologer.equip("星芒")
    return [guard, None, None, drummer, astrologer, None]
