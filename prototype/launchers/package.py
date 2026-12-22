"""Package the existing offline page with a platform launcher."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

here = Path(__file__).resolve().parent
root = here.parent
for platform, launcher in [('macOS','OCaIR.command'),('Linux','ocair.sh')]:
    name = 'OCaIR-' + platform + '-0.4'
    with ZipFile(root / (name + '.zip'), 'w', ZIP_DEFLATED) as out:
        for src in (root/'OCaIR-PC.html', root/'desktop.md', here/'README.md', here/launcher):
            out.write(src, name + '/' + src.name)
