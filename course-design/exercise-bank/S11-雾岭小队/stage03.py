"""第 3 关 · 裂甲石门 · 学生编队。"""
from heroes import Hero


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    scout = Hero("阿岚", "猎人", 12, 7)
    # 敌方前排石甲卫有物抗，后排石门弩手仍会行动。
    # 让猎人装备瞄准射击；技能可用时选技能，冷却时普攻。
    return [guard, None, None,  # 前排 [0–2]
            None, scout, None]  # 后排 [3–5]
