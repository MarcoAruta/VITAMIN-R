# S4H vs VITAMIN-R: audit dei risultati originali (17 novembre 2026)

Fonte: `S4H_vs_VITAMIN_R_TUTTI_RISULTATI.zip` allegato dall’utente; l’archivio originale e tutti i task/log sono conservati.

**Record totali: 1458**, distribuiti in sei campagne.

| Checker | TRUE | FALSE | TIMEOUT | ERROR | Totale |
|---|---:|---:|---:|---:|---:|
| s4h | 0 | 0 | 0 | 486 | 486 |
| vitamin_baseline | 325 | 146 | 15 | 0 | 486 |
| vitamin_full | 325 | 146 | 15 | 0 | 486 |

**Conclusione:** tutti i task S4H sono falliti con `No module named 'pkg_resources'`. Non vi sono tempi S4H validi: nessuno speedup esterno è calcolabile da questi dati. Questi `ERROR` non sono timeout né prove di inferiorità prestazionale di S4H.

**Caveat metodologico:** ogni caso risulta `case_semantic_bound_equivalent=False`: lo stesso k numerico non implica lo stesso budget di strategie nei due checker (costo legacy per agente vs collettivo). Il grafico comparativo esterno resta una misura operativa con questo limite e non prova un confronto semantico a parità di bound.

**Prossimo passo:** installare `setuptools==80.9.0` nell'interprete Python che lancia il runner e ripetere i soli task S4H. Il rerun non altera questi CSV: salvarlo in nuove cartelle `runs_fixed_s4h/<axis>`.
