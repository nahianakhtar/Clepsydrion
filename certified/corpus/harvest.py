import json,hashlib,urllib.request,datetime,sys,pathlib,time
out=pathlib.Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
rows=[]
for i,(yr,au,ti,doi,url,tier) in enumerate(json.load(open("sources.json")),1):
    slug=f"{i:02d}_{yr}_"+"".join(ch for ch in au.split(",")[0].split(" ")[-1] if ch.isalnum())
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (research-corpus-fetch)'})
        b=urllib.request.urlopen(req,timeout=90).read()
        ok=b[:5]==b'%PDF-'
    except Exception as e:
        b=b'';ok=False;print('ERR',url,e)
    utc=datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
    if ok:
        (out/f"{slug}.pdf").write_bytes(b)
    rows.append(dict(year=yr,authors=au,title=ti,doi=doi,url=url,tier=tier,file=f"{slug}.pdf" if ok else None,bytes=len(b),sha256=hashlib.sha256(b).hexdigest() if ok else None,fetched_utc=utc,ok=ok))
    print(ok,len(b),yr,au); time.sleep(1)
json.dump(rows,open(out/'_fetch_log.json','w'),indent=1)
