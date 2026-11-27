import json, csv, urllib.request, urllib.parse, datetime, statistics, math, time
from pathlib import Path
TOWNS = {'Clonmel':(52.351525,-7.694598),'Fermoy':(52.125,-8.325),'Mallow':(52.131120,-8.656720),'Bandon':(51.725,-8.775),'Enniscorthy':(52.502307,-6.566852),'Ennis':(52.846700,-8.981800),'Athlone':(53.425,-7.975),'Carrick-on-Shannon':(53.943200,-8.095600)}
START='2016-01-01'; END='2025-12-31'
start=datetime.date.fromisoformat(START); end=datetime.date.fromisoformat(END)
expected=[(start+datetime.timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
def percentile(values,p):
    s=sorted(values); pos=(len(s)-1)*p; i=math.floor(pos); j=math.ceil(pos)
    return s[i]+(s[j]-s[i])*(pos-i)
rows=[]; raw=[]
for town,(lat,lon) in TOWNS.items():
    url='https://flood-api.open-meteo.com/v1/flood?'+urllib.parse.urlencode(dict(latitude=lat,longitude=lon,daily='river_discharge',start_date=START,end_date=END,timezone='GMT',cell_selection='nearest'))
    print('Fetching',town,flush=True)
    with urllib.request.urlopen(url,timeout=90) as r: data=json.load(r)
    dates=data['daily']['time']; vals=data['daily']['river_discharge']
    if dates!=expected or len(vals)!=len(expected) or any(v is None or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in vals): raise ValueError(f'{town}: incomplete or invalid daily data')
    p95=percentile(vals,.95); p99=percentile(vals,.99)
    winters={}
    for y in range(2016,2025):
        lo=f'{y}-10-01'; hi=f'{y+1}-03-31'; active=False; count=0
        for d,v in zip(dates,vals):
            if lo<=d<=hi:
                high=v>=p99
                if high and not active: count+=1
                active=high
        winters[f'{y}/{str(y+1)[-2:]}']=count
    counts=list(winters.values())
    row=dict(town=town,query_lat=lat,query_lon=lon,returned_lat=data['latitude'],returned_lon=data['longitude'],start_date=START,end_date=END,observations=len(vals),mean_m3s=statistics.mean(vals),p95_m3s=p95,p99_m3s=p99,winter_events_total=sum(counts),first_four_winters=sum(counts[:4]),last_four_winters=sum(counts[-4:]),winter_events=winters,source_url=url)
    rows.append(row); raw.extend({'town':town,'date':d,'river_discharge_m3s':v} for d,v in zip(dates,vals))
    print(town, 'mean',round(row['mean_m3s'],2),'P95',round(p95,2),'P99',round(p99,2),'events',sum(counts),flush=True)
    time.sleep(1)
Path('history_summary.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
for filename, records in [('history_summary.csv',[{k:v for k,v in r.items() if k!='winter_events'} for r in rows]),('history_daily.csv',raw)]:
    with open(filename,'w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader(); w.writerows(records)
print('Created history_summary.json, history_summary.csv and history_daily.csv')
