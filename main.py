"""Shortest Path Blitz -- fastest exact single-source shortest-path solver.

Reads one case from standard input (fallback: the single ``*.in`` file under
``MAKEFUN_INPUT_DIR``): one line ``N M Q``, then ``M`` lines ``u v w`` for a
directed edge from ``u`` to ``v`` of non-negative integer weight ``w``, then
``Q`` lines ``s t`` per query. Node ids are 0-based; a 1-based case (some id
equals ``N``) is detected and shifted automatically.

Writes one line per query: the exact minimum total weight from ``s`` to
``t``, or ``-1`` when ``t`` is unreachable from ``s``.

Method: one search per distinct query source, grouping all queries that
share a source, with early exit as soon as every target of that source is
settled. A source with a single target is matched by direct comparison on
pop, with no dict at all. Two search engines, picked by the largest edge
weight: 0-1 BFS with a deque when every weight is 0 or 1, otherwise
Dijkstra with a binary heap. In heap mode, once a forward run proves
expensive (thousands of nodes reached) a reverse graph is built lazily --
only when a later lone-target query can actually use it -- and those
queries then run bidirectional Dijkstra (forward heap + backward heap,
stopping when the two frontiers meet), which explores far less of a huge
graph. Distance arrays are fresh per source while the total allocation
stays bounded (n * sources), and otherwise one array is reused with a
touched-list reset, which stays cheap when each run reaches only a small
part of a huge graph.

Python 3.13, standard library only. Deterministic: no wall clock, no
randomness, no hash-order dependence; the same input gives byte-identical
output.
"""

import os
import sys
from collections import deque
from heapq import heappop, heappush

INF = 1 << 62
_BIDIR_POP_LIMIT = 1024
_FRESH_LIMIT = 20_000_000


def _read_input():
    data = sys.stdin.buffer.read()
    if data:
        return data
    folder = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        names = os.listdir(folder)
    except OSError:
        return b""
    for name in names:
        if name.endswith(".in"):
            try:
                with open(os.path.join(folder, name), "rb") as f:
                    return f.read()
            except OSError:
                return b""
    return b""


