# Insurance Assistant (RAG): plan

A home insurance assistant that joins rules from several documents into one clear answer, with the source of every rule.

> **Status: in development.** The design and the technical plan are finished, and the code is next. The images below show the design, not a running app.

## The problem

A customer asks: "I paid €2,000 for repairs. When do I get my money back?" The answer is spread over five documents: the contract, the area rules, the identity rules, the security rules and the payment rules. It is also different for each customer, because different rules apply to them.

![Design: a customer gets one plan, with a source for each step](images/customer-plan.png)

## What it will do

- **For customers:** give one answer for their own situation, and link each step to the exact rule
- **For admins:** connect the rules, see what each client gets, and correct answers that were wrong or unclear
- **When the documents say nothing:** say so, and offer a person instead of guessing

![Design: the admin changes a rule and sees the result for each client](images/connected-rules.png)

## How the AI part works

1. **The LLM understands the question,** such as money back or "is this covered?".
2. **For money questions, code does the work.** It picks the rules that fit the customer and calculates the amount. The AI never does the maths.
3. **For coverage questions, RAG finds the rules.** It searches by meaning and by words, only in the contract version that applies to that customer.
4. **The LLM answers using only the rules found.**
5. **Code checks the answer.** Every rule must be one that was found, every quote must match word for word, and every number must be in the rules.

When a person corrects an answer, similar questions will use the correction.

## Planned stack

Python, FastAPI, PostgreSQL with pgvector, React, TypeScript, Docker and an LLM API

## Roadmap

- [x] Design and technical plan
- [ ] Project setup with Docker
- [ ] Documents, and the rules that apply to each customer
- [ ] Plan calculation, with tests
- [ ] Admin pages for clients and connected rules
- [ ] Chat that understands the question
- [ ] Document search and answers with sources
- [ ] Corrections by a person
- [ ] Evaluation on at least 40 test questions, with the score published here
- [ ] Online demo

## Limits

The company, the clients and all the rules are made up, including the legal ones. This is not insurance or legal advice. The first version has no login and no PDF upload.

## Author

Ali Reza Baqeri · [GitHub](https://github.com/Ali-Reza-Baqeri-01) · [LinkedIn](https://www.linkedin.com/in/ali-reza-baqeri-977342368/)
