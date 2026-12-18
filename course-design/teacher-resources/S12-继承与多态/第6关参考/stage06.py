"""S12 第 6 关固定编队。先换用 Priest，再比较单疗和群疗。"""
from heroes import Hero, Priest


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    knight = Hero("汐月", "圣骑士", 15, 5)
    medic = Priest("小满", "牧师", 14, 3)
    guard.equip("重击")
    knight.equip("审判")
    medic.equip("治疗术")
    medic.equip("群体治疗")
    guard.equip("铁徽")
    guard.equip("破甲斩")
    return [guard, None, None,  # 前排 [0–2]
            knight, None, medic]  # 后排 [3–5]
