# Decisions

What was chosen, what else was on the table, and what the numbers said. The search numbers below are from the dev half of the questions (40 with an answer), because that half was used to choose. The held-out half is in the README.

## Search by meaning, then sort again

| Search | Hit@1 | Hit@3 | Hit@5 |
|---|---|---|---|
| Keyword (PostgreSQL full text) | 28% | 38% | 52% |
| Meaning (multilingual-e5-small) | 55% | 80% | 85% |
| Both, merged by rank | 38% | 60% | 80% |
| Meaning, then sorted by a second model | 75% | 92% | 92% |

Merging keyword and meaning search is common advice, but here it made things worse. People describe a problem ("my phone is gone") and the manual uses other words ("second factor"), so the keyword list mostly added noise. A proper BM25 ranking was better than PostgreSQL's own (57% instead of 38% in the top 3) and still added nothing after merging. The app therefore only uses search by meaning.

The second model reads the question together with each of the 20 closest passages. It costs about a second on a CPU and gives the biggest gain. With only 10 passages it was faster and worse (68% / 85% / 88%).

## PostgreSQL instead of a vector database

There are 1133 passages. PostgreSQL with pgvector compares all of them without an index in a few milliseconds, so the results are exact and there is one database to run. An index would only matter with far more text.

## A small language model on the own machine

Questions to a helpdesk can hold private details, so they should not have to leave the machine. It also costs nothing per answer. Two sizes of Qwen3.5 were tried on four CPU cores:

- 2B: about 10 seconds per answer, but mixed up steps and refused questions it had the right passage for.
- 4B: about 20 to 30 seconds, clearly better answers. This one is used.

Any server with the OpenAI chat API works (`LLM_URL`, `LLM_MODEL`, `LLM_KEY`), so a larger model is a setting and not a rewrite.

## Checks in code, not by a second model

After each answer, plain code checks that every source exists and that every number in the answer is in the passages. If not, the model gets one more try, then the app says it doesn't know. This is cheap and always gives the same result. It can't notice a wrong sentence that has no number in it. The answer test measures how often that happens.

## LangGraph for four steps

A loop would do for search, write, check and retry. The graph makes the steps and the way back visible, and a new step (such as asking a follow-up question) fits in without touching the others.

## Tickets are only drafted

The app fills in a subject, a description and the questions support would ask. It never sends anything. The person reads it first.

## Left out

- **Accounts and chat history.** Nothing is stored and questions are not logged.
- **Tracing (Langfuse).** It was planned. It needs several more services, and the saved test answers already show what went wrong and where.
