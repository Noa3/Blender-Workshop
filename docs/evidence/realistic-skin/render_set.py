"""Offline batch. Freeze each variant first; spawn one fresh Cycles process per still and repeat all six cells."""
import argparse, json, os, pathlib, shlex, shutil, subprocess
from datetime import datetime, timezone

ROOT=pathlib.Path(__file__).resolve().parent
GRID=[f'{l}-{s}' for l in ('front','rim') for s in ('off','modest','long')]
EXTRA=['front-smooth-finish','front-wide-key','front-no-bump']

def main():
    p=argparse.ArgumentParser(); p.add_argument('--out',type=pathlib.Path,required=True); p.add_argument('--threads',type=int,default=8); p.add_argument('--blender',default='blender'); args=p.parse_args()
    out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise SystemExit('Use a new empty output directory; nothing overwritten.')
    exe=shutil.which(args.blender); assert exe, 'Blender not found'
    cfg=out/'isolated-config'; cache=out/'cache'; tmp=out/'tmp'; logs=out/'logs'
    for d in (cfg,cache,tmp,logs): d.mkdir()
    env={**os.environ,'BLENDER_USER_RESOURCES':str(cfg),'BLENDER_USER_CONFIG':str(cfg),'XDG_CACHE_HOME':str(cache),'XDG_CONFIG_HOME':str(cfg),'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1'}
    common=[exe,'-b','--factory-startup','--disable-autoexec','--offline-mode','-t',str(args.threads)]
    def run(stage,argv):
        command=shlex.join(argv); print(command,flush=True)
        with (logs/(stage+'.txt')).open('w',encoding='utf-8') as f: status=subprocess.run(argv,env=env,stdout=f,stderr=subprocess.STDOUT).returncode
        with (out/'commands.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps({'stage':stage,'command':command,'returncode':status,'finished_utc':datetime.now(timezone.utc).isoformat()})+'\n')
        if status: raise SystemExit(f'{stage}: {status}; see {logs/(stage+".txt")}')
    run('freeze',common+['--python-exit-code','1','--python',str(ROOT/'build_skin.py'),'--','--out',str(out/'scenes')])
    for batch,names in [('raw',GRID+EXTRA),('repeat',GRID)]:
        for n in names: run(batch+'-'+n,common+[str(out/'scenes'/(n+'.blend')),'--python-exit-code','1','--python',str(ROOT/'render_skin.py'),'--','--out',str(out/batch)])
    print('Rendered: 6 matrix + 3 isolated controls + 6 independent cold repeats.')
if __name__=='__main__': main()
