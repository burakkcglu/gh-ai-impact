import subprocess, requests, time
tok=subprocess.run(["gh","auth","token"],capture_output=True,text=True).stdout.strip()
s=requests.Session(); s.headers.update({"Authorization":f"Bearer {tok}","Accept":"application/vnd.github+json"})
def q(query):
    for _ in range(4):
        r=s.get("https://api.github.com/search/commits",params={"q":query,"per_page":1}); time.sleep(2.5)
        if r.ok: j=r.json(); return j["total_count"], j["incomplete_results"]
        time.sleep(10)
    return None,None
for d in ("2026-03-11","2026-06-10","2026-11-11"):
    print(d, "copilot-swe-agent coauthor:", q(f'"copilot-swe-agent" committer-date:{d}'), "| author-name Copilot:", q(f'author-name:Copilot committer-date:{d}'))
