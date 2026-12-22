"""Online Beta-Bernoulli routing with a separate full-feedback evaluator."""
import json
from random import Random
from statistics import mean
from collect9 import ROOT, timed, program, prompt
from collect8 import observe
from arena import bfs, plan
from team import prompt as trip_prompt

DOMAINS = ('Navigation','Travel','Math','Intent','Tools')
METHODS = ('Context TS','Global TS','Random','Program','Qwen3','Hand rule')


class Router:
    def __init__(self, seed, method='Context TS'):
        self.rng = Random(seed)
        self.method = method
        self.memory = {}

    def counts(self, domain):
        key = '*' if self.method == 'Global TS' else domain
        return self.memory.setdefault(key, [[1,1],[1,1]])

    def choose(self, domain):
        if self.method == 'Random':
            return self.rng.randrange(2), []
        if self.method in ('Program','Qwen3'):
            return int(self.method=='Qwen3'), []
        if self.method == 'Hand rule':
            return int(domain in ('Intent','Tools')), []
        draws = [self.rng.betavariate(a,b) for a,b in self.counts(domain)]
        return int(draws[1] > draws[0]), draws

    def feedback(self, domain, arm, reward):
        if reward not in (0,1):
            raise ValueError('Binary rewards only')
        self.counts(domain)[arm][1-reward] += 1


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8-sig'))


def cheapest(facts):
    return min((q for q in facts['quotes'] if q['ok']), key=lambda q:q['total'])['id']


def dataset():
    rows = read('day9-local.json')
    for item in read('day5-results.json')['rows']:
        f = item['facts']
        r = item['results']['Planner']
        rows.append(dict(domain='Travel', text=item['name']+' / '+f['route'], facts=f,
                         target=item['target'], runs=[timed(lambda: cheapest(f)),[r['pick'],r['ms']]]))
    for i,item in enumerate(read('day8-actions.json')[:24]):
        obs = observe(item['board'])
        n = len(plan(obs.board,obs.position,obs.goal))
        valid = [a for a,p in obs.options.items() if len(plan(obs.board,p,obs.goal))==n-1]
        runs = [[item['runs'][k]['action'],item['runs'][k]['ms']] for k in ('BFS','Qwen3')]
        rows.append(dict(domain='Navigation',text=f'Grid {i+1} · optimal first step',
                         board=item['board'],target=valid,runs=runs))
    return rows


def grade(row, pick):
    target = row['target']
    return int(pick in target if isinstance(target,list) else pick==target)


def run(rows, seed, method, live=None):
    order = list(range(len(rows)))
    Random(seed).shuffle(order)
    router = Router(seed+10000,method)
    events = []
    for i in order:
        row = rows[i]
        domain = row['domain']
        arm, draws = router.choose(domain)
        pick,ms = row['runs'][arm] if live is None else live(row,arm)
        reward = grade(row,pick)
        router.feedback(domain,arm,reward)
        events.append(dict(i=i,arm=arm,draws=draws,reward=reward,pick=pick,ms=ms,
                           after=[pair.copy() for pair in router.counts(domain)]))
    return events


def dispatch(row,arm,choose):
    d = row['domain']
    if d == 'Navigation':
        obs = observe(row['board'])
        return timed(lambda: choose(obs) if arm else bfs(obs))
    if d == 'Travel':
        f = row['facts']
        return timed(lambda: choose((f,'Planner',{}),trip_prompt) if arm else cheapest(f))
    args = (d,row['text'],row['options'])
    return timed(lambda: choose(args,prompt) if arm else program(*args))


def summary(events):
    return [sum(e[k] for e in events) for k in ('reward','arm','ms')]


def experiment(rows):
    # Only the evaluator computes counterfactual scores.
    totals = {d:[sum(grade(r,r['runs'][a][0]) for r in rows if r['domain']==d)
                 for a in range(2)] for d in DOMAINS}
    scores, examples = {}, {}
    for method in METHODS:
        trials = [summary(run(rows,s,method)) for s in range(100)]
        scores[method] = [round(mean(col),2) for col in zip(*trials)]
        examples[method] = run(rows,0,method)
    return dict(rows=rows,scores=scores,examples=examples,totals=totals)


if __name__ == '__main__':
    rows = dataset()
    data = experiment(rows)
    print(data['totals'], data['scores'])
    print('Seed 0',summary(data['examples']['Context TS']))
    raw = json.dumps(data).replace('<',r'\u003c')
    (ROOT/'day9-results.json').write_text(raw,encoding='utf8')
    page = ROOT/'bandit.html'
    if page.exists():
        (ROOT/'AgentArena-Day9.html').write_text(
            page.read_text(encoding='utf-8-sig').replace('__DATA__',raw),encoding='utf8')
