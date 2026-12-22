# Sort the clauses of a regulation

`document.md` holds numbered paragraphs of a regulation. Someone wants to
check software against it by running the software: give a program inputs, look
at its outputs, and see whether a clause was broken.

Go through every paragraph and split it into its separate requirements
(clauses). For each clause decide:

- **checkable**: a single run of a program could show the clause broken. The
  text fixes something a program computes or decides: an amount, a limit, a
  rate, a deadline or period, an order, a list of accepted or refused things,
  or that something must or must not happen when stated conditions hold.
- **not checkable**: it is about conduct, governance, wording, training,
  documents, security practice, a definition that decides nothing, or it
  gives no testable condition or outcome.
- **unsure**: it might be checkable but depends on something the text leaves
  open. Say what.

A definition that fixes a threshold, a formula or a list is checkable. A
clause does not stop being checkable because it has exceptions, because a
person could also do it by hand, or because only some programs do it.

Write `clauses.jsonl`, one JSON object per line, in document order:

    {"paragraph": "12", "item": "(5)", "verdict": "checkable",
     "quote": "...", "reason": "..."}

- `paragraph`: the paragraph's id exactly as in `document.md`.
- `item`: the item inside it, as the text numbers it, or "".
- `quote`: the clause's words, copied exactly, one unbroken passage of at
  least 20 characters. For a checkable clause quote all of it that states the
  condition and the outcome.
- `reason`: one short sentence. For a checkable clause, name the outcome a
  run would show.

Every paragraph needs at least one line. One line can cover a whole paragraph
that is not checkable. Work only from this folder. Then stop.
