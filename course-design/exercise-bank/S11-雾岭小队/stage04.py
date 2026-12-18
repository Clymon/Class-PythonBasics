"""第 4 关 · 风口守线 · 学生编队。"""
from heroes import Hero


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    scout = Hero("阿岚", "猎人", 12, 7)
    scout.equip("瞄准射击")
    # 石像攻击前排，后排斥候会射我方后排。
    # 给战士装上破甲斩和铁徽，观察两名敌人的目标与行动顺序。
    return [guard, None, None,  # 前排 [0–2]
            None, scout, None]  # 后排 [3–5]
