# Encode rules from a regulation

You are writing a regulation's rules as executable Python, so that a
program's outputs can be checked against them. Work only from the files in
this folder. There is no other information to find: no web, no repository.

## The files

- `documents.md`: the document the texts come from and its date.
- `sources/<rule-id>.md`: the clauses to encode, then the paragraphs they
  come from. Encode the clauses listed; the rest is context.
- `interface.json`: for each rule, its inputs and outputs (name, kind,
  meaning). These are fixed: use exactly these names, kinds and values.
- `rulekit.py`: the template. Import from it; do not change it.

## What to write

For each rule, `rules/<rule-id>.py`, defining `VERSIONS: list[Rule]` with one
version. Start it with `from rulekit import ...`. It may import only rulekit
and the standard modules calendar, collections, dataclasses, datetime,
decimal, fractions, functools, itertools, math and typing.

Write `gaps.json` alongside: `{"<rule-id>": ["..."]}`, every condition or
requirement in the text that the interface has no input or output for, each
in one sentence. Give an empty list where there is none.

For each rule:

- `id` is the rule id, `record` its first clause id, `cite` your citation of
  the paragraph, `effective` the date in `documents.md`.
- `inputs` and `outputs`: from `interface.json`.
- `readings`: each reasonable reading of the text as a separate reading: a
  function from inputs to `{output: Allowed}`. Where the text is ambiguous
  (how a period is counted, whether a limit is itself allowed, what a phrase
  covers, how an amount is rounded), encode every reasonable reading. Name a
  reading by what it takes the text to mean. An output a reading does not
  constrain is left out, or given `ANYTHING`.
- Rules are one-sided. Constrain only what the text requires or forbids. An
  outcome kinder to the customer than the text demands is allowed, and so is
  an outcome the text says nothing about.
- `probes`: a function returning inputs at every decision boundary, on both
  sides of each threshold, with every input present. At least 6.
- `valid`: False for inputs that are impossible together (default: all are
  possible).
- `invariant_to` and `invariant_outputs`: inputs the text says an output must
  not depend on, and which outputs.
- `source`: "primary". Other fields are optional.

Values: ints are `int`; amounts and percentages `decimal.Decimal` (15 means
15%); dates `datetime.date`; bools `bool`; enums the strings listed. An input
whose meaning says it can be absent or empty is `None` then; never leave it
out.

When the files are written, read them back once for errors: they will be
imported and run as they stand. Then stop.


## Fix these first

A check of the files already in this folder found the problems below. Correct
the files, change nothing else, then stop.

- rules/credit-reversal-request.py: probe {'request_made': True, 'credit_outstanding': Decimal('2000'), 'liability_with_business': False, 'timeframe_agreed': False, 'agreed_working_days': None}: ['agreed_working_days'] not of the interface's kind
- rules/default-reporting.py: probe {'procedure_board_approved': True, 'procedure_followed': True, 'cardholder_intimated': True, 'intimation_date': datetime.date(2026, 3, 10), 'dispute_raised': False, 'dispute_settled': False, 'dispute_settlement_date': None}: ['dispute_settlement_date'] not of the interface's kind
- rules/default-status-update.py: probe {'reported_as_defaulter': False, 'report_date': None, 'dues_settled': True, 'settlement_date': datetime.date(2026, 3, 10), 'as_of_date': datetime.date(2026, 4, 10)}: ['report_date'] not of the interface's kind
- rules/terms-change-notice.py: probe {'terms_altered': False, 'change_effective_date': None}: ['change_effective_date'] not of the interface's kind
- rules/terms-deemed-acceptance.py: probe {'notice_given': True, 'notice_date': datetime.date(2026, 3, 10), 'withdrawn': False, 'withdrawal_date': None, 'as_of_date': datetime.date(2026, 3, 10)}: ['withdrawal_date'] not of the interface's kind
