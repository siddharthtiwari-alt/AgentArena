"""Replay the workload with live calls to the selected expert only."""
from day9 import read, run, summary, dispatch, ROOT
from local_llm import model
import json

if __name__ == '__main__':
    rows = read('day9-results.json')['rows']
    for row in rows:
        del row['runs']
    with model() as choose:
        events = run(rows,0,'Context TS',lambda r,a: dispatch(r,a,choose))
    (ROOT/'day9-live.json').write_text(json.dumps(events),encoding='utf8')
    print('Hits, Qwen3 calls, expert milliseconds:',summary(events))
