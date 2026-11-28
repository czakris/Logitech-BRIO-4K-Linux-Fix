# Logitech BRIO 4K – Linux Camera Fix

Poprawka obsługi kamery Logitech BRIO 4K pod Linuksem: problemy transmisji USB 3.0, awarie kontrolera ASMedia ASM1042A, błędy xHCI/UVC, utrata klatek i niestabilny obraz 4K30 / Full HD60.

[English](README.md) · [Wyniki testów](docs/VALIDATION.md) · [Szczegóły instalacji](docs/INSTALLATION.pl.md) · [Licencje](LICENSES/README.md)

**v0.2-rc2 — eksperymentalne wydanie źródłowe.** Poprawkę kamery sprawdzono na wskazanym sprzęcie. Instalator nie jest jeszcze zwalidowanym rozwiązaniem jednego kliknięcia. Nie zastępuj działającego kernela na ważnym komputerze bez niezależnej kontroli i możliwości odzyskania systemu.

## Przetestowana konfiguracja

- Logitech BRIO 4K (USB `046d:085e`)
- ASMedia ASM1042A (PCI `1b21:1142`), USB 3.0
- ASUS Crosshair V Formula-Z, AMD FX-8350, x86_64
- Artix Linux / OpenRC, Linux 7.2.10-artix1-1-brio

FIX79, 4K30: **3569/3571 niepustych buforów bez flagi błędu V4L2 (99,944%)**, zero luk w numeracji w teście 120 s. W osobnym teście Portable potwierdzono działanie 4K30 oraz Full HD60 na już poprawionym kernelu. Nie gwarantujemy zerowej utraty klatek ani poprawnego dekodowania każdego obrazu.

## Szybkie użycie (źródła, bez sudo)

Wymagania: Python 3, Git i istniejące zgodne źródła Linux 7.2.10 należące do użytkownika (nie same zainstalowane nagłówki). Nie uruchamiaj podczas innej kompilacji tego drzewa.

```sh
sha256sum -c SHA256SUMS
python3 install.py selftest
python3 install.py detect
python3 install.py check --source /ścieżka/do/linux
python3 install.py prepare --source /ścieżka/do/linux
```

Ostatni krok nakłada łatkę na osiem plików i tworzy ich lokalną kopię. Te polecenia nie pobierają kernela, nie tworzą drugiego drzewa ani pakietów, nie kompilują i nie instalują systemowo. `python3 install.py revert --source /ścieżka/do/linux` odwraca łatkę źródłową, a nie zainstalowany kernel.

Zmiany obejmują UVC, xHCI, USB Core i wspólny nagłówek USB. Sama wymiana modułu UVC w standardowym kernelu nie wystarczy. Kbuild musi przebudować wymagane zależności; jeżeli brakuje zgodnych artefaktów, może być konieczna pełna kompilacja. Zachowaj konfigurację kernela oraz możliwość odzyskania systemu. Szczegóły opcji uruchomieniowych i eksperymentalnych narzędzi Artix w [instrukcji](docs/INSTALLATION.pl.md).

Nie dostarczamy poprawek sieciówki ani binariów. Zastąpienie kernela może jednak wpłynąć na moduły zewnętrzne, dlatego eksperymentalny mechanizm wdrażania Artix odmawia pracy w takich konfiguracjach, w tym z Broadcom wl. Nie deklarujemy kompatybilności z innymi dystrybucjami ani wersjami kernela.

## Licencje

Kod Linux zachowuje licencje poszczególnych plików zgodne z GPL v2. Nasze samodzielne skrypty, szablony konfiguracji i dokumentacja: GNU GPL-3.0-only. Szczegóły: [LICENSES](LICENSES/README.md), [pochodzenie kodu](docs/PROVENANCE.md).
