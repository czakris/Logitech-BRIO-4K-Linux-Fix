# Logitech BRIO 4K – Installation Guide

## Requirements

- Complete Linux 7.2.10 kernel source tree.
- Python 3 and Git.
- Kernel build tools appropriate for your Linux distribution.
- Logitech BRIO 4K webcam.
- ASMedia ASM1042A USB 3.0 controller.

The camera fix was tested on Artix Linux. Compatibility with other distributions depends on their kernel sources and configuration.

## 1. Getting started

Clone the repository:

```bash
git clone https://github.com/czakris/Logitech-BRIO-4K-Linux-Fix.git
cd Logitech-BRIO-4K-Linux-Fix
```

Verify file integrity and detect supported hardware:

```bash
sha256sum -c SHA256SUMS
python3 install.py selftest
python3 install.py detect
```

## 2. Applying the patch

Check source compatibility:

```bash
python3 install.py check --source /path/to/linux
```

Apply the patch:

```bash
python3 install.py prepare --source /path/to/linux
```

The script modifies eight kernel source files and automatically creates a backup of the original files.

It does not download another kernel or modify the existing system configuration. Use a complete, user-owned kernel source tree rather than installed kernel headers.

Do not modify or compile the same source tree concurrently.

## 3. Building the kernel

The patch modifies the UVC driver, xHCI driver, USB core and a shared USB header.

An existing, compatible Kbuild tree can be used:

```bash
python3 install.py build --source /path/to/linux --release RELEASE --jobs 2
```

Replace `RELEASE` with the appropriate kernel release. Adjust the number of parallel build jobs to suit your hardware.

Incremental compilation can reuse compatible build artifacts. A full rebuild may be necessary if compatible artifacts are unavailable or additional dependencies require rebuilding.

Install the resulting kernel according to your distribution's standard procedure. Retain a working kernel and a recovery option.

Replacing only `uvcvideo.ko` in an unpatched kernel is not sufficient.

## 4. Kernel parameters

Display the recommended BRIO parameters:

```bash
python3 apply.py boot-args
```

Additional configuration files are provided in the `config/` directory:

- `boot-args.txt` – kernel parameters.
- `uvcvideo-brio.conf.example` – UVC driver parameters.
- `99-logitech-brio-4k.rules` – udev rule.
- `logitech-brio-4k-exposure` – camera exposure configuration script.

These parameters are intended exclusively for the patched kernel. UVC parameter activation depends on how the driver is loaded.

### GRUB configuration

Preview the configuration changes:

```bash
sudo python3 install.py activate --pkgbase linux --image /vmlinuz-linux
```

After verifying the selected boot entry:

```bash
sudo python3 install.py activate --pkgbase linux --image /vmlinuz-linux --apply
```

Adjust the package name and kernel image path to match your system.

The script creates a backup of the GRUB configuration and modifies only matching kernel entries. Parameters may need to be reapplied after regenerating the GRUB configuration.

To restore the previous configuration:

```bash
sudo python3 install.py rollback-grub --backup /path/to/backup
```

Restoration requires that the GRUB configuration has not been modified since activation.

## 5. Reverting the source patch

```bash
python3 install.py revert --source /path/to/linux
```

This command reverts changes to the kernel source files. It does not replace or restore the installed kernel.

## 6. Optional Artix Linux installation tools

The repository includes experimental tools for replacing and restoring existing kernel packages:

- `deploy-artix.py` – installation of prepared kernel packages.
- `rollback-artix.py` – restoration of previous kernel packages.
- `test-rollback.py` – offline rollback tests.

### Package verification

```bash
sudo python3 deploy-artix.py \
    --pkgbase linux \
    --kernel /path/to/new-kernel.pkg.tar.zst \
    --headers /path/to/new-headers.pkg.tar.zst \
    --old-kernel /path/to/old-kernel.pkg.tar.zst \
    --old-headers /path/to/old-headers.pkg.tar.zst
```

By default, the script performs verification without installing packages.

The replacement packages must retain the existing package names while using different package versions and distinct kernel module release directories.

Configurations using external kernel modules or DKMS are not supported by the automated installation tool. Package archives and their parent directories must be controlled by root.

After verifying package compatibility and preparing a recovery environment, installation can be enabled by appending the following options to the previous command:

```bash
--apply --trusted-packages
```

The installer creates backups of boot files and a recovery manifest. Keep the original kernel and header package archives.

### Restoring the previous kernel

Preview the recovery operation:

```bash
sudo python3 rollback-artix.py \
    --recovery /path/to/recovery-directory
```

To perform the recovery:

```bash
sudo python3 rollback-artix.py \
    --recovery /path/to/recovery-directory \
    --apply
```

After restoring the packages, verify the initramfs and bootloader configuration before rebooting.

**Note:** Automated package replacement and system rollback remain experimental and have not been validated through a complete live package transaction. Prepare a working recovery environment before using these tools.

## 7. Test results

The Logitech BRIO 4K camera was successfully tested with the ASMedia ASM1042A USB 3.0 controller on Artix Linux using kernel 7.2.10.

| Test | Result |
| --- | --- |
| 4K resolution | 3840 × 2160 |
| Full HD resolution | 1920 × 1080 |
| Full HD60 median frame rate | 58.43 FPS |
| 4K30 median frame rate | 29.54 FPS |
| Extended 4K streaming test | 120 seconds |
| Non-empty buffers without V4L2 error flags | 99.944% |
| Buffer sequence gaps during the extended test | 0 |

The frame-rate measurements were obtained using the portable UVC driver on an existing patched kernel.

See [VALIDATION.md](VALIDATION.md) for detailed test results.

## Licensing

Modified Linux kernel source files retain their original licenses.

Independent installation scripts, configuration templates and documentation are licensed under GNU GPL-3.0-only.

See [LICENSES](../LICENSES/README.md) for details.
