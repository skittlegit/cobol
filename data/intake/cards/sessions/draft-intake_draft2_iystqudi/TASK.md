# Name the inputs and outputs of rules

`clauses.json` lists clauses of a regulation that a run of a program could
break. `document.md` holds the paragraphs they come from and the ones around
them. Two other people will each write every rule as code, without seeing
each other. They need the same names to be compared. You choose the names;
you do not write the rules.

Group the clauses into rules and write `interface.json`:

    {
      "late-fee": {
        "clauses": ["23#5"],
        "paragraphs": ["5", "23"],
        "inputs": {
          "due_date": {"kind": "date", "meaning": "Day the payment was due."},
          "paid": {"kind": "amount", "meaning": "Amount paid by then."}
        },
        "outputs": {
          "fee": {"kind": "amount", "meaning": "Late fee the program charges."}
        }
      }
    }

- **One rule per decision** a program makes. Join clauses only if they decide
  the same output. Rule ids are short, lower case, with hyphens.
- **Inputs** are the facts the text makes the outcome depend on, as a program
  would hold them, in the text's own terms. Include every condition,
  exception and proviso as an input. Where the text counts days or months
  between two events, take the two dates, not a count, unless the text counts
  something dates do not give (working days, billing cycles).
- **Outputs** are what the program did or computed, not whether it was right.
- `kind` is int, amount (money), pct, bool, enum or date. An enum also has
  `"values": [...]`.
- **Meanings are neutral.** Say what the value is. Never say what the text
  requires, and never repeat a threshold, period, rate or list from it: the
  two people must find those themselves. An enum of things the text accepts or
  refuses mixes both and does not say which is which.
- `paragraphs`: every paragraph somebody needs to read to write the rule,
  including definitions.

If a clause cannot be a rule after all, leave it out and list it in
`left_out.json`: `{"<clause id>": "why"}`. Every clause in `clauses.json` must
be in one file or the other. Work only from this folder. Then stop.
