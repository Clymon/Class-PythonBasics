"""每名英雄保存自己的装备。游戏把本次战况传给 choose_action。"""


class Hero:
    def __init__(self, name, role, hp, attack):
        self.name = name
        self.role = role
        self.hp = hp
        self.attack = attack
        self.gear = []

    def equip(self, name):
        self.gear.append(name)

    def choose_action(self, state):
        available = state["可用技能"]
        for name in ("重击", "审判", "瞄准射击", "炎爆术", "破甲斩", "寒冰箭", "背刺"):
            if name in available:
                return {"动作": name}
        return {"动作": "普攻"}


class Priest(Hero):
    def choose_action(self, state):
        available = state["可用技能"]
        if state["受伤人数"] >= 2 and "群体治疗" in available:
            return {"动作": "群体治疗"}
        if "治疗术" in available:
            return {"动作": "治疗术"}
        return super().choose_action(state)
