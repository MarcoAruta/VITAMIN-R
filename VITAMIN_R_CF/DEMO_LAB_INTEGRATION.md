# Integrazione nella VITAMIN Workbench

## Decisione architetturale

**Non creare un secondo model checker.** La UI locale e' un modulo dimostrativo collegato alla CLI NatATL attuale tramite un sottile adapter HTTP. Per la produzione, la Workbench puo' mostrare `Strategy Lab` come scheda o route dedicata, mantenendo la navigazione e il caricamento dei modelli esistenti.

La Workbench online su https://vitamin.r2.enst.fr e' un servizio gestito esternamente: questo ZIP **non ne modifica il deployment**, ne' dichiara accesso ai suoi sorgenti. La library `vitamin-model-checker` e' stata usata solo per l'integrazione locale.

### Moduli forniti

- `demo/natatl_counterfactual_demo.py`: server localhost e API JSON; usa l'implementazione esistente `execute`.
- `demo/natatl_counterfactual_demo_legacy.py`: precedente server conservato per compatibilita' e audit; mantiene `execute` isolato.
- `demo/natatl_lab/index.html`: struttura pagina.
- `demo/natatl_lab/style.css`: styling autonomo, nessuna risorsa CDN.
- `demo/natatl_lab/app.js`: graph explorer, selettore certificati, animazione, confronto metriche; DOM creation senza HTML non fidato.

### Contratto dati per l'integrazione ufficiale

`POST /api/check` accetta un body di tipo:

```json
{"model":"Transition\n...", "formula":"<{1,2},3>F goal", "semantics":"recall", "mode":"full", "compare":true, "atl":false, "timeout":15}
```

Ritorna `{"runs":[{"mode":"baseline", "elapsed":..., "result":...}, ...]}`.
La UI legge da `result`: `Status`, `Satisfiability`, `Search Statistics`, `Failure Evidence`, `Winning Strategy per agent`, `Witness Complexity`.
Nessuna metrica viene inventata lato JavaScript. Se la Workbench restituisce una propria forma normalizzata, mappare i campi nel bridge senza modificare il core NatATL.

### Checklist prima del deploy pubblico

1. Richiedere accesso/manutenzione del repo Workbench e validare le route/API ufficiali.
2. Autenticazione, protezione CSRF, limiti payload, concorrenza e timeout lato server.
3. Process sandbox con cgroup/Job Objects e restrizioni di CPU, RAM e disk I/O. Il demo locale limita solo il tempo per worker.
4. Coda dei job e cancellazione dall'UI; la versione localhost esegue in modo sincrono e non supporta stop dell'esecuzione lato client.
5. Test con differenti versioni browser, formule e CGS grandi, accessibilita' completa, conservazione/cleanup file temporanei e audit dei risultati.
6. Unificare CSS e routing con il tema Workbench senza imporre un design diverso al sito pubblico.

### Qualita' epistemica della demo

`/api/graph` costruisce soltanto la rappresentazione statica di un CGS. Per fare emergere un *grafo ridotto* realmente indotto dalla strategia sarebbe necessaria una specifica API backend che fornisca `R_sigma` o il prodotto Recall con memoria. **Questa versione non inventa ne' traccia archi ridotti inesistenti.**

La distinzione fra un lasso tutorial e un certificato del backend e' obbligatoria. `Timeout` e `UNKNOWN_LIMIT` non vengono mai trasformati in risposte negative.
