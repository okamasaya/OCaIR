import numpy as np

def below(T):
    """差がちょうど0.035になる2万組のうち、「0.035未満」と判定された数"""
    n = 0
    for h in range(200):              # 異なる画素の数
        for r in range(100):          # 縦横比の差は 0.1 に固定
            near = T(h) / T(640) + T(0.35) * abs(T(1) - T((1000 + r) / 1000))
            far = T(h) / T(640) + T(0.35) * abs(T(1) - T((1100 + r) / 1000))
            n += bool(far - near < T(0.035))
    return n

def below_int():
    n = 0
    for h in range(200):
        for r in range(100):
            near = 20_000_000 * h + 4480 * (r * 1000)
            far = 20_000_000 * h + 4480 * ((r + 100) * 1000)
            n += far - near < 448_000_000
    return n

print("float64:", below(np.float64), "/ 20000")
print("float32:", below(np.float32), "/ 20000")
print("整数   :", below_int(), "/ 20000")
