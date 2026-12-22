"""Tabular Q-learning on the Day 2 delivery maps. Python standard library only."""
import json
from pathlib import Path
from random import Random
from statistics import mean
from arena import LIMIT, legal, locate, run

ROOT = Path(__file__).resolve().parent
CHECKS = [0, 1, 5, 10, 25, 50, 100, 200, 500]
SEEDS = range(20)


def update(row, action, reward, following, alpha=.5, gamma=.95):
    # An empty successor means terminal delivery, with no future reward.
    target = reward + gamma * max(following.values(), default=0)
    row[action] += alpha * (target - row[action])


def train(board, seed):
    rng = Random(seed)
    start, goal = locate(board, 'S'), locate(board, 'G')
    moves = {(x, y): dict(legal(board, (x, y)))
             for y, line in enumerate(board)
             for x, cell in enumerate(line) if cell not in '#G'}
    q = {s: dict.fromkeys(actions, 0.) for s, actions in moves.items()}
    wins = 0
    for episode in range(CHECKS[-1] + 1):
        if episode in CHECKS:
            # Independent random stream so evaluation cannot influence training.
            tie = Random(10000 + seed)
            def policy(obs):
                row = q[obs.position]
                best = max(row.values())
                return tie.choice([a for a in row if row[a] == best])
            result = run(board, policy)
            yield dict(episode=episode, wins=wins, spl=result['spl'],
                       path=[start] + [s['position'] for s in result['steps']],
                       start_values={a: round(v, 3) for a, v in q[start].items()})
        if episode == CHECKS[-1]:
            break
        epsilon = max(.05, 1 - episode / 350)
        s = start
        for _ in range(LIMIT):
            row = q[s]
            if rng.random() < epsilon:
                action = rng.choice(list(row))
            else:
                best = max(row.values())
                action = rng.choice([a for a in row if row[a] == best])
            dest = moves[s][action]
            done = dest == goal
            # Time limit truncates sampling. Only the goal ends the value process.
            update(row, action, 20 if done else -1, {} if done else q[dest])
            if done:
                wins += 1
                break
            s = dest


def replay(board, recorded):
    actions = iter(step['action'] for step in recorded['steps'])
    result = run(board, lambda obs: next(actions))
    path = [recorded['start']] + [s['position'] for s in recorded['steps']]
    if (result['spl'] != recorded['spl'] or
            [list(result['start'])] + [list(s['position']) for s in result['steps']] != path):
        raise ValueError('Day 2 trace mismatch')
    return dict(path=path, spl=result['spl'])


def experiment():
    old = json.loads((ROOT / 'day2-results.json').read_text(encoding='utf-8-sig'))
    if old['limit'] != LIMIT:
        raise ValueError('Incompatible move budget')
    maps = []
    for i, (name, board) in enumerate(old['maps'].items()):
        opponents = {k: replay(board, records[i]) for k, records in old['players'].items()}
        trials = [list(train(board, seed)) for seed in SEEDS]
        maps.append(dict(name=name, board=board, opponents=opponents, trials=trials))
        print(name, 'final deliveries', sum(t[-1]['spl'] > 0 for t in trials), '/', len(trials))
    def score(rows):
        values = [row['spl'] for row in rows]
        return dict(delivered=sum(v > 0 for v in values), total=len(values),
                    spl=round(mean(values), 4))
    scores = {k: score(m['opponents'][k] for m in maps) for k in old['players']}
    for j, n in enumerate(CHECKS):
        scores[f'Q @ {n}'] = score(t[j] for m in maps for t in m['trials'])
    return dict(maps=maps, scores=scores, checkpoints=CHECKS)


if __name__ == '__main__':
    data = experiment()
    for label, stats in data['scores'].items():
        print(label, stats)
    raw = json.dumps(data, separators=(',', ':'))
    (ROOT / 'day6-results.json').write_text(raw, encoding='utf8')
    template = (ROOT / 'learning.html').read_text(encoding='utf-8-sig')
    (ROOT / 'AgentArena-Day6.html').write_text(template.replace('__RUNS__', raw), encoding='utf8')
