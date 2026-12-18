#!/usr/bin/env python3
"""核验22项原要求的本次/分阶段/后续安置，不把后续计划算作本次覆盖。"""
import argparse
import hashlib
import json
from build_first_session import parse_sources, ROOT
TARGET=ROOT/'course-design/S01-官方要求与参考课件内容对应表.md'
REGISTRY=ROOT/'course-design/S01-内容覆盖清单.json'

def make_report():
    pages,_=parse_sources();items=json.loads(REGISTRY.read_text());known={r['id'] for r in items}
    assert len(known)==len(items)==22,'原要求清单不得静默删改数量'
    for p in pages:
        assert set(p['requirements'])<=known,f'{p["id"]}未知要求'
    rows=[];counts={k:0 for k in ['current','staged','deferred']};labels=dict(current='本次',staged='分阶段',deferred='后续')
    for r in items:
        status=r['delivery'];assert status in counts;counts[status]+=1
        linked=[(i,p) for i,p in enumerate(pages,1) if r['id'] in p['requirements']]
        if status in {'current','staged'}:assert linked,f'{r["id"]}缺本次落点'
        if status=='current':assert any(p['type']=='practice' for _,p in linked),f'{r["id"]}缺实践'
        if status=='deferred':assert not linked,f'{r["id"]}后续项目被误计首讲'
        follow=r['followup']
        if status!='current':assert follow and all(follow.get(k) for k in ['where','content','evidence','status'])
        location='、'.join(str(i) for i,_ in linked) or '—'
        later='—' if not follow else follow['where']+'；'+follow['content']+'；验收：'+follow['evidence']+'；'+follow['status']
        rows.append(f'| {r["id"]} {r["name"]} | {r["official"]}；{r["reference"]} | {r["standard"]} | {labels[status]} | {location}；{r["current_standard"]} | {later} |')
    provenance=[]
    for path in sorted((ROOT/'sources/official-docs').glob('*.docx')):
        provenance.append(f'- `{path.relative_to(ROOT)}`：SHA-256 `{hashlib.sha256(path.read_bytes()).hexdigest()}`。')
    return '''# 首次课：官方原要求与当前教学安置

2026-10-21。按用户选择的赫尔辛基小步教学方式变更实施设计，保留22项原要求和原验收文字。原官方教案未修改。这是现行教学安置表，不声称学校已批准排课变更。

本次/分阶段/后续分别为8/7/7项。“本次”表示按当前标准安排，不等于学生已掌握；“分阶段”本次只完成列出的部分；“后续”尚未讲解或验收，不计首讲覆盖。后续位置已经明确，制作进度见各项状态；第二讲部分材料已制作，但未现场授课验收，仍须在对应单元落实。

四节45分钟先导入程序/Python/PyCharm，再按官方截图认识界面并创建运行；随后采用输出→输入和变量→当前值与类型→数值输入和计算；float仅限简单小数接收；第三小节新增print文件输出、UTF-8与关闭并实际打开核验，完整文件读写仍在后续文件单元。先前62页全范围方案的校验报告只表示历史状态，不能沿用来证明当前范围全覆盖。

[适配依据](S01-赫尔辛基方式与中文情境适配.md) · [现行教案](lesson-plans/S01-第一课-输入输出.md)

| 原要求 | 官方/原参考位置 | 原标准（保留） | 安置 | 本次页码与范围 | 后续位置、剩余内容与验收 |
|---|---|---|---|---|---|
'''+ '\n'.join(rows)+'''\n
## 官方来源留存

'''+ '\n'.join(provenance)+'''\n
原参考PPT仍保留本地sources/教学资料/01_Python概述/课件/第1章 Python概述.ppt与02_Python语法基础/课件/第2章 Python语法基础.ppt；此前文本核对记录和62页对应表在docs/project/history/2026-10-21-赫尔辛基方式改编前。原资料不因本次教学路线调整而删除。

## 核验

check_content_coverage.py --check检查编号、当前落点、后续归属与本表一致性；verify_first_session.py核对13段示范和20题中文练习。自动检查不检查学校批准状态，也不证明后续材料完成或学生掌握。
'''

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check',action='store_true');args=ap.parse_args();s=make_report()
    if args.check:
        if not TARGET.exists() or TARGET.read_text()!=s:raise SystemExit('对应表需更新：运行本脚本不加--check')
    else:TARGET.write_text(s)
    print('通过：22项原要求保留，8项本次、7项分阶段、7项后续；后续未计为首讲已覆盖。')
if __name__=='__main__':main()
