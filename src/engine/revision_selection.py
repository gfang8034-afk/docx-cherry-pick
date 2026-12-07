"""Prove which ordered Word revisions implement one source text change.

Word supplies all locations. This module only assigns existing revisions to a
source change, preserving adjacent delete/insert pairs as indivisible groups.
"""
from functools import lru_cache


def groups(rows, context, guard):
    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        next_row = rows[i+1] if i+1 < len(rows) else None
        paired = (row['type'] == 2 and next_row and next_row['type'] == 1
                  and row['end'] == next_row['start'])
        if paired:
            removed, added = row['text'], next_row['text']
            ids, owner = (i+1,i+2), next_row
            i += 2
        else:
            removed = row['text'] if row['type'] == 2 else ''
            added = row['text'] if row['type'] == 1 else ''
            ids, owner = (i+1,), row
            i += 1
        if owner['context'] != context or not (removed or added) or removed == added:
            continue
        if guard(removed) or guard(added) or any(c in removed+added for c in '\r\x07'):
            continue
        result.append((removed, added, ids))
    return result


def assignments(before, after, candidates):
    """Return at most two complete proofs. Two means ambiguous, never partial.

    A proof must reconstruct the entire source before/after pair, preserving
    all intervening text. Short tokens are allowed only inside such a proof.
    """
    if before == after or len(candidates) > 128:
        return ()

    @lru_cache(maxsize=8192)
    def solve(i, x, y):
        if i == len(candidates):
            return ((),) if before[x:] == after[y:] else ()
        old, new, ids = candidates[i]
        results = list(solve(i+1,x,y))
        if len(results) >= 2:
            return tuple(results[:2])
        start = x
        while start <= len(before):
            pos = before.find(old,start) if old else start
            if pos < 0:
                break
            new_pos = y+pos-x
            if (before[x:pos] == after[y:new_pos]
                    and after[new_pos:new_pos+len(new)] == new):
                for tail in solve(i+1,pos+len(old),new_pos+len(new)):
                    results.append(((i,pos,new_pos),)+tail)
                    if len(results) >= 2:
                        return tuple(results)
            start = pos+1
        return tuple(results)

    return tuple([n for i,_,_ in proof for n in candidates[i][2]] for proof in solve(0,0,0))
