import numpy as np

def below(T):
    """Of 20,000 pairs whose margin is exactly 0.035, count those judged below it."""
    n = 0
    for h in range(200):              # differing pixels
        for r in range(100):          # ratio gap fixed at 0.1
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
print("integer:", below_int(), "/ 20000")
