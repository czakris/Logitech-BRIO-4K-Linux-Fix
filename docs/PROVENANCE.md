# Code provenance

This project was developed to resolve USB 3.0 video streaming problems affecting the Logitech BRIO 4K camera when connected to the ASMedia ASM1042A controller under Linux.

The patch is based on Linux 7.2.10 and modifies eight source files covering the UVC driver, xHCI driver and USB core.

## Upstream contributions

The patch includes an xHCI dequeue correction corresponding to work by Mathias Nyman, with earlier contributions by Michal Pecio.

References:

- [xHCI dequeue correction – kernel commit](https://git.zx2c4.com/laptop-kernel/commit/drivers/usb?id=7c0c31c66a7f9daace156bac427aafb2f4bbb5fc)
- [Original patch submission](https://patch.msgid.link/20260806142113.2436238-7-mathias.nyman@linux.intel.com)
- [Earlier Linux USB development discussion](https://lore.kernel.org/linux-usb/20250225125939.7a248e38@foxbook/)

Exact correspondence with the upstream patch has not yet been independently verified.

## Hardware compatibility

The portable implementation identifies the ASMedia ASM1042A controller by its PCI vendor and device identifiers rather than a fixed PCI address.

This allows the hardware-specific correction to operate independently of the controller's location on the PCI bus.

## Licensing

Modified Linux kernel source files retain their original licenses. Independent installation tools, configuration templates and project documentation are licensed under GNU GPL-3.0-only.

See [LICENSES](../LICENSES/README.md) for details.