def main():
    data = _read_input()
    if not data:
        return
    nums = list(map(int, data.split()))
    if len(nums) < 3:
        return
    n = nums[0]
    m = nums[1]
    q = nums[2]
    if q == 0:
        return
    if n <= 0:
        sys.stdout.write("\n".join(["-1"] * q) + "\n")
        return

    # Node ids are 0-based unless some id equals N, which only a 1-based
    # case can contain. (When every id is < N both readings agree on all
    # labels that occur, so no other case needs shifting.)
    top = -1
    if m:
        a = max(nums[3:3 + 3 * m:3])
        b = max(nums[4:3 + 3 * m:3])
        top = a if a > b else b
    if q:
        c = max(nums[3 + 3 * m:3 + 3 * m + 2 * q])
        if c > top:
            top = c
    off = 1 if top == n else 0
    maxw = max(nums[5:3 + 3 * m:3]) if m else 0

    # Forward adjacency: one list of (neighbour, weight) tuples per node.
    adj = [[] for _ in range(n)]
    idx = 3
    for _ in range(m):
        u = nums[idx] - off
        v = nums[idx + 1] - off
        w = nums[idx + 2]
        idx += 3
        adj[u].append((v, w))

    # Group queries by source; s == t answers itself with 0.
    ans = [-1] * q
    groups = {}
    qi = 3 + 3 * m
    for k in range(q):
        s = nums[qi] - off
        t = nums[qi + 1] - off
        qi += 2
        if s == t:
            ans[k] = 0
        else:
            g = groups.get(s)
            if g is None:
                groups[s] = [(t, k)]
            else:
                g.append((t, k))
    del nums

    if groups:
        # Fresh distance arrays per source while the total allocation
        # stays bounded; otherwise one reused array with a touched-list
        # reset. use_touched is False exactly in fresh mode.
        fresh = n * len(groups) <= _FRESH_LIMIT
        use_touched = not fresh
        dist = [INF] * n
        distb = [INF] * n
        touched = []
        touchedb = []
        radj = None
        need_radj = False

        if maxw <= 1:
            # 0-1 BFS with a deque: same grouping and early exit, no heap.
            for s, qlist in groups.items():
                if len(qlist) == 1:
                    t0 = qlist[0][0]
                    ks = (qlist[0][1],)
                    pending = None
                    remaining = 1
                else:
                    pending = {}
                    for t, k in qlist:
                        lst = pending.get(t)
                        if lst is None:
                            pending[t] = [k]
                        else:
                            lst.append(k)
                    t0, ks = -1, None
                    remaining = len(pending)
                if fresh:
                    dist = [INF] * n
                dist[s] = 0
                if use_touched:
                    touched.append(s)
                dq = deque((s,))
                append = dq.append
                appendleft = dq.appendleft
                popleft = dq.popleft
                while dq:
                    u = popleft()
                    d = dist[u]
                    if u == t0:
                        for k in ks:
                            ans[k] = d
                        break
                    if ks is None:
                        lst = pending.pop(u, None)
                        if lst is not None:
                            for k in lst:
                                ans[k] = d
                            remaining -= 1
                            if remaining == 0:
                                break
                    for v, w in adj[u]:
                        nd = d + w
                        if nd < dist[v]:
                            if use_touched and dist[v] == INF:
                                touched.append(v)
                            dist[v] = nd
                            if w:
                                append(v)
                            else:
                                appendleft(v)
                if use_touched:
                    for v in touched:
                        dist[v] = INF
                    touched.clear()
        else:
            for s, qlist in groups.items():
                if len(qlist) == 1:
                    # Lone query: no dict at all, target matched directly.
                    t0 = qlist[0][0]
                    ks = (qlist[0][1],)
                    pending = None
                    remaining = 1
                else:
                    # pending: distinct target -> query indices asking for it.
                    pending = {}
                    for t, k in qlist:
                        lst = pending.get(t)
                        if lst is None:
                            pending[t] = [k]
                        else:
                            lst.append(k)
                    t0, ks = -1, None
                    remaining = len(pending)

                if ks is not None and need_radj and radj is None:
                    # A previous expensive run asked for the reverse
                    # graph, and this lone-target query is the first that
                    # can use it: build it now, never before.
                    radj = [[] for _ in range(n)]
                    for u, outs in enumerate(adj):
                        for v, w in outs:
                            radj[v].append((u, w))
                    need_radj = False

                if ks is not None and radj is not None:
                    # Bidirectional Dijkstra for a lone target.
                    if fresh:
                        dist = [INF] * n
                        distb = [INF] * n
                    dist[s] = 0
                    if use_touched:
                        touched.append(s)
                    distb[t0] = 0
                    if use_touched:
                        touchedb.append(t0)
                    hf = [(0, s)]
                    hb = [(0, t0)]
                    best = INF
                    while hf and hb:
                        if hf[0][0] <= hb[0][0]:
                            d, u = heappop(hf)
                            if d != dist[u]:
                                continue
                            if d + hb[0][0] >= best:
                                break
                            db = distb[u]
                            if db != INF:
                                cand = d + db
                                if cand < best:
                                    best = cand
                            for v, w in adj[u]:
                                nd = d + w
                                if nd < dist[v]:
                                    if use_touched and dist[v] == INF:
                                        touched.append(v)
                                    dist[v] = nd
                                    heappush(hf, (nd, v))
                                    dbv = distb[v]
                                    if dbv != INF:
                                        cand = nd + dbv
                                        if cand < best:
                                            best = cand
                        else:
                            d, u = heappop(hb)
                            if d != distb[u]:
                                continue
                            if d + hf[0][0] >= best:
                                break
                            df = dist[u]
                            if df != INF:
                                cand = d + df
                                if cand < best:
                                    best = cand
                            for v, w in radj[u]:
                                nd = d + w
                                if nd < distb[v]:
                                    if use_touched and distb[v] == INF:
                                        touchedb.append(v)
                                    distb[v] = nd
                                    heappush(hb, (nd, v))
                                    dfv = dist[v]
                                    if dfv != INF:
                                        cand = nd + dfv
                                        if cand < best:
                                            best = cand
                    if best != INF:
                        for k in ks:
                            ans[k] = best
                    if use_touched:
                        for v in touched:
                            dist[v] = INF
                        touched.clear()
                        for v in touchedb:
                            distb[v] = INF
                        touchedb.clear()
                    continue

                # Forward Dijkstra with early exit once every target
                # settles. A lone target is matched by direct comparison
                # (t0); several targets go through the pending dict.
                if fresh:
                    dist = [INF] * n
                dist[s] = 0
                if use_touched:
                    touched.append(s)
                heap = [(0, s)]
                while heap:
                    d, u = heappop(heap)
                    if d != dist[u]:
                        continue
                    if u == t0:
                        for k in ks:
                            ans[k] = d
                        break
                    if ks is None:
                        lst = pending.pop(u, None)
                        if lst is not None:
                            for k in lst:
                                ans[k] = d
                            remaining -= 1
                            if remaining == 0:
                                break
                    for v, w in adj[u]:
                        nd = d + w
                        if nd < dist[v]:
                            if use_touched and dist[v] == INF:
                                touched.append(v)
                            dist[v] = nd
                            heappush(heap, (nd, v))
                if radj is None:
                    reached = (len(touched) if use_touched
                               else n - dist.count(INF))
                    if reached > _BIDIR_POP_LIMIT:
                        need_radj = True
                if use_touched:
                    for v in touched:
                        dist[v] = INF
                    touched.clear()

    sys.stdout.write("\n".join(map(str, ans)) + "\n")


if __name__ == "__main__":
    main()
