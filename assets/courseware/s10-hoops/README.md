# S10 街机投篮截图与游戏源码

基于实际分发包在 macOS 上运行，Python 3.11.15，Pygame 2.6.1，SDL Cocoa。截图来自 1060×650 游戏画布并保存为不带 alpha 的 RGB PNG。首图取自学生包，其余由教师包按本关规定操作获得。

| 截图 | 操作 |
|---|---|
| 00-启动界面.png | 学生工程运行 play.py |
| 01-开机广播.png | 第一关点击启动 |
| 02-远投提示.png | 第二关选远投 |
| 03-投偏累计不变.png | 第三关依次近投命中、远投命中、远投投偏 |
| 04-挑战局结算.png | 第四关切校准，开启挑战并完成同样三球 |

固定界面使用 Pygame 的[事件](https://www.pygame.org/docs/ref/event.html)和[绘图](https://www.pygame.org/docs/ref/draw.html) API。打包及课堂课件的入口为 tools/courseware/build_tenth_session.py。
