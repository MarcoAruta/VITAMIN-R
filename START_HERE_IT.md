# VITAMIN-R AAMAS 2027 — archivio unificato

**Questo e il progetto consolidato.** Non sostituire la cartella `VITAMIN_R_CF` con le versioni ZIP precedenti: la versione piu recente dell'interfaccia Explain Verdict e gia qui.

## 1. Avvia la demo (PyCharm, Windows PowerShell)
Apri `VITAMIN_R_CF` come progetto, oppure usa un terminale dalla sua directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

Apri http://127.0.0.1:8765 . L'LLM e opzionale: la spiegazione deterministica funziona senza Ollama. Segui `VITAMIN_R_CF/EXPLAIN_VERDICT_START_IT.md`.

## 2. Dove sono benchmark e test gia eseguiti
- `VITAMIN_R_CF/validation/`: prove gia eseguite, log e smoke.
- `evidence/internal_natatl_360/`: **360 run originali**, 180 pair e statistiche.
- `VITAMIN_R_CF/experiments/natatl_extension/`: generatore dei nuovi benchmark 50--100 stati.
- `VITAMIN_R_CF/benchmarks/natatl_extension_50_100/`: modelli e casi pilot.
- `benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/`: comparatore S4H contro VITAMIN-R, eseguibile in proprio.
- `paper/current_overleaf/`: Overleaf piu recente con screenshot piccolo, audit S4H e ablation.
- `source_archives/`: tutti i 9 ZIP originali senza modifiche.

## 3. Confronto esterno: non confondere i risultati
Il CSV da 360 righe e **baseline vs full VITAMIN-R**. NON e un confronto S4H. Il progetto S4H contiene script e casi, ma nei nove ZIP non ci sono i risultati della campagna head-to-head ~3000 run. Per produrli avvia il runner nel progetto comparator; vedi `benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark/START_HERE_IT.md`.

Quando disponi dei CSV del confronto, copia in `evidence/external_s4h/results.csv` e usa lo script `paper/current_overleaf/scripts/plot_external_s4h_vs_vitamin.py --results <path> --out <output>`.

## 4. Overleaf
Carica il contenuto **della cartella** `paper/current_overleaf/`, non tutto questo archivio, dentro un progetto Overleaf. Le versioni precedenti sono in `paper/history/`.

## 5. Informazioni sui dati
Leggi `evidence/PROVENANCE.md` e `MANIFEST_SHA256.json`; distinguono dati osservati, benchmark input e risultati solo descritti nei messaggi.
