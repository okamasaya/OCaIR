"""F-014. Experimental rail status ROI. Coordinates are local to the cell."""
import numpy as np
from PIL import Image

from .background import yellow_mask


def left_edge(cell):
    """Keep the full cell if the yellow cluster lacks the expected geometry."""
    mask = yellow_mask(cell)
    ys, xs = np.nonzero(mask)
    w, h = cell.size
    if h < 12 or w < 2 * h or len(xs) < 0.05 * h * h:
        return 0
    span = xs.max() - xs.min() + 1
    height = ys.max() - ys.min() + 1
    if not (0.35*h <= span <= 0.8*h and 0.35*h <= height <= 0.85*h
            and xs.max() < w * 0.3 and xs.min() > 0):
        return 0
    return int(xs.max()) + 1 + max(1, round(h / 25))


def trial(cell, percent=100, inset=0, right=0):
    """Compare a fixed 19px cut to a marker-relative cut on simulated inputs."""
    w, h = cell.size
    if percent <= 0 or min(inset, right) < 0 or right >= w:
        raise ValueError('invalid scale or margins')
    rgb = cell.convert('RGB')
    if inset or right:
        padded = Image.new('RGB', (w + inset - right, h), rgb.getpixel((0, 0)))
        padded.paste(rgb, (inset, 0))
        rgb = padded
    size = tuple(round(x * percent / 100) for x in rgb.size)
    if min(size) < 1:
        raise ValueError('empty scaled cell')
    scaled = rgb.resize(size, Image.Resampling.LANCZOS)
    edge = left_edge(scaled)
    fixed = 19 if scaled.width > 19 and yellow_mask(scaled).mean() >= 0.005 else 0
    return tuple(scaled.crop((x, 0, *scaled.size)) for x in (fixed, edge))


def evaluate(rows, tessdata, **options):
    """Score verified non-normal cells and check normal cells for unintended cuts."""
    from collections import Counter
    from .regions import batch

    cases = Counter()
    normal = cuts = 0
    for cell, truth in rows:
        if not truth or truth in ('見切れ', '判読不可'):
            continue
        if truth == '平常運転':
            normal += 1
            expected = round((cell.width + options.get('inset', 0) - options.get('right', 0))
                             * options.get('percent', 100) / 100)
            cuts += trial(cell, **options)[1].width != expected
        else:
            cases[truth, cell.size, cell.convert('RGB').tobytes()] += 1
    pairs = [trial(Image.frombytes('RGB', size, pixels), **options)
             for _, size, pixels in cases]
    result = dict(normal=normal, normal_cuts=cuts, total=sum(cases.values()))
    for i, name in enumerate(('fixed', 'adaptive')):
        answers = []
        for start in range(0, len(pairs), 32):
            answers.extend(batch([p[i] for p in pairs[start:start+32]], tessdata, 7))
        result[name] = sum(n for ((truth, _, _), n), answer in
                           zip(cases.items(), answers, strict=True) if truth == answer)
    return result
