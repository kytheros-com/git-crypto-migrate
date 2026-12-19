"""Independent public-only replay for this finite corpus, not an admission parser."""
import base64
import nodecms
import sys
import shutil
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
D = lambda x: base64.b64decode(x, validate=True)
B = lambda x: base64.b64encode(x).decode()
H = lambda b: hashlib.sha256(b).hexdigest()
num = lambda b: int.from_bytes(b, 'big')
ident = b'Lab <lab@example.invalid> 1700000000 +0000'
limit = 65536


def framed(fmt, kind, b):
    return hashlib.new(fmt, kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()


def classify(name, link):
    if name in (b'.', b'..'):
        return 'reject'
    result = 'allow'
    for v in [name, *name.split(b'\\')]:
        v = re.sub(rb'\xe2\x80[\x8c-\x8f\xaa-\xae]|\xe2\x81[\xaa-\xaf]|\xef\xbb\xbf',b'',v)
        v = v.lower().split(b':')[0].rstrip(b'. ')
        if v in (b'.git', b'git~1'):
            return 'reject'
        if link and (v in (b'.gitmodules',b'.gitignore',b'.gitattributes',b'.mailmap')
                     or re.fullmatch(rb'[a-z0-9]{1,6}~[1-9][0-9]*',v)):
            result = 'defer'
    return result


def grammar(fmt,rows):
    out = []
    for j,(kind,raw,oid,log) in enumerate(rows):
        b = D(raw)
        assert framed(fmt,kind,b)==oid
        if kind=='commit':
            assert b==header(fmt,kind)+b'\n'*j
            verdict = ('reject','empty','blank')[j]
        else:
            mode,rest=b.split(b' ',1)
            name,blob=rest.split(b'\0',1)
            assert blob.hex()==framed(fmt,'blob',b'file\n')
            verdict=classify(name,mode==b'120000')
        assert log['argv'][-1]==oid and log['rc'] in (0,1)
        diag = D(log['err'])+D(log['out'])
        out.append([verdict,log['rc'],diag.replace(oid.encode(),b'ID').decode('ascii','replace')])
    return out


def header(fmt,kind):
    tree=framed(fmt,'tree',b'').encode()
    if kind=='commit':
        return b'tree '+tree+b'\nauthor '+ident+b'\ncommitter '+ident+b'\n'
    return b'object '+tree+b'\ntype tree\ntag lab\ntagger '+ident+b'\n'


def extract(obj,fmt,kind):
    assert len(obj)<=limit
    if kind=='tag':
        assert obj.count(b'\n-----BEGIN ')==1
        pos=obj.index(b'\n-----BEGIN ')+1
        assert obj[:pos].startswith(header(fmt,kind)+b'\n')
        return obj[:pos],obj[pos:],0
    headers,body=obj.split(b'\n\n',1)
    lines=headers.split(b'\n')
    field=b'gpgsig ' if fmt=='sha1' else b'gpgsig-sha256 '
    assert len(lines)>3 and lines[3].startswith(field)
    assert all(line.startswith(b' ') for line in lines[4:])
    armor=b'\n'.join([lines[3][len(field):]]+[l[1:] for l in lines[4:]])+b'\n'
    msg=b'\n'.join(lines[:3])+b'\n\n'+body
    return msg,armor,len(obj)-len(msg)


def decode(a,family):
    if len(a)>limit:
        raise OverflowError
    label={'ssh':b'SSH SIGNATURE','openpgp':b'PGP SIGNATURE'}.get(family,b'SIGNED MESSAGE')
    lines=a.split(b'\n')
    assert lines[0]==b'-----BEGIN '+label+b'-----'
    assert lines[-2:]==[b'-----END '+label+b'-----',b'']
    body=lines[1:-2]
    if family=='openpgp':
        assert body.pop(0)==b'' and re.fullmatch(b'=[A-Za-z0-9+/]{4}',body.pop())
    assert all(1<=len(s)<=76 for s in body)
    text=b''.join(body)
    assert text and base64.b64encode(D(text))==text
    return D(text)


def ssh(b,pub,msg):
    def string(d):
        n=num(d[:4])
        assert len(d)>=4+n
        return d[4:4+n],d[4+n:]
    assert b[:10]==b'SSHSIG\0\0\0\1'
    key,t=string(b[10:])
    assert key==D(pub.split()[1])
    ns,t=string(t)
    reserved,t=string(t)
    alg,t=string(t)
    sig,t=string(t)
    assert (ns,reserved,alg,t)==(b'git',b'',b'sha512',b'')
    scheme,s=string(sig)
    raw,end=string(s)
    assert not end and scheme==(b'rsa-sha2-512' if pub.startswith(b'ssh-rsa ') else pub.split()[0])
    pre=b'SSHSIG'+b''.join(len(x).to_bytes(4,'big')+x for x in
                          [ns,reserved,alg,hashlib.sha512(msg).digest()])
    return raw,scheme.decode(),len(key),pre


def pgp(b,msg):
    assert b[0] in (136,137)
    i=2+(b[0]&1)
    assert num(b[1:i])==len(b)-i
    p=b[i:]
    assert p[:2]==b'\4\0' and p[2] in (1,17,19,22)
    n=6+num(p[4:6])
    pre=msg+p[:n]+b'\4\xff'+n.to_bytes(4,'big')
    m=n+2+num(p[n:n+2])
    assert p[m:m+2]==hashlib.new({8:'sha256',9:'sha384',10:'sha512'}[p[3]],pre).digest()[:2]
    raw=p[m+2:]
    rest=raw
    for _ in range(1 if p[2]==1 else 2):
        length=(num(rest[:2])+7)//8
        assert length and len(rest)>=length+2
        rest=rest[length+2:]
    assert not rest
    return raw,'v4/%d/%d'%(p[2],p[3]),pre


# Read only the observed CMS TLV shapes. Bound depth and require exact end positions.
def tlv(b,pos=0,depth=0):
    assert depth<24
    start=pos
    tag,n=b[pos:pos+2]
    pos+=2
    assert tag and tag&31!=31
    indefinite=n==128
    if n>128:
        width=n-128
        assert width<=4
        n=num(b[pos:pos+width])
        pos+=width
    content=pos
    end=pos+n
    children=[]
    if tag&32:
        while (b[pos:pos+2]!=b'\0\0' if indefinite else pos<end):
            item,pos=tlv(b,pos,depth+1)
            children.append(item)
        if indefinite:
            end=pos
            pos+=2
        else:
            assert pos==end
    else:
        assert not indefinite
        pos=end
    assert pos<=len(b)
    return (tag,b[content:end],children,b[start:pos]),pos


def cms(b,msg,cert):
    outer,n=tlv(b)
    assert n==len(b) and outer[2][0][1].hex()=='2a864886f70d010702'
    sd=outer[2][1][2][0][2]
    assert len(sd[2][2])==1 and sd[2][2][0][1].hex()=='2a864886f70d010701'
    if len(sd)==5:
        assert sd[3][1]==cert
    assert sd[-1][0]==49 and len(sd[-1][2])==1
    signer=sd[-1][2][0][2]
    assert signer[-1][0]==4 and len(signer) in (5,6)
    pre=msg
    if len(signer)==6:
        assert signer[3][0]==160
        pre=b'1'+signer[3][3][1:]
        attrs=signer[3][2]
        digests=[a[2][1][2][0][1] for a in attrs if a[2][0][1].hex()=='2a864886f70d010904']
        assert digests==[hashlib.new({32:'sha256',48:'sha384',64:'sha512'}[len(digests[0])],msg).digest()]
    return signer[-1][1],signer[-2][2][0][1].hex(),pre


def verify(row,msg,a,wire,pub,sig):
    fam=row['family']
    logs={}
    def check(label,cmd,data=b'',expected=True):
        p=subprocess.run(cmd.split(),input=data,capture_output=True,timeout=15)
        logs[label]=dict(rc=p.returncode,out=B(p.stdout),err=B(p.stderr),cmd=cmd)
        assert p.returncode>=0
        if expected is not None:
            assert (p.returncode==0)==expected,(label,cmd,p.stderr[:500])
        return p.stdout
    Path('public').write_bytes(pub)
    Path('data').write_bytes(msg)
    Path('bad').write_bytes(msg+b'!')
    Path('armor').write_bytes(a)
    assert wire.count(sig)==1
    broken=wire.replace(sig,sig[:-1]+bytes([sig[-1]^1]))
    Path('wire').write_bytes(wire)
    Path('broken').write_bytes(broken)
    Path('trim').write_bytes(a[:-1])
    if row['alg'].startswith('ML-DSA-'):
        nodecms.build()
        Path('cert').write_bytes(pub)
        cmd=' '.join(nodecms.CMD)
        check('valid',cmd,msg)
        check('payload',cmd,msg+b'!',False)
        Path('wire').write_bytes(broken)
        check('signature',cmd,msg,False)
        Path('wire').write_bytes(wire)
        cert,n=tlv(pub)
        assert n==len(pub)
        spki=cert[2][0][2][6]
        assert spki[0]==48 and len(spki[2][0][2])==1
        assert spki[2][0][2][0][1].hex()=='6086480165030403'+{'ML-DSA-44':'11','ML-DSA-65':'12','ML-DSA-87':'13'}[row['alg']]
        return logs,len(spki[3])
    if fam=='ssh':
        Path('allowed').write_bytes(b'lab '+pub)
        bad64=base64.b64encode(broken)
        Path('wrong').write_bytes(a.splitlines()[0]+b'\n'+b'\n'.join(
            bad64[i:i+70] for i in range(0,len(bad64),70))+b'\n'+a.splitlines()[-1]+b'\n')
        cmd='ssh-keygen -Y verify -f allowed -I lab -n git -s armor'
        check('valid',cmd,msg)
        check('payload',cmd,msg+b'!',False)
        check('signature',cmd.replace('armor','wrong'),msg,False)
        check('principal',cmd.replace(' lab ',' other '),msg,False)
        check('namespace',cmd.replace(' git ',' other '),msg,False)
        check('untrusted-math','ssh-keygen -Y check-novalidate -n git -s armor',msg)
        check('no-lf',cmd.replace('armor','trim'),msg,None)
    elif fam=='openpgp':
        cmd='gpg --batch --no-options --no-autostart --no-auto-key-retrieve --status-fd 1 --no-default-keyring --keyring ./public --verify armor data'
        assert b'VALIDSIG' in check('valid',cmd)
        check('payload',cmd.replace(' data',' bad'),expected=False)
        check('signature',cmd.replace('armor','broken'),expected=False)
        assert b'NO_PUBKEY' in check('missing',cmd.replace('./public','./missing'),expected=False)
        check('no-lf',cmd.replace('armor','trim'),expected=None)
        Path('alternate').write_bytes(a.replace(b'PGP SIGNATURE',b'PGP MESSAGE'))
        check('message-label',cmd.replace('armor','alternate'))
        Path('double').write_bytes(wire*2)
        check('two-packets',cmd.replace('armor','double'))
        check('packets','gpg --batch --no-autostart --list-packets wire')
    else:
        pem=check('certificate','openssl x509 -inform DER -in public')
        Path('leaf').write_bytes(pem)
        spki=check('key','openssl x509 -in leaf -pubkey -noout')
        check('expired','openssl verify -attime 4102444800 -CAfile leaf leaf',expected=False)
        cmd='openssl cms -verify -binary -inform DER -in wire -content data -certfile leaf -noverify'
        assert check('valid',cmd)==msg
        check('payload',cmd.replace(' data',' bad'),expected=False)
        check('signature',cmd.replace(' wire',' broken'),expected=False)
        # Pin the path check inside the disposable certificate lifetime.
        start=check('not-before','openssl x509 -in leaf -startdate -noout')
        t=datetime.datetime.strptime(start.decode().strip(),'notBefore=%b %d %H:%M:%S %Y GMT')
        at=int(t.replace(tzinfo=datetime.timezone.utc).timestamp())+1
        check('trusted',cmd.replace('-noverify',f'-CAfile leaf -attime {at}'))
        if fam=='x509':
            check('missing',cmd.replace('-certfile leaf','-nointern'),expected=False)
        return logs,len(D(b''.join(spki.splitlines()[1:-1])))
    return logs,None


def audit(row):
    fmt,kind,fam=row['fmt'],row['kind'],row['family']
    obj=D(row['object'])
    assert obj==D(row['packed']) and framed(fmt,kind,obj)==row['oid']
    msg,a,folded=extract(obj,fmt,kind)
    assert msg==D(row['payload'])==header(fmt,kind)+b'\nLab\n\nsecond line\n'
    assert a==D(row['armor'])
    wire=decode(a,fam)
    pub=D(row['public'])
    if fam=='ssh':
        sig,scheme,key,pre=ssh(wire,pub,msg)
    elif fam=='openpgp':
        sig,scheme,pre=pgp(wire,msg)
        key=len(pub)
    else:
        sig,scheme,pre=cms(wire,msg,pub)
        key=None
    status=D(row['logs'][-1]['err'])
    if fam=='cms' and row['alg'] in ('rsa:2048','p384'):
        assert b'VALIDSIG' in status and b'TRUST_UNDEFINED' in status
    if fam=='x509':
        assert b'VALIDSIG' in status and b'TRUST_FULLY' in status
    if fam=='cms':
        assert (pre!=msg)==row['attrs']
        assert D(row['logs'][-3 if row['alg'].startswith('ML-') else -2]['out'])==wire
    if fam=='openpgp':
        assert b'VALIDSIG' in status
    assert row['logs'][-1]['rc']==(1 if fam=='cms' else 0)
    if kind=='commit':
        native=b'gpgsig ' if fmt=='sha1' else b'gpgsig-sha256 '
        other=b'gpgsig-sha256 ' if fmt=='sha1' else b'gpgsig '
        for bad in (obj.replace(native,other),obj.replace(native,other+b'x\n'+native)):
            try:
                extract(bad,fmt,kind)
            except AssertionError:
                continue
            raise ValueError('alternate field accepted')
    for bad in [a[:-1],a[:-10],a+b'junk',a+a,a.replace(b'\n',b'\r\n')]:
        try:
            decode(bad,fam)
        except (AssertionError,ValueError):
            continue
        raise ValueError('bad armor accepted')
    with tempfile.TemporaryDirectory(dir='/tmp') as home:
        os.chdir(home)
        os.environ.update(HOME=home,GNUPGHOME=home,TMPDIR=home)
        logs,spki=verify(row,msg,a,wire,pub,sig)
        os.chdir('/tmp')
    return dict(oid=row['oid'],scheme=scheme,raw=len(sig),public=key or spki,
                certificate=0 if key else len(pub),envelope=len(wire),armor=len(a),
                folded=folded,maxline=max(map(len,a.splitlines())),size=len(obj),
                provider_input=B(pre),signature=B(sig),checks=logs)


def main():
    assert __debug__
    os.environ.clear()
    os.environ.update(PATH='/usr/bin:/bin',LC_ALL='C',TZ='UTC')
    result={}
    for p in sorted((ROOT/'evidence').glob('*.json')):
        data=json.loads(p.read_bytes())
        for name,(path,digest) in data['tools'].items():
            actual=Path(shutil.which(name)).resolve()
            assert str(actual)==path and H(actual.read_bytes())==digest, name
        result[p.name]=dict(digest=H(p.read_bytes()),rows=[],grammar={})
        for fmt,rows in data['grammar'].items():
            result[p.name]['grammar'][fmt]=grammar(fmt,rows)
        for row in data['rows']:
            result[p.name]['rows'].append(audit(row))
        print(p.name,len(data['rows']))
    assert sum(len(group['rows']) for group in result.values())==80
    assert all(len(rows)==251 for rows in result['grammar.json']['grammar'].values())
    assert set(result['grammar.json']['grammar'])=={'sha1','sha256'}
    print('Public replay complete')
    if '--save' in sys.argv:
        (ROOT/'replay.json').write_text(json.dumps(result,indent=1)+'\n')
    else:
        saved=json.loads((ROOT/'replay.json').read_bytes())
        for collection in [saved,result]:
            for group in collection.values():
                for row in group['rows']:
                    for check in row['checks'].values():
                        # Temporary paths, process identifiers and times may differ.
                        del check['out'],check['err']
        assert saved==result
        print('Recorded commitments, measurements and check statuses agree')


if __name__=='__main__':
    main()
