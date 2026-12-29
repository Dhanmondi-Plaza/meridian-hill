"""Local joint review of rendered copy, product brief, interface and screenshots."""
import re

def measure(c,brief):
    goal,action,terms,ideal,alternative=brief
    body=c['copy']
    found=[a['top'] for a in c['actions'] if re.search(action,a['text'],re.I)]
    top=min(found) if found else None
    title=' '.join(h['text'] for h in c['heads'][:2])
    claims=len(re.findall(r'being (?:confirmed|developed)|not (?:yet|a confirmed|a list)|no opening date|may change|still (?:being|in development)|not finalized',body,re.I))
    return dict(words=len(body.split()),caveats=claims,actionY=top,photoY=c['image'],formY=c['form'],
                firstAction=top is not None and top<c['height'],productNamed=bool(re.search(terms,body[:240],re.I)),
                headlineSpecific=bool(re.search(terms,title,re.I)),aboveFoldActions=len([a for a in c['actions'] if a['top']<c['height']]),
                evidence=bool(re.search(r'recipe|testing|behind the scenes|test kitchen|brew|steep|batch|tasting',body,re.I)))

def review(ctx,brief,visual,embed):
    # Separate the image-to-positioning comparison from the copy-to-goal comparison.
    goal,action,terms,ideal,alternative=brief
    m=measure(ctx,brief)
    snippets=[h['text'] for h in ctx['heads'][:3]]+[ctx['copy'][:260]]
    labels=[goal,ideal,alternative]+snippets
    vectors=embed(labels)
    m.update(imagePositionMargin=round(float(visual@(vectors[1]-vectors[2])),4),
             messageFit=round(float(max(vectors[3:]@vectors[0])),4),
             imageCopyFit=round(float(max(vectors[3:]@visual)),4))
    return m

def critique(old,new,brief):
    issues=[]; blockers=[]
    if old['actionY'] is not None and new['actionY'] is None:blockers.append('Primary task language disappeared. Verify the action or update its approved vocabulary.')
    if old['formY'] is not None and new['formY'] is None:blockers.append('Email input disappeared. Restore the signup path or explicitly revise coverage.')
    if new['caveats']>1:issues.append(f"Copy · {new['caveats']} uncertainty phrases. Keep one accurate disclosure.")
    if not new['firstAction']:issues.append('Conversion · Check first-screen access to '+brief[0]+'.')
    if new['aboveFoldActions']>5:issues.append('Hierarchy · Separate the next action from lower-priority shortcuts.')
    if not new['productNamed']:issues.append('Positioning · Lead with the specific product or task instead of general introductory copy.')
    if new['imagePositionMargin']<0:issues.append('Visual direction · Compare the first view with '+brief[3]+'.')
    if new['messageFit']<old['messageFit']-.03:issues.append('Message · The new opening copy has a weaker semantic match to the stated goal.')
    if new['imageCopyFit']<old['imageCopyFit']-.03:issues.append('Story · Verify the photo supports the headline and the promised outcome.')
    if 'bubble tea' in brief[0]:
        if new['photoY'] is None or new['photoY']>360:issues.append('Desirability · Show the drink earlier. Its top should be visible within 360px.')
        if not new['evidence']:issues.append('Story · Replace a generic progress claim with a real recipe test.')
        if new['formY'] is None or new['formY']>850:issues.append('Conversion · Move signup closer to the first product image.')
    if not issues:issues.append('Review the choice of imagery and copy against the brand brief with a real customer.')
    return issues,blockers

def test():
    brief=['bubble tea','notify','tea','drink','template']
    a=measure(dict(copy='Tea still being developed. No opening date.',heads=[],actions=[dict(text='Notify me',top=40)],image=900,form=800,height=720),brief)
    assert a['caveats']==2 and a['firstAction']
    a.update(imageCopyFit=.2,messageFit=.2,imagePositionMargin=.1)
    assert len(critique(a,dict(a,formY=None,actionY=None),brief)[1])==2
    print('Creative review tests passed')
