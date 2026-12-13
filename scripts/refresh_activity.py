"""Generate a local SVG from the GitHub contribution calendar. No dependencies."""
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from html import escape

QUERY = '''query($login:String!) { user(login:$login) { contributionsCollection {
 totalCommitContributions totalPullRequestContributions totalIssueContributions
 contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount contributionLevel } } }
 } } }'''
COLORS = {'NONE':'#262d44','FIRST_QUARTILE':'#354775','SECOND_QUARTILE':'#536eb0','THIRD_QUARTILE':'#7aa2f7','FOURTH_QUARTILE':'#bb9af7'}

def render(collection, today):
    cal = collection['contributionCalendar']
    weeks = cal['weeks'][-53:]
    days = {dt.date.fromisoformat(d['date']):d['contributionCount'] for week in weeks for d in week['contributionDays']}
    dates = sorted(d for d in days if d <= today)
    if not dates:
        raise ValueError('Empty contribution calendar')
    longest = run = 0
    previous = None
    for day in dates:
        if days[day] > 0:
            run = run + 1 if previous and day - previous == dt.timedelta(days=1) else 1
            longest = max(longest, run)
        else:
            run = 0
        previous = day
    last = min(today, dates[-1])
    if last == today and not days.get(last, 0):
        last -= dt.timedelta(days=1)
    current = 0
    while days.get(last, 0) > 0:
        current += 1
        last -= dt.timedelta(days=1)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="860" height="254" viewBox="0 0 860 254" role="img" aria-label="GitHub contribution activity"><title>GitHub contribution activity</title>', '<rect x="1" y="1" width="858" height="252" rx="14" fill="#141827" stroke="#303956"/>']
    def text(x,y,value,size=14,color='#a9b5d5',weight=400,anchor='start'):
        s.append(f'<text x="{x}" y="{y}" font-family="Verdana,DejaVu Sans,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')
    text(23,30,'GitHub / contribution telemetry',18,'#e4e9ff',700)
    text(837,29,'52-WEEK WINDOW',11,'#7dcfff',600,'end')
    items=[('Contributions',cal['totalContributions']),('Commits',collection['totalCommitContributions']),('Pull requests',collection['totalPullRequestContributions']),('Current streak',f'{current}d'),('Longest streak',f'{longest}d')]
    for i,(label,value) in enumerate(items):
        x=23+i*166
        text(x,67, f'{value:,}' if isinstance(value,int) else value,25,'#bb9af7' if i>2 else '#e4e9ff',700)
        text(x,86,label,12)
    for i,week in enumerate(weeks):
        for day in week['contributionDays']:
            x=23+i*15.5; y=107+day['weekday']*15
            color=COLORS.get(day['contributionLevel'], '#262d44')
            label=escape(f"{day['date']}: {day['contributionCount']} contributions")
            s.append(f'<rect x="{x}" y="{y}" width="11.5" height="11.5" rx="2" fill="{color}"><title>{label}</title></rect>')
    text(23,238,'Updated '+today.isoformat()+' UTC · visible GitHub activity',11)
    text(710,238,'Less',10)
    for i,c in enumerate(COLORS.values()):
        s.append(f'<rect x="{742+i*14}" y="228" width="10" height="10" rx="2" fill="{c}"/>')
    text(837,238,'More',10,anchor='end')
    s.append('</svg>')
    return ''.join(s)

def main():
    token=os.environ['GH_TOKEN']
    login=os.environ.get('PROFILE_LOGIN','Digvijayb07')
    req=Request('https://api.github.com/graphql',data=json.dumps({'query':QUERY,'variables':{'login':login}}).encode(),headers={'Authorization':f'Bearer {token}','Content-Type':'application/json','User-Agent':'profile-activity-refresh'})
    with urlopen(req,timeout=30) as response:
        result=json.load(response)
    if result.get('errors') or not result.get('data',{}).get('user'):
        raise RuntimeError('GitHub GraphQL returned no usable profile data')
    today=dt.datetime.now(dt.timezone.utc).date()
    output=Path(__file__).resolve().parents[1]/'assets'/'activity.svg'
    output.write_text(render(result['data']['user']['contributionsCollection'],today),encoding='utf-8')

if __name__=='__main__':
    main()
