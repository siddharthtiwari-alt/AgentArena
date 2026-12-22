"""Synthetic questions. Qwen3 chooses one letter. No tools are executed."""
from pathlib import Path
import json
import random
import re
from time import perf_counter_ns
from local_llm import model

ROOT = Path(__file__).resolve().parent
GROUPS = {
    'Intent': [
        ('Cancel', 'Cancel my booking|Call off the reservation|I no longer want to travel|Please scrap my ticket|Drop my reservation entirely|I will not be going after all'),
        ('Reschedule', 'Reschedule my trip|Move my train to Friday|Can I go a day later|Change my departure date|Push the journey back a week|Switch to an earlier train'),
        ('Refund', 'Refund my fare|When will my money come back|Return the amount I paid|I need reimbursement|Where is my credit for the cancelled train|Reverse the charge please'),
        ('Status', 'Booking status please|Is my ticket confirmed|Has my train left yet|Check my waiting list position|Is the service delayed|Where is the train now')],
    'Tools': [
        ('Calculator','Calculate 17 times 8|What is 14 percent of 300|Divide 56 by 7|Sum these prices|Find the square root of 81|Convert fifteen hours to seconds'),
        ('Calendar','Add a calendar event|Schedule lunch tomorrow|Block an hour on Monday|Remind me next week|Am I free on Friday|Book a slot for our meeting'),
        ('Weather','Check the weather|Will it rain in Delhi|Should I bring an umbrella today|Forecast for Pune|How hot is it outside|Will there be snow tomorrow'),
        ('Email','Send an email|Forward this to my manager|Reply to the recruiter|Show unread messages in my inbox|Draft a letter to my professor|Find my sent correspondence')]
}


def tasks():
    rng = random.Random(901)
    for domain, groups in GROUPS.items():
        options = [name for name,_ in groups]
        for name, phrases in groups:
            for text in phrases.split('|'):
                yield domain, text, options, name
    for _ in range(24):
        a,b,c = rng.randint(30,99),rng.randint(3,12),rng.randint(1,29)
        answer = a*b-c
        options = list(map(str,[answer,answer+c,answer-1,answer+1]))
        rng.shuffle(options)
        yield 'Math', f'{a} * {b} - {c}', options, str(answer)


def program(domain, text, options):
    if domain == 'Math':
        a,b,c = map(int,re.findall(r'\d+',text))
        return str(a*b-c)
    words = re.findall('[a-z]+',text.lower())
    # Small keyword baseline. Resolve ties in option order.
    return max(options,key=lambda o: sum(w.startswith(o.lower()[:5]) for w in words))


def prompt(task):
    domain,text,options = task
    choices = dict(zip('ABCD',options))
    goal = {'Tools':'Select the best tool', 'Intent':'Classify the travel request',
            'Math':'Solve the arithmetic'}[domain]
    msg = goal+' for: '+text+'\n'+str(choices)+'\nAnswer with one letter.'
    p = '<|im_start|>user\n'+msg+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
    return dict(prompt=p,temperature=0,n_predict=3,grammar='root ::= "A" | "B" | "C" | "D"',seed=42),choices


def timed(fn):
    start = perf_counter_ns()
    answer = fn()
    return [answer,(perf_counter_ns()-start)/1e6]


def collect():
    rows = []
    with model() as choose:
        for d,t,opts,answer in tasks():
            runs = [timed(lambda: program(d,t,opts)),timed(lambda: choose((d,t,opts),prompt))]
            if any(pick not in opts for pick,_ in runs):
                raise ValueError('Invalid answer')
            rows.append(dict(domain=d,text=t,options=opts,target=answer,runs=runs))
            if len(rows)%12 == 0:
                print(len(rows),flush=True)
    (ROOT/'day9-local.json').write_text(json.dumps(rows),encoding='utf8')


if __name__ == '__main__':
    collect()
