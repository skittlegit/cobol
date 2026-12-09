# Write test inputs for COBOL programs

Each folder in `programs/` holds one COBOL program that implements a rule
about credit cards or KYC, as written by an Indian bank. Next to it:

- `binding.json`: how the rule's inputs become the lines the program
  ACCEPTs, and how its DISPLAY lines become the rule's outputs. Rule inputs
  the binding does not use are facts about the world the program does not
  see; they still count when the run is judged.
- `sweep.json`: the inputs a mechanical sweep already tries: for each rule
  input, the values it uses, and the statements (source line numbers) that
  none of its runs execute.
- The source, its copybooks and any program it calls.

`rules.py` (in this folder) is the rulebook every run is judged by: each
rule's `readings` say what an output must be for given inputs, `valid` says
which inputs can happen at all, and `marks` are the rule's own thresholds.
A run is a finding only if its outputs break every reading.

**Your task.** For each program, write `inputs/<PROGRAM>.json`: a JSON list
of at most 15 objects, each giving a value for every input of the
program's rule (`interface` in `sweep.json` lists them with their kinds).
Write dates as `"YYYY-MM-DD"`, amounts and percentages as strings such as
`"10.50"`, booleans as `true`/`false`, enums as one of the listed values.
Every input must be valid for the rule and representable by the program
(fit its PICTURE; the binding shows which field each input feeds).

Choose inputs the sweep does not already try that are most likely to show
the program breaking the rule, or to run statements the sweep never runs.
Read the program's conditions and constants against the rule: look for
values between a program's threshold and the rule's, for ranges the program
cannot represent at the marks, for combinations of inputs the sweep does
not pair, and for branches no sweep input enters. Explain nothing in the
JSON; put any notes in `notes/<PROGRAM>.md` if you want.

You cannot run anything. Work only from the files here. Do every program.
When all are done, write `DONE.md` listing each program and how many inputs
you wrote for it.
