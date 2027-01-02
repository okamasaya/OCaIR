"""Desktop counterpart of frozen reference.engine.glyphs, with failure context."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Stop:
    reason: str
    value: int = 0
    index: int = 0
    sides: str = ''

    def guidance(self):
        if self.reason == 'contrast':
            return f'明暗差が不足しています（処理時 {self.value}、必要値 50以上）。文字と背景の差が大きい画像を選んでください。'
        if self.reason == 'count':
            return f'候補が{self.value}個あります。余分な線や模様を外し、62文字以内の1行に絞ってください。'
        if self.reason == 'height':
            return f'左から{self.index}番目の候補は処理時の高さが{self.value}画素です。10画素以上になるよう拡大して撮り直すか、小さな点や線を範囲から外してください。'
        if self.reason == 'edge':
            return f'左から{self.index}番目の候補が範囲の{self.sides}端に接しています。周囲に余白を含めて選び直してください。'
        return '切り出せない原因は不明です。文字がある範囲を1行だけ選び直してください。'


def segment(rgb):
    """Return the complete line or the first failed check, never a partial line."""
    y = rgb.astype(np.uint16)
    gray = (3*y[:,:,0]+6*y[:,:,1]+y[:,:,2])//10
    low, high = int(gray.min()), int(gray.max())
    if high-low < 50:
        return [], Stop('contrast', high-low)
    mid = (low+high)/2
    mask = gray < mid if gray[[0,-1]].mean()>mid else gray > mid
    edges = np.flatnonzero(np.diff(np.pad(mask.any(0),1)))
    if not len(edges):
        return [], Stop('unknown')
    if len(edges)>124:
        return [], Stop('count', len(edges)//2)
    result = []
    for index,(l,r) in enumerate(edges.reshape(-1,2),1):
        t,b = np.flatnonzero(mask[:,l:r].any(1))[[0,-1]]
        w,h = r-l,b-t+1
        if h<10:
            return [], Stop('height',int(h),index)
        sides = '・'.join(side for side,touch in (
            ('左',l==0),('右',r==mask.shape[1]),('上',t==0),('下',b+1==mask.shape[0])) if touch)
        if sides:
            return [], Stop('edge',index=index,sides=sides)
        rows = t+((np.arange(32)+.5)*h/32).astype(int)
        cols = l+((np.arange(20)+.5)*w/20).astype(int)
        result.append((mask[np.ix_(rows,cols)].flatten(), float(w/h)))
    return result,None
