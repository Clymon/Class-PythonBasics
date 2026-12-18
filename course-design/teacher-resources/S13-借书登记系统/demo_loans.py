"""借书登记课堂示范使用的固定数据。"""

from loans import Loan


def sample_loans(first_returned=False):
    return [Loan(1, "小林", "西游记", first_returned),
            Loan(2, "小陈", "三国演义")]


def short_summary(records):
    return f"共有 {len(records)} 条借阅记录" if records else "没有借阅记录"
