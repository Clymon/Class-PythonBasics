"""图书角值班菜单。运行本文件开始登记。"""

from pathlib import Path

from loans import borrow_book, return_book
# ★ 3B / 4A：在这里导入 storage 的保存/读取函数
# 第 3、4 小节的存档函数导入位置。

DATA_FILE = Path(__file__).with_name("借阅记录.json")


# ==================== 系统已写好：查看记录，不用改 ====================
def show_records(records):
    if not records:
        print("暂无借阅记录。")
        return
    for record in records:
        status = "已归还" if record.returned else "借出"
        print(f"{record.number}  {record.reader}  {record.title}  {status}")


# ==================== ★ 你的任务：按小节逐步补全下面 3 个函数 ====================
def read_number():
    text = input("归还编号：")
    # ★ 2B：用 try/except ValueError 把 text 转成整数返回；
    #       转换失败时打印 "请输入整数编号。" 并返回 None。
    print("编号转换功能待完成。")
    return None


def load_at_start():
    # ★ 4A：删除下面 4 行占位代码，改成 return load_records(DATA_FILE)
    if DATA_FILE.exists():
        print("发现已有存档。完成读取功能后可继续。")
        return None
    return []


def save_on_exit(records):
    # ★ 3B：调用 save_records(DATA_FILE, records)，再打印 f"已保存 {len(records)} 条记录。"
    print("保存功能将在第 3 小节接入。")


# ==================== 系统已写好：主菜单循环，不用改 ====================
def main():
    try:
        records = load_at_start()
    except (OSError, ValueError):
        print("存档无法读取，原文件已保留。")
        return
    if records is None:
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
