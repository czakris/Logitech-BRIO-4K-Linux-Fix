#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Opt-in Artix package replacement. Requires trusted, already built native packages."""
import argparse, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile
from pathlib import Path

STATE = Path('/var/lib')

def req(ok, why):
    if not ok: raise RuntimeError(why)

def cmd(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT).strip()

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def trusted(p):
    p = p.resolve(strict=True)
    for q in (p, *p.parents):
        st=q.stat(); req(st.st_uid==0 and not st.st_mode & 0o022, 'package and parents must be root-owned and not group/world writable: '+str(q))
    req(p.is_file() and p.stat().st_nlink==1, 'expected regular package archive')
    return p

def info(p):
    name, version = cmd('pacman','-Qp','--',str(p)).split()
    return name, version

def members(p):
    return {s.removeprefix('./').rstrip('/') for s in cmd('bsdtar','-tf',str(p)).splitlines()}

def kernel_release(p):
    paths=members(p)
    found=[m.split('/')[3] for m in paths if re.fullmatch(r'usr/lib/modules/[^/]+/vmlinuz',m)]
    req(len(found)==1,'expected one kernel image in package'); return found[0]

def reject_external(release):
    root=Path('/usr/lib/modules')/release
    for n in ('extra','updates','weak-updates'):
        p=root/n
        req(not p.exists() or not any(p.rglob('*.ko*')), 'external module present; preserve existing driver compatibility first')
    if shutil.which('dkms'):
        req(not cmd('dkms','status'), 'DKMS present; deployment refused until separately validated')
    for p in (root/'kernel').rglob('*.ko*'):
        if p.is_file():
            # Custom files inside kernel/ are caught by package ownership check below if selected.
            if p.name.startswith('wl.ko'): raise RuntimeError('external Broadcom module present; no deployment')

def root_env():
    req(os.geteuid()==0,'run with sudo only after review')
    os.umask(0o077); os.environ['PATH']='/usr/bin:/usr/sbin:/bin:/sbin'; os.environ['LC_ALL']='C'
    req(re.search(r'^ID=["\']?artix["\']?$',Path('/etc/os-release').read_text(),re.M),'Artix only')
    for t in ('pacman','bsdtar'): req(shutil.which(t),'missing '+t)

def backup_boot(pkg):
    # Standard Artix mkinitcpio naming only. No guessing at unusual boot layouts.
    boot=Path('/boot'); images=[boot/('vmlinuz-'+pkg),boot/('initramfs-'+pkg+'.img')]
    optional=boot/('initramfs-'+pkg+'-fallback.img')
    if optional.exists(): images.append(optional)
    images.append(boot/'grub/grub.cfg')
    for p in images:
        req(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0,'unsupported boot layout: '+str(p))
    return images

