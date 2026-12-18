"""让教师证继承普通借书证的初始化和借书方法。

只改 TeacherCard 的类定义行。完成后应输出
小林 2 ['西游记']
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
    pass


# 下面验证教师证能否沿用父类的代码。
if issubclass(TeacherCard, ReaderCard):
    card = TeacherCard("小林", 2)
    card.borrow("西游记")
    print(card.owner, card.limit, card.books)
else:
    print("请先让 TeacherCard 继承 ReaderCard。")
