"""Fixed protocol. Train on generated maps, then score frozen policies."""
import json
from pathlib import Path
from statistics import mean
import numpy as np
from arena import run, distance, greedy, bfs, LIMIT
from day6 import replay
from dqn import generate, layout, policy, init, train

ROOT = Path(__file__).resolve().parent
SEEDS = (7, 17, 27)


def split(archive):
    used = {layout(b) for b in archive.values()}
    return generate(701, 400, used), generate(702, 100, used)


def visit_rule(obs):
    return min(obs.options, key=lambda a: (
        obs.history.count(obs.options[a]), distance(obs.options[a], obs.goal)))


def trace(board, agent):
    r = run(board, agent)
    return dict(path=[r['start']] + [s['position'] for s in r['steps']], spl=r['spl'])


def evaluate(boards, agents, archive=None):
    rows = []
    for i, (name, board) in enumerate(boards.items()):
        runs = {k: trace(board, agent) for k, agent in agents.items()}
        if archive:
            for label, records in archive.items():
                runs['Qwen3 '+label] = replay(board, records[i])
        rows.append(dict(name=name, board=board, runs=runs))
    scores = {}
    for k in rows[0]['runs']:
        values = [r['runs'][k]['spl'] for r in rows]
        scores[k] = [sum(v>0 for v in values), round(mean(values), 4)]
    print(scores)
    return dict(rows=rows, scores=scores)


def main():
    old = json.loads((ROOT/'day2-results.json').read_text(encoding='utf-8-sig'))
    if old['limit'] != LIMIT:
        raise ValueError('Move limits must match')
    training, test = split(old['maps'])
    agents = {'Greedy': greedy, 'Visit rule': visit_rule, 'BFS': bfs}
    weights = {}
    for seed in SEEDS:
        agents[f'S{seed} / 0'] = policy(init(np.random.default_rng(seed)))
        for n, net in train(training, seed):
            print('Seed', seed, 'episode', n, flush=True)
            agents[f'S{seed} / {n}'] = policy(net)
            for j, p in enumerate(net):
                weights[f's{seed}_{n}_{j}'] = p
    np.savez_compressed(ROOT/'day7-weights.npz', **weights)
    results = {'Generated': evaluate({f'Map {i+1}': b for i,b in enumerate(test)}, agents),
               'Day 2': evaluate(old['maps'], agents, old['players'])}
    raw = json.dumps(results, separators=(',', ':'))
    (ROOT/'day7-results.json').write_text(raw, encoding='utf8')
    template = ROOT/'transfer.html'
    if template.exists():
        (ROOT/'AgentArena-Day7.html').write_text(
            template.read_text(encoding='utf-8-sig').replace('__DATA__', raw), encoding='utf8')


if __name__ == '__main__':
    main()
