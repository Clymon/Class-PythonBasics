# S04-03｜while与结束标记

- 课件编号：S04-03
- 课时分钟：45
- 先备知识：前三讲的输入、整数运算、比较和if；本讲语法逐步增加。
- 学习目标：能根据本节任务编写、运行循环程序并解释结束条件。
- 提交物：本节s04_NN.py及每组输入输出记录。
- 验收标准：题卡所有样例通过；能说明本轮变化和结束原因；未通过补验收。

## 页面 s04-map-3

- 页型：intro
- 标题：第3小节：while与停止条件
- 用时分钟：1
- 对应要求：S04
- 执行方式：exec
- 承接问题：本节完成：先检查条件、更新当前值、结束标记、停止与修复。

### 上屏内容

本节完成：先检查条件、更新当前值、结束标记、停止与修复。

### 代码

无。

### 运行证据

```text
见本页证据。
```

### 学生任务

确认本节题号与文件名，随后跟练。

### 知识页数据

```json
{
  "kind": "roadmap",
  "steps": [
    "先检查条件",
    "更新当前值",
    "结束标记",
    "停止与修复"
  ]
}
```

### 展示页数据

```json
{
  "points": [],
  "steps": [],
  "figure": {
    "kind": "hero",
    "num": "03",
    "kicker": "第3小节：while与停止条件",
    "teaser": "不知道要输入几笔，收到什么信号才结束？",
    "chips": [
      "先检查条件",
      "更新当前值",
      "结束标记",
      "停止与修复"
    ],
    "accent": "#8b5cf6"
  }
}
```

### 教师备注（不上屏）

先让学生用本页数字说明实际执行过程，再核对运行；未完成项登记补验收。

## 页面 s04-while-trace

- 页型：concept
- 标题：while：条件成立就执行，再回头检查
- 用时分钟：2
- 对应要求：S04
- 执行方式：exec
- 承接问题：while在每轮开始前检查条件，第一次也会检查。

### 上屏内容

while在每轮开始前检查条件，第一次也会检查。
本例每轮left减1，减到0后不再执行循环体。

### 代码

无。

### 运行证据

```text
3 | True | 显示3，再减到2
2 | True | 显示2，再减到1
1 | True | 显示1，再减到0
0 | False | 不进入，显示完成
```

### 学生任务

本页用于查规则；提交本节题卡列出的.py及各组输入输出记录。

### 知识页数据

```json
{
  "kind": "principles"
}
```

### 展示页数据

```json
{
  "points": [
    "while在每轮开始前检查条件，第一次也会检查。",
    "本例每轮left减1，减到0后不再执行循环体。"
  ],
  "steps": [],
  "figure": {
    "kind": "lesson",
    "headers": [
      "检查时left",
      "left>0",
      "这一轮之后"
    ],
    "rows": [
      [
        "3",
        "True",
        "显示3，再减到2"
      ],
      [
        "2",
        "True",
        "显示2，再减到1"
      ],
      [
        "1",
        "True",
        "显示1，再减到0"
      ],
      [
        "0",
        "False",
        "不进入，显示完成"
      ]
    ],
    "note": "while依靠条件；更新可以是减1、加1或重新输入，不一定写i+=1。"
  }
}
```

### 教师备注（不上屏）

先让学生用本页数字说明实际执行过程，再核对运行；未完成项登记补验收。

## 页面 s04-while

- 页型：example
- 标题：while循环：检查条件与更新变量
- 用时分钟：2
- 对应要求：S04
- 执行方式：exec
- 承接问题：先给left初值；每轮显示后减1，回到while重新检查。

### 上屏内容

作用：条件成立就重复执行，不成立就结束循环。
写法：循环前left=3；每轮检查left>0，循环内left减1。
本例：left减到0时不再进入循环，转到最后的完成提示。

### 代码

```python
left = 3
while left > 0:
    print("待打包：", left)
    left -= 1
print("打包完成")
```

### 运行证据

```text
输入：不需要输入
程序输出：
待打包： 3
待打包： 2
待打包： 1
打包完成
```

### 学生任务

按本节题卡运行核对，节末提交。

### 编程页数据

```json
{
  "layout": "code-output",
  "transcript": [
    {
      "kind": "output",
      "text": "待打包： 3"
    },
    {
      "kind": "output",
      "text": "待打包： 2"
    },
    {
      "kind": "output",
      "text": "待打包： 1"
    },
    {
      "kind": "output",
      "text": "打包完成"
    }
  ]
}
```

