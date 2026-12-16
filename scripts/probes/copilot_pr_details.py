import subprocess, requests, time, collections, re
tok=subprocess.run(["gh","auth","token"],capture_output=True,text=True).stdout.strip()
s=requests.Session(); s.headers.update({"Authorization":f"Bearer {tok}","Accept":"application/vnd.github+json"})
def get(url,**p):
    r=s.get(url,params=p); r.raise_for_status(); return r.json()
def search(q,n=50):
    j=get("https://api.github.com/search/issues",q=q,per_page=n); time.sleep(2.2); return j
# 1) app-authored PRs in Nov 2026: head refs
j=search("is:pr author:app/copilot-swe-agent created:2026-11-01..2026-11-30",40)
refs=[]
for it in j["items"][:25]:
    pr=get(it["pull_request"]["url"]); refs.append(pr["head"]["ref"])
print("app Nov head refs prefixes:",collections.Counter(r.split("/")[0]+"/" if "/" in r else "(none)" for r in refs)); print(refs[:8])
# 2) user-authored copilot/ PRs Nov 2026: body, commits authors
j=search("is:pr head:copilot/ -author:app/copilot-swe-agent created:2026-11-01..2026-11-30",10)
for it in j["items"][:5]:
    pr=get(it["pull_request"]["url"]); cs=get(pr["commits_url"],per_page=5)
    auth=[(c["commit"]["author"]["name"], (c.get("author") or {}).get("login")) for c in cs]
    co=[l for c in cs for l in c["commit"]["message"].splitlines() if l.lower().startswith("co-authored-by")]
    print(it["html_url"], "| head",pr["head"]["ref"], "| commit authors",auth[:3], "| coauth",co[:2], "| body:",(pr["body"] or "")[:120].replace("\n"," "))
