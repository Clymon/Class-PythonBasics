"""第 1 关 · 雾口报到 · 参考编队。"""
from heroes import Hero


def build_team():
    scout = Hero("阿岚", "猎人", 12, 7)
    return [scout, None, None,  # 前排 [0–2]
            None, None, None]  # 后排 [3–5]
