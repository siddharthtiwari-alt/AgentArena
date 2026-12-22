"""Bounded tool-use experiment on the Day 1 local inference adapter."""
from pathlib import Path
from time import perf_counter
import argparse
import json
import webbrowser
from local_llm import model
from travel import Desk,TASKS,LIMIT,Rejected,reference,call,parse

ROOT = Path(__file__).resolve().parent
MODES = ('Schema only','Guided','Rules')


def request(view):
    brief,events,menu = view
    system = ('Choose a single tool call for a fictional same-day train trip. '
              'Read calendar and search once each, then quote A, B, C. '
              'Retry a temporary failure. Never repeat a successful call. '
              'Use finish with the cheapest valid ID (ok=true, lowest total, ties alphabetically), '
              'or NONE if all invalid. No booking. Output one allowed JSON call.')
    lines = [json.dumps(brief)]
    for e in events:
        lines.append(e['call']+' -> '+json.dumps(e['result'],separators=(',',':')))
    lines.append('Allowed now:\n'+'\n'.join(menu)+'\nNext JSON call:')
    prompt = ('<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'+'\n'.join(lines)+
              '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')
    grammar = 'root ::= '+' | '.join(json.dumps(s) for s in menu)
    return dict(prompt=prompt,grammar=grammar,temperature=0,seed=42,n_predict=48),{s:s for s in menu}


def rule_action(desk,menu):
    if parse(menu[0])[0] != "finish":
        return menu[0]
    candidates = [(q['total'],k) for k,q in desk.quotes.items() if q['ok']]
    return call('finish',id=min(candidates)[1] if candidates else 'NONE')


def episode(task,mode,choose=None):
    if mode not in MODES:
        raise ValueError(mode)
    desk = Desk(task)
    events = []
    for _ in range(LIMIT):
        menu = desk.menu(mode!='Schema only')
        before = perf_counter()
        if mode=='Rules':
            raw = rule_action(desk,menu)
        else:
            raw = choose((task.brief(),events,menu),request)
        ms = round((perf_counter()-before)*1000,2)
        try:
            if raw not in menu:
                raise Rejected('Call unavailable in this state')
            result = desk.execute(raw)
            accepted = True
        except Rejected as exc:
            result = dict(error=str(exc))
            accepted = False
        events.append(dict(call=raw,menu=menu,result=result,accepted=accepted,ms=ms))
        if desk.plan is not None:
            break
    expected = reference(task)
    status = 'Correct' if expected==desk.plan else 'Step limit' if desk.plan is None else 'Suboptimal'
    return dict(task=task.brief(),mode=mode,events=events,plan=desk.plan,expected=expected,status=status)


def experiment(modes=MODES):
    rows = []
    def evaluate(mode,choose=None):
        for task in TASKS:
            row = episode(task,mode,choose)
            rows.append(row)
            print(mode,task.name,row['status'],len(row['events']),'calls',
                  sum(not e['accepted'] for e in row['events']),'rejected',flush=True)
    if any(m!='Rules' for m in modes):
        with model() as choose:
            for mode in modes:
                if mode!='Rules':
                    evaluate(mode,choose)
    if 'Rules' in modes:
        evaluate('Rules')
    return dict(limit=LIMIT,rows=rows)


def render(data,stem='AgentArena-Day3'):
    html = (ROOT/'tools.html').read_text(encoding='utf-8-sig')
    out = ROOT/(stem+'.html')
    out.write_text(html.replace('__DATA__',json.dumps(data).replace('<',r'\u003c')),encoding='utf-8')
    return out


if __name__=='__main__':
    p = argparse.ArgumentParser()
    group = p.add_mutually_exclusive_group()
    group.add_argument('--replay',action='store_true')
    group.add_argument('--rules',action='store_true')
    p.add_argument('--open',action='store_true')
    args = p.parse_args()
    path = ROOT/'day3-results.json'
    if args.replay:
        data = json.loads(path.read_text(encoding='utf-8'))
    elif args.rules:
        data = experiment(('Rules',))
    else:
        data = experiment()
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(data,indent=2),encoding='utf-8')
        temp.replace(path)
    page = render(data,'Rules-Day3' if args.rules else 'AgentArena-Day3')
    print(page)
    if args.open:
        webbrowser.open(page.as_uri())
