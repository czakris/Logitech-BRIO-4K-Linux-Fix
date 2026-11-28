#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Explicit recovery using the trusted old Artix packages recorded by deploy-artix.py.
No automatic reboot, no network configuration changes. Not a rescue-media replacement.
"""
import argparse
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location('brio_deploy', Path(__file__).with_name('deploy-artix.py'))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def private_file(p):
    st = p.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o077,
         'unsafe recovery file: ' + p.name)
    return p


def read_record(folder):
    need(folder.is_absolute() and folder.resolve(strict=True) == folder, 'invalid recovery path')
    need(folder.parent == d.STATE and re.fullmatch(r'BRIO-ARTIX-RECOVERY\.[A-Za-z0-9_]+', folder.name), 'invalid recovery directory')
    st = folder.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == 0o700, 'unsafe recovery directory')
    for p in (folder.parent, *folder.parent.parents):
        st = p.stat()
        need(st.st_uid == 0 and not st.st_mode & 0o022, 'unsafe recovery parent')
    r = json.loads(private_file(folder / 'recovery.json').read_text())
    return r


def validate_record(folder, r):
    need(r.get('schema') == 2, 'RC2 recovery record required; RC1 recovery is manual')
    pkg = r.get('pkgbase', '')
    need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+-]*', pkg), 'invalid package base')
    old, new = r['old_release'], r['new_release']
    need(old != new and all(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+\-]*', v) for v in (old,new)), 'invalid release')
    need(len(r['archives']) == len(r['sha256']) == len(r['packages']) == 4, 'invalid archive manifest')
    paths = [d.trusted(Path(p)) for p in r['archives'][2:]]
    names = [tuple(x) for x in r['packages']]
    need([x[0] for x in names] == [pkg,pkg+'-headers']*2, 'package name mismatch')
    need(all(names[i][1]!=names[i+2][1] for i in range(2)), 'ambiguous package versions')
    for p, digest, name in zip(paths, r['sha256'][2:], names[2:]):
        need(d.sha(p) == digest and d.info(p) == name, 'rollback archive changed')
    need(d.kernel_release(paths[0]) == old, 'rollback kernel release mismatch')
    need('usr/lib/modules/'+old+'/build/Makefile' in d.members(paths[1]), 'rollback headers release mismatch')
    required = {'/boot/vmlinuz-'+pkg, '/boot/initramfs-'+pkg+'.img', '/boot/grub/grub.cfg'}
    allowed = required | {'/boot/initramfs-'+pkg+'-fallback.img'}
    need(required <= set(r['boot']) <= allowed, 'unexpected boot backup manifest')
    for k, item in r['boot'].items():
        need(re.fullmatch(r'boot-[0-9]+', item['file']), 'invalid backup filename')
        need(d.sha(private_file(folder / item['file'])) == item['sha256'], 'boot backup changed')
    # Refuse stale recovery records and unknown package states. Do not repair a later upgrade.
    for i in range(2):
        actual = d.cmd('pacman','-Q','--',names[i][0])
        need(actual in (' '.join(names[i]), ' '.join(names[i+2])), 'installed package version not in recovery record')
    return paths, names, old, pkg


def rollback(folder, apply=False):
    d.root_env()
    r = read_record(folder)
    paths, names, old, pkg = validate_record(folder, r)
    print('RECOVERY_MANIFEST=PASS ROLLBACK_ARCHIVES=PASS PACKAGE_STATE=PASS')
    if not apply:
        print('SYSTEM_INSTALL=NONE ROLLBACK=PREVIEW_ONLY'); return
    # No raw file overwrites: native package hooks regenerate boot files. Keep verified backup.
    subprocess.run(['pacman','-U','--',*map(str, paths)], check=True)
    for name in names[2:]:
        need(d.cmd('pacman','-Q','--',name[0]) == ' '.join(name), 'restored package version not confirmed')
        need(re.search(r'\b0 altered files\b',d.cmd('pacman','-Qkk','--',name[0])), 'restored package integrity not confirmed')
    verify_restored(r, old, pkg)


def verify_restored(r, old, pkg, modules=Path('/usr/lib/modules'), boot=Path('/boot')):
    module_image = modules/old/'vmlinuz'
    boot_image = boot/('vmlinuz-'+pkg)
    need(module_image.is_file() and boot_image.is_file() and d.sha(module_image)==d.sha(boot_image), 'restored boot image mismatch; do not reboot')
    need(d.sha(boot_image)==r['boot']['/boot/vmlinuz-'+pkg]['sha256'], 'restored image differs from original; do not reboot')
    for k in r['boot']:
        p = boot / k.removeprefix('/boot/')
        need(p.is_file() and p.stat().st_size>0, 'missing or empty boot file; do not reboot')
    # Never overwrite unrelated GRUB changes. Report if package hooks changed it.
    grub = boot/'grub/grub.cfg'
    print('GRUB_ORIGINAL_MATCH='+str(d.sha(grub)==r['boot']['/boot/grub/grub.cfg']['sha256']))
    print('ROLLBACK_PACKAGES=PASS BOOT_IMAGE=PASS INITRAMFS_PRESENT=YES')
    print('BOOT_VALIDATION=MANUAL_REQUIRED NO_REBOOT=YES RECOVERY_RETAINED=YES')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recovery',type=Path,required=True)
    p.add_argument('--apply',action='store_true')
    a=p.parse_args(); rollback(a.recovery,a.apply); print('FINAL_RC=0')

if __name__=='__main__':
    try: main()
    except (Exception, KeyboardInterrupt) as e:
        print('FAIL: '+str(e)+'\nFINAL_RC=1',file=sys.stderr); sys.exit(1)
