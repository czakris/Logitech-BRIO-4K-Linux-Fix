# Logitech BRIO 4K – Linux Camera Fix (Lite)

Poprawka kamery dla problemów transmisji USB 3.0, xHCI/UVC, utraty klatek i awarii kontrolera ASMedia ASM1042A. Eksperymentalne wydanie źródłowe v0.1; **nie jest automatycznym instalatorem systemowym**. ZIP zawiera edytowalne źródła łatki, skryptów i szablonów konfiguracji, bez obrazu kernela i modułów.

## Szybkie użycie

Wymagania: Python 3, Git, istniejące źródła Linux 7.2.10 należące do użytkownika. Nie uruchamiaj podczas budowania lub edycji tego samego drzewa. Nie stosuj do zainstalowanych nagłówków zamiast pełnych źródeł. Wersja źródeł dystrybucji może zawierać kolidujące poprawki: automat odmówi, jeżeli kontekst łatki nie pasuje. `check` sprawdza kontekst, nie autentyczność źródeł ani zgodność binarną.

```sh
python3 apply.py check --source /ścieżka/do/linux
python3 apply.py apply --source /ścieżka/do/linux
```

Drugi krok jest opcjonalny i modyfikuje wyłącznie osiem plików w istniejącym drzewie. Kopia tych plików z manifestem SHA256 trafia do prywatnego katalogu `BRIO-LITE-BACKUP.*` w katalogu domowym (można wybrać `--backup-parent`). Nie pobiera i nie rozpakowuje kernela, nie tworzy pakietów, nie zmienia .config, nie używa sudo, nie uruchamia kompilacji, nie dotyka GRUB ani sieci. Odwrócenie łatki w źródłach: `python3 apply.py revert --source /ścieżka/do/linux`; również tworzy kopię. Nie jest to rollback zainstalowanego kernela. W razie przerwania operacji zachowaj kopię i sprawdź stan plików przed dalszymi działaniami.

## Kompilacja i aktywacja

Użyj istniejącego, zgodnego drzewa Kbuild i konfiguracji swojego kernela. Zmienione są USB Core, xHCI, UVC i publiczny nagłówek USB. Na testowanym systemie xHCI jest wbudowany w obraz jądra. Samo podmienienie uvcvideo.ko na standardowym kernelu nie wystarczy. Kompilacja przyrostowa może wykorzystać wcześniejsze obiekty, lecz Kbuild może przebudować zależne obiekty po zmianie nagłówka; nie wolno wymuszać pominięcia zależności. Jeśli nie ma zgodnych artefaktów, potrzebna może być pełna kompilacja. Nie zmieniaj lokalnej wersji jądra ani konfiguracji dla samej łatki. Nie nadpisuj działającego kernela lub modułów bez zweryfikowania całego zestawu, initramfs, modułów zewnętrznych (DKMS), podpisów i możliwości odzyskania systemu. Instalacja in-place i rollback systemowy nie zostały jeszcze zwalidowane.

`python3 apply.py boot-args` wypisuje sprawdzone wartości parametrów BRIO; szablon obejmuje opcje xHCI i UVC. Obsługa parametrów UVC z linii poleceń kernela zależy od sposobu ładowania modułu, nie była jeszcze osobno zwalidowana. Nie dodawaj globalnych opcji modprobe nieobsługiwanych przez niezałatany kernel. Reguła udev i skrypt ustawienia ekspozycji są szablonami do integracji, nie są automatycznie instalowane.

## Wyniki

Artix Linux, x86_64, Linux 7.2.10-artix1-1-brio, Logitech BRIO 046d:085e, ASMedia 1b21:1142. W FIX79: 3569/3571 niepustych buforów bez flagi błędu (99,944%), zero luk numeracji, 120 s 4K30. W GH08: test Portable UVC na istniejącym poprawionym kernelu, 300 klatek FHD60 (mediana V4L2 58,43 FPS), 150 klatek 4K30 (29,54 FPS), brak wykrytych wzorców awarii kontrolera, przywrócenie oryginalnego modułu PASS. Nie jest to gwarancja dla innych konfiguracji ani test dekodowania każdego obrazu.

