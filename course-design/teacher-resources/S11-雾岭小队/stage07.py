"""第 7 关 · 营地清剿。让炼金师点名后排的荧灯蛾。"""
from heroes import Hero


class CampHero(Hero):
    def choose_action(self, state):
        available = state["可用技能"]
        move = "普攻"
        for skill in ("腐蚀瓶", "瞄准射击", "重击", "破甲斩"):
            if skill in available:
                move = skill
                break

        if self.role == "炼金师":
            for enemy in state["敌方"]:
                if enemy and enemy.hp > 0 and enemy.name == "荧灯蛾":
                    return {"动作": move, "目标": enemy.name}
        return {"动作": move}


def build_team():
    guard = CampHero("岩青", "战士", 24, 4)
    scout = CampHero("阿岚", "猎人", 12, 7)
    alchemist = CampHero("青釉", "炼金师", 16, 6)
    guard.equip("铁徽")
    guard.equip("重击")
    guard.equip("破甲斩")
    scout.equip("短弓")
    scout.equip("瞄准射击")
    alchemist.equip("腐蚀瓶")
    return [guard, None, None, scout, alchemist, None]
