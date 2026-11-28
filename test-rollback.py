#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Offline fixture tests; no root, no real pacman, no actual boot paths."""
import contextlib, copy, importlib.util, io, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('rollback',Path(__file__).with_name('rollback-artix.py'))
r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        self.paths=[self.p/('pkg'+str(i)) for i in range(4)]
        for i,p in enumerate(self.paths): p.write_bytes(('archive'+str(i)).encode())
        self.names=[('linux','2'),('linux-headers','2'),('linux','1'),('linux-headers','1')]
        self.record={'schema':2,'pkgbase':'linux','old_release':'7.2.10-old','new_release':'7.2.10-new','archives':list(map(str,self.paths)),'sha256':[r.d.sha(p) for p in self.paths],'packages':self.names,'boot':{}}
        for i,k in enumerate(('/boot/vmlinuz-linux','/boot/initramfs-linux.img','/boot/grub/grub.cfg')):
            f=self.p/('boot-'+str(i)); f.write_bytes(('backup'+str(i)).encode()); self.record['boot'][k]={'file':f.name,'sha256':r.d.sha(f)}
        self.installed={'linux':'2','linux-headers':'2'}
        def cmd(*a):
            if a[:3]==('pacman','-Q','--'): return a[3]+' '+self.installed[a[3]]
            if a[:3]==('pacman','-Qkk','--'): return '5 total files, 0 altered files'
            raise AssertionError('unexpected command '+str(a))
        self.stack=contextlib.ExitStack(); self.addCleanup(self.stack.close)
        for name,val in [('root_env',lambda:None),('trusted',lambda p:p),('info',lambda p:self.names[self.paths.index(p)]),('kernel_release',lambda p:'7.2.10-old'),('members',lambda p:{'usr/lib/modules/7.2.10-old/build/Makefile'}),('cmd',cmd)]: self.stack.enter_context(patch.object(r.d,name,side_effect=val))
        self.stack.enter_context(patch.object(r,'private_file',side_effect=lambda p:p))
        self.stack.enter_context(patch.object(r,'read_record',side_effect=lambda p:self.record))
        self.run=self.stack.enter_context(patch.object(r.subprocess,'run',side_effect=AssertionError('real execution forbidden')))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
    def check(self): return r.validate_record(self.p,self.record)
    def test_valid(self): self.assertEqual(self.check()[0],self.paths[2:])
    def test_tampered_archive(self):
        self.paths[2].write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'archive changed'): self.check()
    def test_tampered_boot(self):
        (self.p/'boot-0').write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'backup changed'): self.check()
    def test_stale_record(self):
        self.installed['linux']='3'
        with self.assertRaisesRegex(RuntimeError,'not in recovery'): self.check()
    def test_ambiguous_version(self):
        self.record['packages'][0]=('linux','1')
        with self.assertRaisesRegex(RuntimeError,'ambiguous'): self.check()
    def test_path_escape(self):
        self.record['boot']['/boot/vmlinuz-linux']['file']='../outside'
        with self.assertRaisesRegex(RuntimeError,'invalid backup filename'): self.check()
    def test_preview(self):
        r.rollback(self.p); self.run.assert_not_called()
    def test_failed_transaction(self):
        self.run.side_effect=subprocess.CalledProcessError(1,'mock-pacman')
        with patch.object(r,'verify_restored') as verify:
            with self.assertRaises(subprocess.CalledProcessError): r.rollback(self.p,True)
            verify.assert_not_called()
    def test_transaction_success(self):
        def restore(*a,**kw): self.installed.update({'linux':'1','linux-headers':'1'})
        self.run.side_effect=restore
        with patch.object(r,'verify_restored') as verify:
            r.rollback(self.p,True); verify.assert_called_once()
        self.run.assert_called_once_with(['pacman','-U','--',*map(str,self.paths[2:])],check=True)
    def test_boot_verification(self):
        boot=self.p/'boot'; modules=self.p/'modules'; boot.mkdir(); (boot/'grub').mkdir(); (modules/'7.2.10-old').mkdir(parents=True)
        for k,item in self.record['boot'].items(): (boot/k.removeprefix('/boot/')).write_bytes((self.p/item['file']).read_bytes())
        (modules/'7.2.10-old/vmlinuz').write_bytes((boot/'vmlinuz-linux').read_bytes())
        r.verify_restored(self.record,'7.2.10-old','linux',modules,boot)
        (boot/'vmlinuz-linux').write_bytes(b'wrong')
        with self.assertRaisesRegex(RuntimeError,'image mismatch'): r.verify_restored(self.record,'7.2.10-old','linux',modules,boot)
if __name__=='__main__': unittest.main(verbosity=2)
