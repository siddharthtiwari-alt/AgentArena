"""Full-information expert routing for a batch of independent first moves."""
from time import perf_counter_ns
import json
import numpy as np
from arena import plan, distance, legal
from collect8 import ROOT, TRAIN, TEST, boards, observe, NAMES

FEATURES = ['distance','horizontal','vertical','walls','choices','progress',
            'forward exits','blocked row','blocked column','aligned']


def context(obs):
    x,y = obs.position
    a,b = obs.goal
    d = distance(obs.position, obs.goal)
    forward = [p for p in obs.options.values() if distance(p,obs.goal)<d]
    exits = sum(q != obs.position for p in forward for _,q in legal(obs.board,p))
    return [d/10, abs(a-x)/6, abs(b-y)/4, ''.join(obs.board).count('#')/35,
            len(obs.options)/4, len(forward)/2, exits/6,
            '#' in obs.board[y][min(x,a):max(x,a)+1],
            any(obs.board[j][x]=='#' for j in range(min(y,b),max(y,b)+1)),
            x==a or y==b]


def labels(obs, runs):
    # The referee alone sees shortest paths. Allow several correct moves.
    best = len(plan(obs.board, obs.position, obs.goal))
    return [int(len(plan(obs.board, obs.options[runs[k]['action']], obs.goal)) == best-1)
            for k in NAMES]


def fit(rows):
    observations = [observe(r['board']) for r in rows]
    x = np.array([context(o) for o in observations])
    y = np.array([labels(o,r['runs']) for o,r in zip(observations,rows)])
    mean, scale = x.mean(0), x.std(0)
    scale[scale==0] = 1
    z = (x-mean)/scale
    # Three ridge regressions with unpenalized intercepts.
    weights = np.linalg.solve(z.T@z + 10*np.eye(z.shape[1]), z.T@(y-y.mean(0)))
    latency = np.median([[r['runs'][k]['ms'] for k in NAMES] for r in rows], axis=0)
    return mean, scale, weights, y.mean(0), latency


def route(model, observations, quota):
    if not 0 <= quota <= len(observations):
        raise ValueError('Invalid planner cap')
    mean, scale, weights, bias, latency = model
    x = np.array([context(o) for o in observations])
    estimates = np.clip(((x-mean)/scale)@weights+bias, 0, 1)
    # Break exact ties by training-set median time.
    order = np.argsort(latency[:2])
    choices = order[estimates[:,order].argmax(1)]
    gain = estimates[:,2] - estimates[np.arange(len(x)), choices]
    for i in np.argsort(-gain, kind='stable')[:quota]:
        if gain[i]>0 or (gain[i]==0 and latency[2]<latency[choices[i]]):
            choices[i] = 2
    return choices, estimates, gain


def experiment(rows):
    if [tuple(r['board']) for r in rows] != boards():
        raise ValueError('Expected original disjoint splits in collection order')
    model = fit(rows[:TRAIN])
    test = rows[TRAIN:]
    obs = [observe(r['board']) for r in test]
    policies = {k: [i]*TEST for i,k in enumerate(NAMES)}
    quotas = [0,10,TEST]
    overhead = {}
    for cap in quotas:
        name = f'Router {cap}'
        start = perf_counter_ns()
        choices, estimates, gain = route(model, obs, cap)
        overhead[name] = (perf_counter_ns()-start)/1e6
        policies[name] = choices.tolist()
    # Same cap, no context, allocate to first ten maps.
    policies['First 10'] = [2]*10 + [0]*(TEST-10)
    correct = [labels(o,r['runs']) for o,r in zip(obs,test)]
    details = []
    for i,r in enumerate(test):
        details.append(dict(**r, correct=correct[i], estimates=estimates[i].tolist(),
                            gain=float(gain[i]), start=obs[i].position, options=obs[i].options))
    scores = {}
    for name, actions in policies.items():
        times = [r['runs'][NAMES[a]]['ms'] for a,r in zip(actions,test)]
        scores[name] = dict(hits=sum(y[a] for y,a in zip(correct, actions)),
                            counts=[actions.count(j) for j in range(3)],
                            expert_ms=sum(times), routing_ms=overhead.get(name,0),
                            picks=actions)
    return dict(scores=scores, rows=details, names=NAMES, training=model[3].tolist(),
                median_ms=model[4].tolist(), features=FEATURES, weights=model[2].tolist(),
                center=model[0].tolist(), scale=model[1].tolist())


def main():
    rows = json.loads((ROOT/'day8-actions.json').read_text(encoding='utf8'))
    result = experiment(rows)
    for k,v in result['scores'].items():
        print(k, v['hits'], v['counts'], round(v['expert_ms'],3), round(v['routing_ms'],3))
    print(result['training'],result['median_ms'])
    raw = json.dumps(result)
    (ROOT/'day8-results.json').write_text(raw, encoding='utf8')
    page = ROOT/'routing.html'
    if page.exists():
        (ROOT/'AgentArena-Day8.html').write_text(
            page.read_text(encoding='utf-8-sig').replace('__DATA__',raw),encoding='utf8')


if __name__ == '__main__':
    main()
