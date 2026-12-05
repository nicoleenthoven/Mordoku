import random, json, sys

ROOMS = ["KKKGWW",
         "KKKGWW",
         "EEEGWW",
         "EEEZZZ",
         "CCCZZZ",
         "CCCZZZ"]
ROOM_NAMES = {"K": "Keuken", "G": "Gang", "W": "Woonkamer", "E": "Eetkamer", "Z": "Slaapkamer", "C": "Kantoor"}
FURN = {(0, 0): "plant", (1, 1): "tafel", (1, 2): "stoel", (0, 3): "plant", (2, 3): "kleed",
        (0, 4): "haard", (1, 5): "bank", (2, 4): "tafel", (0, 5): "plant",
        (2, 0): "tafel", (2, 1): "stoel", (3, 2): "stoel",
        (3, 3): "bed", (5, 5): "plant", (4, 4): "kleed", (3, 5): "stoel",
        (4, 0): "tafel", (4, 1): "stoel", (5, 2): "plant", (5, 3): "kleed"}
N = 6
PEOPLE = ["Kapitein Kruidnoot", "Jesse", "Juliette", "Sophie", "Madelon", "Sinterklaas"]
CELLS = [(r, c) for r in range(N) for c in range(N)]
room_of = lambda cell: ROOMS[cell[0]][cell[1]]
ITEM_ON = ["stoel", "bank", "bed", "kleed"]
ITEM_ADJ = ["stoel", "tafel", "plant", "bank", "haard", "bed"]


def nbrs(cell):
    r, c = cell
    return [(r + dr, c + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))]


def at_wall(cell):
    for n in nbrs(cell):
        if not (0 <= n[0] < N and 0 <= n[1] < N) or room_of(n) != room_of(cell):
            return True
    return False


def adj(cell, t):
    return any(FURN.get(n) == t for n in nbrs(cell))


# clue = (kind, arg)
def unary_ok(cl, cell):
    k, a = cl
    if k == "adj": return adj(cell, a)
    if k == "on": return FURN.get(cell) == a
    if k == "wall": return at_wall(cell)
    if k == "nowall": return not at_wall(cell)
    if k == "room": return room_of(cell) == a
    return True


def rel_ok(cl, p, pos):
    k, a = cl
    me = pos[p]
    if k == "alone": return sum(1 for q in range(len(pos)) if room_of(pos[q]) == room_of(me)) == 1
    if k == "with": return room_of(pos[a]) == room_of(me)
    if k == "above": return me[0] < pos[a][0]
    if k == "left": return me[1] < pos[a][1]
    if k == "only_on": return FURN.get(me) == a and all(FURN.get(pos[q]) != a for q in range(len(pos)) if q != p)
    return True


UNARY = {"adj", "on", "wall", "nowall", "room"}


def victim_rule(pos):
    return sum(1 for q in range(len(pos)) if room_of(pos[q]) == room_of(pos[0])) == 2


def count(clues, limit=2):
    allowed = []
    for p in range(len(PEOPLE)):
        cs = [cl for cl in clues[p] if cl[0] in UNARY]
        allowed.append([c for c in CELLS if all(unary_ok(cl, c) for cl in cs)])
    order = sorted(range(len(PEOPLE)), key=lambda p: len(allowed[p]))
    pos = [None] * len(PEOPLE)
    found = [0]

    def rec(i, rows, cols):
        if found[0] >= limit: return
        if i == len(order):
            if victim_rule(pos) and all(rel_ok(cl, p, pos) for p in range(len(PEOPLE)) for cl in clues[p] if cl[0] not in UNARY):
                found[0] += 1
            return
        p = order[i]
        for c in allowed[p]:
            if c[0] in rows or c[1] in cols: continue
            pos[p] = c
            rec(i + 1, rows | {c[0]}, cols | {c[1]})
        pos[p] = None

    rec(0, frozenset(), frozenset())
    return found[0]


