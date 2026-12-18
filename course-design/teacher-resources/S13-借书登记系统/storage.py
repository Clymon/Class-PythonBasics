"""在存档的字典列表与借阅对象列表之间转换。"""

import json

from loans import Loan


def write_json(path, rows):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)


def save_records(path, records):
    rows = []
    for record in records:
        rows.append(record.to_dict())
    # 先完整写入临时文件，再替换正式存档。
    pending = path.with_suffix(".tmp")
    write_json(pending, rows)
    pending.replace(path)


def decode_records(rows):
    # 读回合法的编号、文字和状态后，再创建 Loan 对象。
    if not isinstance(rows, list):
        raise ValueError("存档应包含记录列表")
    records = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("每条记录应为字典")
        number = row.get("number")
        reader = row.get("reader")
        title = row.get("title")
        returned = row.get("returned")
        if type(number) is not int or number < 1 or number in seen:
            raise ValueError("借阅编号无效")
        if not isinstance(reader, str) or not reader.strip():
            raise ValueError("借书人无效")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("书名无效")
        if type(returned) is not bool:
            raise ValueError("归还状态无效")
        seen.add(number)
        records.append(Loan(number, reader, title, returned))
    return records


def load_records(path):
    try:
        with open(path, "r", encoding="utf-8") as file:
            rows = json.load(file)
    except FileNotFoundError:
        return []
    return decode_records(rows)
