"""循环处理两张额度相同且书单都为空的借书证。

只在 TeacherCard 中重写 loan_days，让同一行调用分别得到 14 和 30。
完成后应输出
14
30
"""


class ReaderCard:
    def __init__(self, limit):
        self.limit = limit
        self.books = []

    def loan_days(self):
        return 14


class TeacherCard(ReaderCard):
    def loan_days(self):
        return 30


cards = [ReaderCard(2), TeacherCard(2)]
for card in cards:
    print(card.loan_days())
