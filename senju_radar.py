"""Token-free public GitHub discovery. No downloaded code is executed."""
import os, json, datetime, urllib.request, urllib.parse, pathlib, time
root=pathlib.Path("senju_radar")
root.mkdir(exist_ok=True)
state=root/"state.json"
seen=json.loads(state.read_text()) if state.exists() else {}
today=datetime.datetime.now(datetime.timezone.utc)
since=(today-datetime.timedelta(days=7)).date().isoformat()
topics=["agent memory","multi agent orchestration","local LLM inference","agent tool discovery","continual learning LLM","agent sandbox"]
found={}
errors=[]
for topic in topics:
    q=urllib.parse.urlencode({"q":topic+" pushed:>="+since+" archived:false is:public stars:>10","sort":"updated","per_page":20})
    headers={"Accept":"application/vnd.github+json","User-Agent":"senju-radar"}
    if os.getenv("GH_TOKEN"): headers["Authorization"]="Bearer "+os.environ["GH_TOKEN"]
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.github.com/search/repositories?"+q,headers=headers),timeout=30) as r:
            data=json.load(r)
        if data.get("incomplete_results"): errors.append(topic+": incomplete")
        for x in data["items"]:
            lic=(x.get("license") or {}).get("spdx_id")
            if not lic or lic=="NOASSERTION": continue
            name=x["full_name"]
            if seen.get(name)==x["pushed_at"]: continue
            found[name]={"name":name,"url":x["html_url"],"pushed":x["pushed_at"],"license":lic,"stars":x["stargazers_count"],"topic":topic}
    except Exception as e: errors.append(topic+": "+type(e).__name__)
    time.sleep(2)
ranked=sorted(found.values(),key=lambda x:(x["stars"],x["pushed"]),reverse=True)[:5]
for x in ranked: seen[x["name"]]=x["pushed"]
report={"time":today.isoformat(),"status":"partial" if errors else "ok","errors":errors,"candidates":ranked,"note":"Metadata only; license and safety require review. No LLM calls."}
(root/"latest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
(root/(today.strftime("%Y-%m-%dT%H%M%SZ")+".json")).write_text(json.dumps(report,ensure_ascii=False,indent=2))
state.write_text(json.dumps(seen,indent=2,sort_keys=True))
print(json.dumps(report,ensure_ascii=False))
if errors and len(errors)==len(topics): raise SystemExit(1)
