"""Compatibility candidate for studio.html, retaining Desktop's 62-glyph limit."""
import numpy as np


def glyphs(rgb, *, full_precision=False):
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
        raise ValueError('expected RGB uint8')
    if min(rgb.shape[:2]) < 3:
        return []
    y = rgb.astype(np.uint16)
    raw = (3*y[:,:,0]+6*y[:,:,1]+y[:,:,2])/10
    mid = (raw.min()+raw.max())/2
    if np.ptp(raw) < 50:
        return []
    # Match JS left-to-right accumulation even for a border at the midpoint.
    border = np.cumsum(raw[[0,-1]])[-1]/(2*rgb.shape[1])
    gray = raw if full_precision else raw.astype(np.uint8)
    mask = gray < mid if border > mid else gray > mid
    edges = np.flatnonzero(np.diff(np.pad(mask.any(0),1)))
    if not 2 <= len(edges) <= 124:
        return []
    result = []
    for l,r in edges.reshape(-1,2):
        t,b = np.flatnonzero(mask[:,l:r].any(1))[[0,-1]]
        w,h = r-l,b-t+1
        if h<10 or l==0 or t==0 or r==mask.shape[1] or b+1==mask.shape[0]:
            return []
        rows = t+((np.arange(32)+.5)*h/32).astype(int)
        cols = l+((np.arange(20)+.5)*w/20).astype(int)
        result.append((mask[np.ix_(rows,cols)].flatten(), float(w/h)))
    return result
