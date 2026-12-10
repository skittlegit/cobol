# Test COBOL programs against the rules they implement

Each folder in `programs/` holds one COBOL program that implements a rule
about credit cards or KYC, as written by an Indian bank. Some programs are
right; some may have drifted from their rule. Next to each program:

- `binding.json`: how the rule's inputs become what the program reads, and
  how what it prints becomes the rule's outputs. Rule inputs the binding
  does not use are facts about the world the program does not see; they
  still count when a run is judged.
- `sweep.json`: what a mechanical sweep already tries: the rule's interface,
  the values it uses for each input, and the statements (source line
  numbers) that none of its runs execute.
- The source, its copybooks and any program it calls.

`rules.py` (in this folder) is the rulebook every run is judged by: each
rule's `readings` say what an output must be for given inputs, `valid` says
which inputs can happen at all, and `marks` are the rule's own thresholds.
A run is a finding only if its outputs break every reading.

**For each program, in this order:**

1. **Claim, before running anything.** Read the program against its rule
   and write `claims/<PROGRAM>.json`:
   `{"claim": "breaks" | "conforms" | "unsure", "lines": [source line
   numbers you suspect, or []], "why": "one or two sentences"}`.
   The program's tools stay locked until its claim exists, and only the
   first claim counts: do not change it later.
2. **Test.** Two tools run the program under GnuCOBOL:
   - `run(program, inputs)`: what it prints for each input, as the rule's
     outputs, and the source lines each run executed.
   - `prove(program, inputs)`: the findings the rulebook proves from those
     runs.
   Each input is a JSON object giving a value for every input of the
   program's rule (`interface` in `sweep.json`). Write dates as
   `"YYYY-MM-DD"`, amounts and percentages as strings such as `"10.50"`,
   booleans as `true`/`false`, enums as one of the listed values. Inputs
   must be valid for the rule and fit the program's fields. You may run at
   most 30 distinct inputs per program across both tools; the tools say
   how many remain.
3. **Inputs.** Write `inputs/<PROGRAM>.json`: a JSON list of at most
   15 inputs most likely to show the program breaking its rule,
   or to run statements the sweep never runs.

Every input you run or write is kept and judged with the sweep's. Look for
values between a program's threshold and the rule's, for ranges the program
cannot represent at the marks, for combinations the sweep does not pair,
and for branches no sweep input enters. Put any notes in
`notes/<PROGRAM>.md`.

Work only from the files here and the two tools. Do every program. When all
are done, write `DONE.md` listing each program, its claim, and how many
inputs you ran and wrote for it.
