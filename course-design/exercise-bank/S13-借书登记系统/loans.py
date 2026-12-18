"""借阅记录与登记、归还规则。"""


# ==================== 系统已写好：直接调用，不用改 ====================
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
    """返回下一条可用的借阅编号（空列表返回 1）。"""
    highest = 0
    for record in records:
        if record.number > highest:
            highest = record.number
    return highest + 1


# ==================== ★ 你的任务：补全下面两个函数 ====================
def borrow_book(records, reader, title):
    # ★ 1A：先用 strip() 去掉首尾空格；姓名或书名为空时，返回 "姓名和书名都要填写。"
    # ★ 1B：用 next_number(records) 取新编号，新建 Loan 加入 records，返回 f"已登记，编号 {number}。"
    return "登记功能待完成。"


def return_book(records, number):
    # ★ 2A：遍历 records 找 record.number == number：
    #       已归还 -> 返回 f"编号 {number} 已经归还。"
    #       未归还 -> 改 record.returned = True，返回 f"已归还，编号 {number}。"
    #       全部找完都没有 -> 返回 f"找不到编号 {number}。"
    return "归还功能待完成。"
