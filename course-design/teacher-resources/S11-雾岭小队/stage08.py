"""第 8 关 · 雷鼓岗。让鼓手在多名队员受伤时使用群疗。"""
from heroes import Hero


class RidgeHero(Hero):
    def choose_action(self, state):
        available = state["可用技能"]

        if state["受伤人数"] >= 2 and "战鼓齐鸣" in available:
            return {"动作": "战鼓齐鸣"}
        for skill in ("振奋鼓", "腐蚀瓶", "重击", "破甲斩"):
            if skill in available:
                return {"动作": skill}
        return {"动作": "普攻"}


def build_team():
    guard = RidgeHero("岩青", "战士", 24, 4)
    drummer = RidgeHero("铜铃", "鼓手", 20, 3)
    alchemist = RidgeHero("青釉", "炼金师", 16, 6)
    guard.equip("铁徽")
    guard.equip("重击")
    guard.equip("破甲斩")
    drummer.equip("振奋鼓")
    drummer.equip("战鼓齐鸣")
    alchemist.equip("腐蚀瓶")
    return [guard, None, None, drummer, alchemist, None]
