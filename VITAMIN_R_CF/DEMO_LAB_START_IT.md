# VITAMIN-R STRATEGY LAB - LIVE DEMO LOCALE

**Questo progetto e' una estensione locale sperimentale di VITAMIN, non la Workbench online ufficiale.**
Il motore e' l'identico backend NatATL di VITAMIN-R incluso in questo ZIP.
La nuova interfaccia non simulera' verdetti, speedup, witness o contatori.

## Avvio da PyCharm / Windows PowerShell

1. Estrai lo ZIP e apri `VITAMIN_R_CF` in PyCharm (devi vedere `pyproject.toml`).
2. Apri il terminale PowerShell nella root del progetto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

3. Apri `http://127.0.0.1:8765` nel browser.
4. La pagina funziona senza internet, LLM, account o API key. Per fermarla: `Ctrl+C` nel terminale.

Se hai gia' una `.venv` installata nel precedente VITAMIN-R, puoi conservarla: non devi reinstallare il core.
Per i test: `.\.venv\Scripts\python.exe -m unittest discover -s demo/natatl_lab -p "test_*.py" -v`.

## Tour AAMAS (4-5 minuti)

- **0:00-0:40 - Il problema:** carica *Memory matters*. Mostra il CGS, la coalizione `{1,2}` e il bound `k=3`.
- **0:40-1:30 - Semantica:** esegui Recall Full; mostra il risultato e la strategia ordinata certificata; poi Memoryless sullo stesso file. **Non usare differenze di costo/fallback tra le due semantiche come un benchmark di prestazioni.**
- **1:30-2:30 - Counterwitness:** sul risultato Recall Full seleziona un certificato reale, premi `Replay path`. Mostra il lasso evidenziato, il suo loop e la sua natura di *fallimento di una candidata*, non della formula NatATL esistenziale.
- **2:30-3:45 - A/B test:** attiva `Compare with baseline`, riesegui con la stessa semantica, leggi `Candidates Examined`, `Products Built`, `Temporal Checks` e `Prefixes Pruned`. I tempi mostrati derivano **dalle esecuzioni appena eseguite**, non dal paper. Non aspettarti automaticamente speedup su un caso piccolo.
- **3:45-4:30 - Scalabilita' / limiti:** carica *Adversarial trap*, prova il prefiltro ATL, spiega che un risultato negativo ATL e' prova di impossibilita' NatATL. Una ricerca che scade e' `UNKNOWN`, non `False`.
- **4:30-5:00 - Takeaway:** confronto tra soluzione esaustiva ottimizzata e la certificazione diretta di una candidata. Nessuna LLM e' integrata in questa demo.

## Cosa e' interattivo

- Esempi CGS pre-caricati e editor TXT modificabile.
- Formula NatATL editabile, semantiche memoryless / recall, cinque modi di ottimizzazione, ATL prefilter.
- Stato e transizioni della struttura multiagente esplorabili; nodi cliccabili con labeling.
- Baseline vs modalita' selezionata: due worker **veri e isolati** eseguiti sullo stesso modello.
- Failure certificates restituiti dal backend, con selettore e riproduzione passo per passo.
- Contatori di candidate, costruzioni prodotto, controlli temporali, counterexample rejection, cache e prefix pruning.
- Winning strategy per agente, con costo witness riportato dal verificatore; JSON completo verificabile.

## Limiti da raccontare con accuratezza

- *Conceptual lasso* = solo tutorial; **non** e' un counterwitness calcolato dal checker.
- I certificati reali riguardano candidate perdenti; un singolo certificato **non** prova NatATL `False`.
- Le chiavi delle cache sono interne al verificatore. L'interfaccia visualizza i contatori, non prova da sola la soundness.
- Per Recall il replay di un lasso necessita della configurazione completa dei monitor.
- La vista del CGS e' di supporto. Sui modelli sopra 24 stati mostra un sommario anziche' disegnare un grafo illeggibile; il backend verifica comunque tutto.
- Memoryless e Recall nel backend attuale hanno differenti convenzioni di appropriatezza/fallback; i tempi non vanno presentati come confronto controllato fra queste due semantiche.
- Un bound grande non e' prova di costo minimo grande; il checker puo' arrestarsi sul primo witness economico.
- Il valore pubblicato `2.80x` (49.94 s / 17.84 s) proviene dalla **precedente campagna** Recall alias_control, non dallo smoke test live. Confronto interno baseline/full, **non** contro S4H.
- Browser demo: solo su `127.0.0.1`; non esporre come server pubblico senza autenticazione, rate limit, job queue e policy di risorse.

## Requisiti per una submission alla AAMAS Demo Track

Questa interfaccia fornisce il workflow live e una base reale per il video dimostrativo richiesto dalla CFP. 
Prima della submission, registrare una dimostrazione con verdetti reali e integrare una schermata `Strategy Lab` nella Workbench ufficiale oppure presentarla come modulo locale sperimentale del framework.
Il template 2027 va applicato quando sara' disponibile; per ora usare quello 2026 seguendo le istruzioni CFP.

## API utilizzate

- `GET /api/examples` ritorna i CGS TXT e le formule di esempio.
- `POST /api/graph` ritorna gli stati/archi/label della **sola visualizzazione**.
- `POST /api/check` lancia la CLI `model_checker.natatl_cli` in un processo isolato per ogni modalità.
- `GET /api/health` fornisce stato del server.

Per ulteriori dettagli su come integrare la vista nella Workbench: `DEMO_LAB_INTEGRATION.md`.
