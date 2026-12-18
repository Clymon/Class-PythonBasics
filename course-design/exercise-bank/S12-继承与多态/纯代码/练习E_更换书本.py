"""让同一张借书证先后持有两本不同的书。

完成后应输出
小林 西游记
小林 三国演义
"""


class Book:
    def __init__(self, title):
        self.title = title


class ReaderCard:
    def __init__(self, owner, book):
        self.owner = owner
        # 在这里把传入的 book 保存到 self.book。


card = ReaderCard("小林", Book("西游记"))
if not hasattr(card, "book"):
    print("请先让借书证保存传入的书。")
else:
    print(card.owner, card.book.title)
    # 在这里让同一张卡改为持有 Book("三国演义")。
    print(card.owner, card.book.title)
