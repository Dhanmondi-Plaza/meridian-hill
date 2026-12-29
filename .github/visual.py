"""Compare isolated, local renders. Run from the checkout root."""
import json, os, subprocess as sp, sys, time, signal, shutil, hashlib
from pathlib import Path
from urllib.request import urlopen
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

OUT = Path('visual-results')
SIZES = [(320,720),(390,844),(768,1024),(1024,768),(1440,900),(1920,1080)]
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
                file=OUT/(key+'-'+label+'.png')
                p.screenshot(path=str(file),full_page=True,animations='disabled',caret='hide')
                p.context.close()
                if label=='after' and route in ('/','/index.html'):
                    check_visitor(browser,url,route,w,h,info)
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

def check_visitor(browser,url,route,w,h,info):
    # Separate normal-motion pass. All integrations and all writes stay offline.
    page=browser.new_page(viewport={'width':w,'height':h},reduced_motion='no-preference',service_workers='block')
    page.route('**/*',lambda r:r.continue_() if r.request.method=='GET' and r.request.url.startswith(url+'/') else r.abort())
    try:
        page.goto(url+route,wait_until='load',timeout=60000)
        page.keyboard.press('Tab')
        if not page.evaluate("document.activeElement !== document.body"):
            raise RuntimeError('No keyboard focus on first Tab')
        form=page.locator('form[action="/api/lead"], form[action="/api/homepage"]').first
        if form.count():
            if not form.locator('input[type=email][required]').count():
                raise RuntimeError('Required email field missing')
            valid=form.evaluate("""f=>{
                const email=f.querySelector('input[type=email]')
                email.value='invalid'
                const rejected=!email.checkValidity()
                email.value='visitor@example.invalid'
                return rejected && email.checkValidity()
            }""")
            if not valid: raise RuntimeError('Email validation or recovery failed')
            info['visitor']='keyboard and email validation recovery'
        else:
            contact=page.locator('a[href$="contact.html"]').first
            if not contact.count(): raise RuntimeError('Missing visitor form or contact path')
            dest=contact.evaluate("a=>a.href")
            if not dest.startswith(url+'/') or not page.goto(dest).ok or not page.locator('a.contact-card[href^="mailto:"]').count():
                raise RuntimeError('Contact handoff failed')
            info['visitor']='keyboard and local contact handoff'
    finally:
        page.context.close()

def main(base):
    OUT.mkdir(exist_ok=True)
    errors=[]
    report={}
    # Only a previously reviewed base can authorize a visual difference.
    approvals=Path(base)/'.github/visual-approvals.txt'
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
                report[key]=dict(before=baseline,after=info,changed=ratio,peak=peak,issues=issues,review=token)
                if issues: errors.append(key+' '+','.join(issues))
        browser.close()
    (OUT/'report.json').write_text(json.dumps(dict(revision=os.getenv('REVIEW_SHA'),base=os.getenv('BASE'),screens=report),indent=2))
    if errors: sys.exit('\n'.join(errors))

if __name__=='__main__':
    if sys.argv[1]=='--test':
        assert [w for w,h in SIZES]==[320,390,768,1024,1440,1920]
        a=Image.new('RGB',(390,844),'white')
        b=a.copy()
        b.paste('black',(10,20,55,60))
        assert compare(a,a)[1:]==(0,0)
        assert compare(a,b)[2]>.12
        assert compare(a,Image.new('RGB',a.size,'#fafafa'))[1]==0
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('LOCAL_CHROME') or None)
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
