# Turn worked examples into test cases

A regulator published worked examples for its rules. `examples.json` holds
them word for word: `facts` (with `context` where the facts lean on earlier
text) and `outcome`, what the regulator says must, may or may not happen.
`interface.json` names the inputs and outputs of a set of rules;
`regulation.md` is their text. Other people wrote the rules. You do not see
them, and you do not judge them. You only restate the examples.

Write `cases.json`, with every example id once:

    {
      "EX-1": {"cases": [
        {"rule": "late-fee",
         "inputs": {"due_date": "2026-03-10", "paid": "0"},
         "outputs": {"fee": "25.00"},
         "says": "breaks",
         "because": "may not impose a late fee"}
      ]},
      "EX-2": {"skip": "It is about wording, which no rule covers."}
    }

- `inputs`: every input of the rule. Take each from the example. If the
  example does not give one, use the ordinary value that the example takes for
  granted, and only if the outcome does not depend on it.
- `outputs`: the outcome the regulator speaks about. All of the rule's outputs
  that the example settles; leave out the others.
- `says`: "allowed" if the regulator says that outcome is required or
  permitted, "breaks" if it says it is not. Where an example says what must
  happen, write that as an allowed case, and the nearest plain departure from
  it as a case that breaks the rule. Do not invent a departure the example
  does not settle.
- `because`: the words of `outcome` you rely on, copied exactly, at least 15
  characters.
- Skip an example if no rule covers what it settles, or if the interface
  cannot say its facts. Give the reason in one sentence.
- If you notice that an example contradicts itself (a wrong date or sum), skip
  it and say so.

Values: amounts and percentages are strings ("12.50"; 15 means 15%), dates
ISO strings, ints numbers, bools true or false, enums the strings listed. Work
only from this folder. When it is written, read it back once for errors, then
stop.
