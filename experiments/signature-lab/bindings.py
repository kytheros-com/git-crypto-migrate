"""Additional local bindings for public replay. No configuration or key data."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

os.environ.clear()
os.environ.update(PATH='/usr/bin:/bin',LC_ALL='C',TZ='UTC')
with tempfile.TemporaryDirectory(dir='/tmp') as d:
    os.environ.update(HOME=d,GNUPGHOME=d)
    bindings={}
    for cmd in ('git','ssh','ssh-keygen','gpg','gpgsm','gpg-agent','gpgconf','openssl','node','gcc','python3'):
        p=Path(shutil.which(cmd)).resolve()
        out=subprocess.check_output(['ldd',p],text=True)
        paths=[p]+[Path(v).resolve() for v in re.findall(r'(/[^\s]+) \(0x',out)]
        bindings[cmd]={str(f):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in paths}
    for name in ('openssl','node'):
        path=Path('/usr/include',name)
        bindings[name+'-headers']={str(f):hashlib.sha256(f.read_bytes()).hexdigest()
                                  for f in sorted(path.glob('*.h'))}
    bindings['packages']=subprocess.check_output(
        ['dpkg-query','-W','git','gnupg','gpgsm','libgcrypt20','libksba8','libssl-dev',
         'openssh-client','openssl','nodejs','gcc','python3'],text=True).splitlines()
    print(json.dumps(bindings,indent=1))
