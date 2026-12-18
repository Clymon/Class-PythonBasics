"""第 5 关 · 钟楼竞速 · 参考编队。"""
from heroes import Hero


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    mage = Hero("丹霞", "法师", 10, 6)
    mage.equip("炎爆术")
    mage.equip("寒冰箭")
    mage.equip("磨刀石")
    guard.equip("破甲斩")
    return [guard, None, None,  # 前排 [0–2]
            None, mage, None]  # 后排 [3–5]
