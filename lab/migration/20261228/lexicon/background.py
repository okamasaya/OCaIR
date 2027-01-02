"""Experimental RGB features for cropped cells. No persistence."""
from dataclasses import dataclass

import numpy as np
from PIL import Image


def background(image):
    if not image.width or not image.height:
        raise ValueError('empty crop')
    return np.median(np.asarray(image.convert('RGB')), axis=(0, 1))


@dataclass(frozen=True)
class Reference:
    center: tuple
    scale: tuple

    @classmethod
    def fit(cls, normal):
        samples = [background(image) for image in normal]
        if len(samples) < 2:
            raise ValueError('need two or more verified normal crops')
        return cls(tuple(np.mean(samples, axis=0)),
                   tuple(np.maximum(np.std(samples, axis=0), 4.0)))


def prepare(image, reference):
    """Return original colour evidence and a separate dark-on-white OCR image."""
    rgb = np.asarray(image.convert('RGB'), dtype=np.float32)
    bg = background(image)
    deviation = float(np.max(np.abs(bg - reference.center) / reference.scale))
    distance = np.max(np.abs(rgb - bg), axis=2)
    contrast = np.clip((distance - 12) * 2, 0, 255)
    return {'rgb': bg.tolist(), 'deviation': deviation}, Image.fromarray(
        (255 - contrast).astype('uint8'))


def yellow_mask(image):
    # A yellow warning icon can be present even on a white row.
    r, g, b = np.asarray(image.convert('RGB'), dtype=np.int16).transpose(2, 0, 1)
    yellow = (r > 180) & (g > 140) & (g - b > 60) & (r > b + 80)
    return yellow


def has_yellow(image):
    return bool(yellow_mask(image).mean() >= 0.005)


def rail_flags(image, evidence):
    return {'background_shift': evidence['deviation'] >= 3,
            'yellow': has_yellow(image)}


def guard(review, flags):
    if review['field'] != 'status' or not any(flags.values()):
        return review
    if (review['raw'].strip() != '平常運転' and
            not any(c['word'] == '平常運転' for c in review['candidates'])):
        return review
    return dict(review, state='hold', accepted=None, candidates=[],
                withheld=review['candidates'], reasons=[k for k, v in flags.items() if v])
