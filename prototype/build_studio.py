from pathlib import Path
shared = Path("digits.js").read_text().split("function templates(")[0]
Path("studio.html").write_text(Path("studio.in.html").read_text().replace("/*GLYPHS*/",shared))
# The public page shares the prototype, with a link back to the site.
page = Path("studio.html").read_text()
Path("../studio.html").write_text(page.replace("<h1>", '<a href="./" style="color:inherit">← OCaIR ホーム</a><h1>', 1))
