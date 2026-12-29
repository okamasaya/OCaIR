"""Explore right boundaries in a fixed-height, light-background table."""
import numpy as np
from rounding.local_check import decide
from rounding.right_edge import WIDTH


def divider(row):
    """Return the first narrow vertical valley supported by at least 16 rows."""
    gray = row.astype(float).mean(axis=2)
    edge = np.minimum(gray[:, :-2], gray[:, 2:]) - gray[:, 1:-1]
    candidates = np.flatnonzero((edge >= 20).sum(axis=0) >= 16) + 1
    return next((int(x) for x in candidates if x >= WIDTH), None)


def inspect_cell(row, refs, end=None):
    """end is the exclusive right boundary of the field in source pixels."""
    if row.ndim != 3 or row.shape[0] != 18 or row.shape[2] != 3 or row.dtype != np.uint8:
        raise ValueError('expected 18-row uint8 RGB strip')
    if end is None:
        end = divider(row)
    if end is None or not WIDTH+4 <= end <= row.shape[1]:
        return '?', 'check_boundary'
    guess = decide(row[:,:WIDTH], refs)[1]
    if guess == '?':
        return '?', 'uncertain'
    # Estimate background from the full cell, including the label.
    rgb = row[:,:end].astype(float)
    delta = np.median(rgb, axis=(0,1)) - rgb[:,WIDTH:]
    if (delta.max(axis=2) >= 32).sum() >= 4:
        return '?', 'possible_suffix'
    # Three faint dots on the same scanline, 3 or 4px apart for this font size.
    dark = delta.mean(axis=2) >= 10
    if any((dark[:, :-2*d] & dark[:, d:-d] & dark[:, 2*d:]).any() for d in (3,4)):
        return '?', 'possible_dots'
    return guess, 'accepted'
