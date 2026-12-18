"""小林的旧证限借 2 本。给他补办一张限借 1 本的新证，旧证仍须保留原限额。
改正给 spare 赋值的那一行，然后打印旧证和新证的限额。

预期输出
2 1
"""


class ReaderCard:
    def __init__(self, owner, limit):
        self.owner = owner
        self.limit = limit


original = ReaderCard("小林", 2)
spare = original  # 修改这一行，给同一位读者办一张独立的新证。
spare.limit = 1
print(original.limit, spare.limit)
