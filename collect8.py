"""Collect complete feedback for independent first-move decisions."""
import json
from time import perf_counter_ns
from pathlib import Path
from arena import Observation, locate, plan, bfs
from day2 import BOARDS
from day7 import split
from dqn import layout, generate, policy
from local_llm import model
import numpy as np

ROOT = Path(__file__).resolve().parent
TRAIN, TEST = 80, 40
NAMES = ('DQN', 'Qwen3', 'BFS')


def boards():
    a, b = split(BOARDS)
    used = {layout(x) for x in a+b+list(BOARDS.values())}
    return generate(801, TRAIN, used) + generate(802, TEST, used)


def observe(board):
    s = locate(board, 'S')
    return Observation(tuple(board), s, locate(board, 'G'), (s,))


def network():
    with np.load(ROOT/'day7-weights.npz') as weights:
        return [weights[f's7_2400_{j}'] for j in range(4)]


def measure(agent, obs):
    start = perf_counter_ns()
    action = agent(obs)
    ms = (perf_counter_ns()-start)/1e6
    if action not in obs.options:
        raise ValueError('Invalid agent action')
    return dict(action=action, ms=ms)


def collect():
    rows = []
    agent = policy(network())
    with model() as choose:
        for i, board in enumerate(boards()):
            obs = observe(board)
            runs = {name: measure(fn, obs) for name,fn in zip(NAMES,(agent,choose,bfs))}
            rows.append(dict(board=board, runs=runs))
            if len(rows)%10 == 0:
                print(len(rows), flush=True)
    (ROOT/'day8-actions.json').write_text(json.dumps(rows), encoding='utf8')


if __name__ == '__main__':
    collect()
