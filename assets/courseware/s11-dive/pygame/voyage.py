"""把一次真实调用的结果表现为出航、采集和返航。"""
from dataclasses import dataclass


DURATIONS = (1500, 1100, 1500, 800)


@dataclass
class Voyage:
    robot: int
    zone: int
    began: int
    before: list
    after: list
    trial: bool = False

    def phase(self, now):
        elapsed = max(0, now - self.began)
        for index, duration in enumerate(DURATIONS):
            if elapsed < duration:
                return index, elapsed / duration
            elapsed -= duration
        return 3, 1.0

    def finished(self, now):
        return now - self.began >= sum(DURATIONS)

    def states(self, now):
        phase, progress = self.phase(now)
        states = list(self.before)
        name, energy, score = self.after[self.robot]
        if phase == 0 or (phase == 1 and progress < 0.65):
            score = self.before[self.robot][2]
        states[self.robot] = name, energy, score
        return states

    def cargo(self):
        return self.after[self.robot][2] - self.before[self.robot][2]
