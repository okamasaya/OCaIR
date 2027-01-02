"""In-memory audit for pre-aligned (PIL crop, raw status, verified status) rows."""
import io
import subprocess
from collections import Counter

from PIL import Image

from .background import guard, prepare, rail_flags


def recognize(image, tessdata):
    buf = io.BytesIO()
    image.convert('RGB').resize((image.width * 4, image.height * 4),
                                Image.Resampling.LANCZOS).save(buf, 'PNG')
    out = subprocess.check_output(
        ['tesseract', 'stdin', 'stdout', '--tessdata-dir', str(tessdata),
         '-l', 'jpn', '--psm', '13'], input=buf.getvalue(), timeout=30)
    return ''.join(out.decode().split())


def evaluate(rows, reference, lex, ocr=None):
    counts = {'normal': Counter(), 'other': Counter()}
    for image, raw, truth in rows:
        if not truth or truth in ('見切れ', '判読不可'):
            continue
        group = counts['normal' if truth == '平常運転' else 'other']
        evidence, mono = prepare(image, reference)
        flags = rail_flags(image, evidence)
        review = lex.review(raw, 'status', wide=True)
        group['rows'] += 1
        group['shift'] += flags['background_shift']
        group['flagged'] += any(flags.values())
        group['held'] += 'withheld' in guard(review, flags)
        if ocr:
            group['original'] += ocr(image) == truth
            group['processed'] += ocr(mono) == truth
    return counts
