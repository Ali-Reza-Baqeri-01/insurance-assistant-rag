# Insurance Assistant (RAG)

**Italiano** · [English](README.en.md)

Un assistente per l'assicurazione casa che unisce le regole di più documenti in una risposta chiara e mostra la regola esatta da cui proviene. L'AI risponde, il codice controlla, una persona decide.

[![Demo cliente: la stessa domanda riceve risposte diverse, ognuna con le sue regole](demo/customer.gif)](demo/customer.mp4)

*Clicca sull'immagine per aprire il video del cliente, con musica (45 secondi). C'è anche il [video dell'amministratore](demo/admin.mp4) (49 secondi). Alcune risposte nei video erano già salvate, quindi arrivano subito: una nuova richiede circa 5 secondi.*

## Indice

- [Il problema](#il-problema)
- [Funzionalità](#funzionalità)
- [I documenti](#i-documenti)
- [Come funziona l'AI](#come-funziona-lai)
- [Esempi](#esempi)
- [Architettura](#architettura)
- [Tecnologie](#tecnologie)
- [Avvio](#avvio)
- [Test e valutazione](#test-e-valutazione)
- [Costi](#costi)
- [Privacy e sicurezza](#privacy-e-sicurezza)
- [Limiti](#limiti)

## Il problema

Un cliente chiede: "Ho pagato 2.000 € di riparazioni. Quando riavrò i miei soldi?" La risposta è divisa in cinque documenti: contratto, regole della zona, regole su identità e legge, regole di sicurezza e regole di pagamento. Inoltre cambia da persona a persona, perché a ognuno si applicano regole diverse.

## Funzionalità

**Per il cliente**

- Una risposta unica, adatta alla sua situazione, anche se la domanda è in italiano o contiene errori
- Ogni regola usata, con le parole esatte evidenziate e il motivo per cui conta
- Se i documenti non dicono nulla, l'app lo dichiara e propone di parlare con una persona

**Per l'amministratore**

- Collega le regole dei diversi documenti e vede subito che cosa cambia per ogni cliente
- Riceve un avviso se l'ordine dei passi è sbagliato, per esempio un pagamento prima dei controlli
- Corregge e approva le risposte sbagliate o poco chiare, partendo da una bozza dell'AI

[![Demo amministratore: una persona controlla la bozza dell'AI prima che arrivi al cliente](demo/admin.gif)](demo/admin.mp4)

L'interfaccia, i documenti e le risposte sono in inglese.

## I documenti

Sette documenti, circa 8.500 parole: il contratto di assicurazione (77 clausole, in due versioni) e le regole su zona, identità e legge, sicurezza, pagamenti, richieste di rimborso e assistenza in casa. Sono file Markdown in `backend/app/documents`.

Ogni sezione inizia con un breve riassunto. I riassunti sono stati scritti da un'AI una sola volta, durante lo sviluppo, e sono salvati nei file: l'app in funzione non li paga mai. Un test controlla che ogni numero di un riassunto sia presente anche nella sua sezione.

## Come funziona l'AI

1. **I dati privati vengono nascosti,** come email, numeri di telefono, conti bancari e codici fiscali.
2. **L'LLM capisce la domanda:** rimborso, prezzo, contratto o altro. Scrive anche le parole da cercare in inglese, così una domanda in italiano trova le regole giuste.
3. **Per rimborsi e prezzi risponde il codice.** Sceglie le regole adatte al cliente e fa i calcoli. L'AI non calcola mai un importo.
4. **Prima lettura, con la RAG.** La ricerca trova fino a 8 regole, solo nella versione del contratto firmata dal cliente. L'LLM legge queste regole e tutti i riassunti, sceglie le regole che contano, spiega che cosa significano per la domanda e poi decide.
5. **Lettura completa, solo se serve.** Se la prima lettura non trova la risposta, non è sicura o non supera i controlli, l'LLM legge tutte le regole valide per quel cliente, circa 145.
6. **Il codice controlla la risposta.** Ogni regola deve essere tra quelle inviate, ogni citazione deve essere identica al testo e ogni numero deve comparire nelle regole citate, nei dati del contratto o nella domanda.
7. **Se i controlli falliscono ancora, l'app propone una persona.** Le risposte approvate vengono riutilizzate, parola per parola, per le domande simili sulla stessa versione del contratto.

## Esempi

**Unire più regole.** "L'acqua della lavatrice ha rovinato gli scatoloni sul pavimento della mia cantina chiusa a chiave." Il contratto copre l'acqua e la cantina, ma le regole della zona dicono che vicino al fiume le cose devono stare ad almeno 20 centimetri da terra. Giulia vive nella zona del fiume e riceve un "no". Lena vive in collina: per lei quella regola non vale.

**Calcolare un rimborso.** Qui lavora solo il codice:

| Voce | Importo |
|---|---|
| Riparazione | 2.000 € |
| Quota a carico del cliente | − 200 € |
| Percentuale rimborsata nella zona del fiume | 80% |
| **Rimborso** | **1.440 €** |

Un cliente con la stessa spesa, ma nella zona collinare, riceve 1.800 €.

## Architettura

```
Interfaccia web (Vue)
        |
API (FastAPI)  ->  scelta delle regole e calcoli  ->  PostgreSQL
        |                                               |
Servizio LLM   <-   regole trovate (RAG)   <-   pgvector + ricerca testuale
```

Ogni regola è salvata come un testo separato: i documenti non vengono tagliati a lunghezza fissa.

| Percorso | Contenuto |
|---|---|
| `backend/app/documents` | I documenti con i riassunti |
| `backend/app/plan.py`, `rules.py` | Regole valide per ogni cliente e calcoli. Codice normale, senza AI |
| `backend/app/search.py` | Ricerca per significato e per parole |
| `backend/app/assistant.py` | Come una domanda diventa una risposta |
| `backend/app/ai` | Tutto ciò che riguarda l'AI e i controlli sulle risposte |
| `backend/app/problems.py` | Domande per una persona e risposte approvate |
| `backend/app/routes` | L'API |
| `backend/tests` | Test del codice, con un'AI simulata |
| `backend/evals` | Domande di prova per l'AI reale e risultati |
| `frontend/src` | Le pagine |

## Tecnologie

| Parte | Tecnologie |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Frontend | Vue, TypeScript, Vite, Tailwind CSS |
| Database e ricerca | PostgreSQL con pgvector e ricerca testuale |
| AI | GPT-6 Luna ed embedding tramite OpenRouter, RAG, risposte in formato strutturato |
| Strumenti | Docker Compose, pytest, Ruff |

## Avvio

Serve Docker Desktop, già aperto.

```bash
cp .env.example .env
docker compose up --build
```

Poi apri http://localhost:8000. Senza chiave, l'app usa alcune risposte di esempio. Per usare l'AI reale, inserisci la tua chiave OpenRouter nel file `.env` e ripeti il comando.

| Comando | Cosa fa |
|---|---|
| `docker compose up --build` | Avvia il database e l'app |
| `docker compose down` | Li ferma. I dati restano |
| `docker compose exec app pytest` | Esegue i test, senza chiave o costi |
| `docker compose exec app ruff check .` | Controlla il codice Python |
| `docker compose exec app python -m evals.run` | Valuta l'AI reale. Serve una chiave, costa circa 6 centesimi |
| `docker compose exec app python -m evals.run fresh.json` | Lo stesso, con le domande nuove. Costa circa 2 centesimi |
| `docker compose exec app python -m app.seed --reset` | Ripristina i dati iniziali |

Per lavorare sulle pagine serve anche Node.js: lascia Docker attivo, poi `cd frontend`, `npm install` e `npm run dev`.

## Test e valutazione

**101 test automatici** controllano regole, calcoli, documenti, ricerca e l'intero percorso, con un'AI simulata.

**Valutazione dell'AI reale** su domande inventate, con la risposta giusta scritta prima di interrogare l'AI. Modello: `openai/gpt-6-luna`, 30 dicembre 2026.

| Cosa misuriamo | Prima prova | Dopo le correzioni | Domande nuove |
|---|---|---|---|
| Capisce il tipo di domanda | 49 su 52 | 50 su 52 | 20 su 21 |
| Esito giusto, solo con la prima lettura | 31 su 45 | 39 su 45 | 15 su 18 |
| Esito giusto, con la lettura completa | 37 su 45 | 44 su 45 | 16 su 18 |
| Ha avuto bisogno della lettura completa | **21 su 45** | 10 su 45 | 4 su 18 |
| Cita la regola giusta | 36 su 39 | 38 su 39 | 15 su 15 |
| Dice "non trovato" quando deve | 5 su 5 | 5 su 5 | 2 su 2 |
| Usa una risposta approvata solo quando è adatta | 10 su 10 | 10 su 10 | 6 su 6 |

L'ultima colonna è la più onesta: quelle domande sono state usate una sola volta, dopo tutte le modifiche.

**Cosa ha mostrato la prima prova:** molte letture complete erano inutili. L'AI copiava le parentesi attorno all'ID di una regola e il controllo scartava la risposta, oppure non sapeva in quale zona vive il cliente. Anche ogni "dipende" avviava una lettura completa, che quasi mai cambiava la risposta.

**Le correzioni:** ora il codice toglie le parentesi e invia la zona, e un "dipende" non avvia più la lettura completa.

È una prova piccola, scritta da chi ha costruito l'app. Dopo la prima prova, per quattro domande ho accettato come giusta anche la risposta "dipende", perché il contratto contiene davvero una condizione: questo ha aiutato la seconda colonna, non la terza. Tutti i risultati sono in [backend/evals/results](backend/evals/results).

## Costi

Misurati nella valutazione, in centesimi di dollaro:

| | Token in ingresso | Prezzo |
|---|---|---|
| Prima lettura | circa 3.300 | 0,06 centesimi |
| Lettura completa, solo se serve | circa 10.500 | 0,15 centesimi |

- Nelle prove, circa una domanda su cinque ha richiesto la lettura completa: 100 domande costano circa 10 centesimi.
- Una richiesta identica riceve per 7 giorni la risposta già salvata, gratis. Se cambia una regola o una risposta approvata, cambia anche la richiesta, quindi una risposta vecchia non viene riutilizzata.
- Due limiti giornalieri, nel file `.env`: 200 chiamate all'AI e 40 letture complete.

## Privacy e sicurezza

- L'API restituisce a un cliente solo i suoi dati: il controllo è nel backend, non solo nell'interfaccia.
- L'app non invia all'AI il nome del cliente salvato nei suoi dati. Email, telefoni, conti e codici fiscali scritti nella domanda vengono nascosti.
- Le domande sono trattate come testo non affidabile: all'AI viene detto di non seguire le istruzioni al loro interno, e il codice controlla ogni risposta.
- La chiave del servizio AI resta sul server.
- L'AI non approva e non rifiuta mai una richiesta di rimborso: decide una persona.

## Limiti

- L'azienda, i clienti, le banche e tutte le regole sono inventati, comprese quelle legali. L'app non fornisce consulenza assicurativa o legale.
- I controlli trovano regole, citazioni e numeri inventati. Non possono capire se l'AI trae una conclusione sbagliata da una citazione giusta: per questo ogni risposta mostra la fonte e propone una persona.
- A volte l'AI è troppo prudente e dice "dipende" anche quando il cliente ha già dato abbastanza dettagli.
- Tutti i documenti insieme entrano ancora in una sola richiesta. Con centinaia di documenti, la lettura completa dovrebbe limitarsi ai più vicini alla domanda.
- Non c'è login: un menu sceglie quale cliente sei, la parte dell'amministratore è aperta e tutti vedono gli stessi dati. Non si possono caricare PDF.
- Il calcolo del rimborso riguarda un solo danno d'acqua per ogni cliente.
- I dati privati vengono nascosti con regole semplici, quindi qualcosa può sfuggire.

## Autore

**Ali Reza Baqeri** · [GitHub](https://github.com/Ali-Reza-Baqeri-01) · [LinkedIn](https://www.linkedin.com/in/ali-reza-baqeri-977342368/)
