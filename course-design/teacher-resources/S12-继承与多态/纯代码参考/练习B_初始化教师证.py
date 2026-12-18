"""让教师证保留持卡人、限额和书单，再多存一个借期。

在 TeacherCard 的 __init__ 里补一行调用父类初始化。完成后应输出
小林 2 30 ['西游记']
"""


class ReaderCard:
    def __init__(self, owner, limit):
        self.owner = owner
        self.limit = limit
        self.books = []

    def borrow(self, title):
        if len(self.books) < self.limit:
            self.books.append(title)


class TeacherCard(ReaderCard):
    def __init__(self, owner, limit, days):
        super().__init__(owner, limit)
        self.days = days


# 下面验证教师证能否借书，且保留自己的借期。
card = TeacherCard("小林", 2, 30)
if hasattr(card, "books"):
    card.borrow("西游记")
    print(card.owner, card.limit, card.days, card.books)
else:
    print("缺少 books，请补上父类初始化。")
