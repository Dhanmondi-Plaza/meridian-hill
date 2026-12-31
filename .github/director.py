"""Local design review. python director.py URL trigger destination transient [setup]"""
import json,sys,shutil,os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

def review(browser,url,trigger,destination,transient,setup=None):
    assert urlsplit(url).hostname in ('localhost','127.0.0.1')
    out=Path(os.getenv('EVIDENCE','visual-results/director'))
    out.mkdir(parents=True,exist_ok=True)
    results=[]
    for width,height in [(320,740),(390,844),(1440,960)]:
        for reduced in [False,True]:
            key=f'{width}-{"reduce" if reduced else "normal"}'
            page=browser.new_page(viewport=dict(width=width,height=height),reduced_motion='reduce' if reduced else 'no-preference',service_workers='block')
            page.route('**/*',lambda r:r.continue_() if urlsplit(r.request.url).netloc==urlsplit(url).netloc else r.abort())
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)[:100]))
            page.set_default_timeout(7500)
            row=dict(case=key,errors=errors)
            page.on('framenavigated',lambda frame:row.setdefault('navigation',[]).append(frame.url) if frame==page.main_frame else None)
            results.append(row)
            def snap(name):
                page.screenshot(path=out/f'{key}-{name}.png',timeout=3500)
                if page.evaluate('document.documentElement.scrollWidth>innerWidth+1'): errors.append(name+' overflow')
            try:
                page.goto(url,wait_until='domcontentloaded')
                if setup:page.locator(setup).first.click()
                card=page.locator(trigger).first
                card.wait_for()
                card.evaluate("e=>e.scrollIntoView({block:'center'})")
                page.wait_for_timeout(850)
                card.focus()
                href=card.get_attribute('href')
                snap('start')
                page.evaluate("""s=>{
                  window.trace=[]
                  let start=performance.now()
                  function sample(t){
                    let el=document.querySelector(s), b=el?.getBoundingClientRect()
                    trace.push([Math.round(t-start),b?.x,b?.y,b?.width,b?.height])
                    if(t-start<2200) requestAnimationFrame(sample)
                  }
                  requestAnimationFrame(sample)
                }""",transient)
                card.press('Enter')
                page.wait_for_timeout(180)
                snap('during')
                page.locator(destination).first.wait_for()
                page.wait_for_timeout(1050)
                snap('open')
                row['frames']=page.evaluate('window.trace||[]')
                active=[f for f in row['frames'] if f[1]!=None]
                row['activeFrames']=len(active)
                if reduced and active:errors.append('motion under reduce')
                if not reduced and len(active)<2:errors.append('transition unobserved')
                if page.locator(transient).count():errors.append('overlay remained')
                page.go_back(wait_until='domcontentloaded')
                card.wait_for()
                page.wait_for_timeout(900)
                snap('return')
                row['focus']=page.evaluate('document.activeElement.tagName+document.activeElement.className')
                row['href']=href
                if not page.evaluate('([s,h])=>document.activeElement.matches(s)&&document.activeElement.getAttribute("href")===h',[trigger,href]):errors.append('focus lost')
            except Exception as e:errors.append(str(e)[:180])
            finally:
                page.close()
                print(key,row.get('activeFrames'),errors,flush=True)
                (out/'report.json').write_text(json.dumps(results,indent=1))
    return any(r['errors'] for r in results)

if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
        sys.exit(int(review(b,*sys.argv[1:])))
