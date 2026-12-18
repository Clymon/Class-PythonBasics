# Python编程基础

面向高职软件技术专业，以学生在本机运行程序、纠错和提交为主线。

- [课程设计入口](course-design/README.md)：整体计划、设计规范、讲稿与课件要求。
- [首次课4小节教案](course-design/lesson-plans/S01-第一课-输入输出.md)：4×45分钟，按当前安置表安排输入输出、变量与数值计算，保留原官方要求及后续归属。
- [学生任务卡](course-design/S01-首次课4小节-学生任务卡.md)：任务、源文件、两轮测试和完成标准。
- [学期正式版 v1.0 目录](courseware/released/2026-2027第一学期/学期目录.html)　投影与下发共用同一份课件。
- [首次课HTML课件](courseware/released/2026-2027第一学期/课堂展示_第1课_输入输出.html)：53页，先做程序/Python/PyCharm导入与本机实拍操作，再按赫尔辛基方式小步推进，配四份源稿和20道中文题（17道基础任务、3道综合选做）。
- [课件索引](courseware/README.md)：当前编辑稿、配对源稿、审校与试讲状态。
- [项目协作规范](AGENTS.md)：目录、读取顺序、维护和发布规则。

官方资料保留在Git忽略的sources；当前设计在course-design；草稿在courseware/working。完成审校与现场试讲后才进入released。首次课已重设计，其余课程保留原任务框架，全学期排课与考核权重需按正式文件核定。

[正式版离线总包](courseware/released/2026-2027第一学期/exports/Python编程基础_2026-2027第一学期_v1.0.zip)含 15 份课件及第 10–13 课学生工程。2026-12-19 经课程负责人决定，本次免除实讲要求。运行 `python3 tools/courseware/release.py --check` 核验正式版，去掉 `--check` 可复建。新稿用 `--candidate`，第 14 课用 `--s14`。详见[课件索引](courseware/README.md)。

## 从 Git 获取课件

克隆仓库后，直接打开[正式版学期目录](courseware/released/2026-2027第一学期/学期目录.html)即可离线投影。需要学生工程时，在项目根目录运行 `python3 tools/courseware/release.py` 生成总包与五份实训配套，再执行 `python3 tools/courseware/release.py --check`。环境要求见[复建说明](course-design/审校记录/学期发布候选版-2026-12-18.md#复建)。

仓库保留课堂讲评、练习参考答案及构建所需的工程源文件。发给学生时可只取总包内的「学生实训」。原始资料、班内期末自练导出页、历史快照、检查截图和导出压缩包留在本地，相关本地链接需生成或备有对应资料后才能打开。

复核首次课原工作稿使用 `python3 tools/courseware/build_first_session.py`；检查：`python3 tools/courseware/build_first_session.py --check`。

首次课[内容对应表](course-design/S01-官方要求与参考课件内容对应表.md)区分官方要求、原PPT与本次讲练落点。检查覆盖：`python3 tools/courseware/check_content_coverage.py --check`；代码核验：`python3 tools/courseware/verify_first_session.py`。

首次课[HEL配套习题v2（TXT）](course-design/exercise-bank/S01-赫尔辛基首次课习题-中文适配版.txt)与课件H01—H20为同一套题；[逐题调整表](course-design/S01-HEL习题与课件配套调整表.md)记录旧21题的去向。

- [第二讲单文件课件](courseware/released/2026-2027第一学期/课堂展示_第2课_数字与运算符.html)：四小节42页，算术、赋值、比较逻辑与综合，配18道练习、真实PyCharm截图。
- [第二讲教案](course-design/lesson-plans/S02-第二课-数字与运算符.md) · [配套习题](course-design/exercise-bank/S02-第二讲配套习题.txt)。
- [第四讲单文件课件](courseware/released/2026-2027第一学期/课堂展示_第4课_循环程序控制结构.html)：四小节46页，for/range及字符/名单遍历、累加、while、break/continue；17题、真实运行截图。
- [第四讲教案](course-design/lesson-plans/S04-第四课-循环程序控制结构.md) · [配套习题](course-design/exercise-bank/S04-第四讲配套习题.txt) · [范围与第五讲承接](course-design/S04-教学范围与第五讲承接.md)。
