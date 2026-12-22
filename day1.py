"""Run the agents one at a time, save the trace and build an offline replay."""
import argparse
import json
from pathlib import Path
import webbrowser
from arena import MAPS, LIMIT, greedy, bfs, run
from local_llm import model,installed

ROOT = Path(__file__).resolve().parent


def report(data):
    template = (ROOT/'replay.html').read_text(encoding='utf-8-sig')
    encoded = json.dumps(data,ensure_ascii=True).replace('<',r'\u003c')
    out = ROOT/'AgentArena.html'
    out.write_text(template.replace('__MATCH_DATA__',encoded),encoding='utf-8')
    return out


def tournament(use_model):
    data = dict(limit=LIMIT,maps=MAPS,players={})
    def evaluate(name,policy):
        rows = data['players'][name] = []
        for title,board in MAPS.items():
            result = run(board,policy)
            rows.append(result)
            print(f"{name:12} {title:15} {result['status']:14} moves={len(result['steps']):2}"
                  f"  SPL={result['spl']:.2f}  decision time={result['decision_ms']:.3f} ms",flush=True)
    evaluate('Greedy',greedy)
    evaluate('BFS',bfs)
    if use_model:
        print('Loading Qwen3 on CPU. Startup is excluded from decision times.',flush=True)
        with model() as choose:
            evaluate('Qwen3',choose)
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--classic',action='store_true')
    group.add_argument('--llm',action='store_true')
    parser.add_argument('--open',action='store_true')
    args = parser.parse_args()
    use_llm = args.llm or (not args.classic and installed())
    if not use_llm:
        print('Classic mode. No language model in this run.')
    results = tournament(use_llm)
    (ROOT/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    page = report(results)
    print('Replay:',page)
    if args.open:
        webbrowser.open(page.as_uri())
