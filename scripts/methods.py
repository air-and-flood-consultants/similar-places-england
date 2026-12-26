"""The made-up neighbourhoods and every method in the test. evaluate.py scores them."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from similar_places.model import Fit, carry, mix, nearest, products, products_of_groups, quarters_before, unlike  # noqa: E402

NEAR = 2_000
"""Places whose centre is this close, in metres, are not used for comparison."""


class World:
    """The tables, with the neighbourhoods that may be used for comparison."""

    def __init__(self, raw: Path, listed_too: bool = False):
        w = raw / "work"
        self.a = pd.read_parquet(w / "areas.parquet").round({"e": 0, "n": 0, "imd": 3})  # as published in data/
        monthly = np.load(w / "monthly.npy").astype(float)
        self.people = np.load(w / "people.npy").astype(float)
        q = np.arange(monthly.shape[1]) // 3
        self.quarters = int(q.max()) + 1
        self.claim = np.column_stack([monthly[:, q == i].mean(1) for i in range(self.quarters)])
        self.pop = self.people[:, np.arange(self.quarters) // 4]
        self.listed = self.a[["town_deal", "pride_town", "pride_place"]].any(axis=1).to_numpy()
        self.xy = self.a[["e", "n"]].to_numpy()
        # neighbourhoods: all areas with the same code
        self.code, self.msoa = np.unique(self.a.msoa.to_numpy(), return_inverse=True)
        m = len(self.code)
        add = lambda x: np.column_stack([np.bincount(self.msoa, c, m) for c in x.T])  # noqa: E731
        self.m_claim, self.m_pop = add(self.claim), add(self.pop)
        self.m_rate = self.m_claim / self.m_pop * 100
        w0 = self.pop[:, 0]
        self.m_xy = np.column_stack([np.bincount(self.msoa, self.xy[:, j] * w0, m) / np.bincount(self.msoa, w0, m) for j in (0, 1)])
        any_listed = np.bincount(self.msoa, self.listed, m) > 0
        self.may = np.ones(m, bool) if listed_too else ~any_listed
        self.council, self.region = (pd.factorize(self.a[c], sort=True)[0] for c in ("council", "region"))
        self.councils = np.array(sorted(self.a.council.unique()))
        self.tenth = pd.qcut(self.a.imd.rank(method="first"), 10, labels=False).to_numpy()
        first = np.unique(self.msoa, return_index=True)[1]
        self.m_region, self.m_council = self.region[first], self.council[first]
        self.m_imd = np.bincount(self.msoa, self.a.imd.to_numpy() * w0, m) / np.bincount(self.msoa, w0, m)

    def split(self, seed: int = 2013) -> np.ndarray:
        """True for the councils to choose on."""
        r = np.random.default_rng(seed)
        half = np.zeros(len(self.councils), bool)
        half[r.permutation(len(half))[: len(half) // 2]] = True
        return half


def made_up(w: World, councils: np.ndarray, many: int, seed: int) -> list[np.ndarray]:
    """Random neighbourhoods inside these councils, without listed places: a small area and the nearest ones until there are enough people."""
    r = np.random.default_rng(seed)
    ok = np.flatnonzero(councils[w.council] & ~w.listed)
    by = {c: ok[w.council[ok] == c] for c in np.unique(w.council[ok])}
    tree = {c: cKDTree(w.xy[i]) for c, i in by.items()}
    size = w.pop[:, 0]
    out = []
    while len(out) < many:
        s = r.choice(ok)
        c, want = w.council[s], np.exp(r.uniform(np.log(1000), np.log(12000)))
        i = by[c]
        _, near = tree[c].query(w.xy[s], k=min(len(i), 40))
        near = i[np.atleast_1d(near)]
        stop = int(np.searchsorted(np.cumsum(size[near]), want)) + 1
        if stop <= len(near):
            out.append(np.sort(near[:stop]))
    return out


class Task:
    """One set of made-up neighbourhoods and one start year."""

    def __init__(self, w: World, groups: list[np.ndarray], start: int, years: int = 3):
        self.w, self.groups, self.start, self.kept = w, groups, start, {}
        n = len(groups)
        self.t = t = quarters_before(start)
        self.end = min(t + 4 * years, w.quarters)
        who = np.repeat(np.arange(n), [len(g) for g in groups])
        self.flat, self.who = np.concatenate(groups), who
        add = lambda x: np.column_stack([np.bincount(who, x[self.flat, j], n) for j in range(self.end)])  # noqa: E731
        self.claim, self.pop = add(w.claim), add(w.pop)
        self.rate = self.claim / self.pop * 100
        self.level = self.rate[:, t - 4 : t].mean(1)
        self.council = np.array([w.council[g[0]] for g in groups])
        self.region = np.array([w.region[g[0]] for g in groups])
        self.imd = np.bincount(who, w.a.imd.to_numpy()[self.flat] * w.pop[self.flat, 0], n) / np.bincount(who, w.pop[self.flat, 0], n)
        self.banned = np.tile(~w.may, (n, 1))
        self.banned[who, w.msoa[self.flat]] = True
        centre = np.column_stack([np.bincount(who, w.xy[self.flat, j] * w.pop[self.flat, 0], n) / np.bincount(who, w.pop[self.flat, 0], n) for j in (0, 1)])
        for i, near in enumerate(cKDTree(w.m_xy).query_ball_point(centre, NEAR)):
            self.banned[i, near] = True
        self.m_level = w.m_rate[:, t - 4 : t].mean(1)

    def gap(self, line: np.ndarray) -> np.ndarray:
        """Area less comparison, for each year from the start year on."""
        g = self.rate[:, self.t :] - line
        return np.column_stack([g[:, i : i + 4].mean(1) for i in range(0, g.shape[1], 4)])

    def _level(self, line):
        return line[:, self.t - 4 : self.t].mean(1)[:, None]

    def england(self, way):
        c, p = self.w.claim[:, : self.end].sum(0), self.w.pop[:, : self.end].sum(0)
        line = np.tile(c / p * 100, (len(self.groups), 1))
        return carry(self.level[:, None], self._level(line), line[:, self.t :], way)

    def rest_of_council(self, way):
        k = len(self.w.councils)
        c, p = (np.column_stack([np.bincount(self.w.council, x[:, j], k) for j in range(self.end)]) for x in (self.w.claim, self.w.pop))
        line = (c[self.council] - self.claim) / np.maximum(p[self.council] - self.pop, 1) * 100
        return carry(self.level[:, None], self._level(line), line[:, self.t :], way)

    def region_tenth(self, way):
        w = self.w
        cell = w.region * 10 + w.tenth
        ok = ~w.listed
        c, p = (np.column_stack([np.bincount(cell[ok], x[ok, j], 90) for j in range(self.end)]) for x in (w.claim, w.pop))
        # each small area of the neighbourhood is set beside its own region and tenth, less the neighbourhood itself
        mine = cell[self.flat]
        n = len(self.groups)
        own_c, own_p = np.zeros((n, 90, self.end)), np.zeros((n, 90, self.end))
        np.add.at(own_c, (self.who, mine), w.claim[self.flat, : self.end] * ok[self.flat, None])
        np.add.at(own_p, (self.who, mine), w.pop[self.flat, : self.end] * ok[self.flat, None])
        r = (c[mine] - own_c[self.who, mine]) / np.maximum(p[mine] - own_p[self.who, mine], 1) * 100
        q = w.pop[self.flat, self.t - 1]
        line = np.column_stack([np.bincount(self.who, r[:, j] * q, n) for j in range(self.end)]) / np.bincount(self.who, q, n)[:, None]
        return carry(self.level[:, None], self._level(line), line[:, self.t :], way)

    def same_level(self, k, way):
        """Places with the same level in the year before. Nothing about the path: our data without our idea."""
        i = nearest(np.where(self.banned, np.inf, np.abs(self.level[:, None] - self.m_level)), k)
        line = self.w.m_rate[i, : self.end].mean(1)
        return carry(self.level[:, None], self._level(line), line[:, self.t :], way)

    def near_paths(self, k, window=None):
        a = 0 if window is None else max(0, self.t - 4 * window)
        if window not in self.kept:  # the nearest come in order, so a shorter list is the start of a longer one
            self.kept[window] = nearest(np.where(self.banned, np.inf, unlike(self.rate[:, a : self.t], self.w.m_rate[:, a : self.t])), 100)
        return self.kept[window][:, :k], a

    def same_path(self, k, way, window=None, even=None):
        """Places whose path was nearest: a plain mean, or a weighted mix if ``even`` is given."""
        i, a = self.near_paths(k, window)
        p = self.w.m_rate[i, : self.end]
        if even is None:
            line = p.mean(1)
        else:
            if (k, window, even) not in self.kept:
                self.kept[k, window, even] = mix(products(p[:, :, a : self.t], self.rate[:, a : self.t]), even)
            x = self.kept[k, window, even]
            line = np.einsum("nk,nkt->nt", x, p)
        return carry(self.level[:, None], self._level(line), line[:, self.t :], way)

    def alike(self, k, even, region, poor, council, way):
        """Places whose path was near and that are like the area in other ways: in the same region or council, and about as deprived.

        ``region`` and ``council`` say how many points of the rate another region or council counts for, ``poor`` how many ten points of the
        deprivation score count for.
        """
        w, t = self.w, self.t
        key = (k, even, region, poor, council)
        if key not in self.kept:
            if "unlike" not in self.kept:
                self.kept["unlike"] = np.where(self.banned, np.inf, unlike(self.rate[:, :t], w.m_rate[:, :t]))
            d = self.kept["unlike"] + ((self.imd[:, None] - w.m_imd) / 10 * poor) ** 2
            for theirs, own, weight in ((w.m_region, self.region, region), (w.m_council, self.council, council)):
                if weight:
                    d += weight**2 * (theirs != own[:, None])
            i = nearest(d, k)
            if even is None:
                x = np.full(i.shape, 1 / k)
            else:
                e = (w.m_imd[i] - self.imd[:, None]) / 10 * poor
                gram = products(w.m_rate[i, :t], self.rate[:, :t]) + e[:, :, None] * e[:, None, :]
                gram += products_of_groups(w.m_region[i], self.region, region) + products_of_groups(w.m_council[i], self.council, council)
                x = mix(gram, even)
            self.kept[key] = i, x
        i, x = self.kept[key]
        line = np.einsum("nk,nkt->nt", x, w.m_rate[i, : self.end])
        return carry(self.level[:, None], self._level(line), line[:, t:], way)

    def no_path(self, k, level, council=1.0, region=1.0, poor=1.0, way="add"):
        """The rival for our idea: the same council and region, about as deprived and, if ``level`` is set, at a like level in the year before.

        A plain mean, and nothing about how the places moved.
        """
        w = self.w
        d = region**2 * (w.m_region != self.region[:, None]) + council**2 * (w.m_council != self.council[:, None]) + ((self.imd[:, None] - w.m_imd) / 10 * poor) ** 2
        d = d + ((self.level[:, None] - self.m_level) * level) ** 2
        i = nearest(np.where(self.banned, np.inf, d), k)
        line = w.m_rate[i, : self.end].mean(1)
        return carry(self.level[:, None], self._level(line), line[:, self.t :], way)

    def fit(self, strength, regions=True, poor=False, council=0.0, mixes=None):
        """A straight-line fit of each later quarter on the earlier path, learned over all places that may be used.

        It is learned again for each area without the area's own neighbourhoods and those close by, so that nothing that happened there after the
        start is in it. ``mixes`` (places and weights) also gives how far such a mix went from its own fitted lines.
        """
        w, t, key = self.w, self.t, ("fit", strength, regions, poor, council)
        if key in self.kept and mixes is None:
            return self.kept[key]
        none = lambda r: np.zeros((len(r), 0))  # noqa: E731
        reg = lambda r, d, c: np.hstack([np.eye(9)[r] * 3 if regions else none(r), d[:, None] / 10 if poor else none(r), np.eye(len(w.councils))[c] * council if council else none(r)])  # noqa: E731
        f = Fit(np.hstack([w.m_rate[:, :t], reg(w.m_region, w.m_imd, w.m_council)]), w.m_rate[:, t : self.end], w.may, strength)
        q = np.hstack([self.rate[:, :t], reg(self.region, self.imd, self.council)])
        line = np.zeros((len(q), self.end - t))
        left = [np.zeros_like(line) for _ in mixes or []]
        for j in range(len(q)):
            learned = f.without(np.flatnonzero(self.banned[j]))
            mx, my, b = learned
            line[j] = my + (q[j] - mx) @ b
            for (i, x), out in zip(mixes or [], left):
                out[j] = x[j] @ f.left(i[j], learned)
        self.kept[key] = line
        return line if mixes is None else (line, left)

    def both(self, council, mix_of, share=1.0, others=()):
        """The straight-line fit, put right by how far the places most like the area went from their own fitted lines.

        ``mix_of`` holds the settings of ``alike``. ``others`` are further ones that will be asked for, so that all are worked out in one go.
        """
        fit_of = (0.01, True, True, council)
        if ("left", fit_of, mix_of) not in self.kept:
            many = list(dict.fromkeys((mix_of, *others)))
            for m in many:
                self.alike(*m, "add")
            _, left = self.fit(*fit_of, mixes=[self.kept[m] for m in many])
            self.kept |= {("left", fit_of, m): v for m, v in zip(many, left)}
        return self.kept[("fit", *fit_of)] + share * self.kept["left", fit_of, mix_of]
