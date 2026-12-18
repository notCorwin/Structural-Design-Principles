"""D60 五轴车，对分段线性纵向影响线逐折点求极值。双向遍历覆盖对称端。"""

from functools import cached_property

import numpy as np
from scipy.sparse import csr_matrix

AXES = (0.0, 3.0, 4.4, 11.4, 12.8)
WEIGHT = (30.0, 120.0, 120.0, 140.0, 140.0)


class Truck:
    def __init__(self, m):
        self.x = m.x
        self.z, _, self.a, self.b = m.lanes

    @cached_property
    def projector(self):
        q = np.asarray(AXES)
        rows = []
        cols = []
        vals = []
        x = self.x
        heads = []
        orient = []
        for sign in (1, -1):
            # 车头为前轴位置。车轴在端面内外瞬间有跳跃，另纳入两侧极限。
            ends = np.r_[x[0] + sign * q, x[-1] + sign * q]
            lead = np.unique(
                np.round(
                    np.r_[(x[:, None] + q * sign).ravel(), ends - 1e-7, ends + 1e-7], 9
                )
            )
            for s, w in zip(q, WEIGHT):
                loc = lead - sign * s
                ok = (loc >= x[0] - 1.0e-9) & (loc <= x[-1] + 1.0e-9)
                idx = np.flatnonzero(ok)
                ix = np.clip(np.searchsorted(x, loc[ok]), 1, len(x) - 1)
                t = (loc[ok] - x[ix - 1]) / (x[ix] - x[ix - 1])
                for k, g in ((ix - 1, 1 - t), (ix, t)):
                    rows.extend(len(heads) + idx)
                    cols.extend(k)
                    vals.extend(g * w)
            heads.extend(lead)
            orient.extend([sign] * len(lead))
        mat = csr_matrix((vals, (rows, cols)), shape=(len(heads), len(x)))
        return mat, np.asarray(heads), np.asarray(orient)

    def both(self, r):
        mat, leads, direction = self.projector
        moving = mat @ r
        out = {}
        for sg in (1, -1):
            top = moving.argmax(axis=0) if sg == 1 else moving.argmin(axis=0)
            peak = np.maximum(0, moving[top, np.arange(r.shape[1])] * sg)
            one = int(peak.argmax())
            pair = peak[self.a] + peak[self.b]
            j = int(pair.argmax())
            ids = [one] if 1.2 * peak[one] > pair[j] else [self.a[j], self.b[j]]
            out[sg] = {
                "vehicle": max(1.2 * peak[one], pair[j]),
                "v_z": "|".join(f"{self.z[x]:.4f}" for x in ids),
                "front": "|".join(f"{leads[top[x]]:.7f}" for x in ids),
                "direction": "|".join(str(direction[top[x]]) for x in ids),
            }
        return out
