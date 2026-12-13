import sys,os,tempfile,hashlib,zipfile,shutil
from pathlib import Path
if sys.version_info<(3,10):sys.exit("Python 3.10+ required")
os.umask(0o077)
archive=Path(sys.argv[0]).resolve()
if archive.is_dir():
    root=archive/"milker-0.4"
else:
    base=Path.home()/".milker04"
    base.mkdir(exist_ok=True,parents=True)
    root=base/("build-"+hashlib.sha256(archive.read_bytes()).hexdigest()[:16])/"milker-0.4"
    if not root.exists():
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            with zipfile.ZipFile(archive) as z:z.extractall(tmp)
            Path(tmp,"milker-0.4").rename(root) if root.parent.exists() else Path(tmp).rename(root.parent)
for line in (root/"MANIFEST.sha256").read_text().splitlines():
    digest,name=line.split("  ",1)
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:sys.exit("Integrity failure "+name)
os.execv(sys.executable,[sys.executable,"-B",str(root/"cloud.py"),*sys.argv[1:]])
