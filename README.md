# IT AssetDesk

**Python + tkinter/ttk + SQLite** — lokalna aplikacja desktopowa do ewidencji przykładowego sprzętu IT. Działa offline, bez zewnętrznych bibliotek.

![Okno z fikcyjnymi danymi](docs/preview.png)

## Funkcje

- Karty urządzeń: numer inwentarzowy, nazwa, kategoria, serial, lokalizacja, status, gwarancja i notatka.
- Unikalne numery inwentarzowe i niepuste numery seryjne.
- Połączone wyszukiwanie i filtry.
- Gwarancja do 30 dni i osobny widok terminów przeszłych.
- Historia statusu w tej samej transakcji co zmiana rekordu.
- Wycofanie zachowuje kartę i historię.
- Eksport widocznych rekordów do CSV z UTF-8 BOM.

## Uruchomienie

**Python 3.11+ z tkinter**. W Windows tkinter jest składnikiem standardowej instalacji; niektóre dystrybucje Linuksa wymagają osobnego pakietu systemowego.

    python app.py --demo
    python app.py --demo --db demo.sqlite

Albo START.bat w Windows. --demo dodaje 12 fikcyjnych urządzeń tylko do pustej bazy.
Dane: data/assets.sqlite. Repozytorium nie zawiera bazy użytkownika.

## Kod i testy

- app.py — GUI i zdarzenia.
- model.py — walidacja, SQL, transakcje, filtry i eksport.
- test_model.py — testy z osobnymi bazami tymczasowymi.

    python -m unittest -v test_model

10 testów: trwałość, wymagane pola, unikalność, puste seriale, daty, granice gwarancji, filtry, historia/rollback, demo i CSV. W Windows dodatkowo sprawdzono uruchomienie GUI, tabelę, wyszukiwanie, filtr gwarancji i reset.

## Ograniczenia i pochodzenie

Demonstracja przygotowana z pomocą AI w grudniu 2026, bez rzeczywistych danych pracowników i bez wdrożenia w firmie. Jeden lokalny użytkownik, bez logowania i sieciowego skanowania. SQLite lower/NOCASE ma ograniczoną obsługę wielkości liter spoza ASCII. Kopię bazy wykonuj po zamknięciu programu.
