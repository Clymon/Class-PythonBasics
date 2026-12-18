"""第 4 关 · 风口守线 · 参考编队。"""
from heroes import Hero


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    scout = Hero("阿岚", "猎人", 12, 7)
    scout.equip("瞄准射击")
    guard.equip("铁徽")
    guard.equip("破甲斩")
    return [guard, None, None,  # 前排 [0–2]
            None, scout, None]  # 后排 [3–5]
