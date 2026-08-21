# Build Log — AI usage, honestly

FlyRank requires this to stay honest: where AI helped, where it was wrong,
what you changed. You'll be asked to explain 2-3 lines the evaluator picks
at the demo — "the AI wrote it" isn't an answer, so make sure you actually
understand every piece below before submitting.

## Phase 1 — Design

- Used Claude to scaffold the initial architecture (FastAPI routers, SQLAlchemy
  models, matching/guard logic split into separate modules).
- <YOUR NOTE: did you change the DB schema? add/remove any tables?>

## Phase 2 — Vision pipeline

- <YOUR NOTE: did the Gemini prompt need tuning? did you hit rate limits?
  any images that consistently got misclassified?>

## Phase 3 — Matching engine

- Mismatch guard logic: category check + similarity threshold, in that order.
- <YOUR NOTE: what threshold did you land on after testing? why?>

## Phase 4 — Production layer

- <YOUR NOTE: what edge cases did testing surface? any bugs you found and fixed
  in the AI-generated code?>

## What I'd explain if picked at random

<Pick 2-3 specific lines/functions from your final code and write, in your
own words, what they do and why. This is what the evaluator will ask about.>

Example format:
- `app/matching.py::apply_mismatch_guard` — checks similarity threshold first,
  then category match. Order matters because: <your reasoning>.
