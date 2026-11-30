"""Verify this scratch handoff and exercise the workshop citation merger on a temporary copy.
Usage: python3 evidence/check_package.py /absolute/path/to/Blender-Workshop
"""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

out = Path(__file__).resolve().parent
root = out.parent
repo = Path(sys.argv[1]).resolve()
command = f'python3 evidence/check_package.py {repo}'

def js(p): return json.loads(p.read_text())
def cli(args):
    r = subprocess.run(args, cwd=root, text=True, capture_output=True, check=True, env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
    return r.stdout.strip()

text = (root/'draft.md').read_text()
assert all(x in text for x in ('source:', 'reproduced:', 'assessed:', 'untested:', 'mesh.custom_normal_layer'))
anchors = re.findall(r'<a name="([a-z0-9-]+)"></a>', text)
assert len(anchors) == len(set(anchors)) and {'arcsys-panel-normals','arcsys-dot-ramp','arcsys-hull','arcsys-delivery-limits'} <= set(anchors)
for label in re.findall(r'\[[^\]]*\]\(([^)]+)\)',text):
    if label.startswith('#'): assert label[1:] in anchors, label
    elif not label.startswith(('https://','http://')): assert (root/label).is_file(),label
rows = [json.loads(line) for line in (root/'sources.jsonl').read_text().splitlines() if line.strip()]
ledger = js(out/'citations.json')['sources']
assert len(rows)==len(ledger)==len({o['url'] for o in rows})
assert all(all(o.get(k) for k in ('url','title','author','date','used_for','status')) and o['url'].startswith('https://') for o in rows)
assert {o['url'] for o in rows}=={o['url'] for o in ledger}
assert set(re.findall(r'\[(\d+)\]',text.split('## Sources')[0]))=={str(r['id']) for r in ledger}
checker=repo/'tools/check_citations.py'; raw=repo/'docs/evidence/citation-ledger.json'
assert checker.is_file() and raw.is_file()
verify = cli(['python3','-B',str(checker),'verify',str(root/'draft.md'),str(out/'citations.json'),'--strict'])
pinned=cli(['git','--no-optional-locks','-C',str(repo),'rev-parse','HEAD'])
# Never run the merge against the actual repository ledger.
with tempfile.TemporaryDirectory(dir=root,prefix='.check-') as stage:
    tmp=Path(stage)/'baseline.json'; tmp.write_bytes(raw.read_bytes())
    merge=json.loads(cli(['python3','-B',str(checker),'merge',str(tmp),str(root/'sources.jsonl')]))
    by_url={r['url']:r['id'] for r in js(tmp)['sources']}
source_map={'provenance':'reproduced: '+command,'baseline_head':pinned,'note':'The workshop merger was run against a scratch copy only. Resolve by URL again after other source merges.',
    'local_to_baseline_merge':[{'draft_id':r['id'],'merged_id':by_url[r['url']],'url':r['url']} for r in ledger]}
(out/'source-id-map.json').write_text(json.dumps(source_map,indent=2,ensure_ascii=False)+'\n')

metrics=js(out/'measurements.json'); img=out/metrics['comparison']['path']; reopen=js(out/'reopen.json')
assert hashlib.sha256(img.read_bytes()).hexdigest()==metrics['comparison']['sha256']
assert metrics['comparison']['tiles_match_input_pixels'] and reopen['cold_render_matches_center_beauty_decoded_rgba'] and (out/reopen['scene']).stat().st_size==reopen['bytes']
assert not reopen['external_images'] and reopen['external_libraries']==0 and reopen['embedded_texts']==0
assets={}
for p in sorted(out.glob('*.png')):
    data=p.read_bytes(); w,h=struct.unpack_from('>II',data,16)
    assert data[:8]==b'\x89PNG\r\n\x1a\n' and len(data)<=1_000_000 and max(w,h)<=512
    assets[p.name]={'raster':[w,h],'bytes':len(data)}
for m in ('smooth','panel','untuned'):
    for a in (-12,0,12):
        for typ in ('beauty','ids'): assert f'{m}_{a:+03d}_{typ}.png' in assets
for system,line in (('screen_space','Same screen pixels'),('head_registered','Same cheek surface')):
    n=metrics[system]['eligible_right_down_sites']; ang=metrics[system]['adjacent'];
    vals=[[e['boundary_xor_px'] for e in ang[m]] for m in ('smooth','panel')]
    assert f'| {line} | {n:,} | {vals[0][0]} / {vals[0][1]} | {vals[1][0]} / {vals[1][1]} |' in text
report={'provenance':'reproduced: '+command,'research_sources':len(rows),'citations_strict':verify,'merge_on_disposable_copy':merge,
        'distinct_anchors':anchors,'original_pngs':len(assets),'max_png_bytes':max(a['bytes'] for a in assets.values()),
        'comparison_matches_measurements':True,'cold_open_matches':True,'published_table_matches_json':True,'assets':assets}
(out/'package-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='assets'}))
