"""让同一张借书证先后持有两本不同的书。"""


class Book:
    def __init__(self, title):
        self.title = title


class ReaderCard:
    def __init__(self, owner, book):
        self.owner = owner
        self.book = book


card = ReaderCard("小林", Book("西游记"))
print(card.owner, card.book.title)
card.book = Book("三国演义")
print(card.owner, card.book.title)
