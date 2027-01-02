"""F-013. Compare status cell views without changing source pixels."""
import io
import subprocess

import numpy as np
from PIL import Image

from .background import background, has_yellow


def views(cell):
    yellow = has_yellow(cell)
    rgb = cell.convert('RGB')
    left = 19 if yellow and rgb.width == 115 else 0
    for remove in (False, True):
        start = left if remove else 0
        region = rgb.crop((start, 0, rgb.width, rgb.height))
        yield (remove, False), region
        delta = np.abs(np.asarray(region) - background(region))
        cols = np.flatnonzero((delta.max(axis=2) > 60).sum(axis=0) >= 2)
        end = min(region.width, int(cols[-1]) + 4) if cols.size else region.width
        yield (remove, True), region.crop((0, 0, end, region.height))


def batch(images, tessdata, psm, *, zoom=4, language='jpn'):
    """Run a small in-memory TIFF batch, requiring one output per input."""
    pages = [im.resize((im.width * zoom, im.height * zoom), Image.Resampling.LANCZOS)
             for im in images]
    if not pages:
        return []
    buf = io.BytesIO()
    pages[0].save(buf, 'TIFF', save_all=True, append_images=pages[1:])
    data = subprocess.check_output(
        ['tesseract', 'stdin', 'stdout', '--tessdata-dir', str(tessdata),
         '-l', language, '--psm', str(psm)], input=buf.getvalue(), timeout=120)
    texts = data.decode().split('\f')
    if len(texts) != len(images):
        raise ValueError('OCR page count mismatch')
    return [''.join(t.split()) for t in texts]


def compare(rows, tessdata, chunk=32):
    """Yield (mode, remove icon, trim right, total by truth, hits by truth)."""
    from collections import Counter

    if not 1 <= chunk <= 256:
        raise ValueError('invalid batch size')
    cells = Counter((truth, image.size, image.convert('RGB').tobytes())
                    for image, truth in rows if truth and truth not in ('見切れ', '判読不可'))
    totals = Counter()
    variants = []
    for (truth, size, pixels), count in cells.items():
        totals[truth] += count
        variants.append(dict(views(Image.frombytes('RGB', size, pixels))))
    if not variants:
        return
    for mode in (13, 7):
        for key in variants[0]:
            hits = Counter()
            answers = []
            for i in range(0, len(variants), chunk):
                answers.extend(batch([v[key] for v in variants[i:i + chunk]], tessdata, mode))
            for ((truth, _, _), count), text in zip(cells.items(), answers, strict=True):
                if truth == text:
                    hits[truth] += count
            yield mode, *key, dict(totals), dict(hits)
