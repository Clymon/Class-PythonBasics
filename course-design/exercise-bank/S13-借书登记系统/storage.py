"""在存档的字典列表与借阅对象列表之间转换。"""

import json

from loans import Loan


# ==================== ★ 你的任务 3A：把字典列表写成 JSON 文件 ====================
def write_json(path, rows):
    # ★ 3A：用 with open(path, "w", encoding="utf-8") as file:
    #       再用 json.dump(rows, file, ensure_ascii=False, indent=2) 写入。
    raise NotImplementedError("请先完成 3A 写入 JSON。")


# ==================== 系统已写好：安全保存与字段检查，直接调用，不用改 ====================
def save_records(path, records):
    rows = []
    for record in records:
        rows.append(record.to_dict())
    # 先写临时文件再替换，避免写到一半断电损坏原存档。
    pending = path.with_suffix(".tmp")
    write_json(pending, rows)
    pending.replace(path)


def decode_records(rows):
    """检查 JSON 数据结构，并把字典列表还原成 Loan 对象列表。"""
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


# ==================== ★ 你的任务 4A：从 JSON 文件恢复借阅记录 ====================
def load_records(path):
    # ★ 4A：用 try/except FileNotFoundError 打开 path 并 rows = json.load(file)；
    #       文件不存在时 return []；读取成功后 return decode_records(rows)。
    raise NotImplementedError("请先完成 4A 读取 JSON。")