### 展示页数据

```json
{
  "points": [
    "作用：条件成立就重复执行，不成立就结束循环。",
    "写法：循环前left=3；每轮检查left>0，循环内left减1。",
    "本例：left减到0时不再进入循环，转到最后的完成提示。"
  ],
  "steps": [
    "在s04demo.py运行本页代码，观察3、2、1后如何结束。"
  ],
  "figure": {
    "kind": "screenshots",
    "images": [
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-while.png",
        "label": "代码1—4行",
        "caption": "本机s04demo.py，第1—4行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          150,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-while.png",
        "label": "代码5—5行",
        "caption": "本机s04demo.py，第5—5行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          326,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-while.png",
        "label": "真实运行结果",
        "caption": "直接运行；控制台白色文字为程序输出。",
        "width": 2800,
        "height": 1908,
        "crop": [
          150,
          1420,
          1000,
          230
        ],
        "display_height": 220
      }
    ],
    "compact": true,
    "source": "本机实拍 · PyCharm中文界面 · Python3.12.13 · macOS",
    "source_url": "../../assets/courseware/s04-pycharm-live/README.md",
    "teaching": true,
    "emphasis": [
      {
        "text": "作用：",
        "tone": "key"
      },
      {
        "text": "写法：",
        "tone": "key"
      },
      {
        "text": "本例：",
        "tone": "key"
      },
      {
        "text": "循环内left减1",
        "tone": "rule"
      }
    ]
  }
}
```

### 教师备注（不上屏）

完整代码和文字记录与本机实拍对应。分代码片段查看时保留原有行号关系；不得把后半段当成独立程序运行。

## 页面 s04-task-09

- 页型：practice
- 标题：练习S04-09：显示待打包数量
- 用时分钟：7
- 对应要求：S04
- 执行方式：exec
- 承接问题：工作人员要把剩余资料逐份打包。请在每次打包前显示还剩多少份，打完后显示完成提示。

### 上屏内容

工作人员要把剩余资料逐份打包。请在每次打包前显示还剩多少份，打完后显示完成提示。
输入：最初份数n，为0—4的整数。
输出：“待打包： 份数”逐次从n显示到1，最后显示“打包完成”。0份时只显示完成。
用while检查剩余数是否大于0，每轮减1，完成提示放在循环外。

### 代码

无。

### 运行证据

```text
示例1
输入：
3
输出：
待打包： 3
待打包： 2
待打包： 1
打包完成
解释：打包前依次剩3、2、1份；减到0后条件不成立，显示打包完成。
示例2
输入：
0
输出：
打包完成
解释：第一次检查就不成立，不执行循环体，只显示打包完成。
```

### 学生任务

通过课堂练习系统提交s04_09.py及每组输入输出文本。

### 编程页数据

```json
{
  "layout": "exercise",
  "sample": {
    "input": "3",
    "output": "待打包： 3\n待打包： 2\n待打包： 1\n打包完成"
  },
  "samples": [
    {
      "input": "3",
      "output": "待打包： 3\n待打包： 2\n待打包： 1\n打包完成"
    },
    {
      "input": "0",
      "output": "打包完成"
    }
  ],
  "checks": [
    "每轮left减1，终止时不显示待打包0",
    "left初始为0时也能结束"
  ],
  "explanations": [
    "打包前依次剩3、2、1份；减到0后条件不成立，显示打包完成。",
    "第一次检查就不成立，不执行循环体，只显示打包完成。"
  ],
  "fill": "left = int(input())\nwhile ________:\n    print(\"待打包：\", left)\n    left -= 1\nprint(\"打包完成\")"
}
```

### 展示页数据

```json
{
  "points": [],
  "steps": [
    "工作人员要把剩余资料逐份打包。请在每次打包前显示还剩多少份，打完后显示完成提示。",
    "输入：最初份数n，为0—4的整数。",
    "输出：“待打包： 份数”逐次从n显示到1，最后显示“打包完成”。0份时只显示完成。",
    "用while检查剩余数是否大于0，每轮减1，完成提示放在循环外。"
  ],
  "figure": {
    "kind": "result",
    "filename": "s04_09.py",
    "full_prompt": true,
    "statement_style": "problem",
    "emphasis": [
      {
        "text": "输入：",
        "tone": "key"
      },
      {
        "text": "输出：",
        "tone": "key"
      },
      {
        "text": "每轮减1",
        "tone": "rule"
      },
      {
        "text": "0份时只显示完成",
        "tone": "rule"
      }
    ]
  }
}
```

