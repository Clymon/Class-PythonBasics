"""第 5 关 · 钟楼竞速 · 学生编队。"""
from heroes import Hero


def build_team():
    scout = Hero("阿岚", "猎人", 12, 7)
    # 前排钟楼守卫物抗高，后排符文法师法抗高。
    # 选择物理和法术队员，分别装备技能，并安排技能与目标。
    return [scout, None, None,  # 前排 [0–2]
            None, None, None]  # 后排 [3–5]
