"""第 6 关 · 山巅决战 · 学生编队。"""
from heroes import Hero


def build_team():
    guard = Hero("岩青", "战士", 24, 4)
    scout = Hero("阿岚", "猎人", 12, 7)
    medic = Hero("小满", "牧师", 14, 3)
    # 山巅领主每三轮依次蓄力、雷震全队、普攻；后排还有火种侍卫。
    # 给牧师装备单疗和群疗，让至少三名队员全部存活取胜。
    return [guard, None, None,  # 前排 [0–2]
            scout, None, medic]  # 后排 [3–5]
