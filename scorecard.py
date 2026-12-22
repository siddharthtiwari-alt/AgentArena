"""Export the matched comparisons and check two deterministic controls."""
import csv
import json
from day5 import ROOT, DATA, ALT
from team import summary, STRATEGIES


def comparisons(rows):
    for a,b in [('Panel','Planner'),('Vote','Planner'),('Vote','Solo 3'),
                ('Panel','Solo 5'),('Panel','Vote')]:
        scores=summary(rows,a,b)
        print(f"{a} vs {b}: {scores['fixed']} wins, {scores['spoiled']} losses, "
              f"{len(rows)-scores['fixed']-scores['spoiled']} tied on correctness")


def report(path,writer):
    rows=json.loads(path.read_text(encoding='utf-8'))['rows']
    print(path.name)
    comparisons(rows)
    for name,roles in STRATEGIES.items():
        s=summary(rows,name)
        print(name,s['correct'],'correct,',s['invalid'],'ineligible,',round(s['ms']/len(rows)),'ms/trip')
    unanimous=wrong=0
    for row in rows:
        nominated=[row['trace'][k]['pick'] for k in STRATEGIES['Vote']]
        if len(set(nominated))==1:
            unanimous+=1
            wrong+=nominated[0]!=row['target']
        cheapest=min((q['total'],q['id']) for q in row['facts']['quotes'] if q['ok'])[1]
        writer.writerow([path.stem,row['name'],row['target'],'A',cheapest,
                         *(row['results'][k]['pick'] for k in STRATEGIES)])
        if cheapest!=row['target']:
            raise ValueError('Pricing rule and independent grader disagree')
    print('Unanimous ballots:',unanimous,'of which wrong:',wrong)


if __name__=='__main__':
    with (ROOT/'day5-scores.csv').open('w',newline='',encoding='utf-8') as f:
        table=csv.writer(f)
        table.writerow(['Recording','Case','Expected','Always A','Cheapest eligible',*STRATEGIES])
        for path in (DATA,ALT):
            report(path,table)
