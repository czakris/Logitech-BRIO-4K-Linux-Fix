# Provenance / Pochodzenie

The earlier reference patch (not included in this Lite bundle) was a byte-for-byte copy of the eight-file delta extracted from the local Linux 7.2.10 source archive and NATIVE tree, SHA-256 `f4bf9543592c557a45e7283b678ecfe630338591931f9a64337a0071a7040ba8`. The archive's external authenticity and correspondence between the source tree and the running kernel are not yet established.

The general xHCI dequeue change matches the implementation in Mathias Nyman's **xhci: move dequeue to next valid td instead of past cancelled one** (2026-08-06), committed by Greg Kroah-Hartman (2026-08-14), commit `7c0c31c66a7f9daace156bac427aafb2f4bbb5fc` in the consulted mirror. Exact hunk comparison and distribution baseline review remain pending. The commit credits earlier work by Michal Pecio. Retained unchanged in both variants.

- https://git.zx2c4.com/laptop-kernel/commit/drivers/usb?id=7c0c31c66a7f9daace156bac427aafb2f4bbb5fc
- https://patch.msgid.link/20260806142113.2436238-7-mathias.nyman@linux.intel.com
- https://lore.kernel.org/linux-usb/20250225125939.7a248e38@foxbook/

The portable variant changes only the UVC controller predicate and adds the required PCI include. Other changes remain byte-identical as source diffs. The five non-USB modified source files are intentionally outside this package; the effect of excluding them on a new build has not yet been tested.
