import json, os, re, subprocess, sys

def check(paths, body):
    if not any(re.search(r'\.(?:[cm]?[jt]sx?|css|less|s[ac]ss|html?|vue|svelte|astro|swift|kt|dart|xml|svg|png|jpe?g|webp|avif|woff2?)$|(?:^|/)(?:locales|i18n)/', p, re.I) for p in paths):
        return []
    def field(name):
        m = re.search(r'(?im)^[ \t]*(?:[-*] )?'+re.escape(name)+r':[ \t]*(.+)$',body)
        return m[1].strip() if m else ''
    if len(field('No UI impact')) >= 40:
        print('Reviewer must verify the no-impact justification.')
        return []
    missing = []
    for label in ('Task and reference','Viewports and findings','Keyboard and accessibility','Interaction and recovery','Visual evidence','Regression checks'):
        value = field(label)
        if len(value)<15 or re.search(r'\b(todo|tbd|pending|untested|not tested|blocked)\b',value,re.I) or (label=='Visual evidence' and not re.search(r'https://[^\s)]+',value)):
            missing.append(label)
    return missing

if __name__ == '__main__':
    with open(os.environ['GITHUB_EVENT_PATH']) as f:
        pr=json.load(f)['pull_request']
    paths=subprocess.check_output(['git','diff','--no-renames','--name-only','-z',pr['base']['sha']+'...'+pr['head']['sha']]).decode(errors='replace').split('\0')
    errors=check(paths,pr.get('body') or '')
    if errors:
        sys.exit('See AGENTS.md. Missing or incomplete review evidence for '+', '.join(errors))
