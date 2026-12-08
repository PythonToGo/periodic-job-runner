import json,os,sys,time,subprocess,urllib.request,datetime,base64,hashlib
U=os.environ['CHECK_URL']; U+=('&' if '?' in U else '?')+'page_size=500'; ME=os.environ['ME']; TOPIC=os.environ['NTFY_TOPIC']; KEY=os.environ['STATE_KEY']
END=datetime.datetime(2026,12,9,0,10,tzinfo=datetime.timezone.utc)
UA={'User-Agent':'periodic-check','Accept':'application/json'}
def push(msg,title=None):
    h={'User-Agent':'periodic-check','Priority':'high','Tags':'bell'}
    if title: h['Title']=title
    urllib.request.urlopen(urllib.request.Request('https://ntfy.sh/'+TOPIC,data=msg.encode(),headers=h),timeout=30).read()
def enc(b):
    return subprocess.run(['openssl','enc','-aes-256-cbc','-pbkdf2','-a','-pass','env:STATE_KEY'],input=b,capture_output=True,check=True).stdout
def dec(b):
    return subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-a','-pass','env:STATE_KEY'],input=b,capture_output=True,check=True).stdout
def load(): return json.loads(dec(open('s.dat','rb').read()))
def save(st):
    open('s.dat','wb').write(enc(json.dumps(st,sort_keys=True).encode()))
    subprocess.run('git config user.name bot && git config user.email bot@users.noreply.github.com && git add s.dat && git commit -qm u && git pull -q --rebase && git push -q',shell=True,check=True)
def once(st):
    d=json.load(urllib.request.urlopen(urllib.request.Request(U,headers=UA),timeout=30))
    assert not d.get('next')
    rows=[(s['owner'],s['id'],next((x['score'] for x in s['scores'] if x['column_key']=='H'),'?')) for s in d['submissions']]
    assert rows
    us=next((k for k,r in enumerate(rows,1) if r[0]==ME),None)
    n=0
    for k,(o,i,h) in enumerate(rows,1):
        if st['cur'].get(o)==i: continue
        seen=st['hist'].setdefault(o,[])
        if i not in seen: seen.append(i)
        push(f'{len(seen)}차제출, {o} 현재 {k}등 (H {h}), {ME} 현재 {us}등','New submission')
        st['cur'][o]=i; save(st); n+=1
    return n
def main():
    if os.environ.get('TEST')=='true': push('테스트: 감시가 연결됐습니다','Test')
    st=load(); t0=time.time(); nxt=t0
    while time.time()-t0<float(os.environ.get('LOOP_SEC','20700')):
        if datetime.datetime.now(datetime.timezone.utc)>END: print('closed'); return
        try: once(st)
        except Exception as e: print('err',type(e).__name__)
        nxt+=300; time.sleep(max(1,nxt-time.time()))
    subprocess.run(['gh','workflow','run','run.yml'],check=False)
main()
