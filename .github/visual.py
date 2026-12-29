"""Compare isolated, local renders. Run from the checkout root."""
import json, os, subprocess as sp, sys, time, signal, shutil, hashlib
from pathlib import Path
from urllib.request import urlopen
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

OUT = Path('visual-results')
SIZES = [(320,720),(390,844),(1440,900)]
CONFIG = json.loads(Path('.github/visual.json').read_text())
def compare(a,b):
    size = tuple(map(max, zip(a.size,b.size)))
    def pad(im):
        out=Image.new('RGB',size,'white')
        out.paste(im,(0,0))
        return out
    d=ImageChops.difference(pad(a),pad(b))
    r,g,b=d.split()
    mask=ImageChops.lighter(r,ImageChops.lighter(g,b)).point(lambda v:255 if v>28 else 0)
    count=mask.histogram()[255]
    block=mask.resize((max(1,size[0]//64),max(1,size[1]//64)),Image.Resampling.BOX)
    return mask, count/(size[0]*size[1]), block.getextrema()[1]/255

def capture(browser,root,label,app):
    log=(OUT/(label+'-'+app['name']+'.log')).open('w')
    server=sp.Popen(app['serve'],cwd=root,stdout=log,stderr=sp.STDOUT,start_new_session=True)
    url='http://127.0.0.1:'+str(app['port'])
    data={}
    try:
        for _ in range(100):
            if server.poll() is not None: raise RuntimeError('server exited')
            try:
                with urlopen(url,timeout=4) as resp: break
            except OSError: time.sleep(.5)
        else: raise RuntimeError('server did not return HTTP success')
        for route in app['routes']:
            for w,h in SIZES:
                key=app['name']+'-'+(route.strip('/').replace('/','_') or 'home')+'-'+str(w)
                p=browser.new_page(viewport={'width':w,'height':h},locale='en-US',timezone_id='America/New_York',reduced_motion='reduce',service_workers='block')
                p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
                p.clock.set_fixed_time('2026-12-15T17:00:00Z')
                resp=p.goto(url+route,wait_until='load',timeout=60000)
                if not resp or resp.status>=400: raise RuntimeError(key+' HTTP failure')
                p.add_style_tag(content='*{animation:none!important;transition:none!important;scroll-behavior:auto!important}nextjs-portal,[data-vite-dev-id="overlay"]{display:none!important}')
                p.evaluate("async()=>{document.images && Array.from(document.images).forEach(i=>i.loading='eager');await document.fonts.ready}")
                p.wait_for_timeout(850)
                info=p.evaluate("""()=>({
                  overflow: Math.max(0,document.documentElement.scrollWidth-innerWidth),
                  text:document.body.innerText.trim().length,
                  broken:[...document.images].filter(i=>i.offsetWidth&&i.complete&&!i.naturalWidth&&i.src.startsWith(location.origin+'/')).length,
                  clipped:[...document.querySelectorAll('button,input[type=submit],a[href]')].filter(e=>e.clientWidth>10&&e.scrollWidth>e.clientWidth+3&&getComputedStyle(e).overflowX==='hidden'&&getComputedStyle(e).textOverflow!=='ellipsis').length
                })""")
                # Only aggregate measures and text embeddings leave the local review process.
                context=p.evaluate("""() => {
                  const root=document.querySelector('main')||document.body;
                  const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
                  const snapshot=e=>({text:(e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,140),top:Math.round(e.getBoundingClientRect().top)});
                  const items=sel=>Array.from(root.querySelectorAll(sel)).filter(visible).map(snapshot);
                  const photos=Array.from(root.querySelectorAll('img,video,canvas,model-viewer')).filter(e=>visible(e)&&e.clientWidth>=140&&e.clientHeight>=100);
                  return {copy:root.innerText.slice(0,16000),heads:items('h1,h2,h3').slice(0,24),actions:items('button,a[href],[role=button]').slice(0,90),
                    media:photos.map(e=>({kind:e.localName,y:Math.round(e.getBoundingClientRect().top),height:e.clientHeight})),image:minTop(photos),form:minTop(Array.from(root.querySelectorAll('input[type=email]')).filter(visible)),height:innerHeight};
                  function minTop(nodes){return nodes.length?Math.round(Math.min(...nodes.map(e=>e.getBoundingClientRect().top))):null}
                }""")
                (OUT/(key+'-'+label+'.context')).write_text(json.dumps(context))
                file=OUT/(key+'-'+label+'.png')
                p.screenshot(path=str(file),full_page=True,animations='disabled',caret='hide')
                # Visit lazy media separately so interaction cannot change the baseline.
                views=[]
                for y in sorted(set(max(0,m['y']-40) for m in context['media'] if m['kind']!='img'))[:4]:
                    p.evaluate("y=>window.scrollTo(0,y)",y)
                    p.wait_for_timeout(650)
                    extra=file.with_name(file.stem+'-media-'+str(y)+'.png')
                    p.screenshot(path=str(extra),animations='disabled',caret='hide')
                    views.append(extra.name)
                if views:
                    info['mediaViews']=views
                    p.evaluate("window.scrollTo(0,0)")
                if label=='after':
                    # Trials run only after evidence capture. They never change the tested original.
                    info['trials']=p.evaluate("""()=>{
                        const nodes=[...document.querySelectorAll('button,a[href],input[type=submit],img,table,h1,h2,p')];
                        const problem=e=>e.clientWidth>10 && (e.getBoundingClientRect().right>innerWidth+1 || (e.scrollWidth>e.clientWidth+3 && getComputedStyle(e).overflowX==='hidden' && getComputedStyle(e).textOverflow!=='ellipsis'));
                        const out=[];
                        for(const e of nodes.filter(problem).slice(0,4)){
                            const original=e.getAttribute('style'), rect=e.getBoundingClientRect(), label=e.tagName.toLowerCase()+(e.id?'#'+e.id:'');
                            for(const css of ['max-width:100%;min-width:0;box-sizing:border-box','white-space:normal;overflow-wrap:anywhere;min-width:0;height:auto;max-width:100%']){
                                const prior=document.documentElement.scrollWidth;
                                try{
                                    e.style.cssText+=';'+css;
                                    const next=e.getBoundingClientRect();
                                    if(!problem(e)&&next.height>0&&next.width>0&&document.documentElement.scrollWidth<=prior&&e.scrollHeight<=e.clientHeight+2){
                                        out.push({label,css,x:Math.round(rect.x),y:Math.round(rect.y),before:Math.round(rect.width),after:Math.round(next.width)});
                                        break;
                                    }
                                }finally{if(original===null)e.removeAttribute('style');else e.setAttribute('style',original)}
                            }
                        }
                        return out
                    }""")
                p.context.close()
                data[key]=(file,info)
                print(label,key,info,flush=True)
    except Exception:
        log.flush()
        print(Path(log.name).read_text(errors='replace')[-1600:])
        raise
    finally:
        try: os.killpg(server.pid,signal.SIGTERM)
        except ProcessLookupError: pass
        server.wait(timeout=12)
        log.close()
    return data

def main(base):
    OUT.mkdir(exist_ok=True)
    errors=[]
    report={}
    approvals=Path('.github/visual-approvals.txt')
    allowed=approvals.read_text().splitlines() if approvals.exists() else []
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('LOCAL_CHROME') or None)
        for app in CONFIG:
            old=capture(browser,base,'before',app)
            new=capture(browser,'.','after',app)
            for key,(path,info) in new.items():
                prev,baseline=old[key]
                a,b=Image.open(prev).convert('RGB'),Image.open(path).convert('RGB')
                mask,ratio,peak=compare(a,b)
                mask.save(OUT/(key+'-diff.png'))
                token=key+' '+hashlib.sha256(a.tobytes()+b.tobytes()+str((a.size,b.size)).encode()).hexdigest()
                issues=[]
                if info['text']<2 or max(ImageStat.Stat(b).stddev)<2: issues.append('blank')
                for field in ['overflow','broken','clipped']:
                    if info[field]>baseline[field]: issues.append(field)
                if (a.size!=b.size or ratio>.002 or peak>.12) and token not in allowed:
                    issues.append('visual change')
                report[key]=dict(before=baseline,after=info,changed=ratio,resized=a.size!=b.size,peak=peak,issues=issues,review=token)
                if issues: errors.append(key+' '+','.join(issues))
        browser.close()
    (OUT/'report.json').write_text(json.dumps(report,indent=2))
    if errors: sys.exit('\n'.join(errors))

if __name__=='__main__':
    if sys.argv[1]=='--test':
        a=Image.new('RGB',(390,844),'white')
        b=a.copy()
        b.paste('black',(10,20,55,60))
        assert compare(a,a)[1:]==(0,0)
        assert compare(a,b)[2]>.12
        assert compare(a,Image.new('RGB',a.size,'#fafafa'))[1]==0
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            from io import BytesIO
            p=browser.new_page(viewport={'width':320,'height':720})
            p.set_content('<button>Save</button>')
            shot=lambda:Image.open(BytesIO(p.screenshot())).convert('RGB')
            original=shot()
            assert compare(original,shot())[1]==0
            p.add_style_tag(content='button{background:red;width:400px}')
            assert p.evaluate('document.documentElement.scrollWidth>innerWidth')
            assert compare(original,shot())[1]>.002
            browser.close()
            print('Identical and deliberately regressed browser fixtures passed')
    else: main(sys.argv[1])
