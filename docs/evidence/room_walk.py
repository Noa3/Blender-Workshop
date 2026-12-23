"""Is an overlap test enough to furnish a room? Evidence for the room-walk section. Standard library only: python3 room_walk.py

A 5 x 4 m room with a 0.9 m door gets eight pieces at random places. A visitor 0.6 m wide starts at the door and should come
within 0.4 m of every piece. All lengths are in metres; a piece is (x0, y0, x1, y1).
"""
from collections import deque
import random

WIDTH, DEPTH, CELL, VISITOR, REACH, DOOR = 5.0, 4.0, .05, .6, .4, (.6, 1.5)      # the door is in the wall y = 0
PIECES = {'bed': (2, 1.6), 'wardrobe': (1.8, .6), 'desk': (1.4, .7), 'table': (1.2, .8), 'chest': (1, .5), 'shelf': (.9, .35),
          'chair': (.5, .5), 'stool': (.4, .4)}
FREE_STANDING = {'table', 'chair', 'stool'}
ROOMS = 200


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def reached(placed):
    """Flood the floor from the door. Returns whether the visitor gets in, and one answer per piece."""
    half, columns, rows = VISITOR / 2, round(WIDTH / CELL), round(DEPTH / CELL)

    def free(i, j):
        x, y = (i + .5) * CELL, (j + .5) * CELL
        if not half <= x <= WIDTH - half or y > DEPTH - half:
            return False
        if y < half and not DOOR[0] + half <= x <= DOOR[1] - half:
            return False
        return not any(p[0] - half < x < p[2] + half and p[1] - half < y < p[3] + half for p in placed)
    queue = deque((i, 0) for i in range(columns) if free(i, 0))
    seen = set(queue)
    while queue:
        i, j = queue.popleft()
        for cell in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if cell not in seen and 0 <= cell[0] < columns and 0 <= cell[1] < rows and free(*cell):
                seen.add(cell)
                queue.append(cell)

    def near(p):
        return any(p[0] - REACH <= (i + .5) * CELL <= p[2] + REACH and p[1] - REACH <= (j + .5) * CELL <= p[3] + REACH for i, j in seen)
    return bool(seen), [near(p) for p in placed]


def furnish(seed, along_walls, walk_test, large_first=True):
    source, placed = random.Random(f'room:{seed}'), []
    for name, (length, width) in sorted(PIECES.items(), key=lambda item: item[1][0] * item[1][1], reverse=large_first):
        for _ in range(300):
            w, d = (length, width) if source.random() < .5 else (width, length)
            side = source.randrange(4) if along_walls and name not in FREE_STANDING else None
            if side is not None:                                                 # the long side against the wall
                w, d = (length, width) if side < 2 else (width, length)
            x, y = source.uniform(0, WIDTH - w), source.uniform(0, DEPTH - d)
            if side is not None:
                x, y = {0: (x, 0), 1: (x, DEPTH - d), 2: (0, y), 3: (WIDTH - w, y)}[side]
            box = x, y, x + w, y + d
            if any(overlaps(box, other) for other in placed):
                continue
            if walk_test and not all(reached([*placed, box])[1]):
                continue
            placed.append(box)
            break
    return placed


def usable(**rules):
    count = 0
    for seed in range(ROOMS):
        placed = furnish(seed, **rules)
        entered, near = reached(placed)
        count += len(placed) == len(PIECES) and entered and all(near)
    return count


if __name__ == '__main__':
    results = {}
    for label, rules in {'overlap test only': dict(along_walls=False, walk_test=False),
                         'storage against the walls': dict(along_walls=True, walk_test=False),
                         'and a walk test after each piece': dict(along_walls=True, walk_test=True),
                         'the same, small pieces first': dict(along_walls=True, walk_test=True, large_first=False)}.items():
        results[label] = usable(**rules)
        print(f'{label}: {results[label]} of {ROOMS} rooms are complete and usable')
    first, _, tested, reverse = results.values()
    if not (first < 10 and tested > 150 > 100 > reverse):
        raise SystemExit('The walk test no longer makes the difference')
    print('ROOM_WALK_OK')
