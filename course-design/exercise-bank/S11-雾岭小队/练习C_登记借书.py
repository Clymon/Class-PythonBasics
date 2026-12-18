"""小林借《西游记》，小陈借《城南旧事》。把书登记在各自的证上，分两行打印书单。

预期输出
['西游记']
['城南旧事']
"""


class ReaderCard:
    def __init__(self, owner):
        self.owner = owner
        self.books = None  # 把 None 换成一份空书单。

    def borrow(self, title):
        # 把书名登记到调用这次方法的借书证上。
        pass


lin = ReaderCard("小林")
chen = ReaderCard("小陈")
lin.borrow("西游记")
chen.borrow("城南旧事")
print(lin.books)
print(chen.books)
