"""F-015: controlled 75% resampling of verified railway alert cells."""
from PIL import Image

from .scale import left_edge
from .regions import batch


def variants(cell):
    rgb = cell.convert('RGB')
    if rgb.width != 115 or left_edge(rgb) != 19:
        raise ValueError('expected F-014 alert geometry')
    resize = Image.Resampling.LANCZOS
    original = rgb.crop((19, 0, *rgb.size))
    small = rgb.resize((86, round(rgb.height * .75)), resize)
    edge = left_edge(small)
    if not edge:
        raise ValueError('missing marker after resize')
    adaptive = small.crop((edge, 0, *small.size))
    yield 'adaptive', adaptive
    for x in (13, 14, 15, 16):
        yield f'x{x}', small.crop((x, 0, *small.size))
    yield 'crop_first', original.resize((72, small.height), resize)
    yield 'restore', adaptive.resize(original.size, resize)
    yield 'width_only', original.resize((72, original.height), resize)
    yield 'height_only', original.resize((96, small.height), resize)


def measure(cases, tessdata):
    """Each case is (cell, verified text, repetition count)."""
    inputs = [(dict(variants(cell)), truth, n) for cell, truth, n in cases]
    if not inputs:
        return
    for name in inputs[0][0]:
        images = [v[name] for v, _, _ in inputs]
        answers = []
        for i in range(0, len(images), 32):
            answers.extend(batch(images[i:i + 32], tessdata, 7))
        yield name, [(truth, answer, n) for (_, truth, n), answer
                     in zip(inputs, answers, strict=True)]


def retry_views(image):
    """Experimental second passes on empty adaptive outputs only."""
    from PIL import ImageOps

    yield 'block', 6, image
    yield 'raw_line', 13, image
    for width in (2, 4):
        yield f'border{width}', 7, ImageOps.expand(image, width, 'white')
    green = image.getchannel('G')
    for name, channel in [('green', green), ('blue', image.getchannel('B')),
                          ('gray', image.convert('L')),
                          ('binary', green.point(lambda x: 255 if x > 160 else 0)),
                          ('invert', ImageOps.invert(green))]:
        yield name, 7, channel.convert('RGB')


def retry_empty(cases, baseline, tessdata):
    """Pass adaptive results from measure, preserving order and raw OCR."""
    pending = []
    for (cell, truth, n), (label, text, count) in zip(cases, baseline, strict=True):
        if (truth, n) != (label, count):
            raise ValueError('baseline mismatch')
        if not text:
            pending.append((dict(variants(cell))['adaptive'], truth, n))
    if not pending:
        return
    for group in zip(*(retry_views(im) for im, _, _ in pending), strict=True):
        name, mode, _ = group[0]
        answers = []
        for i in range(0, len(group), 32):
            answers.extend(batch([v[2] for v in group[i:i+32]], tessdata, mode))
        yield name, [(truth, answer, n) for (_, truth, n), answer
                     in zip(pending, answers, strict=True)]
    for zoom in (2, 3, 5, 6, 8):
        answers = []
        for i in range(0, len(pending), 32):
            answers.extend(batch([v[0] for v in pending[i:i+32]], tessdata, 7, zoom=zoom))
        yield f'zoom{zoom}', [(truth, answer, n) for (_, truth, n), answer
                              in zip(pending, answers, strict=True)]
