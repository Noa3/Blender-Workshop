"""Measure grayscale ink density and verify the Freestyle bypass controls."""
import hashlib
import json
from pathlib import Path
from PIL import Image

D = Path(__file__).resolve().parent
N = 480 * 480


def read(name):
    path = D / (name + '.png')
    with Image.open(path) as im:
        assert im.size == (480, 480) and im.mode == 'RGB', (name, im.size, im.mode)
        a, g, b = (im.getchannel(ch).tobytes() for ch in 'RGB')
        assert a == g == b, name
    return a, path.stat().st_size


report = {'dimensions_px': [480, 480], 'render': 'Blender 5.3.0 / Cycles CPU / 32 fixed samples',
          'metric': 'Whole-page PNG sRGB-code density: mean(1 - R/255). Near-black area is count(R<=32)/230400. Not physical ink use.',
          'images': {}, 'freestyle_control': {}}
for fixture in ('ring','courier'):
    cache = {}
    for mode in ('poster','halftone','fixed','poster-no-ink'):
        name = f'{fixture}-{mode}'
        a, size = read(name)
        assert len(a) == N
        assert all(a[y*480+x] == 255 for y in (0,479) for x in range(480)), name
        assert all(a[y*480+x] == 255 for x in (0,479) for y in range(480)), name
        if mode == 'poster':
            assert set(sorted(set(a), key=a.count, reverse=True)[:3]) == {0, 158, 255}
        cache[mode] = a
        report['images'][name] = {'byte_size': size, 'red_channel_sha256': hashlib.sha256(a).hexdigest(),
                                  'ink_density_pct': round(100*(1-sum(a)/(N*255)), 4),
                                  'near_black_pct': round(100*sum(r <= 32 for r in a)/N, 4),
                                  'white_pct': round(100*a.count(255)/N, 4)}
    assert len({cache[k] for k in ('poster','halftone','fixed')}) == 3
    pairs = list(zip(cache['poster-no-ink'], cache['poster']))
    strong = sum(a-b >= 16 for a,b in pairs)
    lighter = sum(b-a > 2 for a,b in pairs)
    assert strong > 500 and lighter == 0, (fixture,strong,lighter)
    report['freestyle_control'][fixture] = {'darkened_by_at_least_16_codes': strong, 'lightened_by_more_than_2_codes': lighter}
report['image_bytes_all'] = sum(row['byte_size'] for row in report['images'].values())
assert report['image_bytes_all'] <= 1_000_000
(D / 'ink-coverage.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
