# Encode credit card and KYC rules

You are encoding Reserve Bank of India rules as executable Python, so that a
program's outputs can be checked against them. Work only from the files in
this folder. There is no other information to find: no web, no repository.

## The files

- `documents.md`: the documents the texts come from, with their dates, and
  dated facts the texts alone do not give.
- `sources/<rule-id>.md`: for each rule, the verbatim paragraphs from every
  document version that has one. Where a passage holds several items, the
  one to encode is named.
- `interface.json`: for each rule, its inputs (name, kind, meaning) and
  outputs (name, kind, meaning). These are fixed: use exactly these names.
- `rulekit.py`: the template. Import from it; do not change it.

## What to write

`blind_rules.py`, defining `VERSIONS: dict[str, list[Rule]]`, a list of
versions for each of the 20 rule ids in `interface.json`, in date order.
Write `NOTES.md` alongside: for each rule, the readings you chose and why,
anything you left out, and any condition in the text that the interface has
no input for.

For each rule and version:

- `effective`: the ISO date the version took effect. Make a new version only
  where what the rule requires changes; decide dates from `documents.md`.
  A rule with no text before some date has no version before it.
- `readings`: each reasonable reading of the text as a separate reading: a
  function from inputs to `{output: Allowed}`. Where the text is ambiguous
  (how a period is counted, what a phrase covers), encode every reasonable
  reading. An output a reading does not constrain is left out, or given
  `ANYTHING`.
- Rules are one-sided. Constrain only what the text requires or forbids: an
  outcome kinder to the customer than the text demands (a larger penalty,
  consent sought when not needed, an earlier review) is allowed.
- `probes`: inputs at every decision boundary of the version, on both sides
  of each threshold, so two encodings can be compared on them.
- `valid`: inputs that are impossible together are not valid (default: all).
- `invariant_to` and `invariant_outputs`: inputs the text says an output must
  not depend on, and which outputs.
- `source`: "primary", or "secondary" for a version built on a document that
  is not in `sources/`.
- `id` is the rule id, `record` the record in `interface.json`, `cite` your
  citation of the document and paragraph. Other fields are optional.

Values: ints are `int`; amounts and percentages `decimal.Decimal`; dates
`datetime.date`; bools `bool`; enums the strings listed.

When the file is written, read it back once for errors: it will be imported
and run as it stands. Then stop.
