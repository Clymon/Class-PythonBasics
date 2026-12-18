"""两张证起初都读取校图书馆，给小林的证指定分馆。

只给 lin 添加同名实例属性。之后修改类上的馆名，小陈的证应读取新馆名。
完成后应输出
校图书馆 校图书馆
实训分馆 新校图书馆
"""


class ReaderCard:
    library = "校图书馆"


lin = ReaderCard()
chen = ReaderCard()
print(lin.library, chen.library)

# 在这里给 lin 指定馆名 "实训分馆"。
ReaderCard.library = "新校图书馆"
print(lin.library, chen.library)
