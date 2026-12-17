"""Offline independent checks of the pinned observations. No Git or probe imports."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def check(condition, where):
    if not condition:
        raise ValueError(where)


def unique(pairs):
    check(len(dict(pairs)) == len(pairs), 'duplicate JSON key')
    return dict(pairs)


def sha512(data):
    return hashlib.sha512(data).hexdigest()


def raw(command, channel='stdout'):
    return bytes.fromhex(command[channel + '_hex'])


def inspect(command, status=0, reason='', output=b''):
    for channel in ('stdout', 'stderr'):
        data = raw(command, channel)
        check(len(data) == command[channel + '_length'] <= 16384, channel)
        check(sha512(data) == command[channel + '_sha512'], channel)
    check(command['observed_status'] == status, command['argv'])
    err = raw(command, 'stderr')
    check((reason.encode() in err) if reason else not err, (reason, err))
    if output is not None:
        check(raw(command) == output, command['argv'])


def reason_for(key):
    identities = {
        'tab-before': 'missingSpaceBeforeEmail', 'missing-sp': 'missingSpaceBeforeEmail',
        'extra-gt': 'missingSpaceBeforeDate', 'no_date': 'missingSpaceBeforeDate',
        'nul': 'nulInHeader', 'pad': 'zeroPaddedDate', 'plus': 'badDate',
        'negative': 'badDate', 'overflow': 'badDateOverflow', 'wide': 'badDateOverflow',
        '+010': 'badTimezone', '+01:00': 'badTimezone', 'extra_tail': 'badTimezone',
    }
    group, _, variant = key.partition('.')
    if group in ('author', 'committer', 'tagger'):
        return identities.get(variant, '')
    if group == 'link' and variant.startswith('.'):
        return variant[1:] + 'Symlink'
    if group == 'name' and variant in ('empty', 'lock', 'space', 'dot'):
        return 'badTagName'
    if group == 'tree' and variant in ('git', 'case', 'short', 'trailing', 'ignorable'):
        return 'hasDotgit'
    return {
        'header.reversed': 'missingAuthor', 'header.after-author': 'missingCommitter',
        'header.crlf': 'bogus commit object', 'commit.nul': 'nulInCommit',
        'tree.empty': 'empty filename', 'tree.dot': 'hasDot:', 'tree.up': 'hasDotdot',
        'tree.slash': 'fullPathname', 'tree.reverse': 'treeNotSorted',
        'tree.nonadjacent': 'duplicateEntries',
    }.get(key, '')


def tag_view(key):
    # Independently specified signature slices, including Git's output record LF.
    pgp = b'-----BEGIN PGP SIGNATURE-----\nAA==\n-----END PGP SIGNATURE-----\n'
    ssh = pgp.replace(b'PGP', b'SSH')
    return {
        'suffix.PGP SIGNATURE': pgp, 'suffix.PGP MESSAGE': pgp.replace(b'SIGNATURE', b'MESSAGE'),
        'suffix.SSH SIGNATURE': ssh, 'suffix.multiple': ssh,
        'suffix.SIGNED MESSAGE': pgp.replace(b'PGP SIGNATURE', b'SIGNED MESSAGE'),
        'suffix.crlf': pgp.replace(b'\n', b'\r\n'), 'suffix.no-lf': pgp[:-1],
        'suffix.suffix': pgp.replace(b'\n', b'X\n', 1), 'suffix.tail': pgp + b'trailer\n',
        'suffix.truncated': pgp[:30],
    }.get(key, b'') + b'\n'


def audit(fmt, run):
    digest = {'sha1': hashlib.sha1, 'sha256': hashlib.sha256}[fmt]
    inspect(run['version'], output=None)
    inspect(run['init'])
    inspect(run['format'], output=fmt.encode() + b'\n')
    empty = digest(b'tree 0\0').hexdigest().encode()
    for key, item in run['generators'].items():
        cmd = item['generate']
        if key == 'no-name':
            inspect(cmd, 128, 'empty ident name')
            continue
        ident = b'Example <' + (b'' if key == 'no-mail' else b'a@b') + b'> 1700000000 +0000\n'
        extra = b'encoding ISO-8859-1\n' if key == 'latin' else b''
        body = b'tree ' + empty + b'\nauthor ' + ident + b'committer ' + ident + extra + b'\ngenerated\n'
        inspect(item['payload'], output=body)
        inspect(cmd, output=digest(b'commit %d\0' % len(body) + body).hexdigest().encode() + b'\n')
    check(set(run['generators']) == {'plain', 'no-name', 'no-mail', 'latin'}, fmt)
    cases = run['cases']
    check(len(cases) == 180 and len(run['deps']) == 5, fmt)
    stats = Counter()
    root = b'tree ' + empty + b'\n'
    identity = b'Example <a@b> 1700000000 +0000\n'
    ordinary = root + b'author ' + identity + b'committer ' + identity
    signed = ordinary + b'\nsubject\n'
    native, alternate = (b'gpgsig', b'gpgsig-sha256')
    if fmt == 'sha256':
        native, alternate = alternate, native
    envelopes = {
        x: tag_view('suffix.' + x)[:-1]
        for x in ('PGP SIGNATURE', 'PGP MESSAGE', 'SIGNED MESSAGE', 'SSH SIGNATURE')
    }
    pgp = envelopes['PGP SIGNATURE']
    check(bytes.fromhex(cases['commit']['payload_hex']) == signed, fmt)
    tag = bytes.fromhex(cases['tag']['payload_hex'])
    check(tag.endswith(b'tag release\ntagger ' + identity + b'\nsubject\n'), fmt)
    for label, armor in envelopes.items():
        obj = bytes.fromhex(cases['field.' + label]['payload_hex'])
        start = obj.index(native + b' ')
        end = obj.index(b'\n\n') + 1
        check(obj[:start] + obj[end:] == signed, label)
        check(obj[start+len(native)+1:end].replace(b'\n ', b'\n') == armor, label)
        check(bytes.fromhex(cases['suffix.' + label]['payload_hex']) == tag + armor, label)
    for key, keys in [('dual', [native, alternate]), ('repeated', [native, native]),
                      ('alternate', [alternate])]:
        obj = bytes.fromhex(cases['field.' + key]['payload_hex'])
        spans = b''.join(k + b' ' + b' '.join(pgp.splitlines(True)) for k in keys)
        check(obj == ordinary + spans + b'\nsubject\n', key)
    for name, obj in list(run['deps'].items()) + list(cases.items()):
        payload = bytes.fromhex(obj['payload_hex'])
        head = b'%s %d' % (obj['kind'].encode(), len(payload))
        oid = digest(head + b'\0' + payload).hexdigest()
        check(oid == obj['oid'] and len(payload) == obj['length'], name)
        line = oid.encode() + b'\n'
        inspect(obj['write'], output=line)
        check(raw(obj['write'], 'stdin') == payload, name)
        if name in run['deps']:
            check(name == oid, name)
            continue
        if obj['base']:
            base = cases[obj['base']]
            check(base['payload_hex'] != obj['payload_hex'] and base['kind'] == obj['kind'], name)
            check(not reason_for(obj['base']), name)
        check(raw(obj['read'], 'stdin') == line and raw(obj['ordinary'], 'stdin') == payload, name)
        inspect(obj['read'], output=oid.encode() + b' ' + head + b'\n' + payload + b'\n')
        check(obj['strict']['argv'][-1] == oid and '--strict' in obj['strict']['argv'], name)
        reason = reason_for(name)
        warning = reason in ('badTagName', 'gitattributesSymlink', 'gitignoreSymlink', 'mailmapSymlink')
        inspect(obj['strict'], int(bool(reason) and not warning), reason)
        stats['warn' if warning else 'error' if reason else 'silent'] += 1
        if name == 'header.crlf':
            reason = 'badTreeSha1'
        inspect(obj['ordinary'], 128 if reason else 0, reason, b'' if reason else line)
        if obj['kind'] == 'tag':
            if name in ('tag.fold', 'tag.encoding', 'tag.alternate'):
                reason = 'extraHeaderEntry'
            check(raw(obj['mktag'], 'stdin') == payload, name)
            inspect(obj['mktag'], 128 if reason else 0, reason, b'' if reason else line)
            inspect(obj['view'], output=tag_view(name))
            stats['tag reject' if reason else 'tag pass'] += 1
        if name.startswith('merge.'):
            lines = payload.split(b'\n')
            parents = [x[7:] for x in lines if x.startswith(b'parent ')]
            target, = [x[16:] for x in lines if x.startswith(b'mergetag object ')]
            check(len(set(parents)) == 2 and target.decode() in run['deps'], name)
            check((target not in parents) == (name == 'merge.unrelated'), name)
            if target in parents:
                check(parents.index(target) == int(name == 'merge.second'), name)
    check(stats == Counter({'silent': 118, 'warn': 7, 'error': 55, 'tag pass': 39, 'tag reject': 20}), stats)
    print(fmt, dict(stats))


def main(path):
    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    for kind, source in [('probe', HERE/'probe.py'), ('helper', HERE.parent/'object_nonconformance.py')]:
        check(sha512(source.read_bytes()) == data[kind + '_sha512'], source)
    check(set(data['formats']) == {'sha1', 'sha256'}, 'formats')
    for fmt, run in data['formats'].items():
        audit(fmt, run)
    check(data['formats']['sha1']['cases'].keys() == data['formats']['sha256']['cases'].keys(), 'cases')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
