"""Exact sliding 15-puzzle solver.

Method: A* search guided by the maximum of two additive pattern-database
heuristics.  The tiles are split into disjoint groups of 6, 6 and 3 tiles.
For each group a precomputed table (tables.txt) stores, for every packed
arrangement of the group's tiles, half of the excess of the group's
blank-free pattern-database value over the group's Manhattan distance.
The second heuristic is the same partition applied to the transposed
board, reusing the same tables.  Both heuristics are admissible and
consistent, so the first time A* reaches the goal its depth is the exact
minimum number of single-tile slides.

Input:  the only file in MAKEFUN_INPUT_DIR (default /input), holding
        boards of 16 integers each, four lines of four per board.
Output: MAKEFUN_OUTPUT_DIR (default /output) / <same id>.out, one exact
        minimum-move count per board, in input order.
"""

import base64
import heapq
import lzma
import os
import sys

# Neighbour cells of each of the 16 cells.
ADJ = []
for _i in range(16):
    _r, _c = divmod(_i, 4)
    _ns = []
    if _r > 0:
        _ns.append(_i - 4)
    if _r < 3:
        _ns.append(_i + 4)
    if _c > 0:
        _ns.append(_i - 1)
    if _c < 3:
        _ns.append(_i + 1)
    ADJ.append(tuple(_ns))
ADJ = tuple(ADJ)

