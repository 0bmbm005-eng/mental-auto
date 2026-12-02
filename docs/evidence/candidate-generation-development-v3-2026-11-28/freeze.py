import hashlib,json,sys
from pathlib import Path
from importlib.metadata import version
import janome
ROOT=Path(__file__).resolve().parent
names=["baseline.py","control.py","generate.py","RULES.txt","inputs.json","expected.PRIVATE.json","freeze.py"]
package=Path(janome.__file__).parent
dependency={str(p.relative_to(package)):hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(package.rglob("*")) if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc"}
record={"python":sys.version,"executable":sys.executable,"janomeVersion":version("Janome"),
    "janomeRoot":str(package),"janomeFiles":dependency,
    "files":{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}
(ROOT/"pre-run-freeze.json").write_text(json.dumps(record,indent=2)+"\n")
print("Frozen",len(names),"experiment files and",len(dependency),"Janome files")
