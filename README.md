# Logitech BRIO 4K – Linux Camera Fix

Linux webcam patch for USB 3.0 streaming issues, ASMedia ASM1042A controller failures, xHCI/UVC errors, frame loss and unstable 4K30 / 1080p60 video capture.

[Polski](README.pl.md) · [Test results](docs/VALIDATION.md) · [Installation details](docs/INSTALLATION.md) · [Licenses](LICENSES/README.md)

**v0.2-rc2 — experimental source release.** The camera patch has been tested on the hardware below. The helper is not a validated one-click system installer. Do not replace a production kernel using this candidate without independent verification and a recovery plan.

## Tested hardware

- Logitech BRIO 4K (USB `046d:085e`)
- ASMedia ASM1042A (PCI `1b21:1142`), USB 3.0
- ASUS Crosshair V Formula-Z, AMD FX-8350, x86_64
- Artix Linux / OpenRC, Linux 7.2.10-artix1-1-brio

Earlier FIX79 4K30 capture: **3569/3571 nonempty buffers without V4L2 error flags (99.944%)**, no sequence gaps in 120 seconds. Portable UVC test: 1080p60 and 4K30 passed on the already patched kernel. These are separate tests, not a guarantee of zero dropped or corrupted frames. See validation details.

## Quick start (source only, no root)

Requires Python 3, Git and an existing compatible user-owned Linux 7.2.10 source tree, not installed kernel headers. Do not run while another build edits that tree.

```sh
sha256sum -c SHA256SUMS
python3 install.py selftest
python3 install.py detect
python3 install.py check --source /path/to/linux
python3 install.py prepare --source /path/to/linux
```

The last command modifies eight source files and backs them up locally. No automatic download, additional kernel package, full-tree copy, compilation or system installation occurs in these steps. `python3 install.py revert --source /path/to/linux` reverses the source patch, not the installed kernel.

The patch modifies UVC, xHCI, USB Core and a shared USB header. A stock kernel cannot be fixed by replacing UVC alone. Rebuild all affected dependencies using matching Kbuild artifacts when available; a full build may be necessary. Use the existing kernel configuration and the distribution's supported build/install workflow. Keep a recoverable original kernel before replacing any installed artifacts. See [installation details](docs/INSTALLATION.md) for limitations, boot options, and experimental Artix helpers.

No network-driver patches or binaries are included. External modules (including Broadcom wl) may be affected by a kernel replacement; the experimental Artix deployment helper refuses such configurations. No claim of support for other distributions or kernel versions.

## Licensing

Linux changes retain upstream per-file licensing (GPL v2 compatible). Original independent scripts, configuration templates and documentation: GNU GPL-3.0-only. See [LICENSES](LICENSES/README.md) and [provenance](docs/PROVENANCE.md). No kernel images or binary modules are distributed.
