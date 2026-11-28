# Logitech BRIO 4K – Linux Camera Fix (Lite)

Source patch for USB 3.0 streaming issues, ASMedia ASM1042A controller failures, xHCI/UVC errors and unstable 4K30 / 1080p60 webcam capture. This is an experimental source release (v0.1), **not a system installer**. The ZIP contains the editable sources of the patch, helper scripts and configuration templates; no kernel image or modules are distributed.

Use Python 3 and Git with an existing user-owned Linux 7.2.10 source tree, not installed headers. Do not edit or build that tree concurrently.

```sh
python3 apply.py check --source /path/to/linux
python3 apply.py apply --source /path/to/linux
```

`check` is read-only and tests patch context, not source authenticity or binary compatibility. `apply` backs up just the eight touched files with SHA256 verification in a private `BRIO-LITE-BACKUP.*` directory in the user's home (`--backup-parent` overrides the parent), then applies the patch. `revert` reverses the source patch and also backs up the files. No downloads, full-tree copies, packages, compilation, root privileges, boot configuration or network changes. If interrupted, retain the backup and inspect the source state before proceeding.

Build using your existing compatible kernel configuration and Kbuild artifacts if available. The patch also changes USB Core, xHCI and a shared USB header. A standalone UVC module cannot fix a stock kernel with built-in xHCI. Kbuild must rebuild any affected dependencies; a full build may be necessary if matching build artifacts are unavailable. Do not force reuse of incompatible objects or modules. In-place system installation and rollback have not yet been validated. Verify the entire kernel/module set, initramfs, DKMS, signing and recovery before replacing a running kernel.

`python3 apply.py boot-args` prints the tested BRIO parameter values. Per-kernel UVC command-line option loading still needs validation. The udev rule/helper are integration templates, not automatically installed. Avoid global module options that an unpatched fallback kernel cannot recognize.

## Evidence

Tested environment: Artix Linux x86_64, Linux 7.2.10-artix1-1-brio, BRIO USB 046d:085e and ASMedia PCI 1b21:1142. FIX79: 3569/3571 nonempty error-free buffers (99.944%), zero sequence gaps in a 120-second 4K30 test. GH08: Portable UVC on the existing patched kernel, 300 frames at 1080p60 (58.43 FPS V4L2 median), 150 at 4K30 (29.54 FPS), no detected controller failure patterns, original UVC restored. No claim of JPEG decoding verification, universal compatibility or full independent Portable kernel runtime validation.

The Portable patch is unchanged from GH06/GH09. GH10 full build has no result at bundle creation. External archive authenticity, complete provenance and other USB regressions remain open. Not yet a stable system installer. Kernel source licensing follows original per-file SPDX notices; standalone script GPL-3.0-only. See docs/PROVENANCE.md.

Licensing / Licencje: [LICENSES/README.md](../LICENSES/README.md).

A separate UVC options template is provided in `config/uvcvideo-brio.conf.example`; it must only be used with the patched kernel.

## Optional installer RC1

Experimental candidate for local validation, not a fully verified end-to-end installer. `python3 install.py selftest` and `python3 install.py detect` run non-root. `check`, `prepare`, and `revert` operate on a user-owned existing source tree (`--source`). `build --source ... --release ... --jobs 2` explicitly requests incremental Kbuild in that same prepared tree; it does not install binaries or force a clean build. Header dependencies may still trigger a large rebuild. Native distribution packaging is still required.

On an already patched, running kernel, `sudo python3 install.py activate --pkgbase linux --image /vmlinuz-linux` checks the existing GRUB entry, installed image and runtime parameters without changing them. Use the actual package base and GRUB image path. `--apply` backs up and syntax-checks GRUB, editing only matching linux commands; it never creates another entry. Regenerating grub.cfg may remove those options. `rollback-grub --backup PATH` restores the verified backup if GRUB has not since changed. UVC boot arguments still require local validation; the udev exposure configuration is an optional template.

`deploy-artix.py` is an opt-in experimental wrapper for existing trusted Artix package archives, not a package builder. It requires the new and rollback kernel/header packages, the same existing package names, a distinct module release, standard boot layout and no external modules or DKMS. Run it without `--apply` first; use `--help` for arguments. The real package replacement path requires root and explicit `--apply --trusted-packages`, saves private boot backups and uses native pacman hooks. It does not reboot or activate GRUB until the patched kernel has been booted and verified. Keep the old packages and a rescue medium. If installation fails, restore the original packages using pacman from the installed or rescue system, inspect initramfs/GRUB and the saved recovery manifest before rebooting. Package rollback and deployment have not been tested LIVE. No universal distro support is claimed. See the Polish instructions for the full cautions.

## RC2 — package recovery

RC2 adds `rollback-artix.py` and offline tests (`python3 test-rollback.py`). The camera patch and source application remain identical to RC1. On the actual Artix host RC1 passed source round-trip (8/8 files) and GRUB preview; live package deployment remains untested.

RC2 requires different package versions and module releases while preserving installed package names. It saves verified, synchronized boot-file backups and a private root-owned recovery manifest. Original package archives are referenced, not duplicated: retain them. Package replacement may make modules for the running kernel unavailable before reboot. Do not attempt experimental installation on an important system without rescue media. The external-module/DKMS guard remains active.

Preview recovery with `sudo python3 rollback-artix.py --recovery /var/lib/BRIO-ARTIX-RECOVERY.<id>` using the actual RC2 path. Only after independent review and rescue preparation consider `--apply`. The script validates archive and backup hashes, package metadata and installed versions, and restores the old packages through pacman. It does not overwrite unrelated GRUB configuration, reboot, or guarantee a bootable result. Review initramfs and GRUB before reboot. Missing or unexpected installed package versions require manual recovery. RC1 records are not supported. Mocked package-manager tests do not establish live deployment safety. Do not test deploy or rollback on the Broadcom wl development host.