def deploy(a):
    root_env()
    req(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+-]*',a.pkgbase),'invalid package name')
    pkgs=[a.kernel,a.headers,a.old_kernel,a.old_headers]
    pkgs=[trusted(p) for p in pkgs]
    n,h,o,oh=pkgs
    names=[info(p) for p in pkgs]
    expected=[a.pkgbase,a.pkgbase+'-headers']*2
    req([i[0] for i in names]==expected,'package names must replace the existing kernel and headers; not add a new kernel package')
    req(all(names[i][1]!=names[i+2][1] for i in range(2)), 'new package versions must differ from old versions for unambiguous recovery')
    for i in (2,3):
        req(cmd('pacman','-Q','--',names[i][0])==' '.join(names[i]),'rollback archive version differs from installed package')
        output=cmd('pacman','-Qkk','--',names[i][0]); req(re.search(r'\b0 altered files\b',output),'installed package has altered/missing files; rollback archives insufficient')
    old=kernel_release(o); new=kernel_release(n)
    req(old==os.uname().release,'rollback kernel does not match running kernel')
    oldroot=Path('/usr/lib/modules')/old
    req((oldroot/'pkgbase').read_text().strip()==a.pkgbase,'running package base mismatch')
    req(sha(oldroot/'vmlinuz')==sha(Path('/boot')/('vmlinuz-'+a.pkgbase)),'current boot image differs from installed package image')
    req(new!=old and re.fullmatch(r'7\.2\.10(?:[-.+][A-Za-z0-9._+\-]+)?',new),'distinct module release required to prevent mixing live old/new modules; package name stays unchanged')
    for path,release in [(h,new),(oh,old)]:
        req('usr/lib/modules/'+release+'/build/Makefile' in members(path),'headers package release mismatch')
    req(not (Path('/usr/lib/modules')/new).exists(),'new module release already exists; review manually')
    reject_external(old)
    files=backup_boot(a.pkgbase)
    # Reject extra unowned kernel files (the original package must describe the installed kernel modules).
    root=Path('/usr/lib/modules')/old/'kernel'; old_members=members(o)
    for f in root.rglob('*.ko*'):
        if f.is_file(): req(str(f).lstrip('/') in old_members,'module absent from rollback package: '+f.name)
    hashes=[sha(p) for p in pkgs]
    print('PACKAGE_NAMES_UNCHANGED=YES NEW_MODULE_RELEASE='+new+' OLD_MODULE_RELEASE='+old)
    print('EXTERNAL_MODULE_GUARD=PASS BOOT_LAYOUT=PASS ROLLBACK_PACKAGE_VERSION=PASS')
    print('PREFLIGHT=PASS; caller must independently verify package provenance and that new packages contain BRIO patch')
    if not a.apply: print('SYSTEM_INSTALL=NONE'); return
    req(a.trusted_packages,'explicit --trusted-packages required')
    req(shutil.disk_usage(STATE).free > sum(p.stat().st_size for p in files)+32*2**20,'insufficient space for boot recovery backup')
    b=Path(tempfile.mkdtemp(prefix='BRIO-ARTIX-RECOVERY.',dir=STATE)); print('RECOVERY='+str(b),flush=True)
    rec={'schema':2,'pkgbase':a.pkgbase,'packages':names,'old_release':old,'new_release':new,'archives':[str(p) for p in pkgs],'sha256':hashes,'boot':{}}
    for i,p in enumerate(files):
        target=b/('boot-'+str(i)); shutil.copy2(p,target); target.chmod(0o600)
        req(sha(target)==sha(p),'boot backup verification failed')
        rec['boot'][str(p)]={'file':target.name,'sha256':sha(target)}
    with (b/'recovery.json').open('x') as f:
        f.write(json.dumps(rec,indent=2)+'\n'); f.flush(); os.fsync(f.fileno())
    for target in b.iterdir():
        with target.open('rb') as f: os.fsync(f.fileno())
    for folder in (b, STATE):
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    print('ROLLBACK_PREVIEW: sudo python3 rollback-artix.py --recovery '+str(b),flush=True)
    req([sha(p) for p in pkgs]==hashes,'archive changed during backup')
    print('BACKUP=PASS; package manager may run standard hooks; review prompts; no automatic reboot',flush=True)
    subprocess.run(['pacman','-U','--',str(n),str(h)],check=True)
    req(cmd('pacman','-Q','--',names[0][0])==' '.join(names[0]),'kernel package install not confirmed')
    req(cmd('pacman','-Q','--',names[1][0])==' '.join(names[1]),'header package install not confirmed')
    req((Path('/usr/lib/modules')/new/'vmlinuz').is_file(),'installed image missing')
    req(sha(Path('/usr/lib/modules')/new/'vmlinuz')==sha(Path('/boot')/('vmlinuz-'+a.pkgbase)),'boot image does not match installed package; recover before reboot')
    print('SYSTEM_INSTALL=PASS_PACKAGE_REPLACEMENT; review initramfs and GRUB before reboot')
    print('GRUB_ACTIVATION=AFTER_BOOT_INTO_PATCHED_KERNEL; use install.py activate after verification')
    print('ROLLBACK_ARCHIVES_RETAINED=YES')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--pkgbase',required=True)
    for n in ('kernel','headers','old-kernel','old-headers'): p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--apply',action='store_true'); p.add_argument('--trusted-packages',action='store_true')
    deploy(p.parse_args()); print('FINAL_RC=0')
if __name__=='__main__':
    try: main()
    except (Exception,KeyboardInterrupt) as e: print('FAIL: '+str(e)+'\nFINAL_RC=1',file=sys.stderr); sys.exit(1)