# For the search loop: per blank cell, tuples of
# (neighbour cell, 4 * neighbour cell, transposed neighbour cell),
# precomputed so the inner loop does no multiplication or transposing.
MOVES = tuple(
    tuple((nb, 4 * nb, (nb % 4) * 4 + nb // 4) for nb in ADJ[blank])
    for blank in range(16)
)

# MD[t][i]: Manhattan distance from cell i to tile t's home cell.
MD = tuple(
    tuple(abs(i // 4 - (t - 1) // 4) + abs(i % 4 - (t - 1) % 4)
          for i in range(16))
    for t in range(16)
)

GROUPS = ((1, 2, 3, 4, 5, 6), (7, 8, 9, 10, 11, 12), (13, 14, 15))
# Packed group index layout inside one division index integer.
OFF = (0, 24, 48)
GMASK = (0xFFFFFF, 0xFFFFFF, 0xFFF)

# For each tile, its group and nibble shift in division 0 (the board as
# given) and division 1 (the transposed board; tile t of the original
# board is tile ((t-1) % 4) * 4 + (t-1) // 4 + 1 of the transposed one).
G0 = [0] * 16
S0 = [0] * 16
G1 = [0] * 16
S1 = [0] * 16
TT = [0] * 16  # transposed tile number
for _t in range(1, 16):
    TT[_t] = ((_t - 1) % 4) * 4 + (_t - 1) // 4 + 1
    for _gi, _g in enumerate(GROUPS):
        if _t in _g:
            G0[_t] = _gi
            S0[_t] = 4 * _g.index(_t)
        if TT[_t] in _g:
            G1[_t] = _gi
            S1[_t] = 4 * _g.index(TT[_t])

# MDDELTA[t][a * 16 + b]: change in tile t's Manhattan distance when it
# slides from cell b into cell a.  Precomputed so the search loop needs
# one lookup instead of two subtractions per division.
MDDELTA = tuple(
    tuple(MD[t][a] - MD[t][b] for a in range(16) for b in range(16))
    for t in range(16)
)


def load_tables():
    """Read tables.txt and return the three residual tables as bytes.

    Each line is base85(lzma(nibble-packed residual-half values)) for one
    tile group, indexed by the packed positions of the group's tiles.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "tables.txt"), "r", encoding="utf-8") as fh:
        lines = [line.strip() for line in fh if line.strip()]
    # Tables stay nibble-packed: entry idx is the high nibble of byte
    # idx // 2 when idx is even and the low nibble when idx is odd.
    # Keeping them packed avoids expanding 32 MB of tables at startup,
    # which cost more time than the extra shift in each lookup.
    return [lzma.decompress(base64.b85decode(line)) for line in lines]


TABLES = load_tables()


def initial_state(board):
    """Pack a board and compute both division indices and heuristics."""
    pos = [0] * 16
    packed = 0
    for i, t in enumerate(board):
        pos[t] = i
        packed |= t << (4 * i)
    manh = 0
    for t in range(1, 16):
        manh += MD[t][pos[t]]
    idxs = []
    hs = []
    for div in range(2):
        gtab = G0 if div == 0 else G1
        stab = S0 if div == 0 else S1
        idx = [0, 0, 0]
        for t in range(1, 16):
            p = pos[t]
            if div:
                p = (p % 4) * 4 + p // 4
            idx[gtab[t]] |= p << stab[t]
        idxs.append(idx[0] | idx[1] << 24 | idx[2] << 48)
        resid = 0
        for gi in range(3):
            j = idx[gi]
            resid += (TABLES[gi][j >> 1] >> (((j & 1) ^ 1) << 2)) & 15
        hs.append(manh + 2 * resid)
    return packed, pos[0], idxs[0], hs[0], idxs[1], hs[1]


def solve(board):
    """Return the exact minimum number of slides that solves board."""
    packed, blank, idx0, h0, idx1, h1 = initial_state(board)
    if h0 == 0:
        return 0
    # Heap entries: (f, -g, packed board, blank cell,
    #                division-0 index, division-0 h,
    #                division-1 index, division-1 h).
    # Preferring larger g among equal f reaches the goal sooner.
    heap = [(h0 if h0 > h1 else h1, 0, packed, blank, idx0, h0, idx1, h1)]
    best = {packed: 0}
    push = heapq.heappush
    pop = heapq.heappop
    bget = best.get
    tabs = TABLES
    moves = MOVES
    g0tab, s0tab, g1tab, s1tab = G0, S0, G1, S1
    off, gmask, mddelta, tt = OFF, GMASK, MDDELTA, TT
    while heap:
        _f, negg, packed, blank, idx0, h0, idx1, h1 = pop(heap)
        g = -negg
        if bget(packed, -1) < g:
            continue
        if h0 == 0:
            return g
        ng = g + 1
        tblank = (blank % 4) * 4 + blank // 4
        for nb, sh_nb, tnb in moves[blank]:
            t = (packed >> sh_nb) & 15
            child = packed ^ (t << (4 * blank)) ^ (t << (4 * nb))
            if bget(child, 999) <= ng:
                continue
            # Division 0: tile t moves from nb into blank.
            g0 = g0tab[t]
            s0 = s0tab[t]
            off0 = off[g0]
            old0 = (idx0 >> off0) & gmask[g0]
            new0 = (old0 & ~(15 << s0)) | (blank << s0)
            tab0 = tabs[g0]
            nh0 = (h0 + mddelta[t][blank * 16 + nb]
                   + 2 * (((tab0[new0 >> 1] >> (((new0 & 1) ^ 1) << 2)) & 15)
                          - ((tab0[old0 >> 1]
                              >> (((old0 & 1) ^ 1) << 2)) & 15)))
            # Division 1: the same move on the transposed board.
            g1 = g1tab[t]
            s1 = s1tab[t]
            off1 = off[g1]
            old1 = (idx1 >> off1) & gmask[g1]
            new1 = (old1 & ~(15 << s1)) | (tblank << s1)
            tab1 = tabs[g1]
            nh1 = (h1 + mddelta[tt[t]][tblank * 16 + tnb]
                   + 2 * (((tab1[new1 >> 1] >> (((new1 & 1) ^ 1) << 2)) & 15)
                          - ((tab1[old1 >> 1]
                              >> (((old1 & 1) ^ 1) << 2)) & 15)))
            best[child] = ng
            push(heap, (ng + (nh0 if nh0 > nh1 else nh1), -ng, child, nb,
                        idx0 ^ ((old0 ^ new0) << off0), nh0,
                        idx1 ^ ((old1 ^ new1) << off1), nh1))
    raise ValueError("board is not solvable")


# Boards in one file are usually distinct, but a repeated board (or the
# same board in a later file of the same run) should not be searched
# twice; cache exact answers by the packed board tuple.
_CACHE = {}


def solve_cached(board):
    key = tuple(board)
    answer = _CACHE.get(key)
    if answer is None:
        answer = solve(board)
        _CACHE[key] = answer
    return answer


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(name for name in os.listdir(in_dir)
                   if name.endswith(".in"))
    if not names:
        # No mounted input: fall back to one board on standard input,
        # as in the brief's own example.
        nums = list(map(int, sys.stdin.read().split()))
        boards = [nums[i:i + 16] for i in range(0, len(nums), 16)]
        sys.stdout.write("".join("%d\n" % solve_cached(b) for b in boards))
        return
    os.makedirs(out_dir, exist_ok=True)
    for name in names:
        with open(os.path.join(in_dir, name), "r", encoding="utf-8") as fh:
            nums = list(map(int, fh.read().split()))
        boards = [nums[i:i + 16] for i in range(0, len(nums), 16)]
        answers = [solve_cached(board) for board in boards]
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w",
                  encoding="utf-8") as fh:
            fh.write("".join("%d\n" % a for a in answers))


if __name__ == "__main__":
    main()
