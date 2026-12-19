"""Synthetic bare repositories only. No input keys, configuration or agent."""
import argparse
import nodecms
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

B = lambda b: base64.b64encode(b).decode()
IDENT = b'Lab <lab@example.invalid> 1700000000 +0000'
LIMIT = 262144


def run(*args, data=b'', record=None, ok=True, env=None):
    p = subprocess.run(list(map(str, args)), input=data, capture_output=True,
                       env=env, timeout=60)
    if max(len(p.stdout), len(p.stderr)) > LIMIT:
        raise OverflowError(args[0])
    if record is not None:
        record.append(dict(argv=list(map(str, args)), stdin=B(data), rc=p.returncode,
                           out=B(p.stdout), err=B(p.stderr)))
    if ok and p.returncode:
        raise RuntimeError(args, p.stderr[:1000])
    return p.stdout


def git(*args, **opts):
    return run('git', *args, **opts)


def write(kind, data):
    return git('hash-object', '-w', '--literally', '-t', kind, '--stdin', data=data).strip().decode()


def grammar(tree):
    headers = b'tree '+tree.encode()+b'\nauthor '+IDENT+b'\ncommitter '+IDENT+b'\n'
    blob = bytes.fromhex(write('blob', b'file\n'))
    names = {b'.', b'..', b'.git', b'git~1', b'git~2', b'.gitx', b'a\\.Git\\b',
             b'.git. :ads', b'.git :', b'.git\t', b'.gi\xfft', b'.gitignore.',
             b'abc123~9', b'abcdefg~1', b'abc~10', b'a~0', b'a~01', b'a_~1',
             b'~1', b'.gitmodulesx', b'gi7eba~1', b'gi7eba~0', b'gi7eba~9'}
    for s in [b'.gitmodules', b'.gitattributes', b'.gitignore', b'.mailmap']:
        names.update([s, s.upper(), s+b' .', s+b':ads', b'a\\'+s, s[1:7]+b'~1',
                      s[:2]+b'\xef\xbb\xbf'+s[2:]])
    for stem in (b"gi7eba",b"gi250a",b"gi7d29",b"maba30",b"gitmod",b"gitign",b"gitatt",b"mailma"):
        names.update([stem+b"~1",stem+b"~9",stem+b"~0",stem+b"~10",stem[:5]+b"~12",stem.upper()+b"~1.",stem+b"~1:ads"])
    for n in [*range(0x200b,0x2011), *range(0x2029,0x2030), *range(0x2069,0x2071),
              0xfefe,0xfeff,0xff00]:
        names.add(b'.gi'+chr(n).encode()+b't')
    rows = []
    def test(kind, payload):
        oid = write(kind, payload)
        assert git('cat-file', kind, oid) == payload
        logs = []
        git('fsck', '--strict', '--no-dangling', '--no-reflogs', oid, record=logs, ok=False)
        rows.append([kind, B(payload), oid, logs[0]])
    # Use a fresh object directory per fsck so previous bad objects cannot pollute results.
    original = Path('objects').resolve()
    for i,(k,b) in enumerate([('commit',headers+b'\n'*j) for j in range(3)] +
                             [('tree',m+b' '+s+b'\0'+blob) for m in (b'100644',b'120000')
                              for s in sorted(names)]):
        with tempfile.TemporaryDirectory(dir=original.parent) as d:
            os.environ.update(GIT_OBJECT_DIRECTORY=d, GIT_ALTERNATE_OBJECT_DIRECTORIES=str(original))
            test(k,b)
    del os.environ['GIT_OBJECT_DIRECTORY'], os.environ['GIT_ALTERNATE_OBJECT_DIRECTORIES']
    return rows


def prepare(family, alg):
    uid = 'Lab <lab@example.invalid>'
    if family == 'openpgp':
        run('gpg','--batch','--pinentry-mode','loopback','--passphrase','','--quick-gen-key',
            uid,alg,'sign','0')
        key = run('gpg','--with-colons','--list-keys',uid).split(b'fpr:::::::::')[-1].split(b':')[0].decode()
        return key,run('gpg','--export',key)
    if family == 'ssh':
        run('ssh-keygen','-q','-t',alg.split(':')[0],*(['-b',alg.split(':')[1]] if ':' in alg else []),
            '-C','lab','-N','','-f','key')
        pub = Path('key.pub').read_bytes()
        Path('allow').write_bytes(b'lab '+pub)
        return str(Path('key').resolve()),pub
    Path('request').write_text('Key-Type: RSA\nKey-Length: 2048\nKey-Usage: sign\nName-DN: CN=Lab\nSerial: random\n%commit\n')
    run('gpgsm','--batch','--pinentry-mode','loopback','--passphrase-fd','0',
        '--output','cert','--gen-key','request',data=b'\n')
    run('gpgsm','--import','cert')
    key = run('gpgsm','--with-colons','-K').split(b'fpr:::::::::')[1].split(b':')[0].decode()
    Path('trustlist.txt').write_text(key+' S\n')
    run('gpgconf','--reload','gpg-agent')
    return key,Path('cert').read_bytes()


