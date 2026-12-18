# CodeCombat官方课程与本课对应核查

核查日期：2026-11-03。教师备课研究，不是学生任务单。依据CodeCombat官方仓库公开教学指南与官方帮助；未创建班级、购买授权、登录逐关试跑或验证自部署。

## 资料时效与结论

公开仓库的CS1指南文首更新日期为2018-08-27，CS2为2016-09-14，CS3为2016-12-19，CS4为2016-10-24，GD1五日稿为2019-03-06。它们可证明设计思路和公开课程序列，不能据此承诺当前账号的关卡序号、解锁条件、全部API或中文资源完全一致。当前官方帮助仍引导教师在Dashboard的Curriculum里查看课程、课件，并从课件备注查对应关卡；学校实际选关应以该处为准。[当前上手指南](https://codecombat.zendesk.com/hc/en-us/articles/1500009108962-CodeCombat-Getting-Started-Guide)

最适合本课的用途是把变量、条件、循环和函数变成可观察的角色行为，并安排修改—运行—解释—换条件复测；不宜直接接管全部课程范围。现有S01输入输出/文件、S02数值运算、S03判断、S04循环保持自己的目标和验收。

## 官方公开课程序列

| 课程 | 公开指南的顺序 | 对本课的意义 |
|---|---|---|
| CS1 | 基础语法、顺序、字符串、注释和参数；while True重复；变量；综合竞技场 | 可作快速操作适应与循环可视化，但不是本课输入输出单元的完整替代 |
| CS2 | if、else、嵌套条件、函数、事件、竞技场 | 当前S03/S04最有衔接价值的选关区；函数与事件属于额外前置，初次试点应避开或提供已讲模板 |
| CS3 | 字符串拼接、算术、对象属性、返回值函数、!=、or/and、相对移动、时间/血量、break/continue | 能练运算和复合判断；仍需对应到普通数字/字符串程序 |
| CS4 | 条件while、列表（原文称Arrays）、嵌套while、优化、对象字面量、Python for、JavaScript for | 可衔接S04后续列表与嵌套；明显不能把平台顺序当作我们已经覆盖for/range的顺序 |
| GD1 | 生成对象、改变目标、改变属性、设计个人游戏并收集同伴反馈 | 比“控制英雄过关”更直接响应用户想改小游戏行为的目标；适合作为后续作品课 |

来源：[CS1](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs1.md)、[CS2](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs2.md)、[CS3](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs3.md)、[CS4](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs4.md)、[GD1](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/gd1-5day.md)。

## 与本课内容的对应和缺口

以下“任务”是本课可设计的变式，不是已验证存在的当前关卡名称。

| 本课目标 | 可视化任务设计 | 必须保留的普通Python验收 |
|---|---|---|
| 变量、赋值和当前值 | 每轮重新寻找目标，将返回的对象存入enemy；比较只寻找一次和反复寻找的差别 | 数值变量更新、input返回字符串、int/float转换 |
| 算术和比较 | 按血量比例、金币金额或距离决定行为；修改阈值比较画面 | 加减乘除、整除取余、round及数值边界；不能仅靠游戏自动结算算作掌握 |
| if/elif/else与and/or | 有目标才攻击；有目标且足够近才攻击，否则执行另一动作 | 60分及格、金额恰好等于预算等脱离游戏的边界测试 |
| while | 持续观察并行动，状态变化后再次判断；对比把观察语句放循环外/内 | 有限条件循环、输入结束标记、初始条件假、变量更新与停止 |
| for/range与列表遍历 | 按次数重复动作；遍历可见单位并筛选 | 标准Python range起止步长、不含终点、字符串与列表遍历 |
| break/continue | 达到目标后退出；不符合规则的记录跳过 | 确认循环后代码可执行、continue不会跳过必要更新；语法能独立使用 |
| 字符串 | 比较角色/物品类型，拼接对话 | 字符串索引、切片、方法、中文文本处理仍需本课专题练习 |
| 列表 | 获取多个对象并逐个处理，读取元素与筛选 | 创建、索引、增删改、排序、共享引用等仍需显式教学；称“列表”，不把原文Arrays照搬为Python数组 |
| 字典 | 用键值对描述对象配置；可在后续函数参数题中迁移 | Python字典的创建、访问、遍历、更新；游戏对象属性不是普通dict，obj.health不能直接等同obj['health'] |
| 元组 | 本批官方公开指南没有建立足够的系统覆盖证据 | 元组、不可变性、解包等保留现行普通Python安排 |
| 函数 | 把重复巡逻/攻击策略抽成函数，传入目标，按需要返回结果 | 区分调用现成hero方法与自己用def/return定义；参数、返回值和作用域独立验收 |
| 文件输入输出 | 游戏对话/状态可作为输出反馈 | hero.say不是print的完整替代；input/open/UTF-8/覆盖写入/关闭仍在PyCharm教学 |

## 第一次使用前必须补的最小解释

1. `hero`是环境提供的角色对象；点号表示调用它的能力；`hero.attack(enemy)`不是Python内置命令。第一次仅给当前关卡需要的2—3个API，不要求学生背完整库。官方语法卡直接以hero.moveRight、攻击参数、while True与变量作为入口。[CS1语法卡](https://files.codecombat.com/docs/resources/Course1PythonSyntaxGuide.pdf)
2. `enemy = hero.findNearestEnemy()`的结果是敌人对象或没有目标的状态，不是自动变成敌人名称或布尔值。`if enemy:`属于真值判断；不能解释成变量必须等于True，也不要改成`enemy == True`。先用存在/不存在的两种场景说明，当前代码具体None行为要逐关实测。官方FAQ明确要求没有目标时先检查，再攻击/测距离。[官方FAQ](https://discourse.codecombat.com/t/faq-check-before-posting/1027)
3. 游戏中`while True`用于不断刷新行为，关卡目标完成后游戏停止展示；不能由此推导while条件自动变False。普通CPython的while True若无break等退出方式会继续执行，应另外练有限条件和显式退出。[CS1循环段](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs1.md#lesson-2---loops)、[CS3控制语句](https://github.com/codecombat/codecombat/blob/master/app/assets/markdown/cs3.md#break-and-continue)
4. 若找不到方法，先检查该关可用命令、英雄/装备和前置要求。官方FAQ提到有些能力由装备提供；不能用更强装备通关就认为程序逻辑正确。[官方FAQ](https://discourse.codecombat.com/t/faq-check-before-posting/1027)

## 旧指南中的准确性问题

CS4的Python for章节同时举了遍历与range例子，也举出外层遍历、内层range的嵌套for。但将range描述为“创建整数数组”的说法不能直接写入本课Python3教材；应按本课标准说明range对象及其产生的取值。不要读取紧随其后的JavaScript for章节后，把初始化/条件/自增三段写法当作Python语法。

CS2的某些教学示例含小写`while true`、弯引号等文本问题。概念可参考，最终上屏代码仍须重新编写并验证；官方来源不等于每个片段都可原样复制运行。

## 平台Python与本机Python的边界

官方解析器Filbert的README说明其将Python源解析为JavaScript AST，并列出支持范围及尚未实现项。这证明不能将游戏环境视为完整CPython运行环境，但该README本身较旧，也不能据此宣称当前平台精确支持/不支持每个Python特性。选择语言、具体API、输入/输出、标准库和报错都需要实际账号环境核验。教材中的文件、异常、第三方模块等仍以机房本机Python为准。[官方Filbert仓库](https://github.com/codecombat/filbert)

## 用法建议与验收

建议先选CS1少量操作适应关，再挑CS2的简单if关（若已获许可）。45分钟先做到“找到目标—判断存在—执行动作”，不同时加入技能冷却、对象类型、距离阈值和事件回调。第一次不以排行榜为主要评价。

每项在游戏里完成后，学生指出哪行条件导致行为变化，再做一份不含hero API的普通Python小题。验收包含：本人改条件、说明后果、运行验证、保留源码和修改记录。已有两道S04简化作业仍可分别检查for+if与while+if，不能只用游戏通关替代。

要让学生设计小游戏，应在适应控制角色之后使用GD1或相近项目：改变目标、对象属性与关卡布局，互玩并提出修改建议；不要把仅控制英雄过关称作已经学会游戏制作。

## 授权与当前实施状态

当前官方上手指南称CS2—CS6、GD1—GD3、WD1/2需要学生许可；教师实际可见范围与地区方案另核实。公开教学指南并不意味着对应所有关卡可免费使用。[当前上手指南](https://codecombat.zendesk.com/hc/en-us/articles/1500009108962-CodeCombat-Getting-Started-Guide)

主仓库明确官网关卡未全部开源，因此拿到源代码、自部署成功与拥有完整课程/关卡访问权是不同事情。[CodeCombat仓库授权说明](https://github.com/codecombat/codecombat#license)

本记录没有更改S01—S04或S05教学计划，没有部署平台或验证当前账号关卡，现阶段只是选课与教学衔接依据。
