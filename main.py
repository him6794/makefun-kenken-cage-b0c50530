import os, sys
from itertools import product

def _tuples(cells, op, target, n):
    """All value tuples (one per cell, in cage order) satisfying op/target and
    row/col distinctness within the cage."""
    m = len(cells)
    if op == '=':
        return [(target,)] if 1 <= target <= n else []
    if m == 1:
        return [(target,)] if 1 <= target <= n else []
    seen_rows = set(); seen_cols = set()
    for r, c in cells:
        if r in seen_rows or c in seen_cols:
            pass  # distinctness handled per-tuple below
    out = []
    for tup in product(range(1, n + 1), repeat=m):
        ok = True
        for i in range(m):
            for j in range(i + 1, m):
                if cells[i][0] == cells[j][0] or cells[i][1] == cells[j][1]:
                    if tup[i] == tup[j]:
                        ok = False; break
            if not ok:
                break
        if not ok:
            continue
        if op == '+':
            if sum(tup) != target: continue
        elif op == '*':
            p = 1
            for v in tup: p *= v
            if p != target: continue
        elif op == '-':
            if abs(tup[0] - tup[1]) != target: continue
        elif op == '/':
            a, b = tup
            if a > b and a % b != 0: continue
            if b > a and b % a != 0: continue
            if max(a, b) // min(a, b) != target: continue
        out.append(tup)
    return out

def solve_one(n, cages):
    """cages: list of (op, target, [(r, c), ...]). Return solved grid as list
    of rows, or None."""
    cell_cage = {}
    cage_tuples = []
    for ci, (op, target, cells) in enumerate(cages):
        for cell in cells:
            cell_cage[cell] = ci
        cage_tuples.append(_tuples(cells, op, target, n))
    full = (1 << n) - 1
    # peers: same row or column
    peers = {}
    for r in range(n):
        for c in range(n):
            peers[(r, c)] = ([(r, cc) for cc in range(n) if cc != c] +
                             [(rr, c) for rr in range(n) if rr != r])
    # singleton cages: pre-assign
    def propagate(dom):
        """dom: dict cell->bitmask. Mutate until fixpoint; False if empty."""
        changed = True
        while changed:
            changed = False
            # row/col: singleton assignment removes value from peers;
            # hidden single: value in exactly one cell of a row/col is fixed.
            for r in range(n):
                for c in range(n):
                    d = dom[(r, c)]
                    if d == 0: return False
                    if d & (d - 1) == 0:  # singleton
                        for p in peers[(r, c)]:
                            if dom[p] & d:
                                nd = dom[p] & ~d
                                if nd == 0: return False
                                dom[p] = nd; changed = True
            # hidden singles in rows and columns
            for line in ([[(r, c) for c in range(n)] for r in range(n)] +
                         [[(r, c) for r in range(n)] for c in range(n)]):
                for v in range(n):
                    bit = 1 << v
                    places = [cell for cell in line if dom[cell] & bit]
                    if not places: return False
                    if len(places) == 1 and dom[places[0]] != bit:
                        dom[places[0]] = bit; changed = True
            # cage tuple filtering
            for ci, (op, target, cells) in enumerate(cages):
                alive = []
                for tup in cage_tuples[ci]:
                    if all(dom[cell] & (1 << (v - 1)) for cell, v in zip(cells, tup)):
                        alive.append(tup)
                if not alive: return False
                for idx, cell in enumerate(cells):
                    union = 0
                    for tup in alive:
                        union |= 1 << (tup[idx] - 1)
                    if dom[cell] & ~union:
                        nd = dom[cell] & union
                        if nd == 0: return False
                        dom[cell] = nd; changed = True
        return True
    dom = {cell: full for cell in cell_cage}
    if not propagate(dom):
        return None
    def search(dom):
        # MRV
        best = None; best_cnt = n + 1
        for cell, d in dom.items():
            cnt = d.bit_count()
            if 1 < cnt < best_cnt:
                best = cell; best_cnt = cnt
        if best is None:
            return dom
        for v in range(n):
            if dom[best] & (1 << v):
                nd = dict(dom); nd[best] = 1 << v
                if propagate(nd):
                    r = search(nd)
                    if r is not None: return r
        return None
    sol = search(dom)
    if sol is None: return None
    grid = [[0] * n for _ in range(n)]
    for (r, c), d in sol.items():
        grid[r][c] = d.bit_length()
    return grid

def solve_text(data):
    toks = data.split()
    if not toks: return ""
    pos = 0
    t = int(toks[pos]); pos += 1
    out = []
    for _ in range(t):
        n = int(toks[pos]); k = int(toks[pos + 1]); pos += 2
        cages = []
        for _ in range(k):
            op = toks[pos]; target = int(toks[pos + 1]); m = int(toks[pos + 2]); pos += 3
            cells = []
            for _ in range(m):
                cells.append((int(toks[pos]), int(toks[pos + 1]))); pos += 2
            cages.append((op, target, cells))
        grid = solve_one(n, cages)
        if grid is None:
            out.append(''.join('0' * n for _ in range(n)))
        else:
            out.append(''.join(str(grid[r][c]) for r in range(n) for c in range(n)))
    return '\n'.join(out) + '\n'

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if os.path.isdir(in_dir):
        for name in sorted(os.listdir(in_dir)):
            if not name.endswith(".in"): continue
            with open(os.path.join(in_dir, name), "rb") as fh:
                data = fh.read().decode()
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
                fh.write(solve_text(data))
        return
    sys.stdout.write(solve_text(sys.stdin.read()))

if __name__ == "__main__":
    main()
