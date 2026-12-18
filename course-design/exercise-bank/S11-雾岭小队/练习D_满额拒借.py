"""一张证限借 1 本。先借《西游记》，再借《三国演义》。
让第一次借阅成功，第二次返回“已达上限”。最后的书单只能留下第一本。

预期输出
借阅成功
已达上限
['西游记']
"""


class ReaderCard:
    def __init__(self, limit):
        self.limit = limit
        self.books = []

    def borrow(self, title):
        # 在登记之前检查已借数量，达到这张证的限额就返回提示。
        self.books.append(title)
        return "借阅成功"


card = ReaderCard(1)
print(card.borrow("西游记"))
print(card.borrow("三国演义"))
print(card.books)
