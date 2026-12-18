"""借阅记录与登记、归还规则。"""


class Loan:
    def __init__(self, number, reader, title, returned=False):
        self.number = number
        self.reader = reader
        self.title = title
        self.returned = returned

    def to_dict(self):
        return {
            "number": self.number,
            "reader": self.reader,
            "title": self.title,
            "returned": self.returned,
        }


def next_number(records):
    highest = 0
    for record in records:
        if record.number > highest:
            highest = record.number
    return highest + 1


def borrow_book(records, reader, title):
    reader = reader.strip()
    title = title.strip()
    if not reader or not title:
        return "姓名和书名都要填写。"
    number = next_number(records)
    records.append(Loan(number, reader, title))
    return f"已登记，编号 {number}。"


def return_book(records, number):
    for record in records:
        if record.number == number:
            if record.returned:
                return f"编号 {number} 已经归还。"
            record.returned = True
            return f"已归还，编号 {number}。"
    return f"找不到编号 {number}。"