### 教师备注（不上屏）

巡视核对：每轮left减1，终止时不显示待打包0；left初始为0时也能结束。
纠偏提示：while前给初值，循环内更新，循环外显示完成。
教师答案（不上屏）：
```python
left = int(input())
while left > 0:
    print("待打包：", left)
    left -= 1
print("打包完成")
```

## 页面 s04-word

- 页型：example
- 标题：while循环：反复输入与结束条件
- 用时分钟：2
- 对应要求：S04
- 执行方式：exec
- 承接问题：word保存当前输入；普通内容处理后再读取下一项。第一次就是完成时不会进入循环。

### 上屏内容

作用：反复读取新内容，直到输入“完成”。
写法：循环前先读第一项；循环内再次input，并把新值存回word。
结束：word为“完成”时，word != "完成"为False，循环结束。

### 代码

```python
word = input()
while word != "完成":
    print("继续登记")
    word = input()
print("登记完成")
```

### 运行证据

```text
输入：发资料、完成
程序输出：
继续登记
登记完成
```

### 学生任务

按本节题卡运行核对，节末提交。

### 编程页数据

```json
{
  "layout": "code-output",
  "transcript": [
    {
      "kind": "input",
      "text": "发资料"
    },
    {
      "kind": "output",
      "text": "继续登记"
    },
    {
      "kind": "input",
      "text": "完成"
    },
    {
      "kind": "output",
      "text": "登记完成"
    }
  ]
}
```

### 展示页数据

```json
{
  "points": [
    "作用：反复读取新内容，直到输入“完成”。",
    "写法：循环前先读第一项；循环内再次input，并把新值存回word。",
    "结束：word为“完成”时，word != \"完成\"为False，循环结束。"
  ],
  "steps": [
    "运行s04demo.py，依次输入“发资料”“完成”，每项后回车。"
  ],
  "figure": {
    "kind": "screenshots",
    "images": [
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-word.png",
        "label": "代码1—4行",
        "caption": "本机s04demo.py，第1—4行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          150,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-word.png",
        "label": "代码5—5行",
        "caption": "本机s04demo.py，第5—5行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          326,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-word.png",
        "label": "真实运行结果",
        "caption": "控制台输入：发资料、完成；每项输入后回车。绿色文字为键盘输入。",
        "width": 2800,
        "height": 1908,
        "crop": [
          150,
          1420,
          1000,
          230
        ],
        "display_height": 220
      }
    ],
    "compact": true,
    "source": "本机实拍 · PyCharm中文界面 · Python3.12.13 · macOS",
    "source_url": "../../assets/courseware/s04-pycharm-live/README.md",
    "teaching": true,
    "emphasis": [
      {
        "text": "作用：",
        "tone": "key"
      },
      {
        "text": "写法：",
        "tone": "key"
      },
      {
        "text": "结束：",
        "tone": "key"
      },
      {
        "text": "循环内再次input",
        "tone": "rule"
      },
      {
        "text": "把新值存回word",
        "tone": "rule"
      },
      {
        "text": "循环结束",
        "tone": "rule"
      }
    ]
  }
}
```

### 教师备注（不上屏）

完整代码和文字记录与本机实拍对应。分代码片段查看时保留原有行号关系；不得把后半段当成独立程序运行。

## 页面 s04-task-10

- 页型：practice
- 标题：练习S04-10：登记到收到完成口令
- 用时分钟：8
- 对应要求：S04
- 执行方式：exec
- 承接问题：资料登记处事先不知道有多少次操作。请不断读取文字，每收到一项普通内容就显示继续登记，收到“完成”才停止。

### 上屏内容

资料登记处事先不知道有多少次操作。请不断读取文字，每收到一项普通内容就显示继续登记，收到“完成”才停止。
输入：每行一段文字，最后一行一定是“完成”；最多4行，文字不为空。
输出：每项普通内容对应一行“继续登记”；“完成”不算普通内容，最后显示“登记完成”。
使用while，每轮重新读取下一项；第一次就是完成时，不显示继续登记。

### 代码

无。

### 运行证据

