# Confronto NatATL memoryless S4H vs VITAMIN-R: istruzioni PyCharm

Questo progetto e' autonomo e non va sovrascritto sul progetto VITAMIN-R che stai gia' utilizzando. Apri la cartella `NatATL_S4H_VITAMINR_Benchmark` in PyCharm come progetto a parte. Imposta la cartella radice come Working Directory. Python consigliato: 3.12, Windows PowerShell.

## Installazione

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .\vitamin_r
.\.venv\Scripts\python.exe -m pip install -r requirements-comparison.txt
```

## Controllo rapido (18 subprocess, circa 5 s di timeout ciascuno)

```powershell
.\.venv\Scripts\python.exe -m compare.runner --preset smoke --timeout 5 --memory-mb 4096 --repeat 1 --out runs\smoke
```

## Pilot con stesso timeout / stessi casi

```powershell
.\.venv\Scripts\python.exe -m compare.runner --preset pilot --timeout 30 --memory-mb 4096 --repeat 1 --out runs\pilot
```

## Benchmark separati per stati, agenti, AP e k

Non farli girare in parallelo sullo stesso PC se i wall-time ti servono per il paper.

```powershell
.\.venv\Scripts\python.exe -m compare.runner --preset states --timeout 90 --memory-mb 4096 --repeat 1 --out runs\states
.\.venv\Scripts\python.exe -m compare.runner --preset agents --timeout 90 --memory-mb 4096 --repeat 1 --out runs\agents
.\.venv\Scripts\python.exe -m compare.runner --preset props  --timeout 90 --memory-mb 4096 --repeat 1 --out runs\props
.\.venv\Scripts\python.exe -m compare.runner --preset k      --timeout 90 --memory-mb 4096 --repeat 1 --out runs\k
```

Ogni preset include i tre motori `s4h`, `vitamin_baseline`, `vitamin_full`. S4H e' l'implementazione vecchia originale; `vitamin_baseline` e' VITAMIN-R memoryless senza cache e pruning controfattuale; `vitamin_full` e' il medesimo backend con tutte le ottimizzazioni. ATL pre-filter e' attivo per default sui due VITAMIN; S4H include il proprio ATL pre-check. L'esecuzione e' SOLO memoryless: il confronto recall con S4H sarebbe semanticamente improprio.

## Testare ESATTAMENTE i modelli NatATL delle tue campagne VITAMIN-R precedenti

Puoi importare i modelli e le formule dal `plan.json` di una campagna gia' eseguita nel progetto VITAMIN-R: non riutilizziamo i vecchi wall-time, perche' S4H e VITAMIN devono essere misurati sullo stesso PC nella stessa nuova campagna. L'importazione usa i soli casi memoryless e le sole formule `<{coalizione},k>F goal`, `X goal` o `G goal` con CGS deterministici totali e azioni GO/IDLE.

Nel terminale PowerShell, sostituisci `YOUR_NATATL_RUN` con il nome effettivo della cartella `runs` che contiene `plan.json` e `models`:

```powershell
$oldRuns = "$env:USERPROFILE\Downloads\NatATL_AAMAAS_Dataset_Expanded\VITAMIN_R_CF\runs\YOUR_NATATL_RUN"
.\.venv\Scripts\python.exe -m compare.import_vitamin_runs --run-dir $oldRuns --out benchmarks\existing_natatl_12.json --limit 12
.\.venv\Scripts\python.exe -m compare.runner --cases benchmarks\existing_natatl_12.json --timeout 60 --memory-mb 4096 --repeat 1 --out runs\existing_natatl_12
```

Per importare tutti i problemi, ripeti il comando senza `--limit 12` ma salva in un **altro** nome JSON; usa anche una nuova `--out`. Attenzione alle istanze ad alto k: possono esaurire tempo o memoria in S4H.

## Timeout lunghi e ripresa

Per una campagna da 1000 s, usa **una cartella diversa**, non sovrascrivere i precedenti output.

```powershell
.\.venv\Scripts\python.exe -m compare.runner --preset pilot --timeout 1000 --memory-mb 4096 --repeat 1 --out runs\pilot_1000
```

Se interrompi un comando, ripetilo identico aggiungendo `--resume`. I record completati vengono riutilizzati. NON modificare timeout/opzioni nella stessa cartella quando riprendi.

## Grafici e dati

In ogni cartella risultati il runner crea:

- `results.csv`: una riga per tool/caso/ripetizione, con verdict, tempo totale, timeout, RAM.
- `pairs.csv`: abbinamenti S4H contro VITAMIN sui medesimi modelli/formule.
- `summary.json`, `summary.md`: conteggi, concordanza, statistiche su casi entrambi positivi.
- `figures/completion.pdf` e `.png`: curve di completamento sul wall-time (log scale).
- `figures/paired_positive.pdf` e `.png`: scatter S4H vs VITAMIN solo per casi positivi concordanti.
- `tasks/<task_id>/stdout.log`, `stderr.log`, `record.json`: output e guasti; per S4H, `legacy_trace.log` e limitato ai primi 2 MB per non saturare il disco.
- `models/<case_id>_vitamin.txt`, `models/<case_id>_s4h.txt`: le due serializzazioni della STESSA struttura di transizione.

Per riunire diverse campagne con **lo stesso timeout** (senza contare due volte casi identici):

```powershell
.\.venv\Scripts\python.exe -m compare.merge_runs --inputs runs\states runs\agents runs\props runs\k --out runs\all_merged
```

Per rigenerare le figure senza rieseguire il benchmark:

```powershell
.\.venv\Scripts\python.exe -m compare.report --out runs\pilot
```

Per preparare il piano senza esecuzione: aggiungi `--plan-only` a un comando con nuova cartella `--out`.

## Limiti di scientificita' da non nascondere nel paper

L'originale S4H usa costo esatto dei guard per **ogni agente**, mentre NatATL implementato in VITAMIN-R usa un budget **collettivo** e il costo del fallback. Il vecchio S4H lascia anche passare sempre le transizioni `I` durante il pruning: questa non e' la stessa semantica dell'azione fallback `IDLE` esplicita in VITAMIN. Per questo `k` numericamente uguale NON equivale ad uguale spazio di strategie. I False S4H non sono certificati dal comparatore. Il frontend originale del pruning S4H contiene inoltre una incompatibilita di stringhe Italiano/Inglese tra produzione del risultato CTL e consumo. Un adattatore locale normalizza la stringa, senza alterare i test CTL o la generazione. L adattatore aggiorna inoltre il percorso temporaneo Windows originale e fornisce il nome `np` alla funzione `eval` per NumPy recente. I due parser PLY ATL/CTL sono ricompilati separatamente dalle stesse grammatiche originali, e sono associati a lexer distinti: i moduli originali condividevano accidentalmente la tabella PLY e il lexer implicito. Il codice algoritmico S4H rimane byte-for-byte identico alla sorgente allegata. Il runner crea una copia temporanea dei suoi sorgenti per ogni esecuzione, cosi le tabelle PLY generate non alterano il progetto originale e la verifica --resume resta stabile. La comparazione serve a documentare comportamento, limiti e miglioramenti dell'implementazione, NON costituisce una prova di speedup su implementazioni semanticamente equivalenti.

Le guardie di S4H sono generate con una procedura parzialmente randomizzata; seed e PYTHONHASHSEED vengono controllati. Almeno 3 ripetizioni sono consigliate per numeri finali:

```powershell
.\.venv\Scripts\python.exe -m compare.runner --preset pilot --timeout 90 --repeat 3 --memory-mb 4096 --out runs\pilot_r3
```

Se ci sono molti `LEGACY_EXHAUSTED_NO_WITNESS_UNCERTIFIED`, `LEGACY_REPORTED_FALSE_UNCERTIFIED`, `LEGACY_PREFILTER_REJECTED`, `ERROR` o divergenze, il grafico delle sole risposte positive e' quello corretto per la parte prestazionale. Conserva anche tutte le divergenze nella tabella di correttezza. I timeout non sono `False`. Una pipeline S4H riparata sarebbe un altro algoritmo e va etichettata separatamente, non spacciata per S4H originale.
