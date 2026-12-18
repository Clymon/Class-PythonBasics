"""第 2 关 · 石桥列阵 · 学生编队。"""
from heroes import Hero


def build_team():
    # 两名队员已经集结。谁应该先承受哨兵的攻击？修改出战顺序。
    scout = Hero("阿岚", "猎人", 12, 7)
    guard = Hero("岩青", "战士", 24, 4)
    return [scout, None, None,  # 前排 [0–2]
            None, guard, None]  # 后排 [3–5]
