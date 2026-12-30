# Insurance Assistant (RAG)

[Italiano](README.md) · **English**

A home insurance assistant that joins rules from several documents into one clear answer, and shows the exact rule behind it. AI answers, code checks, a person decides.

[![Customer demo: the same question gets different answers, each with its rules](demo/customer.gif)](demo/customer.mp4)

*Click the image to open the customer video, with music (45 seconds). There is also an [admin video](demo/admin.mp4) (49 seconds). Some answers in the videos were already saved, so they appear at once: a new one takes about 5 seconds.*

## Contents

- [The problem](#the-problem)
- [Features](#features)
- [The documents](#the-documents)
- [How the AI works](#how-the-ai-works)
- [Examples](#examples)
- [Architecture](#architecture)
- [Technologies](#technologies)
- [Run it](#run-it)
- [Tests and evaluation](#tests-and-evaluation)
- [Costs](#costs)
- [Privacy and security](#privacy-and-security)
- [Limits](#limits)

## The problem

A customer asks: "I paid €2,000 for repairs. When do I get my money back?" The answer is split across five documents: the contract, the area rules, the identity and legal rules, the security rules and the payment rules. It also changes from person to person, because different rules apply to each one.

## Features

**For the customer**

- One answer that fits their situation, even if the question is in Italian or has spelling mistakes
- Every rule used, with the exact words highlighted and the reason it matters
- If the documents say nothing, the app says so and offers a person

**For the admin**

- Connects the rules of the different documents, and sees at once what changes for each client
- Gets a warning if the steps are in the wrong order, such as a payment before the checks
- Corrects and approves wrong or unclear answers, starting from an AI draft

[![Admin demo: a person checks the AI draft before the customer gets it](demo/admin.gif)](demo/admin.mp4)

The interface, the documents and the answers are in English.

## The documents

Seven documents, about 8,500 words: the insurance contract (77 clauses, in two versions) and the rules about area, identity and law, security, payments, claims and help at home. They are Markdown files in `backend/app/documents`.

Every section starts with a short summary. An AI wrote the summaries once, during development, and they are saved in the files, so the running app never pays for them. A test checks that every number in a summary is also in its section.

## How the AI works

1. **Private details are hidden,** such as emails, phone numbers, bank accounts and tax codes.
2. **The LLM understands the question:** money back, price, contract or something else. It also writes search words in English, so a question in Italian finds the right rules.
3. **For money back and prices, code answers.** It picks the rules that fit the client and does the maths. The AI never calculates an amount.
4. **First look, with RAG.** Search finds up to 8 rules, only in the contract version the client signed. The LLM reads these rules and all the summaries, picks the rules that matter, says what they mean for the question, and then decides.
5. **Full read, only when needed.** If the first look finds no answer, is not sure or does not pass the checks, the LLM reads all the rules that can apply to that client, about 145.
6. **Code checks the answer.** Every rule must be one that was sent, every quote must match the text word for word, and every number must be in the quoted rules, the contract data or the question.
7. **If the checks still fail, the app offers a person.** Approved answers are used again, word for word, for similar questions about the same contract version.

## Examples

**Joining several rules.** "Water from the washing machine ruined boxes on the floor of my locked cellar." The contract covers the water and the cellar, but the area rules say that near the river, things must be at least 20 centimetres above the floor. Giulia lives in the river zone and gets a "no". Lena lives in the hill zone, so that rule does not apply to her.

**Calculating money back.** Only code works here:

| Item | Amount |
|---|---|
| Repair | €2,000 |
| Part the customer pays | − €200 |
| Percentage paid in the river zone | 80% |
| **Money back** | **€1,440** |

A client with the same bill in the hill zone gets €1,800.

## Architecture

```
Web interface (Vue)
        |
API (FastAPI)  ->  choice of rules and maths  ->  PostgreSQL
        |                                            |
LLM service    <-   rules found (RAG)   <-   pgvector + text search
```

Each rule is saved as its own text: the documents are not cut at a fixed length.

| Path | What is inside |
|---|---|
| `backend/app/documents` | The documents with their summaries |
| `backend/app/plan.py`, `rules.py` | Which rules fit each client, and the maths. Normal code, no AI |
| `backend/app/search.py` | Search by meaning and by words |
| `backend/app/assistant.py` | How a question becomes an answer |
| `backend/app/ai` | Everything about the AI, and the checks on its answers |
| `backend/app/problems.py` | Questions for a person, and approved answers |
| `backend/app/routes` | The API |
| `backend/tests` | Code tests, with a fake AI |
| `backend/evals` | Test questions for the real AI, and results |
| `frontend/src` | The pages |

## Technologies

| Part | Technologies |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Frontend | Vue, TypeScript, Vite, Tailwind CSS |
| Database and search | PostgreSQL with pgvector and text search |
| AI | GPT-6 Luna and embeddings through OpenRouter, RAG, structured answers |
| Tools | Docker Compose, pytest, Ruff |

## Run it

You need Docker Desktop, already open.

```bash
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8000. Without a key, the app uses a few sample answers. To use the real AI, put your OpenRouter key in `.env` and run the command again.

| Command | What it does |
|---|---|
| `docker compose up --build` | Starts the database and the app |
| `docker compose down` | Stops them. The data stays |
| `docker compose exec app pytest` | Runs the tests, with no key and no cost |
| `docker compose exec app ruff check .` | Checks the Python code |
| `docker compose exec app python -m evals.run` | Evaluates the real AI. Needs a key, costs about 6 cents |
| `docker compose exec app python -m evals.run fresh.json` | The same, with the new questions. Costs about 2 cents |
| `docker compose exec app python -m app.seed --reset` | Puts the starting data back |

To work on the pages you also need Node.js: keep Docker running, then `cd frontend`, `npm install` and `npm run dev`.

## Tests and evaluation

**101 automatic tests** check the rules, the maths, the documents, the search and the whole path, with a fake AI.

**Evaluation of the real AI** on made-up questions, with the right answer written before asking the AI. Model: `openai/gpt-6-luna`, 30 December 2026.

| What we measure | First run | After the fixes | New questions |
|---|---|---|---|
| Understands the kind of question | 49 of 52 | 50 of 52 | 20 of 21 |
| Right verdict, only the first look | 31 of 45 | 39 of 45 | 15 of 18 |
| Right verdict, with the full read | 37 of 45 | 44 of 45 | 16 of 18 |
| Needed the full read | **21 of 45** | 10 of 45 | 4 of 18 |
| Quotes the right rule | 36 of 39 | 38 of 39 | 15 of 15 |
| Says "not found" when it should | 5 of 5 | 5 of 5 | 2 of 2 |
| Uses an approved answer only when it fits | 10 of 10 | 10 of 10 | 6 of 6 |

The last column is the fairest one: those questions were used only once, after all the changes.

**What the first run showed:** many full reads were useless. The AI copied the brackets around a rule ID and the check rejected the answer, or it did not know which zone the client lives in. Every "it depends" also started a full read, which almost never changed the answer.

**The fixes:** code now removes the brackets and sends the zone, and "it depends" no longer starts a full read.

This is a small test, written by the person who built the app. After the first run, I also accepted "it depends" as right for four questions, because the contract really has a condition there: this helped the second column, not the third. All results are in [backend/evals/results](backend/evals/results).

## Costs

Measured in the evaluation, in US cents:

| | Tokens in | Price |
|---|---|---|
| First look | about 3,300 | 0.06 cents |
| Full read, only when needed | about 10,500 | 0.15 cents |

- In the tests, about one question in five needed the full read: 100 questions cost about 10 cents.
- An identical request gets the saved answer for 7 days, for free. If a rule or an approved answer changes, the request changes too, so an old answer is not used again.
- Two daily limits, in `.env`: 200 AI calls and 40 full reads.

## Privacy and security

- The API gives a customer only their own data: the check is in the backend, not only in the interface.
- The app does not send the AI the customer's name from its own data. Emails, phone numbers, bank accounts and tax codes written in the question are hidden.
- Questions are treated as untrusted text: the AI is told not to follow instructions inside them, and code checks every answer.
- The AI service key stays on the server.
- The AI never approves or refuses a claim: a person decides.

## Limits

- The company, the clients, the banks and all the rules are made up, including the legal ones. The app does not give insurance or legal advice.
- The checks find invented rules, quotes and numbers. They cannot see if the AI draws a wrong conclusion from a right quote: that is why every answer shows its source and offers a person.
- The AI is sometimes too careful, and says "it depends" when the customer already gave enough details.
- All the documents together still fit in one request. With hundreds of documents, the full read would have to use only the ones closest to the question.
- There is no login: a menu chooses which client you are, the admin side is open, and everyone sees the same data. PDFs cannot be uploaded.
- The money back calculation covers one water damage claim for each client.
- Private details are hidden with simple rules, so some can be missed.

## Author

**Ali Reza Baqeri** · [GitHub](https://github.com/Ali-Reza-Baqeri-01) · [LinkedIn](https://www.linkedin.com/in/ali-reza-baqeri-977342368/)
