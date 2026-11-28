#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""BRIO Lite: check/apply/reverse source patch; never build or install a kernel."""
import argparse, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PATCH = ROOT / 'patches/brio-4k-linux-7.2.10.patch'
DIGEST = '7704986bc8b9fac42321c7bd81276961c7f04af0ca35987fc298c12c4667ba9d'
FILES = ('drivers/media/usb/uvc/uvc_video.c', 'drivers/media/usb/uvc/uvcvideo.h',
         'drivers/usb/core/hcd.c', 'drivers/usb/core/urb.c', 'drivers/usb/host/xhci-pci.c',
         'drivers/usb/host/xhci-ring.c', 'drivers/usb/host/xhci.h', 'include/linux/usb.h')
def require(ok, msg):
    if not ok: raise RuntimeError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(src):
    out = {}
    for rel in FILES:
        p = src / rel
        require(p.resolve(strict=True) == p, 'symlink in source path: '+rel)
        st = p.stat()
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, 'not a private regular file: '+rel)
        out[rel] = sha(p)
    return out

def git_apply(src, reverse=False, check=True):
    args = ['git','-c','apply.ignoreWhitespace=false','apply','--no-index','--whitespace=nowarn']
    if reverse: args += ['--reverse']
    if check: args += ['--check']
    env = {k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_COUNT='0', LC_ALL='C')
    return subprocess.run(args+[str(PATCH)],cwd=src,env=env,capture_output=True,text=True)

def version(src):
    s=(src/'Makefile').read_text()
    v=[]
    for key in ('VERSION','PATCHLEVEL','SUBLEVEL'):
        m=re.search(r'^'+key+r'\s*=\s*(\d+)\s*$',s,re.M)
        require(m,'missing version in kernel Makefile'); v.append(m.group(1))
    return '.'.join(v)

def safe_source(path):
    src=path.resolve(strict=True)
    require(src.is_dir(), 'not a source tree')
    require(not any(src==p or p in src.parents for p in map(Path,('/usr','/lib','/lib64','/etc','/boot','/sys','/proc','/dev','/run','/root'))), 'system source path refused; use user-owned workspace')
    require(src.stat().st_uid==os.getuid(), 'source directory must be owned by current user')
    require(version(src)=='7.2.10','only Linux 7.2.10 baseline supported')
    return src

def backup(src, parent, before):
    parent=parent.resolve(strict=True)
    require(parent.is_dir() and parent.stat().st_uid==os.getuid(), 'backup parent must be user-owned')
    require(parent!=src and src not in parent.parents, 'backup must be outside source tree')
    b=Path(tempfile.mkdtemp(prefix='BRIO-LITE-BACKUP.',dir=parent))
    print('SOURCE_BACKUP='+str(b),flush=True)
    for rel in FILES:
        dst=b/'files'/rel; dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src/rel,dst); require(sha(dst)==before[rel], 'backup verification failed: '+rel)
    (b/'before.json').write_text(json.dumps({'source':str(src),'files':before,'patch':DIGEST},indent=2)+'\n')
    print('BACKUP=PASS files=8 bytes='+str(sum((b/'files'/r).stat().st_size for r in FILES)),flush=True)
    return b

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['check','apply','revert','boot-args'])
    ap.add_argument('--source',type=Path); ap.add_argument('--backup-parent',type=Path,default=Path.home())
    a=ap.parse_args()
    require(sha(PATCH)==DIGEST,'patch SHA256 mismatch')
    if a.action=='boot-args':
        print('\n'.join(l for l in (ROOT/'config/boot-args.txt').read_text().splitlines() if not l.startswith('#'))); return
    require(os.geteuid()!=0,'run as normal user, never sudo')
    require(a.source is not None,'--source is required'); require(shutil.which('git'),'git is required')
    src=safe_source(a.source); before=snapshot(src)
    forward=git_apply(src); reverse=git_apply(src,True)
    require(not(forward.returncode==0 and reverse.returncode==0),'ambiguous patch state')
    state='BASE_COMPATIBLE' if forward.returncode==0 else 'PORTABLE_PRESENT' if reverse.returncode==0 else 'INCOMPATIBLE'
    print('PATCH_SHA256='+DIGEST+'\nSOURCE_VERSION=7.2.10\nSOURCE_STATE='+state,flush=True)
    if state=='INCOMPATIBLE':
        print(forward.stderr.strip(),file=sys.stderr); raise RuntimeError('patch does not match; no modifications')
    if a.action!='check':
        wanted='BASE_COMPATIBLE' if a.action=='apply' else 'PORTABLE_PRESENT'
        require(state==wanted,'wrong source state for action; no modifications')
        b=backup(src,a.backup_parent,before)
        require(snapshot(src)==before,'source changed during backup; stop')
        # Do not run while another process is building/editing this tree.
        proc=git_apply(src,a.action=='revert',False)
        require(proc.returncode==0, 'patch operation failed; backup retained: '+proc.stderr.strip())
        after=snapshot(src)
        require(git_apply(src,a.action=='apply').returncode==0,'post-apply reverse/forward check failed; backup retained')
        (b/'after.json').write_text(json.dumps(after,indent=2)+'\n')
        print('SOURCE_CHANGE=PASS action='+a.action)
    else:
        require(snapshot(src)==before,'source changed during check')
        print('SOURCE_CHANGE=NONE')
    print('KERNEL_BUILD=NONE SYSTEM_INSTALL=NONE GRUB_CHANGES=NONE WIFI_CHANGES=NONE\nFINAL_RC=0')
if __name__=='__main__':
    try: main()
    except (Exception,KeyboardInterrupt) as e:
        print('FAIL: '+str(e)+'\nFINAL_RC=1',file=sys.stderr); sys.exit(1)
