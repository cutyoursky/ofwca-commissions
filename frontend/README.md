# Frontend – OFWCA Commissions

Angular 22 + Angular Material. Opis całego projektu: [../README.md](../README.md).

## Uruchomienie

```
npm install
npm start          # http://localhost:4200, /api -> http://127.0.0.1:8000 (proxy.conf.json)
npx ng test        # testy (Vitest)
npx ng build       # build produkcyjny do dist/
```

Backend musi działać na porcie 8000 (`python -m scripts.demo` albo `uvicorn ...` z folderu `backend`).

## Struktura

```
src/app/api/models.ts     kopia docs/models.ts (kontrakt; test w backendzie pilnuje zgodności)
src/app/api/api.ts        ApiService – jedyne miejsce z wywołaniami HTTP; komunikatBledu
src/app/wspolne/format.ts formatowanie kwot (pipe kwota), procentów i okresów
src/app/ekrany/           ekrany: import, transakcje, do-wyjasnienia, rozliczenie, nota, stawki
```

## Uwaga (Windows)

Vitest wymaga ścieżki z wielką literą dysku. Jeśli `ng test` kończy się błędem
„Vitest failed to find the runner”, uruchom testy z `C:\...` (cmd / PowerShell),
a nie z `c:\...` (np. terminal Git Bash).