Łatka Portable jest identyczna z GH06/GH09; żadnych zmian runtime. Pełny build GH10 pozostaje w trakcie / bez wyniku w chwili przygotowania paczki. Autentyczność lokalnego archiwum bazowego, dokładne pochodzenie wszystkich zmian i test regresji innych USB pozostają otwarte. Nie publikować jako stabilnego instalatora bez tych kontroli. Licencje plików kernela pozostają zgodne z oryginalnym SPDX; samodzielny skrypt GPL-3.0-only. Zob. docs/PROVENANCE.md.

Licensing / Licencje: [LICENSES/README.md](../LICENSES/README.md).

Osobny szablon parametrów UVC: `config/uvcvideo-brio.conf.example`; stosować wyłącznie z poprawionym kernelem.

## Instalator RC1 — opcjonalny

Wariant eksperymentalny do samodzielnej walidacji. Nie pobiera ani nie kopiuje drzewa kernela, nie wymusza kompilacji, nie tworzy osobnego pakietu kernela. `install.py` ma komendy `detect`, `check`, `prepare`, `build`, `revert`, `activate`, `rollback-grub` i `selftest`.

```sh
python3 install.py selftest
python3 install.py detect
python3 install.py check --source /ścieżka/do/linux
```

`prepare` nakłada łatkę z kopią ośmiu plików. `build --source ... --release ... --jobs 2` uruchamia zwykłe przyrostowe Kbuild w tym samym przygotowanym drzewie, bez `make clean`. Nie wymusza przebudowy wszystkich modułów, ale zmiana wspólnego nagłówka może jej wymagać. Nie instaluje plików binarnych. Po kompilacji trzeba przygotować pakiety zgodne z własną dystrybucją i jej konfiguracją. Nie należy używać nagłówków zamiast pełnych źródeł.

### Aktywacja na działającym, poprawionym kernelu

`sudo python3 install.py activate --pkgbase linux --image /vmlinuz-linux` sprawdza gotowy kernel, urządzenia oraz dokładny wpis GRUB; domyślnie nie zapisuje zmian. `--apply` wykonuje kopię GRUB, sprawdza składnię i zapisuje parametry wyłącznie w pasujących liniach `linux`/`linuxefi`. Nazwy `linux` i `/vmlinuz-linux` są przykładami, trzeba użyć rzeczywistych wartości. Nie stosować na niepoprawionym kernelu. Nie zmienia `/etc/default/grub` ani innych wpisów; po ponownym wygenerowaniu grub.cfg należy ponownie aktywować opcje. UVC na linii poleceń kernela wymaga lokalnej walidacji; nie instalujemy globalnych opcji modprobe. Reguła udev i skrypt ekspozycji pozostają opcjonalnymi szablonami. `rollback-grub --backup /var/lib/BRIO-GRUB-BACKUP...` przywraca kopię tylko wtedy, gdy konfiguracja nie została później zmieniona.

### Zastąpienie istniejącego pakietu Artix (osobny etap, NIE przetestowane LIVE)

`deploy-artix.py` to eksperymentalny wrapper pacmana, a nie generator pakietów. Przyjmuje istniejące, zaufane lokalne archiwa nowych i starych pakietów kernela oraz nagłówków. Muszą mieć identyczne nazwy pakietów jak zainstalowane; wydanie modułów musi się różnić, aby nie mieszać modułów załadowanych przed restartem. Nie tworzy dodatkowego wpisu GRUB ani dodatkowej nazwy pakietu. Standardowe hooki dystrybucji mogą wykonywać działania związane z instalacją. Automat odmawia instalacji w razie wykrycia DKMS lub modułów zewnętrznych (w tym Broadcom wl), rozbieżności metadanych albo niestandardowego rozruchu. Nie nadaje się więc do bezpośredniego uruchomienia na obecnej konfiguracji deweloperskiej z wl. Nie zastępuje walidacji ABI, podpisów, initramfs i autentyczności pakietów.

