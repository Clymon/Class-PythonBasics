'use strict';

(() => {
  const consolePanel = document.querySelector('[data-dive]');
  if (!consolePanel) return;

  const rules = JSON.parse(document.getElementById('dive-rules').textContent);
  const robotButtons = [...consolePanel.querySelectorAll('[data-robots] button')];
  const zoneButtons = [...consolePanel.querySelectorAll('[data-zones] button')];
  const cards = [...consolePanel.querySelectorAll('[data-robot]')];
  const log = consolePanel.querySelector('[data-log]');
  const turnLabel = consolePanel.querySelector('[data-turn]');
  const launch = consolePanel.querySelector('[data-launch]');
  const reset = consolePanel.querySelector('[data-reset]');
  const team = consolePanel.querySelector('[data-team]');
  const initialMessage = log.textContent;
  let robots, turn, robotIndex, zoneIndex;

  function markChoice(buttons, selected) {
    buttons.forEach((button, index) => button.setAttribute('aria-pressed', String(selected === index)));
  }

  function render() {
    cards.forEach((card, index) => {
      const { energy, score } = robots[index];
      card.querySelector('[data-energy]').textContent = energy;
      card.querySelector('[data-score]').textContent = score;
      card.querySelector('progress').value = energy;
    });
    markChoice(robotButtons, robotIndex);
    markChoice(zoneButtons, zoneIndex);
    const finished = turn > rules.turns;
    launch.disabled = finished;
    [...robotButtons, ...zoneButtons].forEach(button => { button.disabled = finished; });
    turnLabel.textContent = finished ? '本局结束' : `第 ${turn} / ${rules.turns} 回合`;
    team.textContent = robots.reduce((total, robot) => total + robot.score, 0);
  }

  robotButtons.forEach((button, index) => button.addEventListener('click', () => {
    robotIndex = index;
    render();
  }));
  zoneButtons.forEach((button, index) => button.addEventListener('click', () => {
    zoneIndex = index;
    render();
  }));

  launch.addEventListener('click', () => {
    const robot = robots[robotIndex];
    const zone = rules.zones[zoneIndex];
    if (robot.energy < zone.cost) {
      log.textContent = `${robot.name}去${zone.name}：电量不足，仍有 ${robot.energy} 格、${robot.score} 分。`;
    } else {
      robot.energy -= zone.cost;
      robot.score += zone.points;
      log.textContent = `${robot.name}去${zone.name}：找到宝箱，剩 ${robot.energy} 格，累计 ${robot.score} 分。`;
    }
    turn += 1;
    render();
  });

  function restart() {
    robots = rules.robots.map(robot => ({ ...robot, score: 0 }));
    turn = 1;
    robotIndex = 0;
    zoneIndex = 0;
    log.textContent = initialMessage;
    render();
  }

  reset.addEventListener('click', restart);
  restart();
})();

document.querySelectorAll('[data-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    const code = document.getElementById(button.dataset.copy);
    const status = button.parentElement.querySelector('[data-copy-status]');
    try {
      await navigator.clipboard.writeText(code.textContent);
      status.textContent = '已复制';
    } catch {
      code.closest('details').open = true;
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = '代码已选中，可用系统快捷键复制';
    }
  });
});
