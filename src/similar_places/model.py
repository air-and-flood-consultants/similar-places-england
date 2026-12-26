"""The sums: which neighbourhoods were like an area before a year, and how the two lines run after it.

Everything works on claimants in 100 residents aged 16 to 64, by quarter. The page does the same sums in the reader's browser (scripts/page.js).
"""

from __future__ import annotations

import numpy as np

FIRST = 2013
"""The first year of the count for small areas."""


def quarters_before(start: int) -> int:
    """How many quarters there are before a start year."""
    return (start - FIRST) * 4


def simplex(v: np.ndarray) -> np.ndarray:
    """The nearest set of weights that are not negative and add to one, for each row."""
    u = -np.sort(-v, axis=-1)
    c = np.cumsum(u, axis=-1) - 1
    k = np.arange(1, v.shape[-1] + 1)
    m = (u - c / k > 0).sum(-1, keepdims=True)
    return np.maximum(v - np.take_along_axis(c, m - 1, -1) / m, 0)


def unlike(own: np.ndarray, others: np.ndarray) -> np.ndarray:
    """The mean squared distance between two sets of paths: (n, quarters) and (m, quarters) give (n, m)."""
    d = (own**2).sum(1)[:, None] + (others**2).sum(1)[None] - 2 * own @ others.T
    return np.maximum(d, 0) / own.shape[1]


def nearest(d: np.ndarray, k: int) -> np.ndarray:
    """The ``k`` smallest of each row, smallest first."""
    part = np.argpartition(d, k, axis=1)[:, :k]
    order = np.argsort(np.take_along_axis(d, part, 1), axis=1, kind="stable")
    return np.take_along_axis(part, order, 1)


def products(paths: np.ndarray, own: np.ndarray) -> np.ndarray:
    """How the differences of ``paths`` (n, k, quarters) from ``own`` (n, quarters) go together: (n, k, k)."""
    a = paths - own[:, None, :]
    return a @ a.transpose(0, 2, 1) / own.shape[1]


def products_of_groups(theirs: np.ndarray, own: np.ndarray, weight: float) -> np.ndarray:
    """The same for a group such as a region: ``theirs`` (n, k) and ``own`` (n). Being in another group counts for ``weight`` points."""
    other = (theirs != own[:, None]).astype(float)
    same = (theirs[:, :, None] == theirs[:, None, :]).astype(float)
    return weight**2 / 2 * (same - 1 + other[:, :, None] + other[:, None, :])


def mix(gram: np.ndarray, even: float, steps: int = 300) -> np.ndarray:
    """Weights that are not negative, add to one and bring the mix nearest to the area. ``gram`` comes from ``products``.

    ``even`` pulls the weights towards equal ones: with 0 a few places can carry all the weight. The steps are fixed and start from equal weights,
    so the page and the tool land on the same numbers.
    """
    n, k, _ = gram.shape
    size = np.trace(gram, axis1=1, axis2=2) / k
    gram = gram + (even * size)[:, None, None] * np.eye(k)
    step = 1 / np.maximum(np.abs(gram).sum(2).max(1), 1e-12)
    w = np.full((n, k), 1 / k)
    z, s = w, 1.0
    for _ in range(steps):
        new = simplex(z - step[:, None] * (gram @ z[:, :, None])[:, :, 0])
        s2 = (1 + np.sqrt(1 + 4 * s * s)) / 2
        z = new + (s - 1) / s2 * (new - w)
        w, s = new, s2
    return w


class Fit:
    """A straight-line fit (ridge) of the later quarters ``y`` on what was known before, ``x``, over the places that ``may`` be used.

    The sums over all places are kept, so that it can be learned again for each area without the places that must stay out.
    """

    def __init__(self, x: np.ndarray, y: np.ndarray, may: np.ndarray, strength: float):
        self.x, self.y, self.may, self.strength = x, y, may, strength
        u, v = x[may], y[may]
        self.n, self.sx, self.sy, self.xx, self.xy = len(u), u.sum(0), v.sum(0), u.T @ u, u.T @ v

    def without(self, out: np.ndarray):
        """The middle and the slopes, learned without the places numbered in ``out``."""
        out = out[self.may[out]]
        u, v = self.x[out], self.y[out]
        n = self.n - len(out)
        mx, my = (self.sx - u.sum(0)) / n, (self.sy - v.sum(0)) / n
        g = self.xx - u.T @ u - n * np.outer(mx, mx) + self.strength * n * np.eye(len(mx))
        return mx, my, np.linalg.solve(g, self.xy - u.T @ v - n * np.outer(mx, my))

    def left(self, i: np.ndarray, learned) -> np.ndarray:
        """How far the places ``i`` went from their own fitted lines."""
        mx, my, b = learned
        return self.y[i] - my - (self.x[i] - mx) @ b


LIKE = 300
"""How many made-up neighbourhoods say how big a gap has to be."""


def like(level: np.ndarray, size: np.ndarray, their_level: np.ndarray, their_size: np.ndarray) -> np.ndarray:
    """The made-up neighbourhoods nearest in level and in number of people, both on a log scale, nearest first."""
    log = lambda x: np.log(np.maximum(np.asarray(x, float), 0.1))  # noqa: E731
    return nearest((log(level)[:, None] - log(their_level)) ** 2 + (log(size)[:, None] - log(their_size)) ** 2, LIKE)


def limits(level, size, their_level, their_size, gaps: np.ndarray, share: float = 0.9) -> np.ndarray:
    """The gap that nine in ten like neighbourhoods stayed under, up or down, for each year (columns of ``gaps``)."""
    i = like(level, size, their_level, their_size)
    return np.quantile(np.abs(gaps)[i], share, axis=1)


def carry(own_level, their_level, their_line, way: str):
    """Move a comparison line so that it starts from the area's own level: by adding, in proportion, or not at all."""
    if way == "add":
        return own_level + their_line - their_level
    if way == "ratio":
        return own_level * their_line / np.maximum(their_level, 1e-9)
    return their_line
