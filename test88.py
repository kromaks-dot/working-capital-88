"""Run with Python 3.9+ from the project directory, with port 8080 free."""
import sqlite3, json, subprocess, time, tempfile, os
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError, URLError

root = Path(__file__).resolve().parent
exe = root / 'build' / ('rest_server.exe' if os.name=='nt' else 'rest_server')
base = 'http://127.0.0.1:8080'
client = build_opener(ProxyHandler({}))
def http(path, data=None, token='', status=200, method=None):
    raw = data if isinstance(data,str) else json.dumps(data)
    req = Request(base + ('/api/v1.1' if path!='/health' else '') + path,
                  raw.encode() if data is not None else None, method=method)
    req.add_header('Content-Type','application/json')
    if token: req.add_header('Authorization','Bearer '+token)
    try: r=client.open(req,timeout=4)
    except HTTPError as e: r=e
    body=r.read()
    assert r.code==status,(path,r.code,status,body)
    print(method or req.get_method(),path,r.code)
    return json.loads(body or b'{}')

def run():
    assert subprocess.check_output(['curl','-fsS','--noproxy','*',base+'/health'])
    http('/counters'); http('/history')
    def login(u):return http('/auth/login',dict(username=u,password=u))['token']
    u,a=login('user1'),login('admin1')
    http('/auth/profile',token=u);http('/auth/refresh',{},u)
    http('/auth/users',status=401);http('/auth/users',token=u,status=403)
    http('/auth/users',token=a);http('/admin/stats',token=a)
    test=http('/admin/run-tests',token=a)
    print('BASE',test['passed']);assert test['passed']==20
    http('/auth/register',dict(username='demo88',password='demo88'),status=200)
    http('/auth/users/password',dict(username='demo88',new_password='new88'),a,method='PUT')
    http('/auth/users',dict(username='demo88'),a,method='DELETE')
    path='/works/calc-individual'
    hist='/works/history-individual'
    keys=['revenue','stock','wip','goods','payable']
    x=dict(zip(keys,[1000000,30,45,60,60]))
    http(path,x,status=401)
    cases=[(x,(369863,135,75)),(dict(zip(keys,[500000,45,30,40,40])),(157534,115,75)),
           (dict(zip(keys,[0,1,1,1,1])),(0,3,2)),
           (dict(zip(keys,[10**12,365,365,365,365])),(3*10**12,1095,730)),
           (dict(x,payable=135),(369863,135,0)),(dict(x,payable=365),(369863,135,-230)),
           (dict(x,stock=30.5,revenue=365),(136,135.5,75.5))]
    for k in keys:
        for v in ([-1,10**12+1] if k=='revenue' else [0,366]):
            cases.append((dict(x,**{k:v}),None))
    cases += [({k:v for k,v in x.items() if k!='payable'},None),
              (dict(x,stock='30'),None),('{"stock":1,"stock":2}',None)]
    assert len(cases)==20
    for i,(data,expected) in enumerate(cases,1):
        res=http(path,data,u,200 if expected else 400)
        if expected:
            c,o,f=expected
            assert res==dict(capital=f'Потребность в ОК: {c}',operating=f'Операционный цикл: {o} дней',
                             financial=f'Финансовый цикл: {f} дней'),res
        else: assert res.get('error')
        print(i, 'PASS',res)
    for n,value in [(60,'75.000000'),(135,'0.000000'),(1,'impossible')]:
        assert http(path+'?plan=1',dict(x,payable=n),u)['reduce_days']==value
    assert len(http(hist,token=u))==7
    assert not http(hist,token=a)
    http('/works/calc',{'data':[15,25,35]},u);http('/works/history',token=u)
    with sqlite3.connect(Path(tmp)/'data'/'rest.db') as db:
        db.execute("CREATE TRIGGER stop88 BEFORE INSERT ON works "
                   "BEGIN SELECT RAISE(ABORT, 'test write failure'); END")
    http(path,x,u,500)
    assert len(http(hist,token=u))==8
    db.close()
    http('/auth/logout',{},u)
    http('/auth/profile',token=u,status=401)
    print('VARIANT 88: 20/20, PLAN: 3/3')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/'data').mkdir()
        proc=subprocess.Popen([exe],cwd=tmp,stdout=subprocess.DEVNULL)
        try:
            for i in range(50):
                time.sleep(.1)
                if proc.poll() is not None: raise RuntimeError('Server stopped')
                try: http('/health');break
                except URLError: pass
            else: raise RuntimeError('Server unavailable')
            run()
        finally:
            proc.terminate();proc.wait()
