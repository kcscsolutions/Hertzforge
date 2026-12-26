"""Each step of the skew reading that is too uncertain on one platform, to compare between them."""
import math, sys
import numpy as np
sys.path.insert(0, 'tests')
import test_screening_skew as skew
from hertzforge.core import screening as sc
from scipy.signal import correlate

late = 61e-3
both = [30.0 * skew.one_tone(skew.TIME - x) + skew.tones(skew.RATE, 32.0, late=x) for x in (0.0, late)]
a = np.stack([both[0], np.ones(both[0].size)]); b = np.stack([both[1], np.ones(both[1].size)])
print('sum of the signals', repr(float(both[0].sum())), repr(float(both[1].sum())))
c = np.abs(correlate(b[0] - b[0].mean(), a[0] - a[0].mean(), method='fft'))
top = np.argsort(-c)[:6]
print('correlation peaks (lag, value over the largest - 1):', [(int(i) - (a.shape[1] - 1), float(c[i] / c.max() - 1)) for i in top])
coarse = sc._coarse(a[0], b[0], np.stack([a[1], b[1]]) > 0)
print('coarse', coarse)
frame = 2 ** int(np.clip(math.log2(max((a.shape[1] - abs(coarse)) / 8.0, 64.0)), 6, 12))
late_n = coarse
for again in range(3):
    one, two = sc._overlapping(a, b, late_n)
    read = sc._skew_of(one[0], two[0], (one[1] > 0) & (two[1] > 0), skew.RATE, int(frame), sc.SKEW_MATCH)
    if read is None:
        print('pass', again, 'no reading'); break
    f = read[0]
    print('pass', again, 'late', late_n, 'delay', repr(f.delay), 'error', repr(f.error), 'match', repr(f.match), 'scatter', repr(f.scatter), 'at_top', repr(f.at_top),
          'lines used', int((f.weights > 0).sum()), 'top line', int(np.flatnonzero(f.weights > 0).max()) if (f.weights > 0).any() else None)
    moved = round(f.delay)
    if abs(moved) < 4 or a.shape[1] - abs(late_n + moved) < 8 * int(frame):
        break
    late_n += moved
print('limits: scatter', sc.SKEW_SCATTER_DEG, 'at_top', sc.PHASE_LIMIT_DEG)
print('result', sc.estimate_skew(*both, skew.RATE))
