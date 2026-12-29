"""Independent screenshot review. No screenshot or prompt leaves the runner."""
import json, sys, os, hashlib, re, subprocess
from pathlib import Path
from PIL import Image, ImageOps
from urllib.parse import urlparse

out=Path('visual-results')
cfg=json.loads(Path('.github/designos.json').read_text())
axes=[
 ('Hierarchy',14,'one obvious primary action and clear hierarchy','competing calls to action and confusing hierarchy','Keep one primary action in the first viewport.'),
 ('Composition',12,'balanced visual composition','unbalanced dense blocks','Rebalance the main block and secondary content.'),
 ('Typography',10,'legible editorial typography','tiny illegible text','Compare heading and body sizes at actual scale.'),
 ('Spacing',10,'aligned rows and consistent spacing','misaligned uneven spacing','Align repeated edges and use the spacing scale.'),
 ('Identity',10,cfg['direction'],'generic template with unrelated branding','Restore the product’s own type, logo and palette.'),
 ('Restraint',10,'simple focused interface','decorative glows and excessive nested cards','Remove the weakest container or duplicate heading.'),
 ('Density',8,'scannable concise useful information','cluttered badges and redundant labels','Group repeated metadata and remove redundant labels.'),
 ('Color',8,'clear contrast and cohesive color palette','low contrast and clashing colors','Check contrast and reserve accents for priority actions.'),
 ('Craft',6,'polished consistent controls','unfinished buttons and inconsistent controls','Reuse the closest established control.'),
 ('Platform',5,'responsive web design','cropped desktop interface','Check wrapping and controls at the narrowest width.')]
def validate(token, review, major):
    if not isinstance(review,dict) or review.get('token')!=token or review.get('decision')!='candidate': return False
    def useful(s):
        return isinstance(s,str) and len(s.strip())>=18 and len(set(s.lower()))>=7 and not re.search(r'\b(todo|tbd|pending|placeholder)\b',s,re.I)
    if not all(useful(review.get(k)) for k in ('reason','refinement','verification')): return False
    if major:
        refs=review.get('references',[])
        if not isinstance(refs,list) or not any(isinstance(r,dict) and urlparse(str(r.get('url'))).scheme=='https' and urlparse(str(r.get('url'))).hostname and useful(r.get('lesson')) for r in refs):return False
        directions=review.get('directions',[])
        if not isinstance(directions,list) or len(directions)!=5 or not all(useful(s) for s in directions) or len({s.strip().casefold() for s in directions})!=5:return False
        links=review.get('prototypes')
        if not isinstance(links,list) or len(links)!=5:return False
        try:
            if not all(isinstance(u,str) and urlparse(u).scheme=='https' and urlparse(u).hostname and not re.search(r'\s',u) for u in links):return False
        except ValueError:return False
        if len(set(links))!=5 or review.get('selected') not in list('ABCDE'):return False
        if not all(useful(review.get(k)) for k in ('motion','performance')):return False
    return True

def test():
    t='sample'
    r=dict(decision='candidate',token=t,reason='The action remains easy to find.',refinement='Removed a repeated footer action.',verification='Tested checkout with keyboard input.')
    assert not validate(t,{},False) and validate(t,r,False) and not validate(t,r,True)
    r.update(references=[dict(url='https://example.org/flow',lesson='Use one action for saving.')],directions=['Keep the single list layout.','Replace cards with a compact grid.','Use a focused stepper with a summary.','Rotate a physical product model.','Reveal options with touch.'],prototypes=['https://example.org/'+k for k in 'ABCDE'],selected='B',motion='Reduced motion stops the spin.',performance='Measured startup on a mobile device.')
    for bad in [dict(directions=r['directions'][:3]),dict(prototypes=['https://example.org/']*5),dict(selected=''),dict(motion=''),dict(performance='')]:assert not validate(t,dict(r,**bad),True)
    assert validate(t,r,True) and not validate('stale',r,True)
    assert not validate(t,dict(r,decision='before'),True)
    print('Missing, stale, rejected and incomplete redesign reviews blocked')

