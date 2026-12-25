# Kummerkasten

**Deutsch:** Ein IT-Helpdesk-Assistent, der Fragen zu Nextcloud aus dem offiziellen Handbuch beantwortet, auf Deutsch und Englisch. Jede Antwort nennt ihre Quelle. Steht etwas nicht im Handbuch, sagt er das und entwirft auf Wunsch ein Ticket. Das Sprachmodell läuft auf dem eigenen Rechner, Fragen verlassen ihn also nicht. Gemessen an 100 Testfragen, Ergebnisse unten.

An IT helpdesk assistant that answers Nextcloud questions from the official user manual, in German and English. Every answer links to the section it came from. If the manual doesn't cover a question, it says so and can draft a support ticket.

A "Kummerkasten" is the box where Germans drop notes about their troubles.

<img src="docs/screenshot.png" alt="One question answered with a link to the manual, and one the manual does not cover, with a ticket draft" width="640">

## How well does it work?

Half of the 100 questions were used to choose the search and write the prompt. These are the results on the other half, which was only measured at the end:

| 50 held-out questions | German | English | Both |
|---|---|---|---|
| Right section among the first 5 | 13 of 20 | 19 of 20 | 80% |
| Answer has the expected facts | 13 of 20 | 19 of 20 | 80% |
| Not in the manual, and says so | 5 of 5 | 5 of 5 | 100% |

An answer takes about 25 seconds on four CPU cores without a graphics card, and costs nothing but electricity.

What the numbers hide:

- **German is weaker.** The search misses the right section more often, and then the app mostly says that it doesn't know. The gap was much smaller on the first half of the questions (18 and 19 of 20 in the first 5).
- **"Expected facts" is a word search**, for example for "30 days". Reading all answers showed errors in both directions. The worst one: asked how to log in after losing the phone with the 2FA codes, it says to create backup codes, which only works while you can still log in. That counts as right.
- **The questions were drafted with an AI tool** and checked by a script against the manual, not collected from real users.

All answers are in [evals/results](evals/results), so you can judge them yourself.

## Try it

You need Docker, about 8 GB of free memory and 5 GB of disk space.

```sh
docker compose up --build
```

Then open <http://localhost:8000>. The first start downloads about 4 GB of models. Until the language model is ready, the page says that it isn't responding.

To use another language model, point it to any server with the OpenAI chat API:

```sh
LLM_URL=http://host.docker.internal:11434/v1 LLM_MODEL=your-model docker compose up --build app db
```

## How it works

```mermaid
flowchart LR
  Q[Question] --> S[Find 20 passages<br>by meaning]
  S --> R[Second model<br>picks the best 5]
  R --> W[Language model<br>writes the answer]
  W --> C{Sources real?<br>Numbers in the text?}
  C -- yes --> A[Answer with links]
  C -- no, once --> W
  C -- no, twice --> N[I don't know<br>and a ticket draft]
```

- **Search:** PostgreSQL with pgvector. The embedding and sorting models run with ONNX on the CPU.
- **Answers:** a LangGraph graph around Qwen3.5-4B, served by llama.cpp.
- **API:** FastAPI. The page is React, TypeScript and Tailwind.
- **For other AI tools:** an MCP server at `/mcp` with `search_manual` and `read_manual_page`.

Why it is built this way, and what was tried and dropped: [docs/decisions.md](docs/decisions.md).

## Develop

```sh
docker run -d -p 127.0.0.1:5432:5432 -e POSTGRES_USER=kummerkasten \
  -e POSTGRES_PASSWORD=kummerkasten pgvector/pgvector:pg17
uv sync && uv run python -m kummerkasten.ingest
uv run uvicorn --factory kummerkasten.api:create_app --reload
cd web && npm install && npm run dev

uv run pytest                        # needs the database
uv run python -m evals.run_search    # compares the search methods, about 5 minutes
uv run python -m evals.run_answers   # needs the language model, about an hour on a CPU
```

CI runs the tests and fails when the search gets worse. The answer test is too slow for CI and is run by hand.

## Limits

- It knows the user manual and nothing else. It can't look into accounts or change anything.
- The page has no login. Put it behind one before others can reach it.
- A wrong sentence without a number in it gets past the checks. The links are there to verify.

## License

The code is under the [MIT license](LICENSE). The passages in `data/` come from the Nextcloud user manual, © Nextcloud contributors, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), see [data/README.md](data/README.md). This project is not connected to Nextcloud GmbH.
