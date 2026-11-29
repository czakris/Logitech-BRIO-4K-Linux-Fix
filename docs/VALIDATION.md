# Validation

## Tested hardware

- Camera: Logitech BRIO 4K (046d:085e)
- USB 3.0 controller: ASMedia ASM1042A (1b21:1142)
- Motherboard: ASUS Crosshair V Formula-Z
- Processor: AMD FX-8350
- Operating system: Artix Linux / OpenRC
- Linux kernel: 7.2.10

## Video streaming performance

| Test | Result |
| --- | --- |
| 4K30 extended test | 120 seconds |
| Received video buffers | 3571 |
| Non-empty buffers without V4L2 errors | 3569 |
| Buffers with V4L2 errors | 2 |
| Empty buffers | 0 |
| Sequence gaps | 0 |
| Error-free, non-empty buffers | 99.944% |
| Portable UVC – 1080p60 | 58.43 FPS median |
| Portable UVC – 4K30 | 29.54 FPS median |
| Detected controller failure patterns during Portable UVC tests | 0 |

## Patch and installation tests

| Test | Result |
| --- | --- |
| Source patch verification | PASS – 8/8 files |
| Source patch reversion | PASS – 8/8 files |
| Portable UVC driver compilation | PASS |
| Portable UVC driver live testing on the existing patched kernel | PASS |
| GRUB configuration preview | PASS |
| Simulated rollback tests | PASS – 10/10 |

## Conclusion

The camera fix successfully enabled video streaming at 3840 × 2160 (30 FPS) and 1920 × 1080 (60 FPS) on the tested hardware.

The extended 4K streaming test achieved 99.944% non-empty video buffers without V4L2 error flags, with no sequence gaps detected.

Compatibility with other hardware, kernel versions and Linux distributions may vary. Full installation of the Portable kernel and live system rollback have not yet been validated.
