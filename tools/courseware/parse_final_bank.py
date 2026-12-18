"""Build the offline exam bank. Python >=3.9, xlrd==2.0.2. No source code is executed."""

import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import html
import io
import itertools
import json
import keyword
from pathlib import Path
import re
import tokenize
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import zipfile

try:
    import xlrd
except ImportError:
    # The teaching Mac also has xlrd installed in the system Python user site.
    import importlib.util

    local = Path.home() / "Library/Python/3.9/lib/python/site-packages/xlrd/__init__.py"
    if not local.exists():
        raise SystemExit("请先运行 python3 -m pip install xlrd==2.0.2")
    import sys

    spec = importlib.util.spec_from_file_location("xlrd", local)
    xlrd = sys.modules["xlrd"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(xlrd)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "sources/期末自练"
OUTPUT = DATA / "bank_enriched.json"
KINDS = ["单选"] * 40 + ["多选"] * 15 + ["填空"] * 10 + ["判断"] * 20
HOT = 2
# Manual corrections are tied to this edition and its row order. Detect shifts
# before applying them, even when a replacement workbook has the same shape.
EDITION = """
95481346fea9eb35 a6330600c44e15b9 f81d1ce1a6171415 ab0cede2027867aa
4cc4139149ffe45d 6945125eddebfe8c 93113ef1c2470288 bf4304eec7a79c70
86110972199830d6 dfc0e09d1c81e2c5 e6c33dbca26d1c3b 52002b929c660f04
a6d1962ba110995e d3a2805edcd1a960 9fba6f8d09e019f2 ff8fa2a3328fc34d
df3c06da3bb86e95 4d651eef9ca53178 0cebc07c3075e31e 2c0bd790dfab01b7
""".split()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def reference():
    with (ROOT / "courseware/working/Python期末自练与组卷.html").open(encoding="utf8") as f:
        q, p = json.loads(next(line for line in f if line.startswith("const [Q,P]=")).split("=", 1)[1])
    for arr, name, size in [(q, "obj", 255), (p, "prog", 159)]:
        ref = json.loads((DATA / (name + ".json")).read_text(encoding="utf8"))
        check(len(arr) == len(ref) == len(set(x["id"] for x in arr)) == size, name)
        check([x["id"] for x in arr] == [x["id"] for x in ref], name)
    return {int(x["id"]): x for x in q}, p


def word(path, n, edited):
    with zipfile.ZipFile(path) as doc:
        root = ET.fromstring(doc.read("word/document.xml"))
    items = {}
    for para in root.findall(".//{*}p"):
        line = "".join(t.text or "" for t in para.findall(".//{*}t")).strip()
        if re.match(r"^[一二三四]、", line):
            kind = re.search("(单选|多选|填空|判断)题", line)[1]
        elif m := re.match(r"^(\d+)\.(.*)", line):
            j = n * 100 + int(m[1])
            check(j not in items and edited[j]["kind"] == kind, j)
            items[j] = [m[2]]
        elif items and line:
            items[j].append(line)
    check(list(items) == list(range(n * 100 + 1, n * 100 + 86)), path)
    for j, lines in items.items():
        raw = re.sub(r"（[12]\.0）", "", "\n".join(lines))
        yield j, raw, edited[j].copy()


def formula(m):
    data = re.search(r"data='([^']+)'", m[0])
    if not data:
        return "【图】"
    s = json.loads(unquote(data[1]))
    if s.startswith(r"\underline"):
        return "______"
    s = re.sub(r"\\(?:mathrm|text)\{([^{}]*)\}", r"\1", s)
    for a, b in [
        (r"\times", "*"),
        (r"\pi", "π"),
        (r"\,", " "),
        (r"\u0025", "%"),
        (r"\%", "%"),
        (r"\{ \}", "{}"),
        ("^{10}", "**10"),
    ]:
        s = s.replace(a, b)
    return s


def clean(x):
    if isinstance(x, float):
        return str(int(x)) if x.is_integer() else str(x)
    s = re.sub("<img [^>]*>", formula, x)
    s = re.sub(r'<span style="text-decoration: underline;">(?:&nbsp;|\s)+</span>', "______", s)
    s = re.sub(r"<(?:br\s*/?|/p|/pre)>", "\n", s)
    s = html.unescape(re.sub(r"</?(?:p|span|pre|code|strong|b|div|font|u)(?:\s+[^>]*)?>", "", s))
    s = re.sub(r"</?(?:pre|code)>", "", s).replace("\xa0", " ").replace("\u3000", " ")
    s = s.replace(chr(96) * 3 + "python", "").replace(chr(96), "")
    return "\n".join(l.rstrip() for l in s.splitlines() if l.strip()).strip()


def xls(path, n):
    book = xlrd.open_workbook(str(path))
    check(book.biff_version == 80 and book.nsheets == 1, path)
    s = book.sheet_by_index(0)
    check(
        (s.nrows, s.ncols) == (86, 36) and s.row_values(0)[1:5] == ["题型", "题干", "正确答案", "答案解析"],
        path,
    )
    for i, kind in enumerate(KINDS, 1):
        j = 100 * n + i
        r = s.row_values(i)
        count = int(r[9])
        check(r[1] == kind + "题" and not any(r[10 + count :]), j)
        t, a, why = map(clean, r[2:5])
        o = list(map(clean, r[10 : 10 + count]))
        if kind == "填空":
            groups = [list(filter(None, re.split(r"[;；]| 或 ", v))) for v in o]
            if count == 2:
                t += "（两空用空格隔开）"
            a = "|".join(" ".join(v) for v in itertools.product(*groups))
            o = []
        q = dict(id=str(j), kind=kind, t=t, o=o, c="", a=a, why=why)
        if "【图】" in t:
            q["imageSource"] = re.search(r'<img src="([^"]+)"', r[2])[1]
        yield j, t, q


# Keys below identify the first occurrence in the 17 exports, before editing.
EDITED = {
    405: 205,
    467: 369,
    506: 102,
    605: 305,
    667: 367,
    669: 366,
    702: 306,
    704: 104,
    804: 204,
    805: 105,
    806: 304,
    868: 168,
    869: 269,
    1102: 202,
    1103: 103,
    1303: 303,
    1401: 101,
    1402: 302,
    1501: 201,
    1656: 356,
    1856: 156,
    1906: 106,
    2069: 267,
}
NOTES = """
401 print 输出字符串，文字要放在引号内。
402 ** 表示乘方，9 的平方是 81。
403 负数减一，零不变，正数加一，三个分支都要满足。
404 未加引号的 abc 是标识符，不能直接当作字符串字面量。
456 在函数体内绑定的名字默认属于该函数的局部作用域。
468 字符串按位置索引，首字符下标为 0。
469 元组不允许增删元素，del 可以解除变量名与元组的绑定。
501 .py 是 Python 源文件的常用扩展名。
504 %f 按定点小数格式显示数值。
505 y 重新绑定到 100，x 仍指向原字符串 abc。
556 + 拼接两个列表，共有 4 + 3 个元素。
568 普通位置实参按形参声明的先后顺序绑定。
569 字符串不能通过下标原地修改。
656 终止条件让递归停止继续调用自身。
668 元组内所有元素均可哈希时，元组可以作字典键。
701 标识符可以包含数字，但开头不能是数字。
703 input 返回字符串，直接和整数比较大小会引发 TypeError。
705 列表可原地增删或替换元素。
706 input 返回的 '20' 不能直接与整数 18 比较大小。
756 while 条件始终为 True 且没有提前退出时，循环会持续执行。
768 列表、元组和字符串都支持切片。
802 普通赋值语句 y=z+1 不能当成表达式嵌在括号里。
803 先比较 x 与零，只有负数分支会输出 -1。
856 字典用冒号连接键和值，用逗号分隔键值对。
902 二进制浮点相加得到 0.30000000000000004，与 0.3 不相等。
906 keys() 返回可迭代的键视图，转成列表需再调用 list()。
956 sort() 默认按升序原地排列列表。
966 字符串外的 # 开始行注释，直到本行结束。
967 默认参数允许少传，可变参数允许接收额外实参。
968 元组支持索引读取，但不允许按索引重新赋值。
969 append 只在末尾追加，指定位置插入要用 insert。
1001 do 是普通标识符，另外三项都是 Python 关键字。
1006 break 直接退出所在循环，continue 才是跳过本轮余下语句。
1056 tuple 保留三个元素的顺序，输出为 (1, 2, 3)。
1069 长度为 1 的文本仍属于 str 类型。
1156 *args 和 **kwargs 可以接收数目不固定的额外实参。
1167 关键字实参按名字绑定，无需照搬形参的排列顺序。
1206 Python 用长度为 1 的 str 表示字符，没有独立的 char 类型。
1256 从第三项开始，每项等于前两项之和。
1267 普通位置实参应写在关键字实参之前。
1269 引号只界定字符串，相同内容用 print 输出时不带外层引号。
1306 逗号分隔的四个值构成元组，类型名是 tuple。
1366 缩进层次表示语句所属的代码块。
1368 键必须可哈希，列表等可变容器不能作键。
1369 函数局部变量不能在函数外直接按该名字访问。
1456 pass 不执行操作，可在语法要求有语句的位置占位。
1468 大写和小写字母不同，name 与 Name 是两个名字。
1503 x 从 0 开始自增，达到 2 时循环条件不再成立。
1504 title() 将每个单词的首字母转为大写，其余字母转为小写。
1506 while 依靠条件控制循环，循环体可以不输出任何内容。
1556 模块顶层绑定的名字属于该模块的全局作用域。
1568 不指定下标时，非空列表的 pop() 删除并返回末尾元素。
1569 非空列表的第一个元素下标为 0。
1606 strip 从两端移除指定字符集合中的字符，默认移除空白。
1669 列表是可变序列，支持追加、替换、原地排序和反转。
1706 lambda 表达式可创建匿名函数。
1756 break 退出当前循环，continue 跳过本轮余下语句。
1767 *args 将额外的位置实参收集为一个元组。
1806 len 返回容器中的元素个数。
1956 字典的相邻键值对之间用英文逗号分隔。
"""
WHY = {int(k): v for k, v in (line.split(" ", 1) for line in NOTES.strip().splitlines())}

# Image-only exports: keep URL and explicitly flag substitute exercises.
IMAGE_CODE = {
    703: 'age = input()\nif age >= 18:\n    print("已成年！")\nelse:\n    print("未成年！")',
    803: "x = -3\nif x > 0:\n    print(1)\nelif x == 0:\n    print(0)\nelse:\n    print(-1)",
    1503: "x = 0\nwhile x < 2:\n    x += 1\nprint(x)",
}
IMAGE_CODE[706] = IMAGE_CODE[703]


def chapter(i, text):
    for lo, hi, z in [
        (17, 21, 3),
        (22, 26, 4),
        (27, 31, 5),
        (32, 36, 6),
        (37, 40, 7),
        (46, 47, 3),
        (48, 49, 4),
        (50, 51, 5),
        (52, 53, 6),
        (54, 55, 7),
        (61, 61, 3),
        (62, 62, 4),
        (63, 63, 5),
        (64, 64, 6),
        (65, 65, 7),
        (76, 77, 3),
        (78, 79, 4),
        (80, 81, 5),
        (82, 83, 6),
        (84, 85, 7),
    ]:
        if lo <= i <= hi:
            if z == 5 and re.search(r"模块|import |sys\.path|包的", text):
                return 7
            return z
    for z, pat in [
        (5, "形参|实参|默认值|参数|递归|函数内|函数外|局部|全局|lambda|匿名函数"),
        (4, "循环|分支|switch|空语句|条件表达式|程序的输出结果"),
        (3, "列表|字典|元组|集合|list|tuple|append|pop方法"),
        (2, r"字符串|字符|切片|子串|\.format|strip|s\[|浮点类型的数据进行格式化"),
        (1, r"表达式|运算|布尔|浮点|进制|整数|数字类型|复数|除法|幂|[*/%]"),
    ]:
        if re.search(pat, text):
            return z
    return 1 if i in (13, 14, 15, 16, 45, 60, 74, 75) else 0


def revise(j, q):
    q["id"] = str(j)
    if j in WHY:
        q["why"] = WHY[j]
    if j in IMAGE_CODE:
        q.update(
            t=q["t"].splitlines()[0] + "（替代练习，原图待核）",
            c=IMAGE_CODE[j],
            review="原图未取得，代码为另编示例，仅保留原选项与答案位置",
        )
    if j == 403:
        q.update(
            t="当 x 为负、零、正时，y 分别为 x−1、0、x+1。哪段程序符合？",
            review="关系表由原卷正确选项反推，待核原图",
        )
    if j == 645:
        q.update(a="ABCD", why="下标 0 和 -1 对应 P 和 n，两处切片分别得到 yth 和 Pyt。")
    if j == 749:
        q.update(
            a="AC", why="A、C 排除了小于 2 的整数并检查因子，B 会把 1 当作素数，D 遇到一个非因子就下结论。"
        )
    if j == 1947:
        q.update(a="ABCD", why="Python 3.7 起字典保持插入顺序，这四个键按 range(4) 的顺序插入。")
    if j == 1747:
        q["o"][:3] = ["字典的键必须可哈希", "同一字典可以同时保留两个相等的键", "仅含整数的元组可以作为键"]
        q["why"] = "字典按可哈希的键查找，相等的键再次赋值会更新原值。"
    if j == 1341:
        q["o"][3] = "三引号字符串在任何位置都属于注释"
        q["why"] = "# 开始注释，三引号界定的是字符串。"
    if j == 1128:
        q["o"][1] = "3.141592653589793"
    if j == 1230:
        q["o"][0] = "4.0"
    if j == 1206:
        q["o"][3] = "dict"
    if j == 1416:
        q["o"].pop()  # extra distractor retained in the paper overrides
    titles = {
        404: "下列哪一项不是字符串字面量？",
        568: "普通位置实参按形参定义的顺序绑定。",
        668: "只含整数的元组可以作为字典的键。",
        906: "字典的哪个方法返回键视图？",
        1269: "相同的字符串内容用单引号或双引号界定，print 的输出相同。",
        1368: "字典的键必须可哈希。",
        1636: "以下代码执行后，变量 data 的类型是？\n" + q["t"].partition("\n")[2],
    }
    if j in titles:
        q["t"] = titles[j]
    if j == 1756:
        q["t"] = "退出当前循环用 ______，跳过本轮余下语句用 ______。（两空用空格隔开）"
    q["a"] = {
        "字符串（str）": "字符串|str",
        "同一（相同）": "同一|相同",
        "列表 二维列表（嵌套列表）": "列表 二维列表|列表 嵌套列表",
        "reader for 循环": "reader for|reader for循环|reader for 循环",
        "for while": "for while|while for",
        "True False": "True False|False True",
        "'x' 和 'y'": "'x' 和 'y'|x y|'x' 'y'",
        "关闭 close()": "关闭 close()|关闭 close",
        "(1,2,3)": "(1, 2, 3)|(1,2,3)",
    }.get(q["a"], q["a"])
    q["t"] = q["t"].replace(r"\_", "_")
    if "\n" in q["t"]:
        t, *code = q["t"].splitlines()
        if j in (556, 1056, 1306):
            code.pop()
            t = "下列代码的输出结果是？"
        q.update(t=t, c="\n".join(code).replace("return______", "return ______"))
    q["z"] = chapter(j % 100, q["t"] + "\n" + q["c"])
    if j in (403, 703, 706, 803, 1503):
        q["z"] = 4
    return q


def norm(s):
    # Retain literal spaces in strings, keep case, operators and option order.
    return re.sub(r"""('[^'\n]*'|"[^"\n]*")|\s+""", lambda m: m[1] or "", clean(s))


def key(q):
    return (q["kind"], norm(q["t"]), norm(q["c"]), tuple(map(norm, q["o"])))


def split_inline(q):
    t = q["t"]
    if q["c"] or q["kind"] not in ("单选", "填空"):
        return
    patterns = [
        r"(?:在\s*Python\s*中，|Python3中，)?表达式\s*(.+?)\s*的(?:计算)?(?:结果|值|执行结果|结果类型和值).*",
        r"(?:在\s*Python\s*中，)?(?:已知|字符串)\s*(s\s*=\s*['\"][^'\"]+['\"])，则(?:表达式)?\s*(s\[.+?\])\s*的(?:值|结果).*",
        r"(?:执行\s*)?(print\(.+\))\s*后?[， ]*\s*的?输出(?:结果)?.*",
        r"执行\s*(.+?)\s*的结果是.*",
        r"执行\s*(.+?)\s*后，(\w+)\s*的值是.*",
    ]
    for i, pat in enumerate(patterns):
        m = re.fullmatch(pat, t)
        if not m:
            continue
        code = m[1]
        title = "下列表达式的值是？"
        if i == 1:
            code += "\n" + m[2]
        if i == 2:
            title = "下列代码输出什么？"
        if i == 4:
            title = f"执行后 {m[2]} 的值是？"
        if "类型和值" in t:
            title = "下列表达式的类型和值是？"
        code = code.replace("; ", "\n")
        try:
            ast.parse(code)
        except SyntaxError:
            continue
        q.update(c=code, t=title)
        return


def collect(directory):
    edited, p = reference()
    papers, rows, overrides = {}, {}, {}
    first, originals, canonical = {}, {}, {}
    for n in range(1, 21):
        path = directory / f'26秋-25软件技术2班客观题({n}).{"docx" if n<4 else "xls"}'
        paper = papers[str(n)] = []
        entries = list(word(path, n, edited) if n < 4 else xls(path, n))
        signature = json.dumps([(r, q["o"]) for j, r, q in entries], ensure_ascii=False)
        check(
            hashlib.sha256(signature.encode()).hexdigest()[:16] == EDITION[n - 1],
            f"卷{n} 的内容或题序变化，请重新核对按题号绑定的修订",
        )
        for j, r, q in entries:
            tag = f"卷{n}-{j%100:02}"
            original = q.copy()
            original["o"] = q["o"][:]
            if n < 4:
                parts = re.split(r"\n[A-E]\.\s*", r)
                if q["kind"] in ("单选", "多选"):
                    check(len(parts) == len(q["o"]) + 1, tag)
                raw = dict(q, t=parts[0], c="", o=parts[1:] if len(parts) > 1 else q["o"])
                if norm(parts[0]) and "表达式  的" not in parts[0]:
                    originals.setdefault(key(raw), j)
            else:
                k = key(q)
                base = first.setdefault(k, j)
                target = EDITED.get(base, originals.get(k))
                if target:
                    q = edited[target].copy()
                    if base == 1103:
                        rows["103"]["imageSource"] = original["imageSource"]
                else:
                    q = revise(base, q)
            split_inline(q)
            polish(q)
            k = key(q)
            row = canonical.setdefault(k, q)
            if row is q:
                rows[q["id"]] = q
                q["sources"] = []
            elif q["a"] != row["a"] and q["kind"] != "填空":
                raise ValueError((tag, q, row))
            row["sources"].append(tag)
            paper.append(row["id"])
            if n >= 4:
                delta = {
                    k: original[k]
                    for k in ("a", "o", "imageSource")
                    if original.get(k) != row.get(k) and k in original
                }
                if row.get("review"):
                    delta.update(t=r, imageSource=original["imageSource"])
                if delta:
                    overrides[tag] = delta
        check(len(paper) == 85, n)
    for q in rows.values():
        q["freq"] = len(q["sources"])
        q["highFreq"] = q["freq"] >= HOT
    return dict(Q=list(rows.values()), P=p, papers=papers, sourceOverrides=overrides, highFreqMin=HOT)


# Keep inputs and the observable requested by the question when extracting inline code.
INLINE = {
    447: ("下列操作结果正确的有？", "lst = [3, 1, 4, 1, 5]"),
    761: (
        "按顺序写出 k 取得的两个键，用空格隔开。 ______",
        "d = {'x': 1, 'y': 2}\nfor k in d:\n    print(k)",
    ),
    1846: ("单独执行哪几项会改变集合的元素个数？", "s = {1, 2, 3}"),
    108: ("输入 123 后，x 的类型是？", 'x = input("请输入:")'),
    120: ("哪项操作会报错？", "t = (1, 2, 3)"),
    161: ("集合 s 的长度为多少？", "s = {1, 2, 3}\ns.add(2)"),
    205: ("哪项能得到非空切片？", "list = ['a','b','c','d','e']"),
    207: ("输入 12 34 后，a 和 b 的类型分别是什么？", "a, b = input().split()"),
    217: ("执行后 lst 的值是？", "lst = [3, 1, 2]\nlst.sort()"),
    218: ("下列代码输出什么？", "lst = [1, 2, 3, 4, 5]\nprint(lst[1:4])"),
    221: ("运行结果是？", "s = {1, 2, 3}\ns.add([4, 5])"),
    261: ("执行后 len(lst) 的值是？", "lst = [1, 2, 3]\nlst.append([4, 5])"),
    308: ("输入 3.5 后会发生什么？", "x = int(input())"),
    317: ("执行后 len(s) 的值是？", "s = set([1, 2, 2, 3, 3, 3])"),
    318: ("执行后 lst 的值是？", "lst = [1, 2, 3, 4]\nlst = [x + 1 for x in lst if x > 1]"),
    320: ("下列代码输出什么？", "d = {'x': 1, 'y': 2}\nprint(list(d.items()))"),
    361: ("结果中有几个元素？", "lst = [1, 2, 2, 3]\nlist(set(lst))"),
    402: ("下列运算中错误的是？", "a = 9\nb = 2"),
    419: ("a 和 b 的值分别是？", "a, b = (1, 2)"),
    645: ("下列表达式结果正确的有？", "s = 'Python'"),
    719: ("a 和 b 的值分别是？", "a, b = (1, 2)"),
    807: ("输入 123 后，x 的类型是？", "x = input()"),
    1061: ("执行后 len(d) 的值是？", "d = {'a': 1}\nd['b'] = 2"),
    1221: ("最后一个表达式的结果类型是？", "d = {'a': 1, 'b': 2}\nd.keys()"),
    1409: ("下列表达式的值是？", "a, b = 7, 2\na // b"),
    1461: ("执行后 lst 的值是？", "lst = [1, 2, 3, 2]\nlst.remove(2)"),
    1508: ("执行后 x 的类型是？", 'x = 5\nx = "hello"'),
    1718: ("下列代码输出什么？", "lst = [1, 2, 3]\nlst.extend([4, 5])\nprint(lst)"),
    1721: ("下列操作会引发异常的是？", "s = {1, 2, 3}"),
    1746: ("下列说法正确的是？", "a = [1, 2, 3]\nb = a\nc = a[:]"),
    1861: ("最后一个表达式的值是？", "d = {'name': 'Tom', 'age': 18}\nlist(d.values())"),
    1907: ("执行后，下列说法正确的是？", "x = y = 3"),
    2017: ("下列操作合法的是？", "t = ([1, 2], 3)"),
}


def polish(q):
    j = int(q["id"])
    if j in (1324, 1825):
        q["o"] = [v.replace(r"\n", "\n") for v in q["o"]]
    if j in (413, 460, 516, 614, 1015, 1060, 1116, 1160, 1213, 1313, 1315, 1416, 1513, 1560, 1760):
        q["z"] = 2
    if j in (556, 1306, 942, 1807):
        q["z"] = 3
    if j == 902:
        q["z"] = 1
    if j in (1013, 1115):
        q.update(
            t="通常得到什么结果？",
            c="round(2.675, 2)",
            a="A",
            why="2.675 的二进制浮点近似值略小于十进制的 2.675，保留两位小数得到 2.67。",
        )
        q["o"][3] = "3.0"
    if j == 1014:
        q.update(t="字符串的长度是多少？", c=r"'a\nb'", z=2)
    if j == 661:
        q.update(t="最后一个表达式的值是？", c="d = {'a': 1, 'b': 2}\nd.get('c', 0)")
    if j == 762:
        q.update(t="条件表达式的值是？", c="a, b = 10, 20\na if a > b else b")
    if j == 412:
        q["o"][1] = "Python 程序通常由解释器执行，无需使用者先生成机器码文件"
        q["why"] = "CPython 通常先生成字节码，再交给解释器执行。"
    if j == 418:
        q["o"][2] = "只含整数的元组"
        q["why"] = "字典键必须可哈希，元组内每一项都可哈希时才满足条件。"
    if j in (635, 1633):
        q["t"] = "在文本模式下，" + q["t"]
    if j == 707:
        q["t"] = "Python 中，哪种写法能用一个字符串跨行书写说明文字？"
        q["why"] = "三引号允许字符串跨行，真正的注释由 # 引入。"
    if j == 729:
        q["t"] = "只考虑普通位置参数，定义函数时哪项说法正确？"
        q["why"] = "普通位置参数中，无默认值的参数应放在有默认值的参数之前。"
    if j == 1201:
        q["o"][1:3] = ["行注释以 # 开头，连续多行可以逐行写 #", "三引号字符串在任何位置都只是注释"]
        q["why"] = "# 引入行注释，三引号界定的是字符串。"
    if j == 1528:
        q["o"][0] = "一个 .py 源文件可以作为模块导入"
        q["why"] = "模块可以由 .py 文件提供，也可以是内置模块或扩展模块。"
    if j == 1829:
        q["o"][0] = "常规包用 __init__.py 标识，可以包含多个模块"
        q["why"] = "常规包有 __init__.py，命名空间包可以没有该文件。"
    if j == 1145:
        q["why"] = "整数支持任意精度，浮点数有舍入误差，复数用 .imag 取虚部，bool 继承 int。"
    if j == 583:
        q["t"] = "文本文件的 readlines() 返回行列表，并保留各行原有的换行符。"
    if j == 679:
        q.update(
            a="B", why="裸 except 可捕获所有异常，except Exception 捕获不到 KeyboardInterrupt 等异常。"
        )
    if j == 781:
        q.update(a="B", why="闭包可以保留外层函数的局部绑定，函数返回后仍可访问。")
    if j == 870:
        q.update(a="B", why="三引号界定字符串，连续多行注释可逐行使用 #。")
    if j == 883:
        q["t"] = "文本文件的 write() 接受字符串，不能直接写入整数或列表。"
    if j == 1072:
        q.update(
            t="CPython 通常先将源码编译为字节码，再由解释器执行。",
            why="解释执行可以包含编译为字节码的步骤。",
        )
    if j == 1381:
        q["t"] = "在函数中用普通赋值语句重新绑定模块全局名字时，需先用 global 声明该名字。"
    if j == 1570:
        q.update(
            t="id() 返回对象的身份标识，在该对象的生命周期内保持不变。",
            why="对象存活期间标识唯一且稳定，具体实现不一定是内存地址。",
        )
    if j == 1571:
        q.update(
            t="dir() 可以列出对象的许多属性和方法名。", why="dir() 便于探索对象的属性，但不保证列举完整。"
        )
    if j == 1773:
        q.update(a="B", why="脚本不在当前目录时也能指定相对路径，例如 python sub/hello.py。")
    if j == 1874:
        q.update(a="A", why="恰好居中时舍入到偶数，因此 2.5 取 2，3.5 取 4。")
    if j == 1349:
        q.update(a="ABCD", why="三个 range 都含三个数，while 也从 0 递增到 3，共执行三轮。")
    if j == 1435:
        q["o"][3] = "二进制文件的 write() 只能写入字符串"
        q["why"] = "with 退出时会关闭文件，二进制写入需要字节类对象。"
    if j == 464:
        q["a"] = "数组|元组"
        q["why"] = "列表、元组和一维数组都能按顺序组织一组数据。"
    if j == 469:
        q["t"] = "元组不能增删元素，但可以用 del 删除绑定它的变量名。"
    if j == 1857:
        q["a"] = "两|2|二"
    if j == 1409:
        q["why"] = "7 除以 2 得 3.5，向下取整得到 3。"
    if j == 356:
        q["a"] = "get|dict.get|get()"
    if j in (166, 168, 169, 306, 202, 366, 175, 174):
        q["z"] = {168: 4, 169: 4, 306: 1, 202: 1, 175: 1, 174: 1}.get(j, 0)
    if j == 169:
        q.update(t="range(10) 表示从 0 到 9 的整数序列。", why="省略起点时从 0 开始，终点 10 不参与。")
    if j == 761:
        q["a"] = "x y|'x' 'y'"
    if j == 1761:
        q["z"] = 2
    if j == 557:
        q["z"] = 4
    if j == 219:
        j = 120
    if q["kind"] == "填空":
        q["a"] = {
            "print()": "print|print()",
            "print": "print|print()",
            "input": "input|input()",
            "文档字符串": "文档字符串|docstring",
            "不定长": "不定长|可变长度|变长",
            "公有": "公有|公开|公共",
            "b": "b|'b'|" + '"b"',
            "'a'": "'a'|a|" + '"a"',
            "'__main__'": "'__main__'|" + '"__main__"',
            "字符串": "字符串|str",
            "b, a": "b, a|b,a",
            "x % 2 == 0": "x % 2 == 0|x%2==0|not x % 2",
            "2+3j": "2+3j|(2+3j)",
        }.get(q["a"], q["a"])
    if j in INLINE:
        q["t"], q["c"] = INLINE[j]
    elif not q["c"] and q["kind"] in ("单选", "填空"):
        m = re.fullmatch(
            r"(?:已知(?:列表)?|在 Python 中，字符串)\s*(.+?)，(?:则|执行|表达式)\s*(?:表达式)?\s*(.+?)\s*(?:的|后，)(?:结果|值|输出).*",
            q["t"],
        )
        if m and j not in (761,):
            code = "\n".join(m.groups()).replace("，", "\n")
            try:
                ast.parse(code)
            except SyntaxError:
                pass
            else:
                q.update(t="最后一个表达式的值是？", c=code)
        if m := re.match(r"列表推导式 (\[.*\]) 的结果", q["t"]):
            q.update(t="下列列表推导式的结果是？", c=m[1])
    if len(q["why"]) > 100 and "；" in q["why"] and q["kind"] == "单选":
        q["why"] = q["why"].split("；")[0] + "。"
    if q["kind"] == "填空" and "____" not in q["t"] + q["c"] and "？" in q["t"]:
        q["t"] = q["t"].replace("？", "？ ______")


def highlight(s):
    out = []
    lines = s.splitlines(True)
    offsets = [0] + list(itertools.accumulate(map(len, lines)))
    end = 0
    for tok in tokenize.generate_tokens(io.StringIO(s).readline):
        name = tok.string
        cls = {tokenize.STRING: "str", tokenize.NUMBER: "num"}.get(tok.type)
        if tok.type == tokenize.NAME:
            if keyword.iskeyword(name):
                cls = "kw"
            elif lines[tok.start[0] - 1][tok.end[1] :].lstrip().startswith("("):
                cls = "fn"
        if cls:
            a, b = [offsets[i - 1] + col for i, col in (tok.start, tok.end)]
            out.extend([html.escape(s[end:a]), f'<i class="{cls}">{html.escape(s[a:b])}</i>'])
            end = b
    return "".join(out) + html.escape(s[end:])


TRACES = {
    103: [
        (1, "a=1，b=3，c=5，d=4"),
        (2, "1 < 3 ✓"),
        (3, "5 < 4 不成立", "skip"),
        (5, "1 < 5 ✓"),
        (6, "3 < 4 ✓"),
        (7, "x = 2"),
    ],
    106: [(3, "按名称传入 a=8、c=2"), (1, "b 沿用默认值 3"), (2, "输出 8 3 2")],
    122: [(1, "分数 85"), (2, "不足 90", "skip"), (4, "达到 80"), (5, "输出 B")],
    123: [(2, "输出 A"), (3, "主动抛出异常"), (5, "捕获后输出 B"), (7, "最后输出 C")],
    124: [(2, "转为整数 -5"), (3, "不是正数", "skip"), (5, "小于 0"), (6, "输出负数")],
    126: [(1, "分数 85"), (2, "不足 90", "skip"), (4, "达到 80"), (5, "输出良好")],
    127: [(2, "外层 x = 10"), (6, "调用 inner"), (4, "绑定外层 x"), (5, "改成 20"), (7, "输出 20")],
    129: [(5, "计算 f(4)"), (4, "4 × 3 × 2 × f(1)"), (3, "f(1) 返回 1"), (5, "输出 24")],
    303: [(1, "x=10，y=20，z=30"), (2, "10 < 20"), (3, "z 暂存 10"), (4, "x 变为 20"), (5, "y 取出 10")],
    322: [(1, "x = 0"), (2, "零的真值为假", "skip"), (5, "输出假")],
    409: [(1, "a = 3"), (2, "b 绑定到 3"), (3, "a 改为 4，b 仍为 3")],
    426: [(1, "空列表"), (2, "条件为假", "skip"), (5, "输出 no")],
    430: [(5, "调用 func"), (3, "x 是尚未赋值的局部变量"), (3, "触发 UnboundLocalError")],
    522: [(2, "有效下标为 0～2"), (3, "下标 5 越界"), (4, "匹配 IndexError"), (5, "输出 IndexError")],
    524: [(4, "i=0，输出 0"), (2, "i=1，条件成立"), (3, "跳出循环"), (6, "跳过 else", "skip")],
    526: [(1, "分数 75"), (2, "不足 90", "skip"), (4, "达到 60"), (5, "输出及格")],
    622: [(2, "输出 A"), (4, "没有异常", "skip"), (6, "输出 C")],
    722: [(3, "10 > 5 成立"), (3, "20 < 15 不成立", "skip"), (6, "result 为 B")],
    923: [(1, "x = 0"), (2, "条件为假", "skip"), (4, "not 0 为真"), (5, "x = 2")],
    1123: [(2, "除数是 0"), (3, "捕获除零错误"), (4, "输出 Error")],
    1322: [(1, "x = 5"), (2, "5 > 3 成立"), (3, "result 为 A"), (4, "不再测试 elif", "skip")],
}
TRACES[1624] = TRACES[322]
ALIASES = {
    105: (["list_one", "list_two"], "[4, 5, 6]", "[4, 5, 3]", True, "下标 2 被改写，两个名字看到同一结果"),
    505: (["x", "y"], "'abc'", "100", False, "y 改绑到整数，x 仍指向原字符串"),
    942: (["lst1", "lst2"], "[1, 2]", "[1, 2, 3]", True, "通过 lst2 追加，lst1 也能看到 3"),
    1746: (["a", "c"], "[1, 2, 3]", "[1, 2, 3]", False, "切片创建新列表，只有 b 与 a 共享列表"),
    1807: (["a", "b"], "[1, 2]", "[1, 2, 3]", True, "两个名字共享列表，追加一次即可"),
}
SLICES = {
    205: ("abcde", "list[:3:2]", [0, 2]),
    260: ("Hello", "'Hello'[1]", [1]),
    304: ("Hi,Andy", "'Hi,Andy'[3]", [3]),
    305: ("12345ab", "list_demo[1], list_demo[5]", [1, 5]),
    460: ("Hello", "'Hello'[::-1]", [4, 3, 2, 1, 0]),
}
LOOPS = {
    125: (range(1, 5), "5", "每个数后都输出短横线，5 不参与"),
    222: (range(3), "3", "pass 不会跳过输出"),
    223: (range(1, 6), "6", "遇到 3 跳过本轮，继续取 4"),
    226: ([10, 7, 4, 1], "-2", "每轮减 3，共执行 4 轮"),
    323: (range(1, 6), "6", "每轮把当前数累加到 total"),
    362: (range(1, 7), "6", "跳过 3，遇到 6 立即退出"),
    423: (range(1, 6), "5", "遇到 5 先退出，累加到 4"),
    562: (range(1, 4), "4", "每一行比上一行多一颗星"),
    662: (range(1, 6), "6", "偶数轮跳过，只输出奇数"),
    823: (range(1, 6), "6", "偶数轮跳过，只累加奇数"),
    824: (range(1, 4), "3", "遇到 3 就退出，不输出 3"),
    925: (range(10, 0, -3), "0", "每轮减 3，到 1 后结束"),
    1425: (range(5, 0, -2), "0", "每轮减 2，终点 0 不参与"),
    1662: (range(1, 5), "5", "累加 1 至 4，不含 5"),
    2024: (range(1, 5), "5", "累加 1 至 4，不含 5"),
}
LOOPS[424] = LOOPS[223]


def special(j, q):
    if j in TRACES:
        steps = TRACES[j]
        return dict(
            type="trace",
            steps=[
                dict(
                    line=s[0],
                    note=s[1],
                    state=(
                        s[2] if len(s) > 2 else "hit" if i == len(steps) - 1 else "run" if i == 0 else "ok"
                    ),
                )
                for i, s in enumerate(steps)
            ],
        )
    if j in ALIASES:
        names, before, after, shared, caption = ALIASES[j]
        return dict(type="alias", vars=names, before=before, after=after, shared=shared, caption=caption)
    if j in (116, 174, 175, 360, 1409, 1614):
        a, b = {175: (-7, 2), 360: (10, 3), 1614: (7, -2)}.get(j, (7, 2))
        return dict(
            type="numline",
            val=a / b,
            floor=a // b,
            ceil=-(-a // b),
            expr=f"{a} // {b}",
            caption=f"向负无穷取整得到 {a//b}" + ("，余数为 -1" if j == 1614 else ""),
        )
    if j in LOOPS:
        values, stop, caption = LOOPS[j]
        items = []
        total = 0
        for v in values:
            out = str(v)
            if j in (362, 423, 824) and str(v) == stop:
                out = "退出"
            elif (j in (223, 424, 362) and v == 3) or (j in (662, 823) and v % 2 == 0):
                out = "跳过"
            elif j in (323, 423, 823, 1662, 2024):
                total += v
                out = f"和={total}"
            elif j == 125:
                out += "-"
            elif j == 226:
                out = str(v - 3)
            elif j == 562:
                out = "*" * v
            items.append(dict(val=str(v), out=out))
        return dict(type="loop", items=items, stop=stop, caption=caption)
    if j in SLICES:
        seq, expr, picked = SLICES[j]
    elif j in (214, 215, 313, 414, 814, 860, 1813, 1914, 218, 220, 917, 1219):
        c = q["c"]
        seq = ast.literal_eval(c.splitlines()[0].split("=", 1)[1].strip())
        expr = re.search(r"(?:lst|s)\[[-:\d]+\]", c.splitlines()[-1])[0]
        parts = expr.split("[")[1][:-1].split(":")
        indices = list(range(len(seq)))
        picked = (
            [indices[int(parts[0])]]
            if len(parts) == 1
            else indices[slice(*(int(k) if k else None for k in parts))]
        )
    else:
        return
    return dict(
        type="slice",
        seq=list(map(str, seq)),
        picked=picked,
        expr=expr,
        caption="按顺序取下标 " + "、".join(map(str, picked)),
    )


# Ordered, literal anchors. Each label must still make sense when shown alone.
CUES = """
.2f 保留两位小数
0.1 + 0.2 二进制近似有误差
sep= 设置值之间的分隔符
end= 替换默认换行符
__main__ 直接运行时的模块名
__name__ 当前模块名
__doc__ 文档字符串
**kwargs 关键字实参收进字典
*args 位置实参收进元组
nonlocal 指向外层函数的名字
global 绑定模块级名字
lambda 创建匿名函数
return 返回结果并结束本次调用
递归 需要能到达的终止条件
默认参数 省略实参才用默认值
关键字参数 按形参名绑定
位置参数 按位置绑定
局部变量 作用域限于所在函数
.lower( 转为小写
.upper( 转为大写
.strip( 清理字符串两端
.split( 拆分成列表
.join( 用分隔符连接字符串
.replace( 返回替换后的新字符串
.count( 统计出现次数
.find( 找不到时返回 -1
.append( 整体追加一个对象
.extend( 逐个追加元素
.remove( 删除首个匹配项
.sort( 原地排序并返回 None
sorted( 返回新的有序列表
.keys( 返回键视图
.values( 返回值视图
.items( 逐对提供键和值
.get( 缺键时可指定默认值
readlines( 所有行组成列表
readline( 从当前位置读一行
read() 从当前位置读到末尾
writelines( 不自动补换行
seek(0) 回到文件开头
with open 离开代码块自动关闭
encoding 指定文本编码
json.loads 从字符串解析
json.dumps 序列化为字符串
csv.reader 逐行解析字段
csv.writer 写入分隔字段
randint 两个端点都可能取到
randrange 不含范围终点
random.random 左闭右开区间
shuffle 原地打乱顺序
choice 随机取一个元素
strftime 时间转字符串
strptime 字符串转时间
sleep 暂停当前线程
sqrt 实数平方根
math.pi 圆周率近似值
finally 退出异常处理前执行
except 匹配异常类型
continue 跳过本轮剩余语句
break 退出最近一层循环
pass 占位，不改变执行顺序
elif 前面未命中才判断
range( 不包含终点
input( 输入结果是字符串
len( 返回元素个数
type( 查看对象类型
divmod 同时得到整商与余数
round 注意浮点近似误差
float( 转成浮点数
int( 转成整数
set( 元素去重
tuple( 构造元组
布尔 假和真对应 0 和 1
浮点 二进制近似表示
字典 键唯一且必须可哈希
元组 不能直接替换元素
列表 可按位置修改元素
字符串 字符不能原地修改
切片 终止下标不参与
缩进 表示代码层次
注释 行注释用井号
标识符 不能以数字开头
// 向负无穷取整
** 幂运算
== 比较是否相等
% 计算余数
"""
ANCHORS = [line.split(" ", 1) for line in CUES.strip().splitlines()]
ANCHORS[1] = ["0.1 + 0.2", "二进制近似有误差"]
TIPS = {
    103: {"A": "5 小于 4 不成立", "C": "3 小于 4，进入内层 if", "D": "1 小于 5，命中 elif"},
    105: {"A": "两个名字共享同一列表", "B": "下标 2 是第三项", "D": "赋值不会复制列表"},
    106: {"A": "b 仍取默认值 3", "B": "print 默认用空格分隔", "D": "逗号不属于输出内容"},
    107: {"B": "只留两位小数", "C": "格式化改变显示精度", "D": "f 表示定点小数"},
    114: {"A": "左侧略大于 0.3", "C": "浮点比较合法", "D": "比较结果为布尔值"},
    116: {"A": "这是普通除法的结果", "C": "向下取整，不是四舍五入", "D": "1 是余数"},
    205: {"A": "负步长要从右往左走", "C": "步长不能是零", "D": "边界不能用字母"},
    228: {"A": "没有指定显示精度", "C": "pi 是 math 的常量", "D": "已直接导入 pi"},
    330: {"B": "平方根返回浮点数", "C": "开方不同于除以二", "D": "已导入 math"},
    125: {"B": "终点 5 不参与", "C": "从 1 开始", "D": "4 仍小于终点 5"},
    129: {"A": "还要乘上前三项", "B": "递归每层相乘", "D": "从 4 开始，没乘 5"},
    218: {"A": "下标 1 对应第二项", "C": "不包含下标 4", "D": "起点下标是 1"},
    222: {"B": "pass 不跳过本轮", "C": "三轮都会输出", "D": "print 在判断块之外"},
    223: {"A": "3 被跳过了", "C": "跳过 3 后还会继续", "D": "恰好只有 3 不输出"},
    226: {"A": "到 1 时还会再减一次", "C": "到 -2 就停了", "D": "每轮减少 3"},
    417: {"A": "append 不展开子列表", "C": "整个子列表作为一项", "D": "只在末尾添加"},
    424: {"A": "continue 不退出循环", "B": "跳过 3，继续到 5", "D": "3 不会输出"},
    524: {"A": "break 会跳过 else", "C": "到 1 时先退出", "D": "首轮已输出 0"},
    824: {"B": "先退出，再也不会打印 3", "C": "到 3 就退出", "D": "这里用的是 break"},
    1013: {"B": "实际存储值略小于中点", "C": "要求保留两位小数", "D": "没有舍入到整数位"},
    1614: {"A": "商要向负无穷取整", "C": "负除数得到负商", "D": "余数与除数同号"},
    749: {"B": "输入 1 会被误判为素数", "D": "一个非因子不足以判定"},
    942: {"D": "赋值没有创建副本"},
    1746: {"D": "全切片会生成新列表"},
}


def callout(q):
    a, o, c = q["a"], q["o"], q["c"]
    result = a.split("|")[0] if not o else "、".join(o[ord(k) - 65] for k in a)
    if len(result) > 36 or q["kind"] == "多选":
        result = "选 " + a
    code = c or q["t"]
    # On option-only syntax questions annotate the actual example.
    if not c and q["kind"] == "单选" and "\n" in o[ord(a) - 65]:
        code, result = o[ord(a) - 65], "选 " + a
    examples = {
        110: ("help(len)", "help", "查看函数说明"),
        148: ("if x > 0: print('正')", ":", "条件后需要冒号"),
        209: ("3 > 2 or 1 > 2", "or", "左侧为真即可"),
        241: ("print(1, 2)", ",", "可传入多个对象"),
        306: ("3>2>1", ">", "两个相邻比较都为真"),
        307: ("a = b", "=", "绑定同一对象"),
        401: ("print('Hello World')", "'Hello World'", "用引号界定文本"),
        558: ("a, b = b, a", "b, a", "先取右侧两个旧值"),
        713: ("int('12a')", "12a", "含非十进制数字字符"),
        802: ("x=(y=z+1)", "y=", "普通赋值不能嵌入表达式"),
        811: ("exit()", "exit", "退出交互式解释器"),
        1144: ("dir(len)", "dir", "查看属性名"),
        1148: ("x > 0 or y > 0 and z > 0", "and", "先于 or 计算"),
        1626: ("if keyword in poem:", "in", "检查是否包含子串"),
    }
    if int(q["id"]) in examples:
        code, token, label = examples[int(q["id"])]
        return dict(type="callout", code=code, parts=[dict(token=token, label=label)], result=result)
    specific = {
        761: ("in d", "遍历键，按插入顺序"),
        1846: ("s =", "只统计成功增删的元素"),
        115: ("{}", "占位符按顺序填入"),
        318: ("if x > 1", "先筛选，再加一"),
        419: ("a, b", "按位置解包"),
        516: ("*", "字符串重复三次"),
        718: ("&", "只保留共有元素"),
        719: ("a, b", "按位置解包"),
        762: ("else", "条件为假，取 b"),
        907: ("x *= 2", "先加到 8，再翻倍"),
        915: ("abs", "取绝对值"),
        919: ("[1][0]", "第二行的第一个元素"),
        1025: ("else", "取 -x 得到 3"),
        1160: ("isdigit", "检查是否全是数字字符"),
        1313: ("*", "重复字符串，不做数值乘法"),
        1416: ("+", "直接拼接两个字符串"),
        1421: ("&", "只保留共有元素"),
        1709: ("b, a", "先取右侧，再依次赋值"),
        1721: ("{1, 2, 3}", "集合不支持下标"),
        1808: ("4 * 2", "先算乘法"),
        1860: ("complex", "实部 2，虚部 3"),
        1907: ("x = y", "两个名字绑定同一对象"),
        1961: ("+", "按原顺序拼接元组"),
        509: ("0", "零的真值为假"),
        515: ("{}", "依次填入两个字符串"),
        916: ("2j", "虚数单位的平方为 -1"),
        1008: ("2 * 3", "先乘后加"),
        1023: ("count += 1", "每轮加一，到 3 停止"),
        1061: ("d['b']", "新增一个键"),
        1315: ("{3 + 4}", "先计算，再转为字符串"),
        1508: ('"hello"', "以最后绑定的对象为准"),
        402: ("b = 2", "平方是 9 × 9"),
        645: ("Python", "末字符 n 的下标也是 -1"),
        1217: ("'a': 3", "后值覆盖前值"),
        1015: ("'py'", "成员检索区分大小写"),
        2017: ("[1, 2]", "内部列表仍可追加"),
        749: ("整数", "先排除小于 2 的数"),
        1349: ("3", "0、2、4 也正好三轮"),
        403: ("x <= 0", "先分出正数，再区分零与负数"),
    }
    if int(q["id"]) in specific:
        token, label = specific[int(q["id"])]
        return dict(type="callout", code=code, parts=[dict(token=token, label=label)], result=result)
    parts = []
    for token, label in ANCHORS:
        if token not in code or any(token in p["token"] for p in parts):
            continue
        if token in ("%", "**", "//") and (not c or "kwargs" in code or "format" in code):
            continue
        if token in ("choice", "shuffle", "randint", "randrange") and "random" not in code:
            continue
        parts.append(dict(token=token, label=label))
        if len(parts) == 2:
            break
    if not parts:
        # Preserve a real explanatory clause, including negation and comparisons.
        clause = re.split("[；。]", q["why"])[0]
        if not c and len(clause) > 32 and not any("\n" in v for v in o):
            return
        names = re.findall(r"[a-zA-Z_]\w*|[\u4e00-\u9fff]{2,}", code, re.ASCII)
        common = [s for s in names if s in clause and s not in ("Python", "在", "的", "是")]
        token = max(common, key=len) if common else code.splitlines()[-1].strip()
        if not c and not common and q["kind"] != "判断" and not any("\n" in v for v in o):
            return
        if not c and len(token) > 32 and not any("\n" in v for v in o):
            return
        parts = [dict(token=token, label=clause)]
    return dict(type="callout", code=code, parts=parts, result=result)


def enrich(q):
    j = int(q["id"])
    if q["c"]:
        q["highlight"] = highlight(q["c"])
    if any("\n" in x for x in q["o"]):
        q["optionHighlights"] = [highlight(x) for x in q["o"]]
    anim = special(j, q) or callout(q)
    if anim:
        q["anim"] = anim
    tips = TIPS.get(j, {}).copy()
    if q["kind"] == "判断":
        clause = re.split("[；。]", q["why"])[0]
        if len(clause) <= 18:
            tips["B" if q["a"] == "A" else "A"] = clause
    elif q["kind"] == "单选" and not tips and q["c"] and len(q["why"].rstrip("。")) <= 18:
        tips = {k: q["why"].rstrip("。") for k in "ABCD"[: len(q["o"])] if k != q["a"]}
    if tips:
        q["wrongTips"] = tips


def validate(bank, programs):
    questions = bank["Q"]
    papers = bank["papers"]
    check(set(papers) == set(map(str, range(1, 21))), "卷号")
    check(bank["P"] == programs and len(programs) == 159, "P 与 HTML 不一致")
    for p in programs:
        check(set("id t fmt tag z cases points hint solution highlight blank".split()) <= p.keys(), p["id"])
    rows = {q["id"]: q for q in questions}
    check(len(rows) == len(questions) == len({key(q) for q in questions}), "重复题")
    inverse = defaultdict(list)
    for n, ids in papers.items():
        check([rows[k]["kind"] for k in ids] == KINDS, n)
        for i, k in enumerate(ids, 1):
            inverse[k].append(f"卷{n}-{i:02}")
    # Independent numerical regression checks for known export errors and traps.
    import math

    expected = {
        113: 2**10,
        114: 0.1 + 0.2 == 0.3,
        116: 7 // 2,
        125: "".join(f"{i}-" for i in range(1, 5)),
        129: math.factorial(4),
        218: [1, 2, 3, 4, 5][1:4],
        228: math.pi,
        302: 3 * 4**2 // 8 % 7,
        315: 2**3,
        316: 3 + 2 * 2,
        330: math.sqrt(16),
        408: 2**3**2,
        509: bool(0),
        614: len(r"\n"),
        901: type(3 / 2),
        1013: round(2.675, 2),
        1014: len("a\nb"),
        1114: divmod(10, 3),
        1219: [10, 20, 30, 40, 50][1:4],
        1614: divmod(7, -2),
    }
    for number, result in expected.items():
        row = rows[str(number)]
        check(row["o"][ord(row["a"]) - 65] == str(result), (number, result))
    check(rows["1874"]["a"] == "A" and (round(2.5), round(3.5)) == (2, 4), "舍入")
    animations = Counter()
    for j, q in rows.items():
        a, o, c = q["a"], q["o"], q["c"]
        check(inverse[j] == q["sources"] and len(inverse[j]) == q["freq"] > 0, j)
        check(all(q[k].strip() for k in ["t", "a", "why"]) and q["z"] in range(8), j)
        check("【图】" not in str(q) and "<img " not in str(q), j)
        check(len(o) == len(set(o)) and all(v.strip() for v in o), j)
        if q["kind"] == "填空":
            check(not o and all(v.strip() for v in a.split("|")), j)
        else:
            check(a == "".join(sorted(set(a))) and set(a) <= set("ABCDE"[: len(o)]), j)
            if q["kind"] == "判断":
                check(a in ("A", "B") and o == ["正确", "错误"], j)
            if q["kind"] == "单选":
                check(a in ("A", "B", "C", "D"), j)
        for k, v in q.get("wrongTips", {}).items():
            check(k not in a and k in "ABCDE"[: len(o)] and 0 < len(v) <= 18, (j, k, v))
        if c:
            ast.parse(c)
            check(html.unescape(re.sub(r"</?i[^>]*>", "", q["highlight"])) == c, j)
        anim = q.get("anim")
        check(anim or not (c or q.get("optionHighlights")), j)
        if not anim:
            continue
        kind = anim["type"]
        animations[kind] += 1
        if kind == "trace":
            for step in anim["steps"]:
                check(
                    1 <= step["line"] <= len(c.splitlines())
                    and step["state"] in ("run", "ok", "skip", "hit"),
                    j,
                )
        elif kind == "slice":
            check(all(0 <= k < len(anim["seq"]) for k in anim["picked"]), j)
        elif kind == "loop":
            check(anim["items"] and all(v["val"] and v["out"] for v in anim["items"]), j)
        elif kind == "alias":
            check(len(anim["vars"]) == 2 and isinstance(anim["shared"], bool), j)
        elif kind == "numline":
            check(anim["floor"] <= anim["val"] <= anim["ceil"], j)
        elif kind == "callout":
            check(
                anim["result"]
                and all(v["token"] and v["token"] in anim["code"] and v["label"] for v in anim["parts"]),
                (j, anim),
            )
    check(len(animations) == 6, "动画类型")
    concepts = sum(
        q["highFreq"] and not q["c"] and "optionHighlights" not in q and "anim" in q for q in questions
    )
    check(concepts >= 60, "高频概念题覆盖不足")
    print("文件 20（DOCX 3，BIFF8 17），每卷 85，Word 对应 255/255")
    print("原始题数", sum(map(len, papers.values())), "唯一客观题", len(rows), "编程题", len(programs))
    print("原始题型", dict(Counter(KINDS * 20)))
    for field in ("kind", "z", "freq"):
        print(field, dict(sorted(Counter(q[field] for q in questions).items())))
    print(
        f"高频 ≥{HOT} 次",
        sum(q["highFreq"] for q in questions),
        "动画",
        sum(animations.values()),
        dict(animations),
    )
    print(
        "代码题全部覆盖",
        sum(bool(q["c"]) for q in questions),
        "另有多行选项题",
        sum("optionHighlights" in q for q in questions),
        "高频概念动画",
        concepts,
        "错项批注题数",
        sum("wrongTips" in q for q in questions),
    )
    print("原图待核", {j: q["sources"] for j, q in rows.items() if q.get("review")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path.home() / "Downloads/软件题库")
    parser.add_argument("--check", action="store_true", help="重新解析并与现有 JSON 对照，不写文件")
    args = parser.parse_args()
    bank = collect(args.input)
    for q in bank["Q"]:
        enrich(q)
    payload = json.dumps(bank, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    validate(json.loads(payload), reference()[1])
    if not args.check:
        import tempfile

        with tempfile.NamedTemporaryFile("w", encoding="utf8", dir=DATA, delete=False) as f:
            f.write(payload)
        Path(f.name).replace(OUTPUT)
    check(json.loads(OUTPUT.read_text(encoding="utf8")) == bank, "磁盘数据与重新构建结果不一致")
    print("校验通过", OUTPUT)


if __name__ == "__main__":
    main()
