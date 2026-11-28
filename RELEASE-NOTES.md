# v0.2-rc2 — Experimental source release

- Logitech BRIO 4K camera fixes for USB 3.0 on tested ASMedia ASM1042A hardware.
- Portable hardware identification by PCI ID rather than machine-specific PCI address.
- Tested 4K30 and 1080p60 Portable UVC operation on an existing patched Linux kernel.
- Lightweight source patch helper, optional incremental Kbuild, GRUB integration templates and experimental Artix deployment/recovery helpers.
- Source and GRUB-preview checks passed on Artix; system package deployment and rollback are not live-validated. External-module guard remains enabled.
- No binary kernel, network-driver modification or private configuration included.

This is a pre-release for technical users. Read the README and limitations before modifying a system.
