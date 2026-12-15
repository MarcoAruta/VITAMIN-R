# VITAMIN-R: esperimenti NatATL 50-100 stati e follow-up timeout

Questo ADDON non modifica il model checker, la semantica o il codice di ricerca. Usa `experiments/natatl_cf/models.py`, gia' incluso nel progetto VITAMIN-R. Collocare la cartella `experiments/natatl_extension/` nello stesso percorso del progetto aperto in PyCharm. Tutti i comandi vanno eseguiti **dalla root VITAMIN_R_CF** con l'ambiente `.venv` attivato.

## Una prima campagna fattibile

1. Generare 32 istanze NatATL, combinando 50/100 stati, 2/8 agenti, 8/12 AP, due famiglie e `k=|A|` o `k=|A|+4`:

```powershell
python experiments/natatl_extension/generate_cases.py --preset pilot
```

2. Eseguire una volta ogni istanza con entrambe le semantiche, confrontando baseline e full, pre-filtro ATL abilitato. **128 verifiche** in totale; deadline 90 s ciascuna:

```powershell
python experiments/natatl_cf/run.py --cases benchmarks/natatl_extension_50_100/pilot/cases.json --semantics memoryless,recall --modes baseline,full --repeat 1 --atl-prefilter --timeout 90 --memory-mb 4096 --out runs/natatl_scale_50_100_pilot
```

```powershell
python experiments/natatl_cf/summarize.py --out runs/natatl_scale_50_100_pilot
```

Non eseguire contemporaneamente due campagne sullo stesso PC per misurare speedup attendibili. Per il paper, fare **3 ripetizioni** sui casi di interesse, con le stesse condizioni, in cartella distinta; per esempio cambiare `--repeat 1` in `--repeat 3` e `--out ...pilot` in `--out ...pilot_repeat3`.

## Sweep piu' ampi, per una variabile alla volta

I preset separano l'effetto della dimensione dei giochi da quello della sintassi o degli agenti:

| Preset | Stati | Agenti | AP | Casi NatATL | Verifiche con 2 backend × 2 modalita' |
|---|---|---|---|---:|---:|
| pilot | 50,100 | 2,8 | 8,12 | 32 | 128 |
| states | 50,60,75,90,100 | 4 | 8 | 160 | 640 |
| agents | 50 | 2,3,4,5,6,7,8 | 10 | 224 | 896 |
| props | 50 | 4 | 8,9,10,11,12 | 160 | 640 |
| stress | 50,75,100 | 4,8 | 8,12 | 252 | 1.008 |
| atl_negative_control | 50,100 | 2,4,8 | 8,12 | 36 | 144 |

La famiglia `atl_negative_control` serve a quantificare il risparmio del prefiltro ATL e **non** va confusa con casi ATL-positivi / NatATL-negativi. Nella campagna principale il prefiltro ATL e' sempre attivo. Non attribuire a counterfactual il tempo risparmiato dal prefiltro se il caso e' scartato prima della ricerca NatATL.

Esempio per lo sweep stati:

```powershell
python experiments/natatl_extension/generate_cases.py --preset states
python experiments/natatl_cf/run.py --cases benchmarks/natatl_extension_50_100/states/cases.json --modes baseline,full --repeat 1 --atl-prefilter --timeout 90 --memory-mb 4096 --out runs/natatl_states_50_100
```

Per `agents` e `props`, sostituire le due occorrenze di `states` e cambiare l'output. Il generatore e' deterministico: stesso preset e stessa versione del codice producono gli stessi modelli. `provenance.json` memorizza SHA256 e parametri.

**Attenzione ai valori grandi di k.** In `stress` gli offset massimi arrivano a 128 oltre il costo minimo della coalizione: non significa che la strategia vincente piu' economica abbia quel costo. La crescita e' combinatoria; partire sempre dal pilot, usare limite RSS e deadline, poi selezionare soltanto gli assi che reggono. Il tempo impostato vale per ciascuna verifica isolata, non per l'intera campagna.

## Replicare a 1000 secondi SOLO gli UNKNOWN_TIMEOUT

Uno stop a 90 secondi e' **UNKNOWN_TIMEOUT**, non un risultato NatATL negativo. Per verificare se le esecuzioni interrotte si concludono con un timeout piu' ampio, crea un nuovo catalogo:

```powershell
python experiments/natatl_extension/select_timeouts.py --results runs/natatl_scale_50_100_pilot --out benchmarks/natatl_timeout_1000
```

Lo script copia i modelli originali, mantiene le formule e produce i `cases.json` separati per backend e modalita'. Esclude **sia `VERIFIED_TRUE` sia `VERIFIED_FALSE`**. Il file `benchmarks/natatl_timeout_1000/RUN_THIS.md` contiene i comandi di riesecuzione, ad esempio:

```powershell
python experiments/natatl_cf/run.py --cases benchmarks/natatl_timeout_1000/recall_full/cases.json --semantics recall --modes full --repeat 1 --atl-prefilter --timeout 1000 --memory-mb 4096 --out runs/natatl_long_recall_full
```

La conversione avviene anche partendo da un semplice `results.csv`, purche' i file originali di modello siano ancora presenti nella directory del progetto. Se il test precedente e' stato fatto con un'altra versione del codice, annotare la differenza di versione: non spacciare la seconda campagna come confronto perfettamente controllato.

## Reporting e correttezza sperimentale

- Tenere separati `VERIFIED_TRUE`, `VERIFIED_FALSE`, `UNKNOWN_TIMEOUT`, `UNKNOWN_MEMORY_LIMIT` ed `ERROR`.
- Fare paired comparisons per **identica** formula/modello/backend, con le medesime opzioni e limiti. Non presentare il confronto memoryless vs recall come speedup perche' cambia lo spazio delle strategie.
- Dare i conteggi assoluti dei casi risolti; per i tempi presentare geometric mean speedup su coppie concluse, oltre al profilo cumulativo sotto deadline.
- Riportare candidati emessi, prefissi potati, controesempi riutilizzati, prodotti costruiti, costo di replay, complessita' del witness e memoria.
- I giochi di questa estensione sono sintetici, non una validazione di deploy in un ambiente fisico. I valori di k sono **upper bound**, non costi minimi certificati.
- Per confronto S4H e NatSTV serve una campagna esterna con semantiche e modelli allineati; non inventare speedup esterni.

## Controlli della grammatica recall

La ricerca recall con `generator="extended"` copre, assumendo correttezza di parser/NFA/prodotto/fixpoint, la sintassi dichiarata:

```
b ::= T | false | p | !b | (b && b) | (b || b)
r ::= b | (r . r) | (r | r) | (r)*
```

Ogni profilo usa regole first-match globalmente appropriate, fallback obbligatorio `(T*, IDLE)` e budget aggregato sui membri di coalizione. La completezza e' relativa a questa grammatica e convenzione di costo, non all'insieme arbitrario di tutte le varianti di NatATL con recall, ne' a memoria perfetta incondizionata. `W` e' implementato internamente ma non abilitato dal parser testuale; `X,F,G,U` sono gli operatori pubblici. I test e la dimostrazione strutturale non costituiscono una prova formalizzata in un proof assistant.

## Autocontrollo dei modelli grandi

Eseguire:

```powershell
python experiments/natatl_extension/selfcheck.py
```

Il controllo indipendente verifica, per modelli generati da 50 stati/2 agenti/8 AP e 100 stati/8 agenti/12 AP, che ogni riga abbia il numero di stati corretto e che tutti i `2^agenti` profili congiunti siano presenti esattamente una volta. E' un controllo dei *fixture*, non una verifica NatATL.