def true_clues(p, pos):
    out = []
    me = pos[p]
    for t in ITEM_ADJ:
        if adj(me, t): out.append(("adj", t))
    for t in ITEM_ON:
        if FURN.get(me) == t:
            out.append(("on", t))
            if all(FURN.get(pos[q]) != t for q in range(len(pos)) if q != p): out.append(("only_on", t))
    out.append(("wall", None) if at_wall(me) else ("nowall", None))
    out = [(k, a) for k, a in out]
    out.append(("room", room_of(me)))
    if sum(1 for q in range(len(pos)) if room_of(pos[q]) == room_of(me)) == 1: out.append(("alone", None))
    for q in range(len(pos)):
        if q == p: continue
        if room_of(pos[q]) == room_of(me): out.append(("with", q))
        if me[0] < pos[q][0]: out.append(("above", q))
        if me[1] < pos[q][1]: out.append(("left", q))
    return out


def text(cl):
    k, a = cl
    art = {"stoel": "een stoel", "tafel": "een tafel", "plant": "een plant", "bank": "een bank", "haard": "de haard", "bed": "een bed", "kleed": "een kleed"}
    if k == "adj": return "Zat naast %s." % art[a]
    if k == "on": return "Stond op een kleed." if a == "kleed" else "Zat op %s." % art[a]
    if k == "only_on": return "Was de enige die op een kleed stond." if a == "kleed" else "Was de enige die op %s zat." % art[a]
    if k == "wall": return "Stond naast een muur."
    if k == "nowall": return "Stond niet naast een muur."
    if k == "room": return "Was in de %s." % ROOM_NAMES[a]
    if k == "alone": return "Was alleen in de kamer."
    if k == "with": return "Was in dezelfde kamer als %s." % PEOPLE[a]
    if k == "above": return "Stond hoger op de plattegrond dan %s." % PEOPLE[a]
    if k == "left": return "Stond links van %s op de plattegrond." % PEOPLE[a]


def make(seed):
    rnd = random.Random(seed)
    cols = list(range(N)); rows = list(range(N))
    rnd.shuffle(cols); rnd.shuffle(rows)
    pos = [(rows[i], cols[i]) for i in range(N)]
    if not victim_rule(pos): return None
    others = [q for q in range(1, N) if room_of(pos[q]) == room_of(pos[0])]
    culprit = others[0]
    if PEOPLE[culprit] != "Sophie": return None
    pools = [true_clues(p, pos) for p in range(N)]
    clues = [[] for _ in range(N)]
    for p in range(1, N):
        # varied: avoid the weakest 'room' type as first pick
        clues[p].append(rnd.choice(pools[p]))
    tries = 0
    while count(clues) != 1:
        p = rnd.randrange(1, N)
        cl = rnd.choice(pools[p])
        if cl in clues[p]: continue
        clues[p].append(cl)
        tries += 1
        if tries > 60: return None
    # prune
    for p in range(1, N):
        for cl in list(clues[p]):
            if len(clues[p]) == 1: break
            clues[p].remove(cl)
            if count(clues) != 1: clues[p].append(cl)
    return pos, culprit, clues


if __name__ == "__main__":
    for seed in range(1, 4000):
        r = make(seed)
        if not r: continue
        pos, culprit, clues = r
        if PEOPLE[culprit] != "Sophie": continue
        total = sum(len(c) for c in clues)
        if total > 12 or total < 8: continue
        # every non-victim clue list must not be trivially one-liner room only
        data = {
            "seed": seed,
            "rooms": ROOMS, "roomNames": ROOM_NAMES,
            "furn": [[r_, c_, t] for (r_, c_), t in FURN.items()],
            "people": [{"name": PEOPLE[i], "pos": list(pos[i]), "clues": [text(cl) for cl in clues[i]]} for i in range(N)],
            "culprit": culprit,
        }
        print(json.dumps(data, ensure_ascii=False))
        break
