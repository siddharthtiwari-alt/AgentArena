"""Build the offline experiment index from the recorded evidence."""
from pathlib import Path
import json
from statistics import mean

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8-sig'))


def overview():
    studies = []

    def add(title, question, unit, note, scores, source=None):
        n = len(studies)+1
        studies.append(dict(title=title, question=question, unit=unit, note=note,
                            scores=scores, source=source or f'day{n}-results.json',
                            replay='AgentArena.html' if n==1 else f'AgentArena-Day{n}.html'))

    for n, title, question in [(1,'Navigation','Can a courier take a detour?'),
                                (2,'Memory & recovery','What happens when a planner can intervene?')]:
        source = 'results.json' if n==1 else 'day2-results.json'
        d = read(source)
        add(title,question,'Delivery rate',
            f"{len(d['maps'])} maps · 18 moves per map. The referee uses shortest paths to check delivery.",
            {k: mean(int(r['spl']>0) for r in rows) for k,rows in d['players'].items()},source)

    rows = read('day3-results.json')['rows']
    add('Tool calling','Can a valid tool call still fail?','Correct trip plans',
        'Four fictional trips per strategy. Valid syntax alone cannot guarantee a feasible plan.',
        {k:mean(r['status']=='Correct' for r in rows if r['mode']==k)
         for k in dict.fromkeys(r['mode'] for r in rows)})
    rows = read('day4-results.json')['rows']
    add('Self-correction','Can review recover a missed saving?','Correct choices',
        'Nine cases. Checked revisions use a deterministic guard. Inspect the ₹650 difference in Campus visit.',
        {k:mean(fn(r)==r['expected']['id'] for r in rows) for k,fn in [
            ('Draft',lambda r:r['draft']['id']),('After review',lambda r:r['plan']['id']),
            ('Checked',lambda r:r['checked_id'])]})
    rows = read('day5-results.json')['rows']
    add('Team decisions','Do more voices improve the choice?','Correct train selections',
        '24 ID-only tasks. Roles share one local model. Open the replay for the mixed-answer experiment.',
        {k:mean(r['results'][k]['pick']==r['target'] for r in rows)
         for k in rows[0]['results']})
    scores = read('day6-results.json')['scores']
    add('Q-learning','How much does practice help?','Delivery rate',
        'Six familiar maps × 20 seeds. A separate table learns each layout. This measures practice.',
        {f'{n} episodes':scores[f'Q @ {n}']['delivered']/scores[f'Q @ {n}']['total']
         for n in [0,25,50,100,200,500]})
    d = read('day7-results.json')['Generated']
    s = d['scores']
    add('DQN transfer','Can a trained courier handle a new map?','Delivery rate',
        '100 held-out maps. DQN averages three seeds after 2,400 episodes each. See Map 18 for a failure.',
        {**{k:s[k][0]/len(d['rows']) for k in ['Greedy','Visit rule','BFS']},
         'DQN':mean(s[f'S{k} / 2400'][0] for k in (7,17,27))/len(d['rows'])})
    d = read('day8-results.json')
    add('Expert routing','When should a planner take over?','Optimal first moves',
        '40 test maps. Router numbers are planner call limits. A correct first step does not guarantee delivery.',
        {k:v['hits']/len(d['rows']) for k,v in d['scores'].items()})
    d = read('day9-results.json')
    add('Adaptive routing','Can feedback teach a router who to trust?','Answer accuracy',
        '120 requests across five domains, shuffled 100 times. Context TS learns only from the chosen answer. The hand rule starts with domain knowledge.',
        {k:v[0]/len(d['rows']) for k,v in d['scores'].items()})
    return studies


def render():
    data = json.dumps(overview(),ensure_ascii=False).replace('<',r'\u003c')
    return (ROOT/'overview.html').read_text(encoding='utf-8-sig').replace('__STUDIES__',data)


if __name__ == '__main__':
    (ROOT/'index.html').write_text(render(),encoding='utf8')
    print('Open index.html')
