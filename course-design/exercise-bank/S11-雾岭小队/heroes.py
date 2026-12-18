"""实验 1 在这里定义队员类；各关的出场名单写在 stage01.py 等文件中。"""

ACTION_FORMAT = "dict"  # 游戏识别动作字典所需，保留本行。

# 实验 1　从下一行开始定义 Hero，在 __init__ 中接收并保存四项数据：
# name（名字）、role（职业）、hp（生命）、attack（攻击）。


# 在 Hero 类中加上下面这个起步方法。写入时去掉行首的 # 和一个空格，
# 让 def 与 __init__ 对齐。轮到这个角色时，游戏读取返回的字典。
#     def choose_action(self, state):
#         return {"动作": "普攻"}

# 实验 3　到第 3 关时，再为每人准备独立的装备列表，增加 equip 方法，
# 并在刚才的 choose_action 中加入技能可用时的分支。
