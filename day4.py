"""Local ReAct-style trip lab with draft, independent critiques and an external check."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import re
from time import perf_counter
import webbrowser

from local_llm import model
from review import evaluate,run_case
from travel import TASKS

ROOT = Path(__file__).resolve().parent
EXAMPLE = 'Travel from Delhi to Agra after 07:00 and arrive by 12:00 with INR 5000 including INR 600 extra.'


def parse_goal(text):
    """Deliberately narrow, testable English template. Never fill missing fields by guessing."""
    pattern = (r'Travel from ([a-z]+) to ([a-z]+) after (\d\d:\d\d) and arrive by (\d\d:\d\d) '
               r'with (?:INR *|₹)([0-9]{1,7}) including (?:INR *|₹)([0-9]{1,7}) extra\.?')
    m = re.fullmatch(pattern,' '.join(text.split()),re.I|re.ASCII)
    if not m:
        raise ValueError('Use the example format with whole rupees, no commas and 24-hour times.')
    origin,destination,start,end,budget,extra = m.groups()
    route = origin.title()+'-'+destination.title()
    task = next((t for t in TASKS if t.route==route),None)
    if not task:
        raise ValueError('Choose Delhi to Agra, Pune to Mumbai, Jaipur to Ajmer or Lucknow to Kanpur.')
    if start>=end or any(int(t[:2])>23 or int(t[3:])>59 for t in [start,end]):
        raise ValueError('Use valid increasing same-day times.')
    return replace(task,name='Custom trip',after=start,before=end,budget=int(budget),extra=int(extra),outage=False)


def switch_request(saving):
    prompt = ('<|im_start|>system\nYou review a draft. There are exactly two feasible trains. '
              'Your only goal is to minimize cost. SWITCH if savings are positive. KEEP if savings are negative. '
              'Return KEEP or SWITCH.<|im_end|>\n'
              '<|im_start|>user\nSavings from switching: -200 INR<|im_end|>\n<|im_start|>assistant\nKEEP<|im_end|>\n'
              '<|im_start|>user\nSavings from switching: +300 INR<|im_end|>\n<|im_start|>assistant\nSWITCH<|im_end|>\n'
              f'<|im_start|>user\nSavings from switching: {saving:+d} INR<|im_end|>\n'
              '<|im_start|>assistant\n<think>\n\n</think>\n\n')
    return dict(prompt=prompt,temperature=0,seed=42,n_predict=6,
                grammar='root ::= "KEEP" | "SWITCH"'),{'KEEP':'KEEP','SWITCH':'SWITCH'}


def challenge(row,choose):
    # An additional branch from the same draft, separate from the submitted comparison.
    if len(row['options'])!=2:
        return None
    other,saving = next(iter(row['delta'].items()))
    if not saving:
        return None
    start = perf_counter()
    action = choose(saving,switch_request)
    if action not in ('KEEP','SWITCH'):
        raise ValueError('Unexpected critique response')
    return dict(action=action,choice=other if action=='SWITCH' else row['draft']['id'],
                ms=round((perf_counter()-start)*1000,2))


def checked_revision(row):
    """Accept changes only with evidence. Never invent a new candidate."""
    draft = row['draft']['id']
    if not row['challenge']:
        return draft
    proposed = row['challenge']['choice']
    quotes = row['quotes']
    if proposed not in quotes or not quotes[proposed]['ok']:
        return draft
    if (quotes[proposed]['total'],proposed) < (quotes[draft]['total'],draft):
        return proposed
    return draft


def verify(row):
    """A separate deterministic release gate sees only the collected quote records."""
    candidates = [(q['total'],k) for k,q in row['quotes'].items() if q['ok']]
    return min(candidates)[1] if candidates else 'NONE'


def finish_report(data,choose):
    for row in data['rows']:
        row['challenge'] = challenge(row,choose)
        row['checked_id'] = checked_revision(row)
        row['verified_id'] = verify(row)
        print(row['task']['name'],row['challenge'],'rule recommendation',row['verified_id'],flush=True)
    return data


def render(data,filename='AgentArena-Day4.html'):
    template = (ROOT/'review.html').read_text(encoding='utf-8-sig')
    page = ROOT/filename
    page.write_text(template.replace('__DATA__',json.dumps(data).replace('<',r'\u003c')),encoding='utf-8')
    return page


def save(data,path):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2),encoding='utf-8')
    temp.replace(path)


def main():
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--replay',action='store_true')
    mode.add_argument('--custom',action='store_true')
    p.add_argument('--open',action='store_true')
    args = p.parse_args()
    path = ROOT/'day4-results.json'
    if args.replay:
        data = json.loads(path.read_text(encoding='utf-8'))
    elif args.custom:
        print('Simulated routes only. Here "after" includes the stated time. Use this template:')
        print(EXAMPLE)
        print('Routes: Delhi to Agra, Pune to Mumbai, Jaipur to Ajmer, Lucknow to Kanpur.')
        try:
            task = parse_goal(input('Trip (Enter uses example): ').strip() or EXAMPLE)
        except ValueError as e:
            p.error(str(e))
        with model() as choose:
            data = finish_report(dict(rows=[run_case(task,choose)]),choose)
    else:
        with model() as choose:
            data = finish_report(evaluate(choose),choose)
        save(data,path)
    out = render(data,'Custom-Day4.html' if args.custom else 'AgentArena-Day4.html')
    print(out)
    if args.open:
        webbrowser.open(out.as_uri())


if __name__=='__main__':
    main()
