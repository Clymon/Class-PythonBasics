"""第 1 关 · 雾口报到 · 组建你的第一支队伍。"""
from heroes import Hero


def build_team():
    # 先在 heroes.py 定义类，再在这里用该类创建你自己的猎人实例。
    # 游戏轮到这名猎人时调用 choose_action，让它返回 {"动作": "普攻"}。
    # 首次试配 16 生命、5 攻击，比较实际伤害与木偶的 12 生命。
    # 把一个 None 换成刚才创建的实例；其余格子留空，再保存并回到游戏检查。
    return [None, None, None,  # 前排 [0–2]
            None, None, None]  # 后排 [3–5]