```text
示例1
输入：
张贴海报
发放资料
完成
输出：
继续登记
继续登记
登记完成
解释：前两项分别显示继续登记；收到完成后只显示最后的登记完成。
示例2
输入：
完成
输出：
登记完成
解释：第一项就要求停止，所以不进入循环，只有登记完成。
```

### 学生任务

通过课堂练习系统提交s04_10.py及每组输入输出文本。

### 编程页数据

```json
{
  "layout": "exercise",
  "sample": {
    "input": "张贴海报\n发放资料\n完成",
    "output": "继续登记\n继续登记\n登记完成"
  },
  "samples": [
    {
      "input": "张贴海报\n发放资料\n完成",
      "output": "继续登记\n继续登记\n登记完成"
    },
    {
      "input": "完成",
      "output": "登记完成"
    }
  ],
  "checks": [
    "完成口令不按普通内容处理",
    "循环内部再次input，避免一直处理旧内容"
  ],
  "explanations": [
    "前两项分别显示继续登记；收到完成后只显示最后的登记完成。",
    "第一项就要求停止，所以不进入循环，只有登记完成。"
  ],
  "fill": "word = input()\nwhile word != \"完成\":\n    print(\"继续登记\")\n    word = ________\nprint(\"登记完成\")"
}
```

### 展示页数据

```json
{
  "points": [],
  "steps": [
    "资料登记处事先不知道有多少次操作。请不断读取文字，每收到一项普通内容就显示继续登记，收到“完成”才停止。",
    "输入：每行一段文字，最后一行一定是“完成”；最多4行，文字不为空。",
    "输出：每项普通内容对应一行“继续登记”；“完成”不算普通内容，最后显示“登记完成”。",
    "使用while，每轮重新读取下一项；第一次就是完成时，不显示继续登记。"
  ],
  "figure": {
    "kind": "result",
    "filename": "s04_10.py",
    "full_prompt": true,
    "statement_style": "problem",
    "emphasis": [
      {
        "text": "输入：",
        "tone": "key"
      },
      {
        "text": "输出：",
        "tone": "key"
      },
      {
        "text": "每轮重新读取",
        "tone": "rule"
      },
      {
        "text": "第一次就是完成",
        "tone": "rule"
      }
    ]
  }
}
```

### 教师备注（不上屏）

巡视核对：完成口令不按普通内容处理；循环内部再次input，避免一直处理旧内容。
纠偏提示：下一次input的返回值重新保存到word。
教师答案（不上屏）：
```python
word = input()
while word != "完成":
    print("继续登记")
    word = input()
print("登记完成")
```

## 页面 s04-zero

- 页型：example
- 标题：while循环：累加与结束标记
- 用时分钟：3
- 对应要求：S04
- 执行方式：exec
- 承接问题：只有非0金额才进入循环累加；更新amount就是读取下一笔，不是给金额加1。

### 上屏内容

作用：累计多笔金额，用约定的标记结束录入。
写法：先读第一笔；非0才累加，循环内再读下一笔并保存到amount。
本例：12、8进入合计，0只用于结束，所以总额为20元。

### 代码

```python
amount = int(input())
total = 0
while amount != 0:
    total += amount
    amount = int(input())
print("支出合计：", total, "元")
```

### 运行证据

```text
输入：12、8、0
程序输出：
支出合计： 20 元
```

### 学生任务

按本节题卡运行核对，节末提交。

### 编程页数据

```json
{
  "layout": "code-output",
  "transcript": [
    {
      "kind": "input",
      "text": "12"
    },
    {
      "kind": "input",
      "text": "8"
    },
    {
      "kind": "input",
      "text": "0"
    },
    {
      "kind": "output",
      "text": "支出合计： 20 元"
    }
  ]
}
```

### 展示页数据