# Transparent signing-only shim. Git passes a file to SSH, stdin to gpg/gpgsm.
SHIM = """#!/usr/bin/python3
import os,sys,subprocess,pathlib
p=pathlib.Path
a=sys.argv[1:]
ssh=os.environ['LAB_TOOL']=='ssh-keygen'
d=p(a[-1]).read_bytes() if ssh else sys.stdin.buffer.read()
p('input').write_bytes(d)
r=subprocess.run([os.environ['LAB_TOOL'],*a],input=b'' if ssh else d,stdout=subprocess.PIPE)
if not r.returncode:
    p('armor').write_bytes(p(a[-1]+'.sig').read_bytes() if ssh else r.stdout)
sys.stdout.buffer.write(r.stdout)
sys.exit(r.returncode)
"""


def native(fmt,fam,alg,key,pub,tree):
    program = {'openpgp':'gpg','x509':'gpgsm','ssh':'ssh-keygen'}[fam]
    os.environ['LAB_TOOL'] = program
    Path('capture').write_text(SHIM)
    Path('capture').chmod(0o700)
    config = ['-c','gpg.format='+fam,'-c','user.signingkey='+key,
              '-c','gpg.ssh.allowedSignersFile='+str(Path('allow').resolve())]
    sign = [*config,'-c','gpg.'+fam+'.program='+str(Path('capture').resolve())]
    for kind in ('commit','tag'):
        logs = []
        msg = b'Lab\n\nsecond line\n'
        if kind == 'commit':
            oid = git(*sign,'commit-tree','-S',tree,data=msg,record=logs).strip().decode()
        else:
            git(*sign,'tag','-s','--cleanup=verbatim','-F','-','lab',tree,data=msg,record=logs)
            oid = git('rev-parse','refs/tags/lab').strip().decode()
        payload = Path('input').read_bytes()
        armor = Path('armor').read_bytes()
        obj = git('cat-file',kind,oid)
        git(*config,'verify-'+kind,'--raw',oid,record=logs,ok=False)
        yield dict(fmt=fmt, family=fam, alg=alg, kind=kind, oid=oid, public=B(pub),
                   payload=B(payload), armor=B(armor), object=B(obj), logs=logs)


