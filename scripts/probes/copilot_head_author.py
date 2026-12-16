import subprocess, requests, time, collections
tok=subprocess.run(["gh","auth","token"],capture_output=True,text=True).stdout.strip()
s=requests.Session(); s.headers.update({"Authorization":f"Bearer {tok}","Accept":"application/vnd.github+json"})
def q(query, per_page=1):
    r=s.get("https://api.github.com/search/issues",params={"q":query,"per_page":per_page}); time.sleep(2.2); r.raise_for_status(); return r.json()
for m,rng in (("2026-03","2026-03-01..2026-03-31"),("2026-11","2026-11-01..2026-11-30")):
    a=q(f"is:pr head:copilot/ created:{rng}"); b=q(f"is:pr head:copilot created:{rng}")
    c=q(f"is:pr head:copilot/ author:app/copilot-swe-agent created:{rng}")
    print(m,"head:copilot/",a["total_count"],a["incomplete_results"],"| head:copilot",b["total_count"],"| + author app",c["total_count"])
    j=q(f"is:pr head:copilot/ -author:app/copilot-swe-agent created:{rng}",per_page=30)
    print("  not app:",j["total_count"], collections.Counter((i["user"]["login"] if i["user"]["type"]!="User" else "User:"+i["user"]["type"]) for i in j["items"]).most_common(5))
    # tek tek PR bağlantıları log'a yazılmaz
