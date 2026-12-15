# VITAMIN-R Strategy Lab | Explain Verdict

Questa versione estende l'INTERFACCIA AAMAS gia presente, senza modificare gli algoritmi NatATL.
La spiegazione deterministica e sempre disponibile; il livello LLM e facoltativo.

## 1. Avvio in PyCharm (Windows PowerShell)

Aprire la cartella `VITAMIN_R_CF` contenente `pyproject.toml`.
Se il progetto VITAMIN-R gia funziona, usare **lo stesso interprete virtuale** senza reinstallare tutto.

```powershell
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

Altrimenti, da un ambiente nuovo Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

Aprire **http://127.0.0.1:8765**. Se la porta e occupata, passare `--port 8766`.

Nel menu superiore scegliere **Explain Verdict**. Caricare un esempio (consigliato `Memory matters`),
selezionare `Memoryless`/`Recall`, premere **Run verification**, poi ispezionare
`Explain Verdict`. Il selettore `Execution` consente di scegliere baseline oppure full senza
eseguire di nuovo il model checker. Il selettore `Language` cambia fra inglese e italiano.

## 2. Come leggere la spiegazione

- **Global formula:** esito da stato iniziale, bound, semantica e provenienza della conclusione.
- **Local candidates:** controesempi di singole strategie generate e poi respinte. NON dimostrano
  da soli la falsita della formula esistenziale NatATL.
- **Evidence ledger:** fatti `E1`, `E2`, ... derivati dal JSON restituito dal backend. Cliccare un fatto
  per mostrare la sua sorgente. Le etichette del CGS sono usate solo per osservazioni verificabili.
- **No definitive verdict:** `UNKNOWN_TIMEOUT`, `UNKNOWN_LIMIT` ed `ERROR` NON sono `False`.

Non viene costruita una falsa prova negativa a partire dai lassi. In particolare:

1. `VERIFIED_TRUE`: viene mostrata la strategia vincente, quando il backend ne esporta una,
   con costo effettivo distinto dal bound.
2. `VERIFIED_FALSE` Memoryless: il backend riporta una decisione di ricerca bounded; **non**
   esporta una prova negativa indipendentemente verificabile. Il pannello lo dice esplicitamente.
3. `VERIFIED_FALSE` Recall: se sono presenti `Negative Certificate` e
   `Supported Grammar Complete=True`, li mostra assieme alla delimitazione del frammento.
   Altrimenti segnala l'assenza di un certificato esportato.
4. Ogni `Failure Evidence` resta marcata `SINGLE_FAILED_CANDIDATE`.

### Nota tecnica

I contatori `Candidates Examined`, `Products Built` e `Prefixes Pruned` descrivono il lavoro
compiuto dal checker; non costituiscono una prova di esaurimento dello spazio delle strategie.
Il backend e la fonte del verdetto; il renderer non prende nuove decisioni NatATL.

## 3. LLM opzionale, **solo in locale**

Di default non viene chiamato alcun modello linguistico. Il pulsante **Ask local LLM** e disabilitato.
Per abilitarlo, installare/avviare Ollama sul proprio computer, procurarsi un modello chat
compatibile con `format=json`, e impostare la variabile del modello PRIMA di avviare la demo:

```powershell
$env:VITAMIN_EXPLAIN_LLM_MODEL = "qwen2.5:7b"
$env:VITAMIN_EXPLAIN_LLM_URL = "http://127.0.0.1:11434/api/chat"
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

In un secondo terminale verificare il funzionamento del servizio Ollama. Il nome del modello
indicato e solo un esempio: va prima scaricato nel proprio Ollama (es. `ollama pull qwen2.5:7b`).

Il livello LLM riceve **soltanto i fatti E1..E18 estratti dal verificatore**, non il CGS TXT
originale ne i log integrali. Il modello deve restituire JSON con frasi e ID di evidenza;
le referenze vengono validate, ma **la correttezza semantica della parafrasi non puo essere
certificata automaticamente da questa sola validazione**. Il risultato e etichettato
`OPTIONAL_LLM_PARAPHRASE_NOT_A_PROOF`. L'indisponibilita dell'LLM non impedisce la spiegazione
simbolica. Solo endpoint HTTP loopback sono consentiti, senza redirect HTTP automatici.

## 4. Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s demo\natatl_lab -p "test_*.py" -v
```

Comprendono i casi `TRUE`, `FALSE`, timeout, mancanza di certificato Recall,
tracce candidate, isolamento delle sessioni e API HTTP con checker simulato.
I test API **non** sostituiscono i test degli algoritmi NatATL.

## 5. Limitazioni e prossimo passo per la demo AAMAS

- I negativi Memoryless sono attestati dalla ricerca, ma manca un proof object esportabile.
- Le `Failure Evidence` non contengono ancora l'identificatore persistente della specifica
  candidata (politica, bound, provenienza e stato radice); dunque non si puo richiamare il
  certificato di quella candidata da un file esterno in maniera indipendente.
- Il renderer non simula il ragionamento completo dei guard e non inventa una dimostrazione
  causale dal solo grafo CGS.
- Questo modulo non ha un endpoint pubblico e non e predisposto per deployment multiutente.

Un'estensione scientificamente utile sarebbe far emettere al backend un `GlobalNegativeCertificate`
verificabile offline (istanza normalizzata, semantica, grammatica, criterio di esaurimento e hash
provenienza) e collegare i lassi a `CandidateFailureCertificate` con identificatori dei profili.
Il modello linguistico rimarrebbe soltanto uno strato di presentazione.