```json
{
  "points": [
    "作用：累计多笔金额，用约定的标记结束录入。",
    "写法：先读第一笔；非0才累加，循环内再读下一笔并保存到amount。",
    "本例：12、8进入合计，0只用于结束，所以总额为20元。"
  ],
  "steps": [
    "运行s04demo.py，依次输入12、8、0，每项后按回车。"
  ],
  "figure": {
    "kind": "screenshots",
    "images": [
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-zero.png",
        "label": "代码1—4行",
        "caption": "本机s04demo.py，第1—4行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          150,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-zero.png",
        "label": "代码5—6行",
        "caption": "本机s04demo.py，第5—6行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          326,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-zero.png",
        "label": "真实运行结果",
        "caption": "控制台输入：12、8、0；每项输入后回车。绿色文字为键盘输入。",
        "width": 2800,
        "height": 1908,
        "crop": [
          150,
          1420,
          1000,
          230
        ],
        "display_height": 220
      }
    ],
    "compact": true,
    "source": "本机实拍 · PyCharm中文界面 · Python3.12.13 · macOS",
    "source_url": "../../assets/courseware/s04-pycharm-live/README.md",
    "teaching": true,
    "emphasis": [
      {
        "text": "作用：",
        "tone": "key"
      },
      {
        "text": "写法：",
        "tone": "key"
      },
      {
        "text": "本例：",
        "tone": "key"
      }
    ]
  }
}
```

### 教师备注（不上屏）

完整代码和文字记录与本机实拍对应。分代码片段查看时保留原有行号关系；不得把后半段当成独立程序运行。

## 页面 s04-task-11

- 页型：practice
- 标题：练习S04-11：用0结束金额录入
- 用时分钟：8
- 对应要求：S04
- 执行方式：exec
- 承接问题：班委逐笔录入支出，录完输入0作为结束标记。请计算0出现之前所有金额的合计。

### 上屏内容

班委逐笔录入支出，录完输入0作为结束标记。请计算0出现之前所有金额的合计。
输入：每笔一个不小于0的整数元，最后一项一定为0；含结束标记最多5项。
输出：“支出合计： 金额 元”。0只表示结束，不再读取后面的数据；第一次为0时合计为0。
使用while，把本笔金额加入合计后，再读取下一笔。

### 代码

无。

### 运行证据

```text
示例1
输入：
12
8
0
输出：
支出合计： 20 元
解释：先加12和8，共20元；0结束，不再等待输入。
示例2
输入：
0
输出：
支出合计： 0 元
解释：没有任何支出记录，合计为0元。
示例3
输入：
5
0
输出：
支出合计： 5 元
解释：只加第一笔5元，然后结束。
```

### 学生任务

通过课堂练习系统提交s04_11.py及每组输入输出文本。

### 编程页数据

```json
{
  "layout": "exercise",
  "sample": {
    "input": "12\n8\n0",
    "output": "支出合计： 20 元"
  },
  "samples": [
    {
      "input": "12\n8\n0",
      "output": "支出合计： 20 元"
    },
    {
      "input": "0",
      "output": "支出合计： 0 元"
    },
    {
      "input": "5\n0",
      "output": "支出合计： 5 元"
    }
  ],
  "checks": [
    "0不进入统计",
    "total在循环前初始化，只显示最终合计"
  ],
  "explanations": [
    "先加12和8，共20元；0结束，不再等待输入。",
    "没有任何支出记录，合计为0元。",
    "只加第一笔5元，然后结束。"
  ],
  "fill": "amount = int(input())\ntotal = 0\nwhile amount != 0:\n    total += amount\n    amount = ________\nprint(\"支出合计：\", total, \"元\")"
}
```

### 展示页数据

```json
{
  "points": [],
  "steps": [
    "班委逐笔录入支出，录完输入0作为结束标记。请计算0出现之前所有金额的合计。",
    "输入：每笔一个不小于0的整数元，最后一项一定为0；含结束标记最多5项。",
    "输出：“支出合计： 金额 元”。0只表示结束，不再读取后面的数据；第一次为0时合计为0。",
    "使用while，把本笔金额加入合计后，再读取下一笔。"
  ],
  "figure": {
    "kind": "result",
    "filename": "s04_11.py",
    "full_prompt": true,
    "statement_style": "problem",
    "emphasis": [
      {
        "text": "输入：",
        "tone": "key"
      },
      {
        "text": "输出：",
        "tone": "key"
      },
      {
        "text": "0作为结束标记",
        "tone": "rule"
      },
      {
        "text": "第一次为0时合计为0",
        "tone": "rule"
      }
    ]
  }
}
```

### 教师备注（不上屏）

巡视核对：0不进入统计；total在循环前初始化，只显示最终合计。
纠偏提示：先读取第一笔；循环内部负责加本笔并读下一笔。
教师答案（不上屏）：
```python
amount = int(input())
total = 0
while amount != 0:
    total += amount
    amount = int(input())
print("支出合计：", total, "元")
```

## 页面 s04-stop

