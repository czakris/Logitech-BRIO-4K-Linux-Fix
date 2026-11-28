#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Lightweight BRIO source installer and scoped GRUB activation (release candidate)."""
import argparse
import hashlib
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
import apply as source_patch

ROOT = Path(__file__).resolve().parent
BOOT_ARGS = tuple(line for line in (ROOT / 'config/boot-args.txt').read_text().split() if re.fullmatch(r'(?:xhci_hcd|uvcvideo)\.brio_[a-z0-9_]+=[01]|xhci_hcd\.brio_isoc_shift=10', line))
KEYS = {p.split('=')[0] for p in BOOT_ARGS}
GRUB = Path('/boot/grub/grub.cfg')

def require(ok, why):
    if not ok:
        raise RuntimeError(why)

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def hardware(sysroot=Path('/sys')):
    def devices(bus, fields, values):
        found = []
        for p in (sysroot / 'bus' / bus / 'devices').glob('*'):
            try:
                if tuple(int((p / f).read_text().strip(), 16) for f in fields) == values:
                    found.append(p.resolve(strict=True))
            except (OSError, ValueError):
                pass
        return found
    cameras = devices('usb', ('idVendor', 'idProduct'), (0x046d, 0x085e))
    controllers = devices('pci', ('vendor', 'device'), (0x1b21, 0x1142))
    return len(cameras), len(controllers), sum(any(h in c.parents for h in controllers) for c in cameras)

def edit_grub(text, image):
    require(re.fullmatch(r'/[A-Za-z0-9_./+\-]+', image) and '..' not in Path(image).parts, 'invalid GRUB image path')
    require(len(BOOT_ARGS) == len(KEYS) == 11, 'invalid bundled parameter template')
    count = 0
    lines = []
    for line in text.splitlines(keepends=True):
        m = re.match(r'^([ \t]*(?:linux|linuxefi)[ \t]+)(\S+)([^\r\n]*)(\r?\n|$)', line)
        if m is None or m[2] != image:
            lines.append(line)
            continue
        tail = m[3]
        # Only conventional, single-line GRUB linux commands. Never reserialize other args.
        require(not re.search(r'[;#\\\'"`]', tail), 'unsupported GRUB syntax on matching line; review manually')
        for key in KEYS:
            tail = re.sub(r'(?<!\S)' + re.escape(key) + r'=[^\s]+(?=\s|$)', '', tail)
        require(not any(re.search(r'(?<!\S)' + re.escape(k) + r'(?=\s|$)', tail) for k in KEYS), 'bare BRIO parameter; review manually')
        lines.append(m[1] + m[2] + tail.rstrip() + ' ' + ' '.join(BOOT_ARGS) + m[4])
        count += 1
    require(count, 'no matching GRUB linux command; provide its exact existing image path')
    return ''.join(lines), count

def require_root():
    require(os.geteuid() == 0, 'this action requires sudo; read the command before running')
    os.umask(0o077)
    os.environ['PATH'] = '/usr/bin:/usr/sbin:/bin:/sbin'

def protected_grub():
    require(GRUB.resolve(strict=True) == GRUB, 'symlinked GRUB configuration is not supported')
    st = GRUB.stat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1, 'unexpected GRUB file type/owner')
    require(not (st.st_mode & 0o022), 'GRUB configuration is writable by other users')
    return st

