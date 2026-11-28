#!/usr/bin/env python3
"""Pinned local HyperFrames wrapper: no telemetry, cloud jobs or auto-install loops."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys


def main():
    here=Path(__file__).resolve().parent
    root=Path(os.environ['DUCKY_EDIT_ROOT']) if os.environ.get('DUCKY_EDIT_ROOT') else here.parent
    local=root/'.tools/node/node_modules/.bin/hyperframes'
    if not local.exists():
        candidates=[Path.home()/'.codex/skills/ducky-edit',Path.home()/'.claude/skills/ducky-edit',Path.home()/'.agents/skills/ducky-edit']
        for c in candidates:
            f=c/'.tools/node/node_modules/.bin/hyperframes'
            if f.exists():local=f;break
    if not local.exists():
        local=Path.cwd()/'node_modules/.bin/hyperframes'
    if not local.exists():
        raise SystemExit('HyperFrames runtime missing. Run the Ducky install.py --setup or npm install in this portable project.')
    args=sys.argv[1:]
    if args and args[0]=='render' and not any(x in ['-w','--workers'] or x.startswith('--workers=') for x in args):
        args+=['--workers',os.environ.get('DUCKY_RENDER_WORKERS','2')]
    if args and args[0] in ['cloud','cloudrun','lambda','auth','publish','share','events','usage','billing','tts','transcribe','capture','feedback','reverse']:
        raise SystemExit('This Ducky route is local and API-free. Use the local editing commands.')
    if args and args[0]=='render':
        for f in Path.cwd().glob('compositions/*.html'):
            if 'DUCKY_UNAUTHORED' in f.read_text(encoding='utf-8'):
                raise SystemExit(f'Planned visual is not authored: {f.name}')
        statefile=Path.cwd()/'build-state.json'
        if statefile.exists():
            build=json.loads(statefile.read_text())
            analysis=Path(build['analysis_project'])
            # A portable copied project may have no analysis folder. Preserve that fact.
            if analysis.exists():
                for filename,field in [('plan.json','plan_sha256'),('transcript.json','transcript_sha256')]:
                    f=analysis/filename
                    actual=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None
                    if actual!=build['state'][field]:
                        raise SystemExit('Project timing is stale after plan/transcript changes; rebuild while preserving authored graphics.')
    env={**os.environ,'DO_NOT_TRACK':'1','HYPERFRAMES_NO_TELEMETRY':'1','HYPERFRAMES_SKIP_SKILLS':'1','HYPERFRAMES_NO_UPDATE_CHECK':'1'}
    # The renderer prefers downloading its managed Chrome unless a path is explicit.
    # Reuse an installed browser to keep ordinary edits offline and inexpensive.
    if not env.get('HYPERFRAMES_BROWSER_PATH'):
        browser=next((shutil.which(name) for name in ['google-chrome','chromium','chromium-browser','chrome'] if shutil.which(name)),None)
        if browser:env['HYPERFRAMES_BROWSER_PATH']=browser
    raise SystemExit(subprocess.call([str(local),*args],env=env))


if __name__=='__main__':main()
