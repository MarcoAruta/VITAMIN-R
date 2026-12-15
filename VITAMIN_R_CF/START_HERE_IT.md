> **Explain Verdict:** nuova estensione dello Strategy Lab con renderer deterministico e LLM locale opzionale. Guida: [EXPLAIN_VERDICT_START_IT.md](EXPLAIN_VERDICT_START_IT.md).

> **Nuova interfaccia AAMAS Strategy Lab:** per il tour interattivo del CGS e dei counterwitness, apri [DEMO_LAB_START_IT.md](DEMO_LAB_START_IT.md). Il comando `python demo/natatl_counterfactual_demo.py` ora apre la nuova vista; il vecchio server rimane in `demo/natatl_counterfactual_demo_legacy.py`.

# VITAMIN-R: counterexample-guided search -- guida operativa

**Snapshot sperimentale del 14 novembre 2026.** Si parte dallo ZIP allegato
`vitamin-model-checker-feat-natatl-memoryless-recall.zip`, che contiene gia'
entrambe le implementazioni e le correzioni documentate dopo la review.
Non e' una release ufficiale di VITAMIN, ne' un aggiornamento pubblicato su GitHub.
Il commento dell'archivio identifica il commit
`2908c73c03bafb9108e62c4dbad6dc2e40936913`; non e' stata verificata la sua
posizione rispetto al branch remoto. Provenienza e differenze sono in `PROVENANCE.json`.

## 1. Ambiente e verifica iniziale