- 页型：example
- 标题：while排错：遗漏变量更新
- 用时分钟：3
- 对应要求：S04
- 执行方式：exec
- 承接问题：每轮都还剩3，说明left没有更新。先停止；本次KeyboardInterrupt与退出130表示手动中断。

### 上屏内容

问题：left一直是3，left>0就一直成立，程序会继续等待输入。
修复：先点击停止按钮，再在循环内补上剩余数减1的语句。
停止记录：本次KeyboardInterrupt和退出130表示手动中断。

### 代码

```python
left = 3
while left > 0:
    input()
    print("还剩：", left)
print("发放完成")
```

### 运行证据

```text
输入：第一份、第二份
程序输出：
还剩： 3
还剩： 3
手动停止后KeyboardInterrupt，退出代码130。
```

### 学生任务

按本节题卡运行核对，节末提交。

### 编程页数据

```json
{
  "layout": "code-output",
  "transcript": [
    {
      "kind": "input",
      "text": "第一份"
    },
    {
      "kind": "output",
      "text": "还剩： 3"
    },
    {
      "kind": "input",
      "text": "第二份"
    },
    {
      "kind": "output",
      "text": "还剩： 3"
    }
  ]
}
```

### 展示页数据

```json
{
  "points": [
    "问题：left一直是3，left>0就一直成立，程序会继续等待输入。",
    "修复：先点击停止按钮，再在循环内补上剩余数减1的语句。",
    "停止记录：本次KeyboardInterrupt和退出130表示手动中断。"
  ],
  "steps": [
    "运行后输入任意文字两次，观察剩余数，再点击顶部红色停止按钮。"
  ],
  "figure": {
    "kind": "screenshots",
    "images": [
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-stop.png",
        "label": "代码1—4行",
        "caption": "本机s04demo.py，第1—4行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          150,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-stop.png",
        "label": "代码5—5行",
        "caption": "本机s04demo.py，第5—5行；按本课每层4空格缩进。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1030,
          326,
          1000,
          220
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-stop.png",
        "label": "真实运行结果",
        "caption": "控制台输入：第一份、第二份；每项输入后回车。绿色文字为键盘输入。",
        "width": 2800,
        "height": 1908,
        "crop": [
          150,
          1420,
          1000,
          230
        ],
        "display_height": 220
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-stop.png",
        "label": "顶部停止按钮",
        "caption": "观察剩余数仍为3后，点击顶部红色方块停止。",
        "width": 2800,
        "height": 1908,
        "crop": [
          1880,
          0,
          600,
          190
        ],
        "display_height": 180
      },
      {
        "src": "../../assets/courseware/s04-pycharm-live/s04-stopped.png",
        "label": "手动停止结果",
        "caption": "本次点击停止后显示KeyboardInterrupt、退出代码130，表示手动中断。",
        "width": 2800,
        "height": 1908,
        "crop": [
          150,
          1660,
          1000,
          190
        ],
        "display_height": 200
      }
    ],
    "compact": true,
    "source": "本机实拍 · PyCharm中文界面 · Python3.12.13 · macOS",
    "source_url": "../../assets/courseware/s04-pycharm-live/README.md",
    "teaching": true,
    "emphasis": [
      {
        "text": "问题：",
        "tone": "key"
      },
      {
        "text": "修复：",
        "tone": "key"
      },
      {
        "text": "停止记录：",
        "tone": "key"
      }
    ]
  }
}
```

### 教师备注（不上屏）

完整代码和文字记录与本机实拍对应。分代码片段查看时保留原有行号关系；不得把后半段当成独立程序运行。

## 页面 s04-task-12

- 页型：practice
- 标题：练习S04-12：停下并修好不结束的发放程序
- 用时分钟：7
- 对应要求：S04
- 执行方式：exec
- 承接问题：发放台原有3份资料，每发出一份就输入任意文字并回车。右侧程序的剩余数一直不变，请停止运行并修复。

### 上屏内容

发放台原有3份资料，每发出一份就输入任意文字并回车。右侧程序的剩余数一直不变，请停止运行并修复。
先运行错误代码，输入两次文字，观察两次都还剩3。点击PyCharm停止按钮，不继续等待。
修复后：每次输入表示发出1份，先让剩余数减1，再显示“还剩： 份数”。3次后依次为2、1、0，最后显示“发放完成”。
提交修改后的文件、停止前现象、修改说明及复测结果。不需要try/except。

### 代码

无。

### 运行证据

