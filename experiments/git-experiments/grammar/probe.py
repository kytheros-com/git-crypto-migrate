"""Bounded OC-020 observations only. No signing, verification or checkout."""
import argparse
import json
from pathlib import Path
import platform
import re
import sys
import tempfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import object_nonconformance as infra

GIT = Path('/usr/bin/git')
IDENT = b'Example <a@b> 1700000000 +0000'
MARKERS = ('PGP SIGNATURE', 'PGP MESSAGE', 'SSH SIGNATURE', 'SIGNED MESSAGE')


def armor(label):
    return f'-----BEGIN {label}-----\nAA==\n-----END {label}-----\n'.encode()


def fixtures(fmt):
    deps = {}
    rows = {}

    def dep(t, b):
        obj = infra.native(fmt, t, b)
        deps[obj['oid']] = obj
        return obj['oid'].encode()

    def case(name, t, b, base=None):
        infra.require(name not in rows and len(b) < 2048, name)
        if base:
            infra.require(rows[base]['payload_hex'] != b.hex(), 'no-op ' + name)
        rows[name] = dict(infra.native(fmt, t, b), base=base)

    tree = b'tree ' + dep('tree', b'') + b'\n'
    auth = b'author ' + IDENT + b'\n'
    comm = b'committer ' + IDENT + b'\n'
    tagger = b'tagger ' + IDENT + b'\n'
    headers = tree + auth + comm
    p, q = [dep('commit', headers+b'\n'+m+b'\n') for m in (b'P', b'Q')]
    blob = bytes.fromhex(dep('blob', b'X\n').decode())
    tag = b'object '+p+b'\ntype commit\ntag release\n'
    body = b'\nsubject\n'
    case('commit', 'commit', headers+body)
    case('tag', 'tag', tag+tagger+body)
    variants = {
        'no-name': b' <a@b>', 'no-mail': b'Example <>', 'both-empty': b' <>',
        'leading': b' Example <a@b>', 'double': b'Example  <a@b>',
        'tab-before': b'Example\t<a@b>', 'tab-in': b'A\tB <a@b>',
        'space-mail': b'Example <a b>', 'raw': b'Ex\xff <host!u>',
        'extra-gt': b'Example <a@b>>', 'missing-sp': b'Example<a@b>',
        'nul': b'Ex\0ample <a@b>', 'cr': b'Ex\rample <a@b>',
    }
    ids = {k: v+b' 1700000000 +0000' for k,v in variants.items()}
    for key, ts in [('zero','0'), ('pad','01'), ('plus','+1'), ('negative','-1'),
                    ('max','9223372036854775807'), ('overflow','9223372036854775808'),
                    ('wide','18446744073709551616'), ('post2038','2147483648')]:
        ids[key] = b'Example <a@b> '+ts.encode()+b' +0000'
    for zone in ['-0000', '+2359', '+2400', '-0060', '+9999', '+010', '+01:00']:
        ids[zone] = IDENT[:-5]+zone.encode()
    ids.update(extra_date_space=IDENT.replace(b'> ', b'>  '),
               no_date=IDENT.split(b'>')[0]+b'>', extra_tail=IDENT+b' ')
    for k, ident in ids.items():
        for role in ('author','committer','tagger'):
            base = 'tag' if role == 'tagger' else 'commit'
            raw = bytes.fromhex(rows[base]['payload_hex'])
            field = role.encode()+b' '
            case(role+'.'+k, base, raw.replace(field+IDENT, field+ident), base)

    for name, h in [('reversed', tree+comm+auth), ('after-author', tree+auth+b'encoding UTF-8\n'+comm),
                    ('continued', headers+b' extra\n'),
                    ('crlf', headers.replace(b'\n',b'\r\n')), ('extension', headers+b'x-extra ok\n')]:
        case('header.'+name, 'commit', h+body, 'commit')
    case('header.empty', 'commit', headers+b'\n', 'commit')
    case('header.eof', 'commit', headers, 'header.empty')
    for name, enc in [('utf','UTF-8'), ('latin','ISO-8859-1'), ('fake','bogus'),
                      ('space','x y'), ('empty',''), ('stateful','ISO-2022-JP'),
                      ('fold','UTF-8\n x'), ('repeat','UTF-8\nencoding UTF-8')]:
        case('encoding.'+name,'commit',headers+b'encoding '+enc.encode()+b'\n'+body,'commit')
    for typ, prefix in [('commit',headers),('tag',tag+tagger)]:
        for name, m in [('nul',b'a\0b'),('opaque',b'\xff\r\nx\ry'),('blank',b'')]:
            case(typ+'.'+name,typ,prefix+b'\n'+m,typ)
    for name, value in [('empty',b''),('slash',b'a/b'),('space',b'a b'),('lock',b'x.lock'),
                        ('dot',b'.x'),('raw',b'\xff'),('at',b'@'),('dash',b'-x')]:
        case('name.'+name,'tag',tag.replace(b'release',value)+tagger+body,'tag')
    case('tag.fold','tag',tag+tagger+b' more\n'+body,'tag')
    case('tag.encoding','tag',tag+tagger+b'encoding UTF-8\n'+body,'tag')
    for name, val in [('file',b'file'),('empty',b''),('dot',b'.'),('up',b'..'),
                      ('git',b'.git'),('case',b'.GiT'),('short',b'git~1'),
                      ('trailing',b'.git. '),('ignorable',b'.g\xe2\x80\x8cit'),
                      ('newline',b'a\nb'),('tab',b'a\tb'),('space',b' a '),
                      ('backslash',b'a\\b'),('slash',b'a/b'),('high',b'\xff')]:
        case('tree.'+name,'tree',b'100644 '+val+b'\0'+blob,None if name=='file' else 'tree.file')
    for name in ['link', '.gitmodules', '.gitattributes', '.gitignore', '.mailmap']:
        case('link.'+name, 'tree', b'120000 '+name.encode()+b'\0'+blob,
             None if name=='link' else 'link.link')
    directory = b'40000 a\0'+bytes.fromhex(tree[5:-1].decode())
    file = b'100644 a.\0'+blob
    case('tree.prefix','tree',file+directory)
    case('tree.unique','tree',b'100644 A\0'+blob+file+directory,'tree.prefix')
    case('tree.reverse','tree',directory+file,'tree.prefix')
    case('tree.nonadjacent','tree',b'100644 a\0'+blob+file+directory,'tree.unique')
    native, other = (b'gpgsig', b'gpgsig-sha256')
    if fmt=='sha256':
        native,other=other,native

    def fold(key, val):
        return key+b' '+val[:-1].replace(b'\n', b'\n ')+b'\n'

    sig = armor('PGP SIGNATURE')
    field = fold(native,sig)
    for label in MARKERS:
        case('suffix.'+label,'tag',tag+tagger+body+armor(label),'tag')
        case('field.'+label,'commit',headers+fold(native,armor(label))+body,'commit')
    for name, suffix in [('multiple',sig+armor('SSH SIGNATURE')), ('tail',sig+b'trailer\n'),
                         ('crlf',sig.replace(b'\n',b'\r\n')),('no-lf',sig[:-1]),
                         ('indent',b' '+sig),('orphan',sig.split(b'\n',1)[1]),
                         ('suffix',sig.replace(b'-----\nAA',b'-----X\nAA')),
                         ('truncated',sig.split(b'AA')[0]),('embedded',b'x'+sig)]:
        case('suffix.'+name,'tag',tag+tagger+body+suffix,'suffix.PGP SIGNATURE')
    for name, value in [('dual',field+fold(other,sig)),('repeated',field*2),
                        ('alternate',fold(other,sig)),('tab',field.replace(b' AA',b'\tAA')),
                        ('empty-line',field.replace(b' AA',b' \n AA')),
                        ('late-encoding',field+b'encoding UTF-8\n')]:
        case('field.'+name,'commit',headers+value+body,'field.PGP SIGNATURE')
    case('field.ordered','commit',headers+b'encoding UTF-8\n'+field+body,'field.PGP SIGNATURE')
    rows['field.late-encoding']['base']='field.ordered'
    rows['encoding.repeat']['base']='encoding.utf'
    rows['encoding.fold']['base']='encoding.utf'
    case('tag.alternate','tag',tag+tagger+fold(other,sig)+body,'tag')
    merge = tree+b'parent '+p+b'\nparent '+q+b'\n'+auth+comm
    case('merge','commit',merge+body)
    for name,target,end in [('parent',p,sig),('second',q,sig),('unsigned',p,b''),
                            ('unrelated',dep('commit',headers+b'\nR\n'),sig)]:
        embed = tag.replace(p,target)+tagger+body+end
        case('merge.'+name,'commit',merge+fold(b'mergetag',embed)+body,'merge.parent' if name in ('unrelated','second') else 'merge')
    return deps,rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    out=parser.parse_args().output
    infra.ENV.update(GIT_AUTHOR_DATE='@1700000000 +0000', GIT_COMMITTER_DATE='@1700000000 +0000')
    meta=dict(host=platform.freedesktop_os_release()['PRETTY_NAME'],machine=platform.machine(),
              python=platform.python_version(),git_sha512=infra.file_digest(GIT),
              helper_sha512=infra.file_digest(Path(infra.__file__)),
              probe_sha512=infra.file_digest(Path(__file__)),formats={})
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for fmt in ('sha1','sha256'):
            deps,rows=fixtures(fmt)
            repo=root/fmt
            repo.mkdir()
            run=dict(deps=deps,cases=rows,env=infra.ENV)
            meta['formats'][fmt]=run

            def call(obj,key,*args,data=b''):
                obj[key]={}
                return infra.invoke(obj[key],GIT,repo,list(args),data)

            def write(obj):
                payload=bytes.fromhex(obj['payload_hex'])
                kind=obj['kind']
                status,b,e=call(obj,'write','hash-object','--literally','-w','-t',kind,'--stdin',data=payload)
                infra.require((status,b,e)==(0,obj['oid'].encode()+b'\n',b''),'literal write')

            for key,args in [('version',['version','--build-options']),
                             ('init',['init','--quiet','--bare','--template=','--object-format='+fmt]),
                             ('format',['rev-parse','--show-object-format'])]:
                code,b,e=call(run,key,*args)
                infra.require(code==0 and not e and (key!='format' or b==fmt.encode()+b'\n'),key)
            for dep in deps.values():
                write(dep)
            run['generators'] = {}
            for variant, user, email, encoding in [
                    ('plain', 'Example', 'a@b', 'UTF-8'), ('no-mail', 'Example', '', 'UTF-8'),
                    ('no-name', '', 'a@b', 'UTF-8'), ('latin', 'Example', 'a@b', 'ISO-8859-1')]:
                gen = run['generators'][variant] = {}
                args = ['-c', 'user.name='+user, '-c', 'user.email='+email, '-c',
                        'i18n.commitEncoding='+encoding, 'commit-tree', next(iter(deps))]
                code, b, e = call(gen, 'generate', *args, data=b'generated\n')
                if code == 0:
                    oid = b.strip().decode()
                    infra.require(re.fullmatch('[a-f0-9]{%d}' % infra.WIDTH[fmt], oid), variant)
                    code, b, e = call(gen, 'payload', 'cat-file', 'commit', oid)
                    infra.require(code == 0 and not e, variant)
                    (repo/'objects'/oid[:2]/oid[2:]).unlink()
            ref=repo/'refs/tags/probe'
            for name,obj in rows.items():
                oid=obj['oid']
                payload=bytes.fromhex(obj['payload_hex'])
                path=repo/'objects'/oid[:2]/oid[2:]
                infra.require(not path.exists(),name)
                write(obj)
                frame=f"{obj['kind']} {len(payload)}".encode()+b'\0'+payload
                infra.require(zlib.decompress(path.read_bytes())==frame,name)
                code,b,e=call(obj,'read','cat-file','--batch',data=oid.encode()+b'\n')
                infra.require((code,b,e)==(0,oid.encode()+b' '+frame.replace(b'\0',b'\n',1)+b'\n',b''),name)
                call(obj,'ordinary','hash-object','-t',obj['kind'],'--stdin',data=payload)
                call(obj,'strict','fsck','--strict','--no-dangling','--no-reflogs','--no-progress',oid)
                if obj['kind']=='tag':
                    call(obj,'mktag','mktag',data=payload)
                    ref.write_text(oid+'\n')
                    call(obj,'view','for-each-ref','--format=%(contents:signature)','refs/tags/probe')
                    ref.unlink()
                path.unlink()
    with out.open('x') as stream:
        json.dump(meta,stream,indent=1)
        stream.write('\n')


if __name__=='__main__':
    main()
