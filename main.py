"""Fastest maze shortest-path solver (make.fun).

Hybrid of two exact searches, chosen per maze from cheap statistics:

* Bitset BFS: the whole grid is one Python int (one bit per cell, an
  extra wall column per row so shifts never wrap).  Each level dilates
  the frontier with four big-int shifts and masks it with the cells not
  yet reached.  Cost per level is proportional to the grid size but
  independent of the frontier width, so it wins on open, random-wall,
  pillar, room and looped mazes where the frontier is wide and the
  shortest path is not much longer than the Manhattan distance.
* Bidirectional cell BFS over a list grid, always expanding the
  smaller frontier.  It wins on perfect mazes, long corridors and
  dense/no-path mazes, where the path is long or one side is enclosed.

The bitset search escapes to the cell search if its frontier stays
tiny and stops growing (a corridor) or if it runs far past the
Manhattan distance (a twisting near-percolation maze), so no maze
kind can make it run for path-length x grid-size time.
"""

import os

# '.'/'S'/'E' -> 0 (open), '#'/'\n' -> 1 (wall); marks 2 and 3 are the
# two search sides.  For the bitset, open -> '1', wall/newline -> '0'.
TG = bytes.maketrans(b".#\nSE", b"\x00\x01\x01\x00\x00")
TB = bytes.maketrans(b".#\nSE", b"10011")


def cell(m, w, s, e):
    """Bidirectional level BFS; expand the smaller frontier.

    Invariant: the two visited sets are disjoint balls of radii da and
    db, so da + db is below the answer; the first step from one ball
    into the other therefore gives da + db + 1 exactly.
    """
    g = list(m.translate(TG))
    g[:0] = [1] * w
    g += [1] * w
    s += w
    e += w
    g[s] = 2
    g[e] = 3
    fa = [s]
    fb = [e]
    da = db = 0
    while True:
        if len(fa) <= len(fb):
            front, mark, other = fa, 2, 3
            da += 1
            is_a = True
        else:
            front, mark, other = fb, 3, 2
            db += 1
            is_a = False
        new = []
        ap = new.append
        for p in front:
            q = p - 1
            v = g[q]
            if not v:
                g[q] = mark
                ap(q)
            elif v == other:
                return da + db
            q = p + 1
            v = g[q]
            if not v:
                g[q] = mark
                ap(q)
            elif v == other:
                return da + db
            q = p - w
            v = g[q]
            if not v:
                g[q] = mark
                ap(q)
            elif v == other:
                return da + db
            q = p + w
            v = g[q]
            if not v:
                g[q] = mark
                ap(q)
            elif v == other:
                return da + db
        if not new:
            return -1
        if is_a:
            fa = new
        else:
            fb = new


def bit(m, w, s, e, man):
    """Bitset BFS from whichever endpoint comes first in the file.

    Bit p of the mask is byte p of the maze (stride w = columns + 1,
    the newline column is a wall bit), so <<1/>>1/<<w/>>w are the four
    moves and none of them can wrap.  Starting from the earlier
    endpoint keeps the frontier int as small as possible while it
    grows.  Escapes to cell() on corridor-like or twisting mazes.
    """
    rem = int(m.translate(TB)[::-1], 2)
    if s < e:
        f, t = 1 << s, e
    else:
        f, t = 1 << e, s
    target = 1 << t
    rem ^= f
    d = 0
    bc32 = -1
    limit = man * 8 // 5 + 96
    while f:
        f = ((f << 1) | (f >> 1) | (f << w) | (f >> w)) & rem
        d += 1
        if f.bit_length() > t and f & target:
            return d
        rem ^= f
        if d == 32:
            bc32 = f.bit_count()
        elif d == 64:
            bc = f.bit_count()
            if bc < 20 and bc <= bc32 + 2 and d < man:
                return cell(m, w, s, e)
        elif d % 128 == 0 and d < man:
            if f.bit_count() < 8:
                return cell(m, w, s, e)
        if d >= limit:
            return cell(m, w, s, e)
    return -1


def solve(m):
    nl = m.find(10)
    if nl < 0:
        c = len(m)
        r = 1
    else:
        c = nl
        r = (len(m) + 1) // (c + 1)
    w = c + 1
    s = m.find(83)
    e = m.find(69)
    sr, sc = divmod(s, w)
    er, ec = divmod(e, w)
    man = abs(sr - er) + abs(sc - ec)
    if man == 1:
        return 1
    if r == 1 or c == 1:
        lo, hi = (s, e) if s < e else (e, s)
        return man if m.find(35, lo, hi) < 0 else -1
    for pos, pr, pc in ((s, sr, sc), (e, er, ec)):
        if not ((pc and m[pos - 1] != 35) or (pc < c - 1 and m[pos + 1] != 35)
                or (pr and m[pos - w] != 35) or (pr < r - 1 and m[pos + w] != 35)):
            return -1
    n = r * c
    # Wall share decides the engine.  On large mazes a strided sample
    # (step chosen not to alias with the row stride) is accurate to a
    # fraction of a percent; only the ambiguous band pays for an exact
    # count.  Dense random walls near 40% twist too much for the
    # bitset, while looped mazes at the same share do not; the share
    # of horizontally adjacent wall pairs in a few chunks separates
    # them (random walls clump, maze walls form thin lines).
    if n >= 20000:
        step = 13
        while w % step == 0:
            step += 4
        sample = m[::step]
        west = sample.count(35) / len(sample)
        if west <= 0.02:
            if m.count(35) == 0:
                return man
        elif west >= 0.465:
            return cell(m, w, s, e)
        elif west > 0.375:
            walls = m.count(35)
            if walls * 1000 > 455 * n:
                return cell(m, w, s, e)
            if walls * 100 >= 39 * n:
                hh = ww = 0
                size = len(m)
                for i in range(8):
                    chunk = m[i * size // 8:i * size // 8 + 2048]
                    ww += chunk.count(35)
                    hh += chunk.count(b"##")
                if ww and hh * 1000 > 265 * ww:
                    return cell(m, w, s, e)
    else:
        walls = m.count(35)
        if not walls:
            return man
        if walls * 1000 > 455 * n:
            return cell(m, w, s, e)
    # The bitset pays per level x grid size; the cell search pays per
    # visited cell.  Use the bitset only when the endpoints are far
    # enough apart for its frontier to fill the grid, but not so far
    # (long thin grids) that its level count dominates.
    if man <= 1400 and man * man * 2 >= n:
        return bit(m, w, s, e, man)
    return cell(m, w, s, e)


def main():
    inp = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = [x for x in os.listdir(inp) if x.endswith(".in")][0]
    with open(os.path.join(inp, name), "rb") as fh:
        data = fh.read()
    if data.endswith(b"\n"):
        data = data[:-1]
    ans = [str(solve(m)) for m in data.split(b"\n\n")]
    if not os.path.isdir(out):
        os.makedirs(out)
    with open(os.path.join(out, name[:-3] + ".out"), "wb") as fh:
        fh.write(("\n".join(ans) + "\n").encode())


main()
