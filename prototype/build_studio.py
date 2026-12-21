from pathlib import Path
shared = Path("digits.js").read_text().split("function templates(")[0]
Path("studio.html").write_text(Path("studio.in.html").read_text().replace("/*GLYPHS*/",shared))
