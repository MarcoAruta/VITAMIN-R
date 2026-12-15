# Recupero S4H senza ripetere VITAMIN-R

I 486 task S4H precedenti hanno `ERROR: No module named pkg_resources` (non timeout). Tutti i CSV originali sono in `runs/`.

Aprire **questa cartella** (`benchmark_s4h/NatATL_S4H_VITAMINR_Benchmark`) come progetto PyCharm. Nel terminale PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .\vitamin_r
.\.venv\Scripts\python.exe -m pip install -r requirements-comparison.txt
.\.venv\Scripts\python.exe -c "import pkg_resources, binarytree, ply; print('S4H dependencies OK')"
```

**Smoke first:**

```powershell
.\.venv\Scripts\python.exe -m compare.runner --preset smoke --engines s4h --timeout 10 --repeat 1 --memory-mb 4096 --out runs_fixed_s4h\smoke
```

Controllare `runs_fixed_s4h/smoke/summary.md`: gli status S4H devono essere diversi da `ERROR`. Se fallisce, NON lanciare gli altri sweep.

**Rerun dei soli S4H:**

```powershell
foreach ($axis in @("pilot", "states", "agents", "props", "k")) {
    .\.venv\Scripts\python.exe -m compare.runner --preset $axis --engines s4h --timeout 90 --repeat 3 --memory-mb 4096 --out "runs_fixed_s4h\$axis"
}
```

**Associare alle vecchie misure VITAMIN-R**, senza modificarle:

```powershell
foreach ($axis in @("smoke", "pilot", "states", "agents", "props", "k")) {
    .\.venv\Scripts\python.exe -m compare.combine_fixed_s4h --old "runs\$axis" --s4h "runs_fixed_s4h\$axis" --out "runs_repaired\$axis"
}
```

Per il grafico finale e' necessario validare concordanza dei risultati e l'effettiva confrontabilita' del costo (`case_semantic_bound_equivalent=False` nei dati originali). Nessun `LEGACY_REPORTED_FALSE_UNCERTIFIED` deve essere trattato come False certificato.
