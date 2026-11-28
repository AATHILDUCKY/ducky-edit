#!/usr/bin/env python3
"""Install/register the portable skill without processing footage or replacing existing skills."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def link(source,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.is_symlink() and dest.resolve()==source.resolve():
        return 'already registered'
    if dest.exists() or dest.is_symlink():
        return 'preserved existing different skill'
    try:
        dest.symlink_to(source.resolve(),target_is_directory=True)
    except OSError:
        # Windows without symlink privilege: copy the complete package.
        shutil.copytree(source,dest,ignore=shutil.ignore_patterns('.git','.tools','__pycache__','dist','uv-cache','node_modules','.venv'))
    return 'registered'


def setup():
    tools=ROOT/'.tools'; tools.mkdir(exist_ok=True)
    python=tools/'venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    env={**os.environ,'UV_CACHE_DIR':str(tools/'uv-cache'),'UV_HTTP_TIMEOUT':'120','DO_NOT_TRACK':'1','HYPERFRAMES_NO_TELEMETRY':'1','HYPERFRAMES_SKIP_SKILLS':'1'}
    uv=shutil.which('uv')
    if not python.exists():
        if uv:
            subprocess.run([uv,'venv','--python','3.12',str(tools/'venv')],env=env,check=True)
        else:
            runtime=shutil.which('python3.12') or sys.executable
            subprocess.run([runtime,'-m','venv',str(tools/'venv')],check=True)
    req=ROOT/'requirements.lock.txt'
    if not req.exists():req=ROOT/'requirements.txt'
    cmd=[uv,'pip','install','--python',str(python),'-r',str(req)] if uv else [str(python),'-m','pip','install','-r',str(req)]
    subprocess.run(cmd,env=env,check=True)
    node=tools/'node';node.mkdir(exist_ok=True)
    (node/'package.json').write_text(json.dumps({'private':True,'dependencies':{'hyperframes':'0.9.104','gsap':'3.14.2'}})+'\n')
    lock=ROOT/'assets/runtime-package-lock.json'
    if lock.exists() and not (node/'package-lock.json').exists():shutil.copy2(lock,node/'package-lock.json')
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    if not npm:raise SystemExit('Install Node 22+ with npm, then rerun --setup')
    subprocess.run([npm,'install','--prefix',str(node),'--no-audit','--no-fund'],env=env,check=True)
    subprocess.run([str(python),str(ROOT/'scripts/ducky_edit.py'),'doctor'],env=env,check=True)


def register(clients,dest):
    targets={'codex':Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'skills','claude':Path.home()/'.claude/skills','agents':Path.home()/'.agents/skills'}
    parents=[targets[c] for c in clients]
    if dest:parents.append(Path(dest).expanduser())
    entries={'ducky-edit':ROOT,'ghost-editor':ROOT/'vendor/ghost-editor','video-use':ROOT/'vendor/video-use'}
    entries.update({name:ROOT/'companions'/name for name in ['hyperframes','hyperframes-cli','ffmpeg-skill','threejs-animation','threejs-fundamentals','claude-shorts','synthcut','data-animation','animated-infographic','presentation-video']})
    results=[]
    for parent in parents:
        for name,source in entries.items():
            if (source/'SKILL.md').exists():
                results.append({'path':str(parent/name),'status':link(source,parent/name)})
    (ROOT/'registration-report.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))


def pack():
    dist=ROOT/'dist';dist.mkdir(exist_ok=True)
    file=dist/'ducky-edit.zip'
    excluded={'.git','.tools','node_modules','__pycache__','.venv','dist','edit','.agents','.codex','.aws'}
    with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(ROOT.rglob('*')):
            rel=p.relative_to(ROOT)
            if any(part in excluded for part in rel.parts) or p.name=='.env' or p.suffix=='.pyc':continue
            if p.is_file():z.write(p,'ducky-edit/'+str(rel))
    print(f'Portable skill: {file} ({file.stat().st_size/1024/1024:.1f} MiB); run scripts/install.py --setup on a new machine')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--setup',action='store_true')
    p.add_argument('--register',nargs='+',choices=['codex','claude','agents'])
    p.add_argument('--dest')
    p.add_argument('--pack',action='store_true')
    a=p.parse_args()
    if a.setup:setup()
    if a.register or a.dest:register(a.register or [],a.dest)
    if a.pack:pack()
    if not any([a.setup,a.register,a.dest,a.pack]):p.print_help()


if __name__=='__main__':main()
