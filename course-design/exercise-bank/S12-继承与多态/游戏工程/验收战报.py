"""在游戏工程中运行。第 5 关保存改前战报并核对改动，第 6 关查看治疗。"""

import ast
import json
import sys
from dataclasses import asdict
from pathlib import Path

from class_loader import load_party
from engine import STAGES


ROOT = Path(__file__).resolve().parent
BASELINE = ROOT / "第5关基线.json"
COMMANDS = {("5", "保存基线"), ("5", "核对"), ("6", "查看")}


def battle_record(team, battle):
    return {
        "队伍": [asdict(member) for member in team],
        "结算": {"通关": battle.won, "星级": battle.stars},
        "行动": [
            {
                "回合": event.round,
                "出手者": event.actor,
                "动作": event.move,
                "目标": event.targets,
                "我方血量": event.hp,
                "敌方血量": event.enemy_lives,
                "我方冷却": event.cooldowns,
                "敌方冷却": event.enemy_cooldowns,
                "剩余物品": event.items,
            }
            for event in battle.events
        ],
    }


def print_medic_actions(index, team, battle):
    medic = next((place for place, member in enumerate(team) if member.role == "牧师"), None)
    print(STAGES[index].title, "｜", battle.reason)
    previous_hp = tuple(member.hp for member in team)
    for event in battle.events:
        if event.actor == medic:
            summary = event.text.splitlines()[0]
            if event.move in {"治疗术", "群体治疗"}:
                details = "、".join(
                    f"{team[target].name} {previous_hp[target]}→{event.hp[target]}"
                    for target in event.targets
                )
                summary += f" {details}"
            print(f"第 {event.round} 回合｜{summary}")
        previous_hp = event.hp
    ending = battle.events[-1].hp
    print("结束血量｜" + "、".join(f"{member.name} {hp}" for member, hp in zip(team, ending)))


def priest_method_lines():
    source = ast.parse((ROOT / "heroes.py").read_text(encoding="utf-8"))
    return {
        node.lineno
        for cls in source.body
        if isinstance(cls, ast.ClassDef) and cls.name == "Priest"
        and any(isinstance(base, ast.Name) and base.id == "Hero" for base in cls.bases)
        for node in cls.body
        if isinstance(node, ast.FunctionDef) and node.name == "choose_action"
    }


def compare_baseline(record):
    try:
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError("找不到第 5 关基线。请用改前版本运行「5 保存基线」。") from None
    if not isinstance(baseline, dict) or not isinstance(baseline.get("行动"), list):
        raise ValueError("基线格式不完整。请用改前版本重新保存基线。")
    if baseline.get("队伍") != record["队伍"]:
        raise ValueError("配点、装备或站位发生变化。请恢复固定编队后再核对。")
    old_moves, new_moves = baseline["行动"], record["行动"]
    for number, (old, new) in enumerate(zip(old_moves, new_moves), 1):
        if not isinstance(old, dict):
            raise ValueError("基线行动记录损坏。请用改前版本重新保存基线。")
        if old != new:
            fields = "、".join(field for field in new if old.get(field) != new[field])
            raise ValueError(f"第 {number} 次行动的{fields}不同。请核对这一回合。")
    if len(old_moves) != len(new_moves) or baseline.get("结算") != record["结算"]:
        raise ValueError("行动次数或结算不同。请核对单疗条件和回退到父类的分支。")
    print(f"第 5 关行为一致｜{len(new_moves)} 次行动的顺序、目标、血量与冷却相同，结算一致。")


def main(args):
    if tuple(args) not in COMMANDS:
        print("请运行以下命令之一")
        print("python 验收战报.py 5 保存基线")
        print("python 验收战报.py 5 核对")
        print("python 验收战报.py 6 查看")
        return 2
    level, command = args
    index = int(level) - 1
    medic_lines = []

    def record_action(file, line, _slot, name, _call, _preview):
        if file == "heroes.py" and name == "小满":
            medic_lines.append(line)

    try:
        team, battle = load_party(
            ROOT / f"stage{int(level):02}.py", index,
            with_battle=True, on_action=record_action,
        )
        print_medic_actions(index, team, battle)
        if level == "6":
            return 0

        used_priest = bool(priest_method_lines().intersection(medic_lines))
        record = json.loads(json.dumps(battle_record(team, battle), ensure_ascii=False))
        if command == "保存基线":
            if used_priest:
                raise ValueError("小满已经使用 Priest。请用改前版本保存基线。")
            BASELINE.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"已保存 {BASELINE.name}。现在修改 heroes.py 和 stage05.py。")
        else:
            if not used_priest:
                raise ValueError("小满还没有执行 Priest.choose_action。请检查导入、实例化和方法缩进。")
            compare_baseline(record)
    except (OSError, ValueError) as error:
        print(f"验收未完成｜{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
