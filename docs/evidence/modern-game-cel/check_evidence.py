"""Check the paired-output contract without Blender, OpenImageIO or NumPy."""
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
p = folder / 'measurements.json'
assert p.is_file(), 'Missing measured three-pose study'
m = json.loads(p.read_text())
assert m['setup']['engine'] == 'CYCLES' and m['setup']['device'] == 'CPU'
assert m['setup']['blender'] == '5.3.0' and m['setup']['denoise'] is False
assert [p['yaw_deg'] for p in m['pairs']] == [-28, 0, 28]
assert len(set(p['camera_key_signature'] for p in m['pairs'])) == 1
for pair in m['pairs']:
    assert pair['aov_max_abs_delta'] == 0, 'A/B changed the UV, coverage or lit decision'
    for control in ('non_face', 'lit_face'):
        c = pair['controls'][control]
        assert c['n'] >= 64 and c['max_abs_rgb8'] <= 1, f'{control} changed or empty'
    for region in ('cheek', 'jaw', 'temple'):
        v = pair['shadow'][region]
        assert v['n'] >= 24, f'Too few deep-shadow samples in {region}: {v["n"]}'
        assert v['mean_delta_Cab'] > 20, f'{region} did not gain shadow chroma'
        assert abs(v['mean_delta_Lstar']) < 1, f'{region} changed brightness rather than just chroma'
assert len({p['shadow']['cheek']['n'] for p in m['pairs']}) == 3, 'Yaw did not change visible shadow coverage'
assert m['negative_control']['rejected'] and 'chroma' in m['negative_control']['reason'].lower()
from PIL import Image
with Image.open(folder / 'comparison.png') as image:
    assert max(image.size) <= 512
    assert image.size == tuple(m['delivery']['grid_size_px'])
    image.verify()
assert (folder / 'comparison.png').stat().st_size <= 1_000_000
print('PASS: three cold render pairs, matched masks, three measured shadow regions, invariant controls, rejected no-op and bounded grid.')