Usa **Python 3.12** (anche 3.11 e' coerente con le dipendenze del progetto).
Evita Python 3.13 in un nuovo ambiente: il pin NumPy ereditato e' 1.26.x.
Esegui tutti i comandi dalla cartella estratta, quella contenente `pyproject.toml`.

```bash
python -m venv .venv
```

Attiva con `.venv\Scripts\Activate.ps1` in Windows PowerShell oppure
`source .venv/bin/activate` su Linux/macOS. Su PyCharm seleziona questo stesso
interprete e questa cartella come working directory.

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev,benchmarks]"
python -m pytest -q model_checker/tests/unit/algorithms/natatl/test_counterfactual.py
python -m pytest -q model_checker/tests
```

`dev` installa gli strumenti di test; `benchmarks` aggiunge psutil, usato per la
memoria del processo. Nessun LLM, servizio cloud o chiave API e' necessario.
La validazione locale del pacchetto e le differenze dell'ambiente sono riportate
in `validation/VALIDATION_REPORT.md`: i test non sostituiscono una prova formale.

## 2. Demo interattiva locale

```bash
python demo/natatl_counterfactual_demo.py
```

Apri l'indirizzo localhost stampato dal programma. L'interfaccia permette di
modificare modello TXT, formula, bound/coalizione, semantica, ablation e timeout;
mostra witness, tracce/lassi fallimentari e contatori, anche affiancando baseline
ed esecuzione ottimizzata. Lo scenario `history_alias` ha osservazioni correnti
identiche ma richiede GO seguito da IDLE: a bound 3 e coalizione {1,2} il backend
recall vince, quello memoryless no. Non e' una comparazione generale di velocita'.
Il server e' per uso personale locale, non un servizio pubblico multiutente.

## 3. Singola verifica da terminale

```bash
python -m model_checker.natatl_cli --model examples/natatl_cf/history_alias.txt --formula "<{1,2},3>F goal" --semantics recall --mode full --timeout 30 --collect-evidence --json runs/example.json
```

Per memoryless cambia `--semantics memoryless`; la sua convenzione ereditata e'
`--appropriateness first-match`. Puoi scegliere esplicitamente `global`.
Recall usa sempre appropriatezza globale e fallback obbligatorio IDLE.
Le differenze semantiche non vengono nascoste: stesso k non significa stesso
problema nei due backend. Per file formula usa `--formula-file formula.txt`.

La nuova API Python e' `model_checker.algorithms.explicit.NatATL.optimized.model_checking`.
Le vecchie entrypoint mantengono il comportamento baseline: per attivare tutte
le nuove ottimizzazioni usa la CLI/API qui descritta, non un vecchio main.py.

## 4. Campagne locali, nell'ordine consigliato

**Smoke di compatibilita':** 30 processi isolati, nessuna pretesa di performance.

```bash
python experiments/natatl_cf/run.py --preset smoke --out runs/smoke --timeout 30 --memory-mb 4096
```

**Pilot:** 360 esecuzioni predefinite, tre ripetizioni, cinque ablation, entrambi
i backend. Serve a scegliere limiti ragionevoli prima delle campagne piu' grandi.

```bash
python experiments/natatl_cf/run.py --preset pilot --out runs/pilot --timeout 60 --memory-mb 4096
```

**Bound k:** separa controlli positivi facili, ricerca fallimentare e sequenze
history-dependent. Il fatto che k=32 termini non prova un witness minimo di costo 32.

```bash
python experiments/natatl_cf/run.py --preset k --out runs/k --timeout 120 --memory-mb 4096
```

Per gli altri assi sostituisci `k` con `states`, `props` o `coalition` e cambia
cartella di output. `--preset suite` combina gli assi (2280 esecuzioni predefinite).
Controlla prima il piano senza eseguirlo:

```bash
python experiments/natatl_cf/run.py --preset suite --out runs/suite --timeout 120 --memory-mb 4096 --plan-only
python experiments/natatl_cf/run.py --preset suite --out runs/suite --timeout 120 --memory-mb 4096 --resume
```

Per riprendere un'esecuzione interrotta, ripeti **lo stesso comando** aggiungendo
`--resume`. Codice, ambiente, input e opzioni devono coincidere. Per cambiare
un limite o il codice crea una nuova cartella. `--retry-unknown` con `--resume`
riprova timeout/errori senza cambiare il protocollo.

Il filtro ATL e' inizialmente **disattivato**: su istanze ATL-negative altrimenti
nasconderebbe il contributo del riuso dei fallimenti. Valutalo come ablation
separata aggiungendo `--atl-prefilter` e usando una nuova cartella di output.

Il dettaglio di famiglie, configurazioni personalizzate, metriche e cautele e'
in `experiments/natatl_cf/README.md`.

## 5. Cosa e' implementato e cosa no

- Cache memoryless dell'esatta relazione dei successori; cache recall del
  quoziente per bisimulazione del prodotto, preservando gli stati originali.
- Riuso di prefissi finiti e lassi ottenuti da strategie complete, ammissibili e
  verificate false. Con recall il lasso viene rieseguito sui **nuovi monitor**:
  la ripetizione del solo stato CGS non giustifica il pruning.
- Pruning anticipato di profili collettivi parziali: alcune strategie individuali
  sono complete, gli altri agenti della coalizione ancora non assegnati.
  Il certificato deve valere per **tutte** le loro azioni ammesse.
- La generazione delle guardie/strategie rimane quella bounded del progetto;
  non e' stata sostituita da POS2NAT. Non si apprendono vincoli su qualsiasi
  regex o lista di regole ancora incompleta. Con un solo agente non esiste il
  pruning di prefissi collettivi, ma rimangono replay e cache.
- La cache recall entra **dopo** aver costruito il prodotto; il replay puo'
  evitarne la costruzione, ma dopo aver controllato l'appropriatezza.
- Limiti di tempo, memoria e candidati danno UNKNOWN, mai FALSE. Il limite
  interno al replay rinuncia soltanto al filtro e prosegue la verifica normale.

## 6. Risultati da conservare e paper

Per ogni campagna conserva l'intera cartella: `results.csv`, `summary.md/json`,
`manifest.json`, `plan.json`, modelli, log e JSON per caso. Non inviare soltanto
medie o screenshot: i risultati UNKNOWN e i contatori parziali sono essenziali.

```bash
python experiments/natatl_cf/summarize.py --out runs/pilot
```

Il paper Overleaf e' consegnato in un archivio separato. Descrive il software e
il protocollo, ma lascia **esplicitamente in sospeso i risultati prestazionali**.
Prima della submission servono campagne completate e analizzate, URL del video,
URL dell'artefatto pubblicato, conferma dei metadati e nota del supervisore.

`by_configuration.csv` aggrega le ripetizioni dello stesso problema e modalita', con contatori e tempi per studiare i bottleneck senza mescolare famiglie e valori di k.

I report e le patch storiche nella radice sono conservati dallo ZIP originale: per il contratto attuale usa `docs/NatATL/SEMANTIC_CONTRACT.md`, `RECALL_COMPLETENESS.md`, `REVIEW_RESOLUTION.md` e la nuova nota `COUNTERFACTUAL_SOUNDNESS.md`. Non riapplicare vecchie patch alla cieca.
