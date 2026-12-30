# Insurance Assistant (RAG)

Un assistente per l'assicurazione casa che unisce le regole di più documenti in una risposta chiara, con la fonte di ogni regola.

> **Stato: in sviluppo.** Progettazione e piano tecnico sono completi, il codice è il prossimo passo. Questo README descrive la prima versione dell'app e le immagini mostrano il design. L'avanzamento è nella [roadmap](#roadmap).

![Design: il cliente riceve un piano unico, con la fonte di ogni passo](images/customer-plan.png)

## Indice

- [Il problema](#il-problema)
- [Funzionalità](#funzionalità)
- [Come funziona l'AI](#come-funziona-lai)
- [Esempio di calcolo](#esempio-di-calcolo)
- [Architettura](#architettura)
- [Tecnologie](#tecnologie)
- [Avvio](#avvio)
- [Test e valutazione](#test-e-valutazione)
- [Privacy e sicurezza](#privacy-e-sicurezza)
- [Roadmap](#roadmap)
- [Limiti](#limiti)

## Il problema

Un cliente chiede: "Ho pagato 2.000 € di riparazioni. Quando riavrò i miei soldi?" La risposta è divisa in cinque documenti: contratto, regole della zona, regole su identità e legge, regole di sicurezza e regole di pagamento. Inoltre cambia da persona a persona, perché a ognuno si applicano regole diverse.

## Funzionalità

**Per il cliente**

- Una risposta unica, adatta alla sua situazione
- Ogni passo è collegato alla regola esatta da cui proviene
- Se i documenti non dicono nulla, l'app lo dichiara e propone di parlare con una persona

**Per l'amministratore**

- Collega le regole dei diversi documenti
- Vede subito che cosa cambia per ogni cliente quando modifica una regola
- Corregge le risposte sbagliate o poco chiare

![Design: l'amministratore modifica una regola e vede il risultato per ogni cliente](images/connected-rules.png)

## Come funziona l'AI

1. **L'LLM capisce la domanda:** per esempio una richiesta di rimborso, oppure "questo danno è coperto?".
2. **Per i rimborsi lavora il codice.** Sceglie le regole adatte al cliente e calcola l'importo. L'AI non fa mai i conti.
3. **Per le domande sulla copertura, la RAG trova le regole.** Cerca per significato e per parole, solo nella versione del contratto valida per quel cliente.
4. **L'LLM risponde usando solo le regole trovate.**
5. **Il codice controlla la risposta.** Ogni regola deve essere tra quelle trovate, ogni citazione deve essere identica al testo e ogni numero deve comparire nelle regole.

Se il controllo fallisce due volte, l'app propone di parlare con una persona. Le correzioni approvate vengono usate per le domande simili.

## Esempio di calcolo

| Voce | Importo |
|---|---|
| Riparazione | 2.000 € |
| Quota a carico del cliente | − 200 € |
| Percentuale rimborsata nella zona del fiume | 80% |
| **Rimborso** | **1.440 €** |

Un cliente con la stessa spesa, ma nella zona collinare, riceve 1.800 €. Tutte le regole dell'esempio sono inventate.

## Architettura

```
Interfaccia web (React)
        |
API (FastAPI)  ->  scelta delle regole e calcoli  ->  PostgreSQL
        |                                               |
Servizio LLM   <-   regole trovate (RAG)   <-   pgvector + ricerca testuale
```

Ogni regola è salvata come un testo separato: i documenti non vengono tagliati a lunghezza fissa.

## Tecnologie

| Parte | Tecnologie |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Database e ricerca | PostgreSQL con pgvector e ricerca testuale |
| AI | API di un LLM, embedding, RAG |
| Strumenti | Docker Compose, pytest |

## Avvio

Il codice non è ancora disponibile. Con la prima versione, un solo comando di Docker Compose avvierà database, backend e interfaccia. Le istruzioni saranno aggiunte qui.

## Test e valutazione

- **Test automatici** su calcoli e regole, con un'AI simulata
- **Valutazione dell'AI** su almeno 40 domande inventate: la stessa domanda per clienti diversi, errori di scrittura, domande in italiano, domande senza risposta nei documenti e tentativi di ingannare l'AI
- **Confronto** tra la sola ricerca per significato e la ricerca combinata

I risultati saranno pubblicati qui, con la data e il modello usato.

## Privacy e sicurezza

- Un cliente può leggere solo i propri dati: il controllo è nel backend, non solo nell'interfaccia.
- All'AI arrivano solo i dati personali necessari per la domanda.
- Domande e documenti sono trattati come testo non affidabile.
- L'AI non approva e non rifiuta mai una richiesta di rimborso: decide una persona.

## Roadmap

- [x] Design e piano tecnico
- [ ] Configurazione del progetto con Docker
- [ ] Documenti e regole valide per ogni cliente
- [ ] Calcolo del piano, con i test
- [ ] Pagine per l'amministratore: clienti e regole collegate
- [ ] Chat che capisce la domanda
- [ ] Ricerca nei documenti e risposte con le fonti
- [ ] Correzioni fatte da una persona
- [ ] Valutazione con risultati pubblicati
- [ ] Demo online

Il piano di lavoro, in inglese, è in [PLAN.md](PLAN.md).

## Limiti

L'azienda, i clienti e tutte le regole sono inventati, comprese quelle legali. L'app non fornisce consulenza assicurativa o legale. La prima versione non ha login e non permette di caricare PDF.

## Autore

**Ali Reza Baqeri** · [GitHub](https://github.com/Ali-Reza-Baqeri-01) · [LinkedIn](https://www.linkedin.com/in/ali-reza-baqeri-977342368/)