Najpierw kontrola odczytowa (wymaga root, bo sprawdza chronione pliki):

```sh
sudo python3 deploy-artix.py --pkgbase linux --kernel /ścieżka/nowy-kernel.pkg.tar.zst --headers /ścieżka/nowe-nagłówki.pkg.tar.zst --old-kernel /ścieżka/stary-kernel.pkg.tar.zst --old-headers /ścieżka/stare-nagłówki.pkg.tar.zst
```

Przykładowe ścieżki należy zastąpić rzeczywistymi. Dopiero po ręcznym potwierdzeniu zgodności pakietów oraz gotowości nośnika ratunkowego można rozważyć `--apply --trusted-packages`. Archiwa i ich katalogi muszą być kontrolowane przez root; nie usuwaj starych archiwów. Skrypt zachowuje kopie plików rozruchowych w prywatnym katalogu `/var/lib/BRIO-ARTIX-RECOVERY.*` i używa `pacman -U` bez automatycznego restartu. W razie błędu nie kontynuuj rozruchu w ciemno: zainstaluj stare pakiety z zachowanych archiwów za pomocą pacmana (w środowisku ratunkowym z zamontowanym systemem i /boot, jeżeli potrzeba), sprawdź initramfs i GRUB oraz porównaj kopie z `recovery.json`. Przywrócenie pakietów nie zostało zautomatyzowane ani przetestowane. Nie uznawaj instalacji za kompletną bez sprawdzenia rozruchu i aktywacji parametrów na poprawionym kernelu.

## RC2 — przywracanie pakietów

RC2 dodaje `rollback-artix.py` i testy offline `python3 test-rollback.py`. Łatka i mechanizm źródłowy pozostają identyczne z RC1. Na rzeczywistym Artix RC1 zwalidowano nakładanie/cofanie łatki (8/8 plików) i podgląd GRUB, nie instalację systemową.

Przy zastępowaniu pakietów RC2 wymaga zachowania nazw istniejącego kernela i nagłówków, ale różnych wersji pakietów oraz odrębnych wydań modułów. Zapisuje zweryfikowane i zsynchronizowane kopie plików rozruchowych oraz manifest recovery.json w katalogu prywatnym roota. Nie kopiuje całych archiwów pakietów: zachowaj ich oryginalne pliki. Po rozpoczęciu wymiany pakietów może dojść do niedostępności modułów aktualnie uruchomionego kernela; nie uruchamiaj eksperymentalnej instalacji na ważnym systemie bez nośnika ratunkowego. Blokada DKMS/modułów zewnętrznych obowiązuje nadal.

Podgląd przywracania (bez zapisu): `sudo python3 rollback-artix.py --recovery /var/lib/BRIO-ARTIX-RECOVERY.<id>` (podstaw rzeczywistą ścieżkę z raportu RC2). Dopiero po weryfikacji i przygotowaniu możliwości odzyskania systemu można dodać `--apply`. Automat sprawdza metadane, sumy archiwów i kopii rozruchowych, wersje pakietów, następnie przywraca stare pakiety za pomocą pacmana. Nie nadpisuje ręcznie GRUB, nie restartuje i nie obiecuje pełnego odzyskania rozruchu: sprawdzenie initramfs, GRUB oraz możliwość uruchomienia pozostają konieczne. Brak lub niespodziewana wersja pakietu wymaga ręcznego odzyskania. Manifesty RC1 nie są obsługiwane. Testy z atrapą pacmana nie są dowodem działania rzeczywistej transakcji pakietowej. Nie uruchamiaj deploy ani rollback na komputerze z Broadcom wl jako testu.
