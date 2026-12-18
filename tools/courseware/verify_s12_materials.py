"""Verify the extracted S12 materials against the actual student loader."""
from pathlib import Path
import shutil
import subprocess
import sys


def verify(folder):
    student = folder / '学生实训'
    teacher = folder / '教师参考'
    game = student / '游戏工程'
    sys.path.insert(0, str(game))
    from class_loader import load_party

    outputs = (
        "小林 2 ['西游记']", "小林 2 30 ['西游记']", '14\n30',
        '校图书馆 校图书馆\n实训分馆 新校图书馆',
        '小林 西游记\n小林 三国演义',
    )
    tasks = sorted((student / '纯代码').glob('练习?_*.py'))
    assert len(tasks) == len(outputs)
    for task, output in zip(tasks, outputs):
        starter = subprocess.check_output([sys.executable, '-I', '-S', str(task)],
                                          cwd=task.parent, text=True).strip()
        assert starter and starter != output, task
        answer = teacher / '纯代码参考' / task.name
        actual = subprocess.check_output([sys.executable, '-I', '-S', str(answer)], text=True).strip()
        assert actual == output, (task, actual, output)

    def cli(stage, command):
        return subprocess.check_output(
            [sys.executable, '验收战报.py', str(stage), command],
            cwd=game, text=True,
        )

    def copy_reference(level, *names):
        for name in names:
            shutil.copyfile(teacher / f'第{level}关参考' / name, game / name)

    def battle(stage):
        return load_party(game / f'stage{stage:02}.py', stage - 1, with_battle=True)

    baseline_team, baseline = battle(5)
    cli(5, '保存基线')
    copy_reference(5, 'heroes.py', 'stage05.py')
    revised_team, revised = battle(5)
    assert baseline_team == revised_team and baseline == revised and revised.won
    assert len(revised.events) == 16
    heal = next(e for e in revised.events if e.move == '治疗术')
    assert (heal.round, heal.targets, heal.hp[0]) == (2, (0,), 23)
    assert any(e.round == 3 and e.actor == 2 and e.move == '惩击' for e in revised.events)
    assert revised.events[-1].round == 4
    cli(5, '核对')

    copy_reference(6, 'stage06.py')
    single_team, single = battle(6)
    cli(6, '查看')
    copy_reference(6, 'heroes.py')
    group_team, group = battle(6)
    assert single_team == group_team and single.won and group.won
    assert not any(e.move == '群体治疗' for e in single.events)
    assert single.events[-1].hp == (11, 8, 8)
    group_index = next(i for i, event in enumerate(group.events) if event.move == '群体治疗')
    first_group = group.events[group_index]
    assert (first_group.round, first_group.targets, first_group.hp) == (2, (0, 1, 2), (24, 15, 14))
    assert tuple(after - before for after, before in zip(first_group.hp, group.events[group_index - 1].hp)) == (1, 1, 4)
    single_index = next(i for i, event in enumerate(group.events) if event.move == '治疗术')
    followup = group.events[single_index]
    assert (followup.round, followup.targets) == (3, (2,))
    assert followup.hp[2] - group.events[single_index - 1].hp[2] == 6
    assert group.events[-1].round == 6 and group.events[-1].hp == (16, 13, 12)
    cli(6, '查看')
    stage6 = game / 'stage06.py'
    original = stage6.read_text(encoding='utf-8')
    equipment = '    medic.equip("群体治疗")'
    assert original.count(equipment) == 1
    try:
        stage6.write_text(original.replace(equipment, '    # medic.equip("群体治疗")'), encoding='utf-8')
        _, no_group = battle(6)
        assert not any(event.move == '群体治疗' for event in no_group.events)
        assert any(event.round == 2 and event.move == '治疗术' and event.targets == (2,) for event in no_group.events)
    finally:
        stage6.write_text(original, encoding='utf-8')
    _, restored = battle(6)
    assert restored == group
    cli(5, '核对')
    print('A–E 参考输出一致，第 5 关战报等价，第 6 关群疗及装备移除、恢复均通过。')


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve())
