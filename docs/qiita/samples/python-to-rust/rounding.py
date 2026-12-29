import numpy as np

rgb = np.array([[1, 1, 100], [55, 55, 55], [100, 100, 100]])
v = rgb @ [3, 6, 1] / 10       # 明るさ: 10.9, 55.0, 100.0
gray = np.floor(v)

early = (gray.min() + gray.max()) / 2   # 先に切り捨ててから、しきい値を計算
late = (v.min() + v.max()) / 2          # 小数のまま、しきい値を計算
print("先に切り捨て:", early, gray < early)
print("後で切り捨て:", late, gray < late)
