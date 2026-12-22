"""Run all scenarios with one CPU model, or render the supplied offline trace."""
from pathlib import Path
import argparse
import json
import webbrowser
from local_llm import model
from team import tasks,play,summary,STRATEGIES

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'day5-results.json'
ALT = ROOT/'day5-amounts.json'


def benchmark(amounts=False):
    rows = []
    with model() as choose:
        for n,task in enumerate(tasks()):
            row = play(task,choose,solo_first=bool((n+n//2)%2),amounts=amounts)
            rows.append(row)
            print(f"{n+1:02} {task.name:16} target {row['target']}  "+
                  '  '.join(f"{k}: {r['pick']}" for k,r in row['results'].items()),flush=True)
    return dict(rows=rows,strategies=STRATEGIES)


def render(data,alt):
    template = (ROOT/'panel.html').read_text(encoding='utf-8-sig')
    page = ROOT/'AgentArena-Day5.html'
    page.write_text(template.replace('__DATA__',json.dumps([data,alt]).replace('<',r'\u003c')),encoding='utf-8')
    return page


def save(data,dest):
    tmp = dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2),encoding='utf-8')
    tmp.replace(dest)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--replay',action='store_true')
    p.add_argument('--open',action='store_true')
    p.add_argument('--study',choices=['both','letters','amounts'],default='both')
    args = p.parse_args()
    studies = []
    for amounts,label,path in [(False,'letters',DATA),(True,'amounts',ALT)]:
        print(label.upper(),flush=True)
        if args.replay or args.study not in ('both',label):
            data=json.loads(path.read_text(encoding='utf-8'))
        else:
            data=benchmark(amounts)
            save(data,path)
        studies.append(data)
        for method in STRATEGIES:
            print(method,summary(data['rows'],method))
    page = render(*studies)
    print(page)
    if args.open:
        webbrowser.open(page.as_uri())
