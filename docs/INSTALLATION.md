# Logitech BRIO 4K – Installation Guide

This patch addresses USB 3.0 streaming issues, frame loss, xHCI/UVC errors and controller failures affecting the Logitech BRIO 4K webcam, particularly when connected to the ASMedia ASM1042A USB 3.0 controller.

## Prerequisites

- Python 3 and Git.
- A complete, writable Linux kernel source tree compatible with the patch.
- Standard kernel build tools appropriate for your Linux distribution.

The patch was developed against Linux 7.2.10. Other kernel versions may require adaptation.

## 1. Download

Clone the repository:

```bash
git clone https://github.com/czakris/Logitech-BRIO-4K-Linux-Fix.git
cd Logitech-BRIO-4K-Linux-Fix
```

Verify the downloaded files and check the available hardware:

```bash
sha256sum -c SHA256SUMS
python3 install.py selftest
python3 install.py detect
```

## 2. Applying the patch

Check whether the patch is compatible with your kernel sources:

```bash
python3 install.py check --source /path/to/linux
```

Apply the patch:

```bash
python3 install.py prepare --source /path/to/linux
```

Replace `/path/to/linux` with the location of your kernel source tree.

The script creates a backup of the eight affected source files before applying the patch. Root privileges are not required.

Use complete kernel sources rather than installed kernel headers. Do not modify or compile the source tree while applying the patch.

## 3. Building the kernel

The patch modifies the UVC driver, xHCI driver, USB core and a shared USB header. Replacing the UVC module alone is therefore insufficient when using an unpatched kernel.

Use your existing kernel configuration and compatible build artifacts whenever possible.

```bash
python3 install.py build --source /path/to/linux --release RELEASE --jobs 2
```

Replace `RELEASE` with the intended kernel release. Adjust the number of parallel build jobs to suit your hardware.

Incremental compilation can reuse existing compatible objects. Changes to shared headers may require additional components to be rebuilt.

The build command does not install the kernel. Use the standard kernel installation or packaging procedure for your Linux distribution.

Before installing, verify that the kernel image, modules and initramfs are consistent, and retain a working recovery option.

## 4. Camera and kernel configuration

Display the BRIO parameters used during testing:

```bash
python3 apply.py boot-args
```

Additional configuration templates are available in the `config/` directory:

| File | Purpose |
| --- | --- |
| `boot-args.txt` | Kernel boot parameters |
| `uvcvideo-brio.conf.example` | UVC driver options |
| `99-logitech-brio-4k.rules` | Optional udev rule |
| `logitech-brio-4k-exposure` | Camera exposure configuration |

These parameters are intended for kernels containing the patch. UVC options must be configured according to how the driver is loaded on your system.

The udev rule and exposure script are optional and are not installed automatically.

### GRUB configuration

On a running, patched kernel, preview the proposed GRUB changes:

```bash
sudo python3 install.py activate --pkgbase linux --image /vmlinuz-linux
```

Replace the example package name and kernel image path with the values used by your distribution.

After reviewing the proposed changes, apply them:

```bash
sudo python3 install.py activate --pkgbase linux --image /vmlinuz-linux --apply
```

The script backs up the GRUB configuration and updates only matching kernel entries.

If the GRUB configuration is regenerated, the parameters may need to be reapplied.

To restore the previous configuration:

```bash
sudo python3 install.py rollback-grub --backup /path/to/backup
```

Restoration requires that the configuration has not been modified since the original activation.

## 5. Removing the source patch

To revert the changes in the kernel source tree:

```bash
python3 install.py revert --source /path/to/linux
```

This reverses the source patch. It does not replace the currently installed kernel.

## 6. Optional Artix Linux package management tools

The repository includes experimental utilities for replacing existing kernel packages and restoring previous versions.

These tools are optional and are not required to apply the camera patch.

| Script | Purpose |
| --- | --- |
| `deploy-artix.py` | Installation of prepared kernel packages |
| `rollback-artix.py` | Restoration of previous kernel packages |
| `test-rollback.py` | Offline recovery tests |

### Package installation

Check the replacement and recovery packages:

```bash
sudo python3 deploy-artix.py \
    --pkgbase linux \
    --kernel /path/to/new-kernel.pkg.tar.zst \
    --headers /path/to/new-headers.pkg.tar.zst \
    --old-kernel /path/to/old-kernel.pkg.tar.zst \
    --old-headers /path/to/old-headers.pkg.tar.zst
```

By default, the script checks the packages without installing them.

The replacement packages must retain the existing package names while using different package versions and distinct kernel module releases.

Package archives and their parent directories must be controlled by root. The automated replacement tool does not support configurations using DKMS or external kernel modules.

After verifying package compatibility and preparing a recovery environment, append `--apply --trusted-packages` to the command to enable installation.

The script uses the native package manager and creates backups of the boot files together with a recovery manifest.

Keep the original kernel and header package archives.

### Package recovery

Preview the recovery operation:

```bash
sudo python3 rollback-artix.py \
    --recovery /path/to/recovery-directory
```

Use the recovery directory created during package installation.

To restore the previous packages:

```bash
sudo python3 rollback-artix.py \
    --recovery /path/to/recovery-directory \
    --apply
```

Verify the initramfs and bootloader configuration before rebooting.

Automated package replacement and recovery remain experimental. A complete live installation and recovery cycle has not yet been validated. Keep a working recovery medium available.

## 7. Tested configuration

The camera fix was tested on the following system:

| Component | Configuration |
| --- | --- |
| Camera | Logitech BRIO 4K |
| USB device ID | 046d:085e |
| USB controller | ASMedia ASM1042A |
| PCI device ID | 1b21:1142 |
| Motherboard | ASUS Crosshair V Formula-Z |
| Processor | AMD FX-8350 |
| Architecture | x86_64 |
| Operating system | Artix Linux / OpenRC |
| Kernel | Linux 7.2.10 |

This is the tested configuration, not a list of mandatory hardware or distribution requirements.

## 8. Performance

The patch enabled video streaming in both 4K30 and Full HD60 modes on the tested hardware.

| Test | Result |
| --- | --- |
| 4K resolution | 3840 × 2160 |
| Full HD resolution | 1920 × 1080 |
| Full HD60 median frame rate | 58.43 FPS |
| 4K30 median frame rate | 29.54 FPS |
| Extended 4K streaming test | 120 seconds |
| Received video buffers | 3571 |
| Non-empty buffers without V4L2 error flags | 3569 |
| Non-empty buffers without V4L2 error flags (%) | 99.944% |
| Empty buffers | 0 |
| Buffer sequence gaps | 0 |

The frame-rate measurements were obtained in a separate test using the portable UVC driver on an existing patched kernel.

Compatibility with other hardware configurations, kernel versions and Linux distributions may vary.

For detailed results, see [VALIDATION.md](VALIDATION.md).

## Licensing

Modified Linux kernel source files retain their original licenses.

Independent installation scripts, configuration templates and documentation are distributed under the GNU General Public License v3.0 only.

See [LICENSES](../LICENSES/README.md) and [Code provenance](PROVENANCE.md) for further information.