def cms(fmt,alg,tree):
    pq = alg.startswith('ML-DSA-')
    if pq:
        nodecms.build()
    else:
        keyargs=['-newkey',alg,'-keyout','secret']
        if alg=='dsa2048':
            run('openssl','genpkey','-genparam','-algorithm','DSA','-pkeyopt',
                'dsa_paramgen_bits:2048','-out','params')
            keyargs=['-newkey','dsa:params','-keyout','secret']
        if alg=='p384':
            keyargs=['-newkey','ec','-pkeyopt','ec_paramgen_curve:P-384','-keyout','secret']
        run('openssl','req','-new','-x509','-nodes',*keyargs,'-subj','/CN=Lab',
            '-out','leaf','-days','30')
        pub = run('openssl','x509','-in','leaf','-outform','DER')
    for kind in ('commit','tag'):
        head = ((b'tree '+tree.encode()+b'\nauthor '+IDENT+b'\ncommitter ') if kind=='commit'
                else (b'object '+tree.encode()+b'\ntype tree\ntag lab\ntagger '))+IDENT+b'\n'
        data = head+b'\nLab\n\nsecond line\n'
        logs = []
        for attrs in (False,True):
            if pq:
                env=dict(os.environ,LAB_GENERATE=alg)
                if not attrs:
                    env['LAB_NOATTR']='1'
                der=run(*nodecms.CMD,data=data,env=env,record=logs,ok=attrs)
                if not attrs:
                    assert logs[-1]['rc']==1 and not der
                    continue
                pub=Path('cert').read_bytes()
            else:
                logs=[]
                der = run('openssl','cms','-sign','-binary','-outform','DER','-signer','leaf',
                      '-inkey','secret',*([] if attrs else ['-noattr']),data=data,record=logs)
            body = base64.b64encode(der)
            armor = b'-----BEGIN SIGNED MESSAGE-----\n'+b''.join(
                body[i:i+64]+b'\n' for i in range(0,len(body),64))+b'-----END SIGNED MESSAGE-----\n'
            name = b'gpgsig ' if fmt=='sha1' else b'gpgsig-sha256 '
            obj = (head+name+b'\n '.join(armor.splitlines())+b'\n'+data[len(head):]
                   if kind=='commit' else data+armor)
            oid = write(kind,obj)
            if pq:
                run('gpgsm','--batch','--no-autostart','--import','cert',record=logs,ok=False)
            git('verify-'+kind,'--raw',oid,record=logs,ok=False)
            yield dict(fmt=fmt,family='cms',alg=alg,kind=kind,attrs=attrs,oid=oid,public=B(pub),
                       payload=B(data),armor=B(armor),object=B(obj),logs=logs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--family',choices=['ssh','openpgp','x509','cms','grammar'],required=True)
    parser.add_argument('alg',nargs='*')
    parser.add_argument('--bin',type=Path,default=Path('/usr/bin'))
    a = parser.parse_args()
    dest = a.output.absolute()
    os.umask(0o077)
    os.environ.clear()
    os.environ.update(PATH=str(a.bin.resolve())+':/usr/bin:/bin',LC_ALL='C',TZ='UTC',
                      GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_TERMINAL_PROMPT='0',
                      GIT_AUTHOR_NAME='Lab',GIT_COMMITTER_NAME='Lab',
                      GIT_AUTHOR_EMAIL='lab@example.invalid',GIT_COMMITTER_EMAIL='lab@example.invalid',
                      GIT_AUTHOR_DATE='1700000000 +0000',GIT_COMMITTER_DATE='1700000000 +0000')
    result = dict(rows=[],grammar={},host=platform.uname()._asdict(),tools={},versions=[])
    del result['host']['node']
    for tool in 'git ssh ssh-keygen gpg gpgsm gpgconf gpg-agent openssl python3'.split():
        p = Path(shutil.which(tool)).resolve()
        result['tools'][tool]=[str(p),hashlib.sha256(p.read_bytes()).hexdigest()]
    if any(i.startswith('ML-DSA-') for i in a.alg):
        for tool in ('node','gcc'):
            p=Path(shutil.which(tool)).resolve()
            result['tools'][tool]=[str(p),hashlib.sha256(p.read_bytes()).hexdigest()]
        result['node']=run('node','-v').decode()
    for alg in a.alg or ['none']:
        for fmt in ['sha1','sha256']:
            with tempfile.TemporaryDirectory(dir='/tmp') as home:
                os.chdir(home)
                os.environ.update(HOME=home,GNUPGHOME=home,TMPDIR=home,XDG_CONFIG_HOME=home)
                try:
                    if not result['versions']:
                        for cmd in ['git version','ssh -V','ssh -Q sig','gpg --version',
                                    'gpgsm --version','openssl version -a','openssl list -signature-algorithms',
                                    'ldd /usr/bin/gpgsm']:
                            run(*cmd.split(),record=result['versions'])
                    git('init','--bare','--template=','--object-format='+fmt,'.')
                    tree = write('tree',b'')
                    if a.family=='grammar':
                        result['grammar'][fmt]=grammar(tree)
                        continue
                    if a.family=='cms':
                        rows=list(cms(fmt,alg,tree))
                    else:
                        key,pub=prepare(a.family,alg)
                        rows=list(native(fmt,a.family,alg,key,pub,tree))
                    pack='objects/pack/pack'
                    git('pack-objects',pack,data=''.join(i['oid']+'\n' for i in rows).encode())
                    git('prune-packed')
                    for i in rows:
                        oid=i['oid']
                        assert not Path('objects',oid[:2],oid[2:]).exists()
                        i['packed']=B(git('cat-file',i['kind'],oid))
                    result['rows'].extend(rows)
                finally:
                    run('gpgconf','--kill','all',ok=False)
                    os.chdir('/tmp')
    with dest.open('x') as f:
        json.dump(result,f,indent=1)
        f.write('\n')


if __name__=='__main__':
    main()
