"""S12 第 5 关固定编队。对照两场战报时使用相同的数值、站位和装备。"""
from heroes import Hero, Priest


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    scout = Hero("阿岚", "猎人", 12, 7)
    medic = Priest("小满", "牧师", 14, 3)
    guard.equip("破甲斩")
    scout.equip("瞄准射击")
    medic.equip("治疗术")
    return [guard, None, None, scout, None, medic]
