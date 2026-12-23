#!/usr/bin/env python3
"""Slitherlink exact solver (stdlib only) - propagation + DFS with trail/undo.

Input : first line "R C"; then R lines of C chars ('.' blank, '0'-'3' clue)
Output: 2R+1 lines, horizontal-edge row first, interleaved.

Protocol: with no argument the puzzle is read from the only .in file in
$MAKEFUN_INPUT_DIR (default /input) and the answer is written to
$MAKEFUN_OUTPUT_DIR/<id>.out (default /output). With an argument, that file
is read and the answer goes to stdout (handy for local runs).
"""
import os
import sys

UNK, ON, OFF = 0, 1, 2


def read_task():
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8", newline="") as f:
            return f.read(), None
    ind = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = sorted(n for n in os.listdir(ind) if n.endswith(".in"))[0]
    with open(os.path.join(ind, name), "r", encoding="utf-8", newline="") as f:
        text = f.read()
    os.makedirs(outd, exist_ok=True)
    return text, os.path.join(outd, name[:-3] + ".out")


def parse(text):
    lines = text.split("\n")
    R, C = map(int, lines[0].split())
    grid = [[(-1 if ch == "." else int(ch)) for ch in lines[1 + r][:C]] for r in range(R)]
    return R, C, grid


class Solver:
    def __init__(self, R, C, grid):
        self.R, self.C = R, C
        HN = (R + 1) * C
        VW = C + 1
        E = HN + R * VW
        self.E = E
        self.hid = lambda r, c: r * C + c
        self.vid = lambda r, c: HN + r * VW + c

        vids = C + 1
        self.vcount = (R + 1) * vids
        self.eu = [0] * E
        self.ev = [0] * E
        for r in range(R + 1):
            for c in range(C):
                e = r * C + c
                self.eu[e] = r * vids + c
                self.ev[e] = r * vids + c + 1
        for r in range(R):
            for c in range(C + 1):
                e = HN + r * VW + c
                self.eu[e] = r * vids + c
                self.ev[e] = (r + 1) * vids + c

        con_edges, ctype, ctarget = [], [], []
        for r in range(R):
            for c in range(C):
                k = grid[r][c]
                if k >= 0:
                    con_edges.append((self.hid(r, c), self.hid(r + 1, c),
                                      self.vid(r, c), self.vid(r, c + 1)))
                    ctype.append(0)
                    ctarget.append(k)
        for r in range(R + 1):
            for c in range(C + 1):
                es = []
                if c > 0:
                    es.append(self.hid(r, c - 1))
                if c < C:
                    es.append(self.hid(r, c))
                if r > 0:
                    es.append(self.vid(r - 1, c))
                if r < R:
                    es.append(self.vid(r, c))
                if len(es) >= 2:
                    con_edges.append(tuple(es))
                    ctype.append(1)
                    ctarget.append(2)
        self.con_edges = con_edges
        self.ctype = ctype
        self.ctarget = ctarget
        self.NC = len(con_edges)
        edge_cons = [[] for _ in range(E)]
        for ci, es in enumerate(con_edges):
            for e in es:
                edge_cons[e].append(ci)
        self.edge_cons = edge_cons
        self.ncons = [len(es) for es in con_edges]

        # state tetap (dipakai ulang tiap pencarian)
        self.st = [UNK] * E
        self.onc = [0] * self.NC
        self.unkc = self.ncons[:]
        self.parent = list(range(self.vcount))
        self.comp = [1] * self.vcount
        self.trail = []
        self.count = 0
        self.closed = False
        self.sol = None

    # ---------------- primitif dengan trail ----------------
    def find(self, x):
        p = self.parent
        while p[x] != x:
            x = p[x]
        return x

    def set_edge(self, e, val, queue):
        st = self.st
        cur = st[e]
        if cur != UNK:
            return cur == val
        tr = self.trail
        tr.append((0, e, cur))
        st[e] = val
        if val == ON:
            if self.closed:
                return False
            u = self.find(self.eu[e])
            v = self.find(self.ev[e])
            if u == v:
                if self.count + 1 != self.comp[u]:
                    return False
                self.closed = True
            else:
                p = self.parent
                if self.comp[u] < self.comp[v]:
                    u, v = v, u
                tr.append((3, v, p[v]))
                p[v] = u
                tr.append((4, u, self.comp[u]))
                self.comp[u] += self.comp[v]
            self.count += 1
        onc = self.onc
        unkc = self.unkc
        for c in self.edge_cons[e]:
            tr.append((1, c, unkc[c]))
            unkc[c] -= 1
            if val == ON:
                tr.append((2, c, onc[c]))
                onc[c] += 1
            queue.append(c)
        return True

    def undo(self, mark):
        st, onc, unkc, parent, comp, tr = self.st, self.onc, self.unkc, self.parent, self.comp, self.trail
        while len(tr) > mark:
            kind, idx, old = tr.pop()
            if kind == 0:
                st[idx] = old
            elif kind == 1:
                unkc[idx] = old
            elif kind == 2:
                onc[idx] = old
            elif kind == 3:
                parent[idx] = old
            else:
                comp[idx] = old

    def propagate(self, queue):
        st, onc, unkc = self.st, self.onc, self.unkc
        ctype, ctarget, con_edges = self.ctype, self.ctarget, self.con_edges
        qi = 0
        while qi < len(queue):
            ci = queue[qi]
            qi += 1
            on = onc[ci]
            unk = unkc[ci]
            if ctype[ci] == 0:
                k = ctarget[ci]
                if on > k or on + unk < k:
                    return False
                if unk:
                    if on == k:
                        for e in con_edges[ci]:
                            if st[e] == UNK and not self.set_edge(e, OFF, queue):
                                return False
                    elif on + unk == k:
                        for e in con_edges[ci]:
                            if st[e] == UNK and not self.set_edge(e, ON, queue):
                                return False
            else:
                if on > 2:
                    return False
                if on == 2:
                    if unk:
                        for e in con_edges[ci]:
                            if st[e] == UNK and not self.set_edge(e, OFF, queue):
                                return False
                elif on == 1:
                    if unk == 0:
                        return False
                    if unk == 1:
                        for e in con_edges[ci]:
                            if st[e] == UNK and not self.set_edge(e, ON, queue):
                                return False
                    elif unk == 2 and not self.closed:
                        # jangan menutup loop selama masih ada edge unknown lain
                        cand = [e for e in con_edges[ci] if st[e] == UNK]
                        if len(cand) == 2:
                            a, b = cand
                            if self.find(self.eu[a]) == self.find(self.ev[a]) and self.count + 1 != self.comp[self.find(self.eu[a])]:
                                if not self.set_edge(a, OFF, queue):
                                    return False
                            elif self.find(self.eu[b]) == self.find(self.ev[b]) and self.count + 1 != self.comp[self.find(self.eu[b])]:
                                if not self.set_edge(b, OFF, queue):
                                    return False
                elif on == 0 and unk == 1:
                    for e in con_edges[ci]:
                        if st[e] == UNK and not self.set_edge(e, OFF, queue):
                            return False
        return True

    def choose(self):
        """Edge terbaik untuk ditebak: perpanjang path dulu, lalu constraint tersempit."""
        st, onc, unkc = self.st, self.onc, self.unkc
        # 1) vertex dengan degree 1 -> perpanjang path
        best = -1
        bestscore = 1 << 30
        for ci in range(self.NC):
            unk = unkc[ci]
            if unk == 0:
                continue
            if self.ctype[ci] == 1 and onc[ci] == 1:
                score = unk - 2  # utamakan unk kecil, preferensikan path
            else:
                score = unk
            if score < bestscore:
                bestscore = score
                for e in self.con_edges[ci]:
                    if st[e] == UNK:
                        best = e
                        break
        return best

    def dfs(self, first=False):
        queue = list(range(self.NC)) if first else self.queue
        if not self.propagate(queue):
            return False
        if self.closed:
            for ci in range(self.NC):
                if self.ctype[ci] == 0 and self.onc[ci] != self.ctarget[ci]:
                    return False
            self.sol = self.st[:]
            return True
        e = self.choose()
        if e < 0:
            return False
        save_count, save_closed = self.count, self.closed
        for val in (ON, OFF):
            mark = len(self.trail)
            q = []
            self.queue = q
            if self.set_edge(e, val, q) and self.dfs():
                return True
            self.undo(mark)
            self.count, self.closed = save_count, save_closed
        return False

    def solve(self):
        self.queue = []
        if not self.dfs(first=True):
            return None
        st = self.sol
        R, C = self.R, self.C
        H = [[st[self.hid(r, c)] == ON for c in range(C)] for r in range(R + 1)]
        V = [[st[self.vid(r, c)] == ON for c in range(C + 1)] for r in range(R)]
        return H, V


def render(R, C, H, V):
    out = []
    for r in range(R):
        out.append("".join("-" if H[r][c] else "." for c in range(C)))
        out.append("".join("|" if V[r][c] else "." for c in range(C + 1)))
    out.append("".join("-" if H[R][c] else "." for c in range(C)))
    return "\n".join(out) + "\n"


def main():
    text, outpath = read_task()
    R, C, grid = parse(text)
    res = Solver(R, C, grid).solve()
    body = render(R, C, *res) if res else ""
    if outpath is None:
        sys.stdout.write(body)
    else:
        with open(outpath, "w", encoding="utf-8", newline="") as f:
            f.write(body)


if __name__ == "__main__":
    main()
