# KenKen solver: cage value-tuple enumeration (row/col-distinct within a
# cage) + bitmask candidate propagation (cage tuples, row/col singles and
# hidden singles) + MRV branching. stdlib only.
import os, sys

_TUPLE_CACHE = {}

def _cage_tuples(op, target, cells, n):
    """All value tuples (one per cell, in listed order) meeting op/target
    and with distinct values on cells sharing a row or column."""
    key = (op, target, cells, n)
    got = _TUPLE_CACHE.get(key)
    if got is not None:
        return got[0]
    m = len(cells)
    out = []
    if op == '=':
        out = [(target,)] if 1 <= target <= n else []
    elif m == 2 and op in ('-', '/'):
        r0, c0 = cells[0]
        r1, c1 = cells[1]
        same = r0 == r1 or c0 == c1
        for a in range(1, n + 1):
            for b in range(1, n + 1):
                if same and a == b:
                    continue
                if op == '-':
                    if abs(a - b) == target:
                        out.append((a, b))
                else:
                    hi, lo = (a, b) if a >= b else (b, a)
                    if lo and hi % lo == 0 and hi // lo == target:
                        out.append((a, b))
    else:
        # '+' or '*' (m >= 2); recursive with sum/product pruning.
        assign = [0] * m
        def rec(k, acc):
            if k == m:
                if acc == target:
                    out.append(tuple(assign))
                return
            r, c = cells[k]
            for v in range(1, n + 1):
                ok = True
                for j in range(k):
                    if assign[j] == v and (cells[j][0] == r or cells[j][1] == c):
                        ok = False
                        break
                if not ok:
                    continue
                if op == '+':
                    na = acc + v
                    if na > target or na + (m - k - 1) > target:
                        continue
                else:  # '*'
                    na = acc * v
                    if na > target or target % na:
                        continue
                assign[k] = v
                rec(k + 1, na)
                assign[k] = 0
        rec(0, 0 if op == '+' else 1)
    _TUPLE_CACHE[key] = (out, [tuple(1 << (v - 1) for v in t) for t in out])
    return out

class _Solver:
    def __init__(self, n, cages):
        self.n = n
        self.full = (1 << n) - 1
        self.cages = []  # (cell_indices tuple, tuples as list of value-bit tuples)
        for op, target, cells in cages:
            _cage_tuples(op, target, tuple(cells), n)
            _bits = _TUPLE_CACHE[(op, target, tuple(cells), n)][1]
            self.cages.append((tuple(r * n + c for r, c in cells), _bits))
        self.units = []
        for r in range(n):
            self.units.append([r * n + c for c in range(n)])
        for c in range(n):
            self.units.append([r * n + c for r in range(n)])

    def _propagate(self, masks, cached=None):
        """Mutate masks (list of bit ints) to a fixpoint; return False on
        contradiction, True otherwise. `cached` maps cage index -> tuple
        list already filtered against the current masks (masks only shrink,
        so a cached list stays valid); updated in place."""
        n = self.n
        stamp = {}
        changed = True
        while changed:
            changed = False
            for ci, (cells, tuples) in enumerate(self.cages):
                if cached is not None and cached[ci] is not None:
                    tuples = cached[ci]
                if not tuples:
                    return False
                st = stamp.get(ci)
                cm = tuple(masks[c] for c in cells)
                if st is not None and cm == st:
                    continue
                kept = []
                for t in tuples:
                    ok = True
                    for k, cmk in enumerate(cm):
                        if not t[k] & cmk:
                            ok = False
                            break
                    if ok:
                        kept.append(t)
                if cached is not None:
                    cached[ci] = kept
                stamp[ci] = cm
                if not kept:
                    return False
                for k, cell in enumerate(cells):
                    union = 0
                    for t in kept:
                        union |= t[k]
                    if union != masks[cell]:
                        if not union:
                            return False
                        masks[cell] = union
                        changed = True
            cage_changed = changed
            for unit in self.units:
                for cell in unit:
                    m = masks[cell]
                    if m == 0:
                        return False
                    if m & (m - 1) == 0:  # singleton: strip from unit peers
                        for peer in unit:
                            if peer != cell and masks[peer] & m:
                                nm = masks[peer] & ~m
                                if not nm:
                                    return False
                                masks[peer] = nm
                                changed = True
                if not cage_changed and not changed:
                    continue
                if all(masks[cell] & (masks[cell] - 1) == 0 for cell in unit):
                    continue
                for v in range(n):
                    bit = 1 << v
                    cnt = 0
                    only = -1
                    for cell in unit:
                        if masks[cell] & bit:
                            cnt += 1
                            only = cell
                            if cnt > 1:
                                break
                    if not cnt:
                        return False
                    if cnt == 1 and masks[only] != bit:
                        masks[only] = bit
                        changed = True
        return True

    def solve(self):
        masks = [self.full] * (self.n * self.n)
        if not self._propagate(masks, [None] * len(self.cages)):
            return None
        return self._search(masks, [None] * len(self.cages))

    def _search(self, masks, cached):
        best_cell = -1
        best_cnt = self.n + 1
        for cell, m in enumerate(masks):
            if m & (m - 1):  # not singleton
                cnt = m.bit_count()
                if cnt < best_cnt:
                    best_cnt = cnt
                    best_cell = cell
                    if cnt == 2:
                        break
        if best_cell < 0:
            return masks
        m = masks[best_cell]
        v = 1
        while m:
            if m & 1:
                trial = list(masks)
                trial[best_cell] = 1 << (v - 1)
                tcached = list(cached)
                if self._propagate(trial, tcached):
                    r = self._search(trial, tcached)
                    if r is not None:
                        return r
            m >>= 1
            v += 1
        return None

def solve_puzzle(n, cages):
    sol = _Solver(n, cages).solve()
    if sol is None:
        return ""
    return "".join(str(sol[idx].bit_length()) for idx in range(n * n))

def solve_text(data):
    lines = data.splitlines()
    if not lines:
        return ""
    t = int(lines[0].split()[0])
    pos = 1
    out = []
    for _ in range(t):
        while pos < len(lines) and not lines[pos].strip():
            pos += 1
        n, k = map(int, lines[pos].split())
        pos += 1
        cages = []
        for _ in range(k):
            parts = lines[pos].split()
            pos += 1
            op = parts[0]
            target = int(parts[1])
            m = int(parts[2])
            cells = [(int(parts[3 + 2 * i]), int(parts[4 + 2 * i]))
                     for i in range(m)]
            cages.append((op, target, cells))
        out.append(solve_puzzle(n, cages))
    return "\n".join(out) + ("\n" if out else "")

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if os.path.isdir(in_dir):
        for name in sorted(os.listdir(in_dir)):
            if not name.endswith(".in"):
                continue
            with open(os.path.join(in_dir, name), "rb") as fh:
                data = fh.read().decode()
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
                fh.write(solve_text(data))
        return
    sys.stdout.write(solve_text(sys.stdin.read()))

if __name__ == "__main__":
    main()
