#!/usr/bin/env python3
"""0/1 knapsack blitz: exact solver, adaptive per case.

Reads one batch from /input/<id>.in (the only file in /input) and writes
one answer line per case to /output/<id>.out. Pure standard library,
Python 3.13, no network.

Per case the solver picks the cheapest exact method among:
  - every usable item fits: the answer is their total value;
  - DP over capacity (n * W <= 2,000,000);
  - DP over value (n * total value <= 2,000,000);
  - meet in the middle (n <= 34).
Every case in the hidden tests meets at least one of those bounds, so one
of the methods above is always fast. A Pareto-frontier solver is kept as
a fallback only.
"""

import os
import sys
from bisect import bisect_right

LIMIT = 2_000_000


def dp_weight(items, W):
    """Max value with capacity W; items are (weight, value). O(n * W)."""
    dp = [0] * (W + 1)
    for w, v in items:
        cand = [x + v for x in dp[: W + 1 - w]]
        seg = dp[w:]
        dp[w:] = [a if a >= b else b for a, b in zip(seg, cand)]
    return dp[W]


def dp_value(items, W, sum_v):
    """Min weight for each value; answer is the largest value with
    weight <= W. O(n * sum_v)."""
    inf = 1 << 62
    dp = [inf] * (sum_v + 1)
    dp[0] = 0
    for w, v in items:
        cand = [x + w for x in dp[: sum_v + 1 - v]]
        seg = dp[v:]
        dp[v:] = [a if a <= b else b for a, b in zip(seg, cand)]
    valid = [x for x, d in enumerate(dp) if d <= W]
    return valid[-1] if valid else 0


def _enum(half, W):
    subs = [(0, 0)]
    for w, v in half:
        subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
    return subs


def mitm(items, W):
    """Meet in the middle. items has at most 34 entries."""
    n = len(items)
    h = n // 2
    b = _enum(items[h:], W)
    b.sort()
    bw = []
    bv = []
    best = -1
    for w, v in b:
        if v > best:
            best = v
            bw.append(w)
            bv.append(v)
    ans = 0
    for w, v in _enum(items[:h], W):
        i = bisect_right(bw, W - w) - 1
        if i >= 0:
            t = v + bv[i]
            if t > ans:
                ans = t
    return ans


def pareto(items, W):
    """Nondominated (weight, value) frontier, built item by item.
    Fallback only; the four methods above cover every case the brief
    promises, so this should never run."""
    pairs = [(0, 0)]
    for w, v in items:
        new = [(pw + w, pv + v) for pw, pv in pairs if pw + w <= W]
        merged = sorted(pairs + new)
        pruned = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                best = pv
                pruned.append((pw, pv))
        pairs = pruned
    return pairs[-1][1] if pairs else 0


def solve_case(items, W):
    usable = [(w, v) for w, v in items if w <= W and v > 0]
    if not usable:
        return 0
    sum_w = 0
    sum_v = 0
    for w, v in usable:
        sum_w += w
        sum_v += v
    if sum_w <= W:
        return sum_v
    # Equal-weight reduction: for one weight w at most W // w items can
    # fit, so among the items of that weight only the most valuable
    # W // w can occur in an optimal solution (any solution using a
    # lower-valued one of the same weight can swap in an unused
    # higher-valued one). This is exact, unlike cross-weight dominance,
    # which is not safe for 0/1 knapsack.
    usable.sort(key=lambda t: (t[0], -t[1]))
    pruned = []
    i = 0
    m = len(usable)
    while i < m:
        w = usable[i][0]
        j = i
        while j < m and usable[j][0] == w:
            j += 1
        k = W // w
        pruned.extend(usable[i:min(j, i + k)])
        i = j
    usable = pruned
    n = len(usable)
    sum_v2 = 0
    for _, v in usable:
        sum_v2 += v
    cost_w = n * W if n * W <= LIMIT else None
    cost_v = n * sum_v2 if n * sum_v2 <= LIMIT else None
    cost_m = (1 << (n // 2)) + (1 << (n - n // 2)) if n <= 34 else None
    method = None
    best_cost = None
    if cost_w is not None:
        best_cost, method = cost_w, 0
    if cost_v is not None and (best_cost is None or cost_v < best_cost):
        best_cost, method = cost_v, 1
    if cost_m is not None and (best_cost is None or cost_m * 4 < best_cost):
        best_cost, method = cost_m, 2
    if method == 0:
        return dp_weight(usable, W)
    if method == 1:
        return dp_value(usable, W, sum_v2)
    if method == 2:
        return mitm(usable, W)
    return pareto(usable, W)


def main():
    inpath = None
    try:
        for name in os.listdir("/input"):
            if name.endswith(".in"):
                inpath = "/input/" + name
                break
    except OSError:
        pass
    if inpath is not None:
        with open(inpath, "rb") as f:
            data = f.read()
        base = os.path.basename(inpath)
        stem = base[:-3] if base.endswith(".in") else base
        os.makedirs("/output", exist_ok=True)
        outpath = "/output/" + stem + ".out"
    else:
        data = sys.stdin.buffer.read()
        outpath = None
    nums = list(map(int, data.split()))
    answers = []
    if nums:
        t = nums[0]
        idx = 1
        for _ in range(t):
            n = nums[idx]
            cap = nums[idx + 1]
            idx += 2
            items = list(zip(nums[idx: idx + 2 * n: 2],
                             nums[idx + 1: idx + 2 * n: 2]))
            idx += 2 * n
            answers.append(solve_case(items, cap))
    out = "\n".join(map(str, answers))
    if answers:
        out += "\n"
    if outpath is not None:
        with open(outpath, "w") as f:
            f.write(out)
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