import creative
def run():
    creative.test()
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    from huggingface_hub import hf_hub_download,model_info
    model='Xenova/clip-vit-base-patch32'
    rev=cfg.get('revision') or model_info(model).sha
    print('CLIP revision',rev,flush=True)
    def get(name): return hf_hub_download(model,name,revision=rev)
    def encoder(kind):
        return ort.InferenceSession(get('onnx/'+kind+'_model_quantized.onnx'),providers=['CPUExecutionProvider'])
    tok=Tokenizer.from_file(get('tokenizer.json'))
    tok.enable_padding(pad_id=49407,pad_token='<|endoftext|>')
    tok.enable_truncation(max_length=77)
    def norm(a): return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-8)
    def encode(session,values):
        res=session.run(None,{i.name:values[i.name] for i in session.get_inputs()})
        return norm(next(x for x in res if x.ndim==2 and x.shape[1]==512))
    text=encoder('text')
    tokens=tok.encode_batch(['a screenshot of an app with '+s for a in axes for s in a[2:4]])
    prompts=encode(text,{'input_ids':np.array([t.ids for t in tokens],dtype=np.int64),'attention_mask':np.array([t.attention_mask for t in tokens],dtype=np.int64)})
    vision=encoder('vision')
    def embed(labels):
        batch=tok.encode_batch(labels)
        return encode(text,{'input_ids':np.array([t.ids for t in batch],dtype=np.int64),'attention_mask':np.array([t.attention_mask for t in batch],dtype=np.int64)})
    from calibration import fit
    calibrate=fit(Path('.github/design-ratings.json'))
    def rate(path,views):
        im=Image.open(path).convert('RGB')
        w,h=im.size
        height=900 if w>700 else 844 if w>320 else 720
        context=json.loads(path.with_suffix('.context').read_text())
        panels=[]
        for y in range(height,h,height):
            start=min(y,h-height)
            panels.append(('y'+str(start),im.crop((0,start,w,start+height))))
        for view in views:
            panels.append((view,Image.open(out/view).convert('RGB')))
        im=im.crop((0,0,w,min(h,height)))
        def assess(im):
            im=ImageOps.pad(im,(224,224),color='#808080')
            x=(np.asarray(im)/255-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]
            v=encode(vision,{'pixel_values':x.transpose(2,0,1)[None].astype('float32')})
            sims=(v@prompts.T).reshape(-1,2)
            scores=100/(1+np.exp(-100*(sims[:,0]-sims[:,1])))
            return v,{a[0]:round(float(s),1) for a,s in zip(axes,scores)}
        v,hero=assess(im)
        def panel(name,scores):
            return dict(view=name,scores=scores,weighted=round(sum(scores[a[0]]*a[1] for a in axes)/93,1),calibration=calibrate(scores))
        detail=[panel('opening',hero)]+[panel(name,assess(pic)[1]) for name,pic in panels]
        metrics=creative.review(context,cfg['brief'],v[0],embed)
        return metrics,hero,dict(media=context.get('media',[]),views=detail,mean=round(sum(x['weighted'] for x in detail)/len(detail),1))
    report=json.loads((out/'report.json').read_text())
    reviews=Path('.github/design-reviews.json')
    library=json.loads(reviews.read_text()) if reviews.exists() else []
    blocked=[]
    paths=subprocess.check_output(['git','diff','--name-only',os.environ['BASE'],'HEAD'],text=True).splitlines()
    ui=[p for p in paths if not p.startswith(('.github/','tests/','docs/')) and re.search(r'\.(tsx|jsx|css|scss|html|vue|svelte|swift|kt|svg|webp|png|avif)$',p,re.I)]
    scope=hashlib.sha256((cfg['repo']+subprocess.check_output(['git','diff','--no-color','--binary',os.environ['BASE'],'HEAD','--',*ui],text=True) if ui else cfg['repo']).encode()).hexdigest()
    covered=any(r['changed']>0 or r.get('resized') for r in report.values())
    config=json.loads(Path('.github/visual.json').read_text())
    expected={app['name']+'-'+(route.strip('/').replace('/','_') or 'home')+'-'+str(w) for app in config for route in app['routes'] for w in [320,390,1440]}
    if not expected.issubset(report):sys.exit('Missing configured screenshots')
    if not report:raise RuntimeError('No screen evidence')
    for k,row in report.items():
        priorMetrics,before,oldPage=rate(out/(k+'-before.png'),row['before'].get('mediaViews',[]))
        metrics,after,newPage=rate(out/(k+'-after.png'),row['after'].get('mediaViews',[]))
        row['pageReview']=dict(before=oldPage,after=newPage)
        rank=sorted(axes,key=lambda a:after[a[0]]-before[a[0]]+.2*after[a[0]])
        major=row['changed']>=.10 or row.get('major',False)
        changed=row['changed']>0 or row.get('resized',False)
        visual=row['review']
        token=hashlib.sha256((scope+visual).encode()).hexdigest()
        row['token']=token
        if not covered and ui:
            row['coverageGap']=ui[:20]
            changed=True
        problems=[f"{field} · {row['before'][field]} → {row['after'][field]}" for field in ('overflow','broken','clipped') if row['after'][field]]
        for t in row['after'].get('trials',[]):
            problems.append(f"Trial · {t['label']} at ({t['x']}, {t['y']}) fit after {t['css']}. Verify surrounding content before adopting.")
        suggestions,failures=creative.critique(priorMetrics,metrics,cfg['brief'])
        problems=failures+suggestions+problems
        row['creative']=dict(before=priorMetrics,after=metrics,blockers=failures)
        if failures:blocked.append(k+' conversion regression')
        print('Creative review',k,metrics,flush=True)
        related=[r for r in library if isinstance(r,dict) and r.get('repo')==cfg['repo'] and r.get('screen')==k and r.get('token')!=token]
        if related: problems.append('Prior preference · '+str(related[0].get('reason',''))[:250])
        ok=any(validate(token,r,major) for r in library)
        row.update(prior=before,scores=after,major=major,required=changed,accepted=ok,
                   critique=problems+[a[0]+' · '+a[4] for a in rank[:3]],
                   score=round(sum(after[a[0]]*a[1] for a in axes)/93,1))
        if changed and not ok:blocked.append(k)
        print(k,'review required' if changed and not ok else 'clear',row['critique'][0])
    payload=dict(version=1,product=cfg,model=model,revision=rev,screens=report,commit=os.getenv('GITHUB_SHA','local'))
    (out/'designos.json').write_text(json.dumps(payload,indent=2))
    if ui and not covered:
        sys.exit('UI files changed without a rendered difference. Add the affected route or state to visual coverage. '+', '.join(ui[:10]))
    if blocked:sys.exit('DesignOS requires screenshot-bound decisions for '+', '.join(blocked))
if __name__=='__main__':
    test()
    if '--test' not in sys.argv:run()
