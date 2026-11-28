# Validation / Walidacja

The results below are separate development checkpoints, not results from an independent end-to-end installation of this release.

| Check | Result |
| --- | --- |
| FIX79 4K30, 120 s | 3571 buffers, 3569 nonempty/no V4L2 error flag, 2 error buffers, 0 empty, 0 sequence gaps |
| GH06 reference replay | 8/8 source files; portable scope and reverse checks passed |
| GH07-fix2 Portable UVC build | PASS against the existing patched kernel Kbuild tree |
| GH08 Portable UVC live | 1080p60: 300 requested frames, V4L2 median 58.43 FPS; 4K30: 150 requested, 29.54 FPS; 0 detected controller failure patterns; original UVC restored |
| RC1 source application/reversion | 8/8 files restored on extracted original sources |
| RC1 GRUB preview | 4 matching image lines; unrelated lines unchanged; syntax and idempotence PASS; actual GRUB untouched |
| RC2 rollback | 10/10 mocked tests in preparation environment; no actual package removal or rollback |

Portable patch SHA-256: `7704986bc8b9fac42321c7bd81276961c7f04af0ca35987fc298c12c4667ba9d`.

Open limitations: independent archive authenticity and full source-to-binary identity not established; no independent full Portable kernel runtime validation; no verified live package replacement, live rollback, or persistent UVC boot argument activation; no universal distribution compatibility or JPEG decoding qualification. The full GH10 build did not have a recorded successful completion. External driver compatibility is not established by the camera tests.

Polski: Wyniki odnoszą się do osobnych etapów. Nie przeprowadzono pełnego wdrożenia i rollbacku systemowego ani nie potwierdzono działania niezależnie zbudowanego kompletnego kernela Portable. Wynik 99,944% oznacza odsetek odebranych buforów bez flagi błędu, nie odsetek wszystkich potencjalnych klatek.
