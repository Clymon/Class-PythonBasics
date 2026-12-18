# CodeCombat 从顺序到 while 的设计复盘

2026-11-03，教师备课记录，不是学生任务单。依据本课 S01—S04 教案、[现有三关设计与实测](2026-11-03-CodeCombat本机试跑记录.md)、[地图原则](../CodeCombat原创关卡设计经验与原则.md)，核对 [Python 3.12 控制流文档](https://docs.python.org/3.12/tutorial/controlflow.html)和 CodeCombat 公开的 [CS1 指南](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs1.md)、[CS3 指南](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs3.md)。旧 CodeCombat 指南的知识出现顺序与本课不同，因此以本课顺序为主，不照搬关卡序号。

这次设计最重要的发现：现有第三关有巡逻守卫，但固定绕行路线可通关，学生无需读取状态。它能练观察和排错，不能作为 `if` 或 `while` 的学习证据。设计条件关时，至少给两种可见状态，并要求同一段代码产生不同动作；设计 `while` 关时，要让学生在运行中重新检查状态，并安排零次和多次两种情形。已知次数与未知次数的对照比单纯增加怪物数量更能说明 `for` 与 `while` 的区别。

另一处风险是平台提前判胜。若角色一碰到短地图终点，程序剩余的多余移动就不再执行，那么硬写“移动五次”也可能通过 2 格、4 格和 5 格三种地图，失去变长关卡的教学意义。多场景判定必须在动作和代码结束时复核最终位置与额外动作；这个机制尚未实现，不能先发布 C15/D18。

设计稿见[逐关路线](../CodeCombat原创关卡路线_顺序至while.md)。当前只完成教学与机制规格，不宣称 B—D 关可玩。游戏中拟用的状态读取 API 必须逐个在本地 Python 编辑器实测；学生仍通过 PyCharm 完成普通 Python 迁移题。未来每做完一关再记录真实浏览器成功/失败证据和学生试教反馈。
