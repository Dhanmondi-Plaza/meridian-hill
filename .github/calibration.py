"""Optional human reference calibration. Never changes raw release evidence."""
import json
def fit(path):
    rows=json.loads(path.read_text()) if path.exists() else []
    models={}
    for key in ('Color','Craft'):
        data={r['reference']:(float(r['model'][key]),float(r['human'][key])) for r in rows if r.get('reference') and key in r.get('model',{}) and key in r.get('human',{})}
        points=list(data.values())
        if not all(0<=n<=100 for pair in points for n in pair):raise ValueError('Ratings must be 0–100')
        if len(points)<12:continue
        def line(p):
            a,b=map(lambda col:sum(col)/len(col),zip(*p))
            slope=sum((x-a)*(y-b) for x,y in p)/max(1e-9,sum((x-a)**2 for x,y in p))
            return lambda x:max(0,min(100,b+slope*(x-a)))
        err=sum(abs(line(points[:i]+points[i+1:])(x)-y) for i,(x,y) in enumerate(points))
        if err<sum(abs(x-y) for x,y in points) and line(points)(100)>line(points)(0):
            models[key]=(line(points),len(points),err/len(points))
    return lambda s:{k:dict(estimate=round(fn(s[k]),1),references=n,mae=round(e,2)) for k,(fn,n,e) in models.items()} or 'uncalibrated'
