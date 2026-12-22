"""Day 2 experiment. Each episode gets a fresh state and the same action budget."""
import argparse
import json
from pathlib import Path
import webbrowser
from arena import run,MAPS,LIMIT
from local_llm import model,request_data
from strategies import decide,memory_prompt

ROOT = Path(__file__).resolve().parent
BOARDS = {**MAPS,
          'South gate': ('...#...','...#...','G..#..S','...#...','.......'),
          'Dead end': ('.......','.####..','S...#.G','.####..','.......'),
          'Corner': ('......G','...###.','.......','.###...','S......')}
MODES = ('Baseline','Memory','Guard','Hybrid')


def episode(board,choose,mode):
    events = []
    def policy(obs):
        raw = choose(obs,request_data if mode=='Baseline' else memory_prompt)
        action,info = decide(obs,raw,mode)
        events.append(info)
        return action
    result = run(board,policy)
    for step,info in zip(result['steps'],events,strict=True):
        step.update(info)
    return result


def evaluate():
    data = dict(limit=LIMIT,maps=BOARDS,players={name:[] for name in MODES})
    with model() as choose:
        for name in MODES:
            for title,board in BOARDS.items():
                r = episode(board,choose,name)
                data['players'][name].append(r)
                print(f"{name:9} {title:14} {r['status']:11} {len(r['steps']):2} steps  "
                      f"SPL {r['spl']:.2f}  overrides {sum(s['proposal']!=s['action'] for s in r['steps'])}",flush=True)
    return data


def replay(data):
    template = (ROOT/'lab.html').read_text(encoding='utf-8-sig')
    out = ROOT/'AgentArena-Day2.html'
    out.write_text(template.replace('__MATCH_DATA__',json.dumps(data).replace('<',r'\u003c')),encoding='utf-8')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--replay',action='store_true',help='Reuse recorded actions without inference')
    parser.add_argument('--open',action='store_true')
    args = parser.parse_args()
    path = ROOT/'day2-results.json'
    if args.replay:
        results = json.loads(path.read_text(encoding='utf-8'))
    else:
        results = evaluate()
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(results,indent=2),encoding='utf-8')
        temp.replace(path)
    page = replay(results)
    print('Replay:',page)
    if args.open:
        webbrowser.open(page.as_uri())
