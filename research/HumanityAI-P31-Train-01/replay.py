"""HumanityAI P31 · Apache-2.0. Opt-in launch of two full training runs on one existing, isolated L4."""
from pathlib import Path
import sys,os,runpy,subprocess
if not __debug__:raise SystemExit("Enable assertions")
if __name__=='__main__':
    if sys.argv[1:]!=['--train-on-l4']:
        raise SystemExit("No work started. Read README.en.md. Training uses compute units. Opt in with --train-on-l4.")
    if sys.platform!="linux" or Path.cwd()!=Path('/content') or Path('/content/drive/MyDrive').is_dir():
        raise SystemExit("Requires isolated Linux /content without mounted Drive.")
    os.umask(0o077)
    here=Path(__file__).resolve().parent
    verify=runpy.run_path(str(here/'verify.py'))
    spec=verify['tree']()
    d=Path('/content')/verify['CASE']
    assert d.resolve()==d and not d.is_symlink() and not d.exists()
    d.mkdir(mode=0o700,exist_ok=False)
    p=d/'programma.py'
    with p.open('xb') as f:f.write(verify['read'](here/p.name))
    for rep in [1,2]:
        assert verify['checksum'](p)==verify['TRAIN']
        subprocess.run([sys.executable,'-IBu',str(p),str(rep),verify['TRAIN']],check=True)
    verify['trained'](d,spec)