```text
示例1
输入：
第一份
第二份
第三份
输出：
还剩： 2
还剩： 1
还剩： 0
发放完成
解释：每次输入后先扣1，剩余数依次为2、1、0。此后while条件不成立，显示完成，不再要求第四项输入。
```

### 学生任务

通过课堂练习系统提交s04_12.py及每组输入输出文本。另交停止前现象及具体修改说明。

### 编程页数据

```json
{
  "layout": "exercise",
  "sample": {
    "input": "第一份\n第二份\n第三份",
    "output": "还剩： 2\n还剩： 1\n还剩： 0\n发放完成"
  },
  "samples": [
    {
      "input": "第一份\n第二份\n第三份",
      "output": "还剩： 2\n还剩： 1\n还剩： 0\n发放完成"
    }
  ],
  "checks": [
    "先减1再显示，最终为2/1/0",
    "三次输入后自行结束，不靠停止按钮结束正确版本"
  ],
  "explanations": [
    "每次输入后先扣1，剩余数依次为2、1、0。此后while条件不成立，显示完成，不再要求第四项输入。"
  ],
  "fill": "left = 3\nwhile left > 0:\n    input()\n    ________\n    print(\"还剩：\", left)\nprint(\"发放完成\")",
  "starter": "left = 3\nwhile left > 0:\n    input()\n    print(\"还剩：\", left)\nprint(\"发放完成\")"
}
```

### 展示页数据

```json
{
  "points": [],
  "steps": [
    "发放台原有3份资料，每发出一份就输入任意文字并回车。右侧程序的剩余数一直不变，请停止运行并修复。",
    "先运行错误代码，输入两次文字，观察两次都还剩3。点击PyCharm停止按钮，不继续等待。",
    "修复后：每次输入表示发出1份，先让剩余数减1，再显示“还剩： 份数”。3次后依次为2、1、0，最后显示“发放完成”。",
    "提交修改后的文件、停止前现象、修改说明及复测结果。不需要try/except。"
  ],
  "figure": {
    "kind": "result",
    "filename": "s04_12.py",
    "full_prompt": true,
    "statement_style": "problem",
    "emphasis": [
      {
        "text": "修复后：",
        "tone": "key"
      },
      {
        "text": "先运行错误代码",
        "tone": "key"
      },
      {
        "text": "点击PyCharm停止按钮",
        "tone": "rule"
      },
      {
        "text": "先让剩余数减1",
        "tone": "rule"
      },
      {
        "text": "3次后",
        "tone": "rule"
      }
    ]
  }
}
```

### 教师备注（不上屏）

巡视核对：先减1再显示，最终为2/1/0；三次输入后自行结束，不靠停止按钮结束正确版本。
纠偏提示：缺少的是循环内的剩余数更新，不是修改while条件。
教师答案（不上屏）：
```python
left = 3
while left > 0:
    input()
    left -= 1
    print("还剩：", left)
print("发放完成")
```

## 页面 s04-summary-3

- 页型：summary
- 标题：第3小节小结：while的条件与更新
- 用时分钟：2
- 对应要求：S04
- 执行方式：exec
- 承接问题：提交s04_09.py—s04_12.py；排错另附停止前两次还剩3的现象与修改说明。

### 上屏内容

while每轮先检查条件。要靠条件结束，就更新条件用到的变量；重新输入时也要保存新值。

### 代码

无。

### 运行证据

```text
一直处理同一项 | 循环内是否读取并保存下一项
剩余数一直不变 | 是否在循环体内减1
刚开始就结束 | 初值是否已让条件为False
```

### 学生任务

本页用于查规则；提交本节题卡列出的.py及各组输入输出记录。

### 展示页数据

```json
{
  "points": [
    "while每轮先检查条件。要靠条件结束，就更新条件用到的变量；重新输入时也要保存新值。"
  ],
  "steps": [],
  "figure": {
    "kind": "lesson",
    "headers": [
      "现象",
      "先检查哪里"
    ],
    "rows": [
      [
        "一直处理同一项",
        "循环内是否读取并保存下一项"
      ],
      [
        "剩余数一直不变",
        "是否在循环体内减1"
      ],
      [
        "刚开始就结束",
        "初值是否已让条件为False"
      ]
    ],
    "note": ""
  }
}
```

### 教师备注（不上屏）

先让学生用本页数字说明实际执行过程，再核对运行；未完成项登记补验收。

