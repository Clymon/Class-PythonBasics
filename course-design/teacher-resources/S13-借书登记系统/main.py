"""图书角值班菜单。运行本文件开始登记。"""

from pathlib import Path

from loans import borrow_book, return_book
from storage import load_records, save_records

DATA_FILE = Path(__file__).with_name("借阅记录.json")


def show_records(records):
    if not records:
        print("暂无借阅记录。")
        return
    for record in records:
        status = "已归还" if record.returned else "借出"
        print(f"{record.number}  {record.reader}  {record.title}  {status}")


def read_number():
    text = input("归还编号：")
    try:
        return int(text)
    except ValueError:
        print("请输入整数编号。")
        return None


def load_at_start():
    return load_records(DATA_FILE)


def save_on_exit(records):
    save_records(DATA_FILE, records)
    print(f"已保存 {len(records)} 条记录。")


def main():
    try:
        records = load_at_start()
    except (OSError, ValueError):
        print("存档无法读取，原文件已保留。")
        return
    print(f"已读取 {len(records)} 条记录。")

    while True:
        print("\n1 登记借书   2 查看记录   3 归还书籍   0 退出")
        choice = input("选择功能：").strip()
        if choice == "1":
            reader = input("借书人：")
            title = input("书名：")
            print(borrow_book(records, reader, title))
        elif choice == "2":
            show_records(records)
        elif choice == "3":
            number = read_number()
            if number is not None:
                print(return_book(records, number))
        elif choice == "0":
            try:
                save_on_exit(records)
            except OSError:
                print("保存失败，记录仍在本次运行中。")
                continue
            print("已退出。")
            return
        else:
            print("请输入菜单中的数字。")


if __name__ == "__main__":
    main()
