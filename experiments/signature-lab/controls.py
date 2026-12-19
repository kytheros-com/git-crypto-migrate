"""Public counterexamples and synthetic resource controls. Never sign."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from audit import ROOT, D, B, decode, framed, limit, tlv


def bounded(stream,budget):
    data=stream.read(budget+1)
    if len(data)>budget:
        return 'exhausted'
    return 'complete'


def limits():
    results={}
    for cap in [16384,limit,262144]:
        for n in [cap-1,cap,cap+1]:
            status=bounded(io.BytesIO(b'X'*n),cap)
            assert status==('exhausted' if n>cap else 'complete')
            results[str((cap,n))]=status
    return results


def trial(r):
    logs={}
    def call(label,args,data=b''):
        p=subprocess.run(['git',*args],input=data,capture_output=True,timeout=15)
        assert p.returncode>=0
        if label:
            logs[label]=dict(rc=p.returncode,out=B(p.stdout),err=B(p.stderr))
        else:
            assert not p.returncode,p.stderr
        return p.stdout
    fmt,kind,fam=r['fmt'],r['kind'],r['family']
    call(None,['init','--bare','--template=','--object-format='+fmt,'.'])
    def store(k,b):
        oid=call(None,['hash-object','-t',k,'--literally','-w','--stdin'],b).strip().decode()
        assert oid==framed(fmt,k,b) and call(None,['cat-file',k,oid])==b
        return oid
    store('tree',b'')
    pub=D(r['public'])
    Path('allow').write_bytes(b'lab '+pub if fam=='ssh' else b'')
    if fam=='openpgp':
        subprocess.run(['gpg','--no-options','--batch','--no-autostart','--import'],
                       input=pub,capture_output=True,check=True,timeout=10)
    def check(name,body):
        oid=store(kind,body)
        call(name,['-c','gpg.ssh.allowedSignersFile='+str(Path('allow').resolve()),
                   'verify-'+kind,'--raw',oid])
    obj=D(r['object'])
    a=D(r['armor'])
    wire=decode(a,fam)
    check('baseline',obj)
    check('changed',obj.replace(b'second line',b'Second line',1))
    if fam in ('openpgp','ssh'):
        assert logs['baseline']['rc']==0 and logs['changed']['rc']!=0
    if kind=='commit':
        field,alt=(b'gpgsig ',b'gpgsig-sha256 ')[::1 if fmt=='sha1' else -1]
        check('alternate',obj.replace(field,alt,1))
        # Both fields carry the same unchanged signature. Neither signs the other.
        block=obj[obj.index(field):obj.index(b'\n\n')+1]
        check('dual',obj.replace(block,block+block.replace(field,alt,1)))
        check('duplicate',obj.replace(block,block*2))
    else:
        check('no-lf',obj[:-1])
        check('truncated',obj[:-9])
        check('trailing',obj+b'garbage\n')
        check('double',obj+a)
        if fam=='openpgp':
            check('message',obj.replace(b'PGP SIGNATURE',b'PGP MESSAGE'))
    for cap in [16384,limit]:
        logs[str(cap)]=bounded(io.BytesIO(a),cap)
    if fam in ('cms','x509'):
        for suffix in [b'',b'\0']:
            bad=wire[:-1] if not suffix else wire+suffix
            try:
                _,end=tlv(bad)
                assert end==len(bad)
            except (AssertionError,ValueError,IndexError):
                continue
            raise ValueError('bad CMS extent')
    return logs


def main():
    assert __debug__
    os.environ.clear()
    os.environ.update(PATH='/usr/bin:/bin',LC_ALL='C',TZ='UTC',GIT_CONFIG_NOSYSTEM='1',
                      GIT_CONFIG_GLOBAL='/dev/null',GIT_TERMINAL_PROMPT='0')
    result={'synthetic':limits(),'objects':{}}
    for p in sorted((ROOT/'evidence').glob('*.json')):
        for r in json.loads(p.read_bytes())['rows']:
            with tempfile.TemporaryDirectory(dir='/tmp') as home:
                os.chdir(home)
                os.environ.update(HOME=home,TMPDIR=home,GNUPGHOME=home)
                result['objects'][r['oid']]=trial(r)
                os.chdir('/tmp')
    path=ROOT/'controls.json'
    if '--save' in sys.argv:
        path.write_text(json.dumps(result,indent=1)+'\n')
    else:
        saved=json.loads(path.read_bytes())
        for d in (saved,result):
            for row in d['objects'].values():
                for key,log in list(row.items()):
                    if isinstance(log,dict):
                        row[key]=log['rc']
        assert saved==result
    print(len(result['objects']),'objects tested')


if __name__=='__main__':
    main()
