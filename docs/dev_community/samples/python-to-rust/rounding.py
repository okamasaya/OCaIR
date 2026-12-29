import numpy as np

rgb = np.array([[1, 1, 100], [55, 55, 55], [100, 100, 100]])
v = rgb @ [3, 6, 1] / 10       # luminance: 10.9, 55.0, 100.0
gray = np.floor(v)

early = (gray.min() + gray.max()) / 2   # truncate first, then take the midpoint
late = (v.min() + v.max()) / 2          # take the midpoint from the exact values
print("truncate early:", early, gray < early)
print("truncate late: ", late, gray < late)