def atomic_grub(data, st, expected):
    fd, name = tempfile.mkstemp(prefix='.brio-grub-', dir=GRUB.parent)
    p = Path(name)
    try:
        with os.fdopen(fd, 'wb') as f:
            os.fchmod(f.fileno(), stat.S_IMODE(st.st_mode)); os.fchown(f.fileno(), st.st_uid, st.st_gid)
            f.write(data); f.flush(); os.fsync(f.fileno())
        subprocess.run(['grub-script-check', str(p)], check=True)
        require(sha(GRUB) == expected, 'GRUB configuration changed concurrently')
        os.replace(p, GRUB)
        d = os.open(GRUB.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(d)
        finally: os.close(d)
    finally:
        p.unlink(missing_ok=True)

def runtime_params():
    absent = [key for key in sorted(KEYS) if not (Path('/sys/module') / key.split('.')[0] / 'parameters' / key.split('.')[1]).is_file()]
    require(not absent, 'running kernel does not expose all BRIO parameters; load patched UVC first; absent: ' + ','.join(absent))

def activate(a):
    require_root(); st = protected_grub(); runtime_params()
    require(hardware()[2] > 0, 'no supported BRIO/ASM1042A topology')
    require(a.image.endswith('/vmlinuz-' + a.pkgbase) or a.image == '/vmlinuz-' + a.pkgbase, 'image does not match chosen package base')
    release = os.uname().release
    modules = Path('/usr/lib/modules') / release
    require((modules / 'pkgbase').read_text().strip() == a.pkgbase, 'running kernel package base differs')
    boot = Path('/boot') / ('vmlinuz-' + a.pkgbase)
    require(boot.is_file() and (modules / 'vmlinuz').is_file() and sha(boot) == sha(modules / 'vmlinuz'), 'cannot establish installed image identity; no GRUB changes')
    before = GRUB.read_bytes(); digest = hashlib.sha256(before).hexdigest()
    after, count = edit_grub(before.decode('utf-8'), a.image)
    data = after.encode('utf-8')
    print(f'GRUB_MATCHED_LINES={count} GRUB_CHANGE_NEEDED={data != before}')
    if not a.apply or data == before:
        print('GRUB_CHANGES=NONE'); return
    require(shutil.which('grub-script-check'), 'missing grub-script-check')
    backup = Path(tempfile.mkdtemp(prefix='BRIO-GRUB-BACKUP.', dir='/var/lib'))
    (backup / 'grub.cfg').write_bytes(before)
    require(sha(backup / 'grub.cfg') == digest, 'backup hash mismatch')
    (backup / 'before.sha256').write_text(digest + '\n')
    (backup / 'after.sha256').write_text(hashlib.sha256(data).hexdigest() + '\n')
    print('GRUB_BACKUP=' + str(backup), flush=True)
    atomic_grub(data, st, digest)
    print('GRUB_CHANGES=PASS REBOOT_REQUIRED=YES')

def restore_grub(a):
    require_root(); st = protected_grub()
    b = a.backup.resolve(strict=True)
    require(b.parent == Path('/var/lib') and b.name.startswith('BRIO-GRUB-BACKUP.') and b.stat().st_uid == 0 and stat.S_IMODE(b.stat().st_mode) == 0o700, 'invalid backup directory')
    for name in ('grub.cfg', 'before.sha256', 'after.sha256'):
        p = b / name
        require(p.resolve(strict=True) == p and p.stat().st_uid == 0 and stat.S_ISREG(p.stat().st_mode) and not p.stat().st_mode & 0o022, 'unsafe backup member')
    require(sha(b / 'grub.cfg') == (b / 'before.sha256').read_text().strip(), 'backup corrupt')
    expected = (b / 'after.sha256').read_text().strip()
    require(sha(GRUB) == expected, 'GRUB changed since activation; automatic rollback refused')
    atomic_grub((b / 'grub.cfg').read_bytes(), st, expected)
    print('GRUB_ROLLBACK=PASS')

def run_source(a, action):
    subprocess.run([sys.executable, str(ROOT / 'apply.py'), action, '--source', str(a.source)], check=True)

def build(a):
    require(os.geteuid() != 0, 'build as normal user')
    src = source_patch.safe_source(a.source)
    require(source_patch.git_apply(src, True).returncode == 0 and source_patch.git_apply(src).returncode != 0, 'apply the portable patch first')
    require((src / '.config').is_file() and (src / 'include/config/auto.conf').is_file(), 'existing configured, prepared Kbuild tree required')
    require(1 <= a.jobs <= 32, 'jobs must be 1..32')
    forbidden = ('KBUILD_', 'KCONFIG_', 'GIT_')
    require(not any(k.startswith(forbidden) or k in ('ARCH','CROSS_COMPILE','LOCALVERSION','MAKEFLAGS','MFLAGS','CC','LD','LLVM','LLVM_IAS','KCFLAGS','KCPPFLAGS') for k in os.environ), 'custom build environment present; run from the original build workflow or clear overrides explicitly')
    config = sha(src / '.config')
    release = subprocess.check_output(['make','-s','kernelrelease'], cwd=src, text=True).strip()
    require(release == a.release, 'source release does not match requested target release')
    require(sha(src / '.config') == config, 'config changed during preflight')
    print('INCREMENTAL_BUILD_START release=' + release, flush=True)
    subprocess.run(['make', f'-j{a.jobs}'], cwd=src, check=True)
    require(sha(src / '.config') == config, 'Kbuild changed configuration; inspect before installing')
    print('BUILD=PASS SYSTEM_INSTALL=NONE')

def selftest():
    original = 'menuentry "one" {\n  linux /vmlinuz-linux root=UUID=abc quiet\n}\nmenuentry "other" {\n linux /vmlinuz-other root=UUID=abc\n}\n'
    result, count = edit_grub(original, '/vmlinuz-linux')
    assert count == 1 and all(k in result for k in BOOT_ARGS)
    assert ' linux /vmlinuz-other root=UUID=abc\n' in result
    assert edit_grub(result, '/vmlinuz-linux')[0] == result
    assert edit_grub(original.replace('quiet', 'quiet xhci_hcd.brio_isoc_shift=12'), '/vmlinuz-linux')[0] == result
    for s, img in [(original, '/missing'), (original.replace('quiet','quiet; evil'), '/vmlinuz-linux'), (original.replace('quiet','quiet xhci_hcd.brio_resync'), '/vmlinuz-linux')]:
        try: edit_grub(s,img)
        except RuntimeError: pass
        else: raise AssertionError('unsafe fixture accepted')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d); h=root/'devices/controller'; c=h/'usb/camera'; c.mkdir(parents=True)
        for p,v in [(h/'vendor','0x1b21'),(h/'device','0x1142'),(c/'idVendor','046d'),(c/'idProduct','085e')]: p.write_text(v)
        for bus,target in [('pci',h),('usb',c)]:
            b=root/'bus'/bus/'devices'; b.mkdir(parents=True); (b/'fixture').symlink_to(target)
        assert hardware(root)==(1,1,1)
        (h/'device').write_text('0x1143'); assert hardware(root)==(1,0,0)
    require(sha(source_patch.PATCH) == source_patch.DIGEST, 'patch digest mismatch')
    print('SELFTEST=PASS grub_scope idempotence replace reject_missing reject_shell reject_bare hardware_positive_negative patch_sha256')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='command',required=True)
    for name in ('check','prepare','revert','build'):
        a=s.add_parser(name); a.add_argument('--source',type=Path,required=True)
        if name=='build': a.add_argument('--jobs',type=int,default=2); a.add_argument('--release',required=True)
    a=s.add_parser('activate'); a.add_argument('--image',required=True); a.add_argument('--pkgbase',required=True); a.add_argument('--apply',action='store_true')
    a=s.add_parser('rollback-grub'); a.add_argument('--backup',type=Path,required=True)
    s.add_parser('selftest'); s.add_parser('detect')
    a=p.parse_args()
    if a.command=='selftest': selftest()
    elif a.command=='detect':
        c,h,m=hardware(); print(f'HARDWARE cameras={c} controllers={h} matched_topology={m}'); require(m>0,'unsupported hardware or camera not connected')
    elif a.command in ('check','prepare','revert'): run_source(a,{'check':'check','prepare':'apply','revert':'revert'}[a.command])
    elif a.command=='build': build(a)
    elif a.command=='activate':
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+-]*',a.pkgbase),'invalid pkgbase'); activate(a)
    elif a.command=='rollback-grub': restore_grub(a)
    print('WIFI_CHANGES=NONE\nFINAL_RC=0')

if __name__=='__main__':
    try: main()
    except (Exception, KeyboardInterrupt) as e:
        print('FAIL: '+str(e)+'\nFINAL_RC=1',file=sys.stderr); sys.exit(1)
