"""Compile the test adapter locally. The host supplies all crypto symbols."""
from pathlib import Path
import subprocess


def build():
    src=Path(__file__).resolve().with_name('provider.c')
    subprocess.run(['gcc','-O2','-Wall','-Werror','-fPIC','-shared',src,'-o','lab.node'],check=True)


CMD=['node','-e',"require('./lab.node')"]
