# COBOL tooling (analysis, testing, mutation) and GnuCOBOL vs IBM Enterprise COBOL semantics

Scope: whether better COBOL tools or mutation operators exist than the plan's choices (tree-sitter-cobol, GnuCOBOL 3.2.0 `-std=ibm`, `-ftraceall`, fixed clock, ROR/CR/SDL/negation/value-table operators), and which GnuCOBOL/IBM differences could produce false findings. Research date 2026-12-08. Around 20 searches and fetches. Several IBM Documentation pages returned empty bodies, and the DTIC CMS.1 thesis returned 403. Those gaps are listed below.

## 1. Static analysis and parsing options: maturity, dataflow and reachability

### Takeaway
No open-source COBOL front end gives reliable, validated dataflow and reachability on real IBM batch code out of the box. ProLeap is the only open-source parser with a built-in semantic graph (data and control flow), but its last release was in 2018 and it does not support dialects. Tree-sitter grammars are fast but syntax-only, so the plan has to build its own call graph, dataflow and slicer, as it does now. One independent bake-off kept a tree-sitter grammar over a newer enterprise grammar. GnuCOBOL's `-X/--Xref` listing is a cheap cross-check for symbol definitions and uses.

### Cited Findings
- ProLeap is ANTLR4-based. It builds an AST and then an Abstract Semantic Graph (ASG) that "provides data and control flow information (e.g. variable access)". It is tested against NIST files. A 2023 maintainer answer said other dialects (IBM Enterprise, GnuCOBOL, Micro Focus) are "currently not [supported] due to limited resources." — [proleap-cobol-parser](https://github.com/uwol/proleap-cobol-parser); [search summary incl. maintainer comment](https://github.com/uwol/proleap-cobol-parser/issues/96)
- An independent project (gitgalaxy, a COBOL-to-deterministic-runtime translator that uses cobc as its oracle) ran a "translator front-end bake-off" in 2026:
  - Its tree-sitter grammar (via `tree_sitter_language_pack` 1.20.0) was usable on 54/54 ported programs, 119/149 unported programs and only 39/150 NIST CCVS85 programs. Re-wrapping continuation lines raised this to 131/149 and 142/150.
  - Spantree's **tree-sitter-cobol-enterprise** (MIT, new in April 2026, targets IBM Enterprise COBOL, EXEC CICS/SQL as typed nodes, claims 65/66 CardDemo files parse) scored lower: 48/54, 71/149, 24/150 NIST.
  - Decision: keep the existing grammar. The main gain came from fixing continuation-line input, not from changing grammar.
  - — [gitgalaxy issue #4378](https://github.com/squid-protocol/gitgalaxy/issues/4378). This is one project's internal planning issue, not peer-reviewed. Whether `tree_sitter_language_pack`'s COBOL grammar is yutaro-sakamoto's was not verified.
- Other front ends listed in the same bake-off (none run head-to-head):
  - **Eclipse Che4z COBOL Language Support** (EPL-2.0, Broadcom-backed, "very active", industrial IBM Enterprise COBOL parser covering CICS, SQL, IDMS, DaCo and copybook preprocessing). Its 2.5.1 CLI produced no output on CALL-containing programs in their test.
  - **mapa** (MIT, ANTLR grammars for IBM Z COBOL, CICS and JCL, plus a call tree).
  - **Cobrix** (Apache-2.0, copybook and EBCDIC reader: COMP-3, ODO, REDEFINES).
  - **cobol-rekt** (MIT, flowcharts and control-flow analysis, flagged as a "reachability and dead-code referee").
  - **TypeCobol** (CeCILL-C, incremental IBM Enterprise COBOL 6 parser in C#).
  - **SuperBOL** (AGPL).
  - — [gitgalaxy issue #4378](https://github.com/squid-protocol/gitgalaxy/issues/4378)
- Koopa is an island-grammar COBOL parser generator for real-world code. In the ProLeap repo it is the source of NIST test files rather than a competitor. No Koopa-vs-ProLeap comparison was found. — [search summary of ProLeap/Awesome-COBOL](https://github.com/iladin/Awesome-COBOL)
- GnuCOBOL 3.2.0 listing options:
  - `-t <file>`: program listing; `-T <file>`: wide listing.
  - `-X, --Xref`: "specify cross reference in listing".
  - `-fsyntax-only`: syntax checking only.
  - `-ftrace`: trace code for executed SECTION/PARAGRAPH; `-ftraceall`: SECTION/PARAGRAPH/STATEMENTS.
  - — [cobc 3.2.0 man page](https://www.gsp.com/cgi-bin/man.cgi?topic=COBC)
- Runtime trace control in GnuCOBOL 3.2:
  - `COB_SET_TRACE` (boolean, default false).
  - `COB_TRACE_FILE` (default stderr; `$$` is replaced by the PID; a leading `+` appends).
  - `COB_TRACE_FORMAT` (default `"%P %S Line: %L"`).
  - — [GnuCOBOL 3.2 runtime.cfg (Debian)](https://sources.debian.org/src/gnucobol3/3.2-4/config/runtime.cfg)

### Inferences
- The plan's choice (a tree-sitter grammar plus its own dataflow and slicer) matches what other 2026 practitioners converged on. The real risk is input normalisation (continuation lines, COPY REPLACING, EXEC masking), which the plan's cleaner already handles. Switching grammars is unlikely to pay off.
- Three cheap cross-checks fit the plan's "verify every finding" stance:
  - cobc's `-X` cross-reference to check def-use claims.
  - `-ftraceall` plus `COB_TRACE_FILE` to check reachability claims dynamically. The plan already uses this for D6 (dead compliance code).
  - cobol-rekt or ProLeap's ASG as an optional second opinion on control flow.
- Che4z is the strongest candidate if CICS/SQL-heavy online programs must be parsed semantically. It is an LSP, though, not a dataflow library.

### Gaps
- No primary-source detail was gathered on IBM watsonx Code Assistant for Z, IBM ADDI or Rocket/Micro Focus Enterprise Analyzer: their dataflow and impact-analysis capabilities, or whether any offline or free tier exists. All are commercial and mainframe-oriented. Not verified here.
- No measured accuracy figure for dataflow or slicing on COBOL from any tool was found.
- The yutaro-sakamoto/tree-sitter-cobol repo itself (activity, NIST pass rate) was not fetched.

## 2. COBOL test generation and symbolic execution

### Takeaway
COBOL symbolic execution exists in research and in IBM's commercial tooling, but there is no open-source COBOL symbolic engine. The practical open route is GnuCOBOL's generated C plus KLEE, demonstrated in 2026 on small CodeNet programs. Unit-test frameworks (cobol-check, zUnit, Test4z) give harnesses, not generation.

### Cited Findings
- Coward, *Symbolic execution and the testing of COBOL programs* (Open University PhD, 1993), built SYMBOL. It was described as the first symbolic execution testing system for a commercial data-processing language. — [ORO thesis PDF](https://oro.open.ac.uk/65929/1/C348608.pdf)
- Cited in this area (not read in full): Iwama & Tateishi, "COBOL symbolic execution for test data generation based on bit-vector logic", *Computer Software* 32:114–127 (2015); Sasaki et al., "Applying test data generation using SMT solver to COBOL". — references surfaced via [arXiv 2506.10999](https://arxiv.org/pdf/2506.10999)
- IBM (Kumar et al.), "Automated Validation of COBOL to Java Transformation" (ASE 2024 tool paper; arXiv 2506.10999):
  - Symbolic-execution-based generation of unit tests for the source COBOL program, mocking external resource calls.
  - Used to check semantic equivalence of watsonx Code Assistant for Z (WCA4Z) translations.
  - A companion FSE 2025 paper says earlier COBOL symbolic execution "does not handle enterprise COBOL constructs like CICS, ... Db2".
  - — [ACM 10.1145/3691620.3695365](https://dl.acm.org/doi/10.1145/3691620.3695365); [ACM 10.1145/3696630.3728548](https://dl.acm.org/doi/pdf/10.1145/3696630.3728548)
- SEDCoT (Entin, Gu, Knapp, Chen; arXiv 2607.04092v2, Sep 2026):
  - States that "no open-source symbolic execution engine currently supports direct test case generation for COBOL".
  - Workaround: GnuCOBOL translates COBOL to C, then KLEE runs on the C.
  - On 319 IBM Project CodeNet COBOL programs (median 32 LOC, max 210), about 500 inputs per program reached 88.42% statement and 52.97% branch coverage. Average generation took 2.5 minutes per program.
  - It treats GnuCOBOL as ground truth while noting that GnuCOBOL passes 98.3% of NIST COBOL85.
  - — [arXiv 2607.04092](https://arxiv.org/html/2607.04092)
- COBOL Check (Open Mainframe Project, Apache-2.0):
  - Started December 2020 by Dave Nicolette as a Java rewrite of cobol-unit-test.
  - Tests at section or paragraph level, off-platform on Windows, macOS and Linux, with a VS Code extension.
  - — [OMP intro](https://openmainframeproject.org/?p=11853); [cobol-check history wiki](https://github.com/openmainframeproject/cobol-check/wiki/History)
- IBM zUnit is commercial xUnit for Enterprise COBOL/PL/I, part of IBM Developer for z/OS. — [IBM zUnit overview](https://www.ibm.com/support/knowledgecenter/SSQ2R2_14.2.0/com.ibm.etools.rdz.zunit.doc/topics/c_zunit_overview.html)
- Broadcom Test4z is commercial, with paragraph- and section-level tests, a VS Code extension, a CLI and ISPF. — [Broadcom Test4z](https://mainframe.broadcom.com/test4z)

### Inferences
- For the plan's tier-1 "executed" verification of a boundary finding (D5), cobc-to-C plus KLEE could, in principle, generate the witness input. SEDCoT shows this works for tiny programs. On CardDemo-sized batch programs with file I/O, the cost is untested. A targeted harness (drive the paragraph with chosen inputs) is more realistic, and cobol-check's paragraph-level mocking pattern is a reasonable model.
- IBM's test generation sits inside WCA4Z and is not usable offline.

### Gaps
- No public results of symbolic or concolic testing on realistic (more than 1k LOC) batch COBOL with files were found.
- Whether cobol-check runs cleanly under GnuCOBOL 3.2 was not verified, although "off-platform" implies GnuCOBOL.
- IBM Test Accelerator for Z was not researched.

## 3. COBOL mutation testing: history, tools, operator sets

### Takeaway
A COBOL mutation system (CMS.1) existed at Georgia Tech in 1980. Its operator catalogue could not be retrieved (DTIC returned 403), so no published, verified COBOL operator set is available here to adopt verbatim. The one modern open-source COBOL mutator (cobmut) uses a PIT-style set: AOR, ROR, LOR, CR (including 88-level VALUE/THRU boundaries), SDL, CBR, NC and INC. This closely matches the plan's operators. The plan can cite cobmut and PIT for alignment, and keep its domain operators (value-table edits) as additions.

### Cited Findings
- 1980 Georgia Tech record: *Testing COBOL Programs by Mutation*, School of Information and Computer Science, Georgia Institute of Technology, 1980, author listed as Jeanne Marie Hanks. — [UW–Madison catalog citation](https://search.library.wisc.edu/catalog/999787685102121/cite)
- A DTIC report on the **CMS.1 COBOL mutation system** has a table of contents covering mutagenic operators, "efficiency of mutagenic operators", equivalent mutants, subsets of mutants, and a CMS.1 users' manual. The full text could not be fetched (HTTP 403), so the operator names are unverified. — [DTIC ADA091029](https://apps.dtic.mil/sti/pdfs/ADA091029.pdf)
- The brief's attribution of CMS.1 to Acree was not confirmed by any retrieved source. The retrieved record names Hanks. — [UW–Madison catalog](https://search.library.wisc.edu/catalog/999787685102121/cite)
- Offutt & Ammann list COBOL among the languages with designed mutation operators (alongside Fortran, C, Lisp, Ada and Java), citing earlier work. They do not list the COBOL operators. — [Offutt & Ammann, Mutation 2006](https://www.irisa.fr/manifestations/2006/Mutation2006/papers/2_Final_version.pdf)
- **cobmut** (GitHub `acherm/cobol-mutator`), a single-file Python tool tested with GnuCOBOL 3.2. Operators:
  - AOR, including ADD↔SUBTRACT and MULTIPLY↔DIVIDE.
  - ROR, including word forms (GREATER THAN etc.).
  - LOR (AND↔OR, NOT deletion).
  - CR: numeric literal n → n+1, n−1, 0; **also 88-level VALUE/THRU boundaries**.
  - SDL (single-line statement → CONTINUE).
  - Off by default: CBR (`>`↔`>=`), NC (negate conditions, toggle NOT on 88-level and class tests), INC.
  - Profiles: `classic` (AOR, ROR, LOR, CR, SDL) and `pit` (mirrors PIT defaults).
  - Sites are found by line-local lexical analysis, not a parser, and only in the PROCEDURE DIVISION (plus 88-level values). Non-compiling mutants are classed "stillborn".
  - README examples report mutation scores (a payroll program at 94.74%, with one equivalent survivor and one real boundary gap).
  - Only 3 commits; license not shown.
  - — [acherm/cobol-mutator](https://github.com/acherm/cobol-mutator)
- **OpenCBS** (2022) is an open-source COBOL defects benchmark. It reconstructs defective COBOL programs from forum posts, so it is a source of *real* COBOL fault patterns. — [arXiv 2206.06260](https://arxiv.org/pdf/2206.06260)

### Inferences
- The plan's operators map one-to-one onto cobmut and PIT families: relational replacement is ROR; constant replacement is CR; statement deletion is SDL; condition negation is NC; value-table edits extend CR's 88-level/VALUE mutation.
- Operators missing from the plan that matter for regulatory drift:
  - **CBR** (conditional boundary, `>`↔`>=`). This is the classic boundary error and fits D5 better than general ROR.
  - **AOR**.
  - **LOR** (AND↔OR, dropping a NOT, which models a missing check).
  - **88-level THRU boundary** edits.
  - Adding CBR and LOR is cheap and defensible by citation.
- Many naive ROR/CR mutants are equivalent or unrealistic. OpenCBS's forum-derived defects could be used to sanity-check that the operator mix resembles real COBOL faults. No study ranking COBOL operators by realism for business-rule faults was found.

### Gaps
- CMS.1 operator list and efficiency results: unverified (DTIC 403).
- Acree's role: unverified.
- No modern study (2015–2026) of COBOL mutation operator realism was found. Jia & Harman (2011) and Papadakis et al. (2019) were not fetched in this pass.

## 4. GnuCOBOL 3.2 vs IBM Enterprise COBOL: numeric and semantic differences

### Takeaway
`-std=ibm` gets several things right:
- Big-endian 2/4/8-byte binary.
- IBM-style truncation of intermediate decimal places (`arithmetic-osvs: yes`).
- IBM MOVE semantics.
- Host sign acceptance for packed decimal.

It diverges from IBM's *defaults* in at least two places that can create false findings:
1. **`binary-truncate: no`** behaves like TRUNC(BIN), but IBM's default is **TRUNC(STD)**.
2. **`numeric-literal-length: 31`** assumes ARITH(EXTEND), but IBM's default is ARITH(COMPAT), with an 18-digit PICTURE limit and 30-digit intermediates. GnuCOBOL does not model the 30/31-digit cap; it keeps up to 38 digits.

ROUNDED with an addition or subtraction as the last COMPUTE operation differs even between IBM V4 and V5/V6. Arithmetic-edge findings therefore need a hedge or a cross-check on the exact flags.

### Cited Findings
**What `-std=ibm` sets.** GnuCOBOL `ibm.conf` = `include "ibm-strict.conf"` + `ibm.words` + `lax.conf-inc`. [ibm.conf](https://raw.githubusercontent.com/OCamlPro/gnucobol/gcos4gnucobol-3.x/config/ibm.conf). `ibm-strict.conf` (copyright 2001–2023) sets:

| Setting | Value |
| --- | --- |
| `binary-size` | `2-4-8` |
| `binary-truncate` | `no` |
| `binary-byteorder` | `big-endian` |
| `arithmetic-osvs` | `yes` |
| `move-ibm` | `yes` |
| `perform-osvs` | `yes` |
| `hostsign` | `yes` (comment: "Allow Hex 'F' for NUMERIC test of signed PACKED DECIMAL field") |
| `defaultbyte` | `0` |
| `pretty-display` | `no` |
| `numeric-literal-length` | `31` (comment: "for ARITH(EXTENDED), otherwise 18") |
| `complex-odo` | `yes` |
| `odoslide` | `yes` |
| `larger-redefines` | `error` |
| `ebcdic-symbolic-characters` | `no` |
| `format` | `cobol85` (comment: "CHECKME") |

Several entries are marked "# not verified yet". — [ibm-strict.conf](https://raw.githubusercontent.com/OCamlPro/gnucobol/gcos4gnucobol-3.x/config/ibm-strict.conf). This was fetched from the 3.x development branch; the 3.2.0 release file may differ slightly.

**cobc 3.2.0 flag definitions:**
- `-fbinary-truncate`: "numeric truncation according to ANSI".
- `-fno-trunc`: "allow numeric field overflow, non-ANSI behaviour".
- `-farithmetic-osvs`: "limit precision in intermediate results to precision of final result (less accurate)".
- `-fsign=`: "define display sign representation, default: machine native".
- `-fhostsign`: allow hex `F` for NUMERIC test of signed packed decimal.
- `-fmove-ibm`: "MOVE operates as on IBM (left to right, byte by byte)".
- `-fbinary-size` (2-4-8, 1-2-4-8, 1--8) and `-fbinary-byteorder` (native, big-endian).
- `-fdefault-colseq=` (default NATIVE).
- `-d/--debug` = `-fstack-check -fec=EC-ALL`.
- `-std` dialects include `ibm-strict, ibm, mvs-strict, mvs`.
- — [cobc 3.2.0 man page](https://www.gsp.com/cgi-bin/man.cgi?topic=COBC)

**IBM TRUNC** (Enterprise COBOL 6.4):
- Default `TRUNC(STD)`: truncate to PICTURE digits.
- `TRUNC(OPT)`: the compiler assumes the data conforms to PICTURE. "unpredictable results could occur", and "It is not possible to predict the truncation without seeing the code sequence generated".
- `TRUNC(BIN)`: binary items are treated as native (like COMP-5), truncated only at halfword, fullword or doubleword.
- `TRUNC` has no effect on COMP-5.
- IBM's examples:
  - `PIC S99 BINARY`, `MOVE 123451`: STD gives 51; OPT and BIN give −7621.
  - `PIC 9(6) BINARY`, `MOVE 1234567891`: STD and OPT give 567891; BIN gives 1234567891.
- — [IBM TRUNC option, 6.4](https://www.ibm.com/docs/en/cobol-zos/6.4.0?topic=options-trunc)

**IBM ARITH:**
- `ARITH(COMPAT)` (default): at most 30 digits for fixed-point intermediates.
- `ARITH(EXTEND)`: at most 31 digits, and 128-bit floating-point intrinsic results.
- Intermediate results arise in multi-target ADD/SUBTRACT GIVING, in intrinsic functions, and in statements with ROUNDED.
- — [IBM 6.1 "Intermediate results and arithmetic precision"](https://www.ibm.com/support/knowledgecenter/SS6SG3_6.1.0/com.ibm.cobol61.ent.doc/PGandLR/concepts/cpinr02.html)
- Under ARITH(COMPAT), PICTURE allows at most 18 digits for packed, zoned and numeric-edited items. A newer ARITH(FULL) behaves like EXTEND except for the intermediate digits kept. — [IBM docs (SS7FZ2 1.2.0)](https://www.ibm.com/docs/en/SS7FZ2_1.2.0/pg/ui/up0012.html). The 30/31 figures come from the 6.1 page; the current 6.4 page returned no body text.

**GnuCOBOL intermediate precision and `arithmetic-osvs` history:**
- GnuCOBOL intermediates use a scale of 38 (GMP), "to keep as much precision as possible".
- `arithmetic-osvs` was added (Ron Norman, shipped in GnuCOBOL 2.2) because IBM truncates intermediate decimal places to those of the final result.
- Reported example: IBM MVS Enterprise COBOL V4.2 gives **100**, while GnuCOBOL default (and Micro Focus default) gives **188**. Micro Focus `ARITHMETIC=OSVS/VSC2` gives 100.
- Maintainers decided not to lower the 38-digit scale to IBM's 30/31.
- — [GnuCOBOL feature request #175](https://sourceforge.net/p/gnucobol/feature-requests/175/)

**Concrete reproducer (gitgalaxy #4287):**
- Program: `A PIC 9 VALUE 1`, `B PIC 9 VALUE 3`, `C PIC 999 VALUE 300`, `R PIC 999V99`, `COMPUTE R = A / B * C`.
- Results: GnuCOBOL 3.1.2 `-std=ibm` gives `099.00`; with `-fno-arithmetic-osvs` it gives `099.99`.
- IBM's documented rule (quotient keeps max(d1−d2, dmax) decimals, dmax = 2 from R) predicts 99.00, matching `-std=ibm`. This is the author's derivation, not an IBM run.
- The issue notes "the 30-digit cap of ARITH(COMPAT) is still not modelled by GnuCOBOL".
- Business impact on IBM's DBB sample EPSMPMT (mortgage payment): 599550.79 with the aligns vs 599550.51 without.
- — [gitgalaxy issue #4287](https://github.com/squid-protocol/gitgalaxy/issues/4287); [PR #4654](https://github.com/squid-protocol/gitgalaxy/pull/4654)

**IBM's own version-to-version ROUNDED difference:** V5/V6 vs earlier compilers can differ on valid data: "If the last operation in a COMPUTE with ROUNDED is addition or subtraction" and an operand's decimal precision differs from the intermediate's, the operand may be rounded before the operation when right-shifted. Separately, invalid data gives results that can vary with OPT/ARCH, and IBM suggests `INVDATA` / NUMCHECK for migration. — [IBM "Changes at run time with Enterprise COBOL V5 and V6" (6.3)](https://www.ibm.com/docs/SS6SG3_6.3.0/migrate/igymrun.html)

**ROUNDED default mode:** a 2010 GnuCOBOL mailing-list post understood ROUNDED (no MODE) as NEAREST-AWAY-FROM-ZERO, in a thread about a worked example differing between OpenCOBOL and a mainframe. It is anecdotal. — [gnucobol-users 2010-02](https://lists.gnu.org/archive/html/gnucobol-users/2010-02/msg00015.html)

**Fixed clock:**
- GnuCOBOL 3.2 `COB_CURRENT_DATE` / `current_date` "specify an alternate Date/Time to be returned to ACCEPT statement; this is used for testing purposes ... partial setting is allowed".
- Type: "numeric string in format YYYYDDMMHHMISS or date string or seconds since the epoch as @SSSSSSSS".
- Examples: `"2026/03/16 16:40:52"` and `current_date YYYYMMDDHHMMSS+01:00`.
- Note: the comment says YYYYDDMM while the example is YYYYMMDD. This looks like a doc typo; test it.
- — [GnuCOBOL 3.2 runtime.cfg](https://sources.debian.org/src/gnucobol3/3.2-4/config/runtime.cfg)

**Oracle-validity caveat:** GnuCOBOL passes 98.3% of NIST COBOL85, with some subsets untested. — [SEDCoT arXiv 2607.04092](https://arxiv.org/html/2607.04092)

### Inferences (which differences could create false findings)
1. **Binary (COMP/COMP-4/BINARY) overflow.** `-std=ibm` sets `binary-truncate: no`, which approximates TRUNC(BIN)/TRUNC(OPT). IBM's default is TRUNC(STD) (truncate to PICTURE). A COMP field exceeding its PICTURE would wrap or keep high digits under the plan's run but be truncated on an IBM shop using the default. Fix: add `-fbinary-truncate` to emulate TRUNC(STD), or record the assumed TRUNC per finding. TRUNC(OPT) is by IBM's own statement unpredictable, so no emulator can match it. Avoid findings that depend on out-of-PICTURE binary values.
2. **Intermediate truncation (`arithmetic-osvs`).** It is on under `-std=ibm` and matches IBM's documented decimal-place rule in the reproducer. Keep it. Do **not** pass `-fno-arithmetic-osvs`. Results such as A/B*C differ in the second decimal (99.00 vs 99.99), so any D5 or threshold finding on a COMPUTE with division before multiplication is flag-sensitive.
3. **Intermediate digit cap.** IBM caps at 30 (COMPAT) or 31 (EXTEND); GnuCOBOL keeps up to 38. Divergence appears only for very large or very precise intermediates, which is rare in card and KYC logic but possible with interest-rate exponentiation.
4. **ARITH default mismatch.** `ibm-strict.conf` assumes ARITH(EXTEND) literal length (31) while IBM defaults to COMPAT (18). Programs with literals or PICTUREs over 18 digits compile under GnuCOBOL but would not under IBM defaults. This is low risk for CardDemo.
5. **ROUNDED with +/− as the last operation.** IBM V5+ itself changed behaviour. GnuCOBOL's choice was not verified, so treat off-by-one-cent ROUNDED findings as tier-2 at best unless the rounding position is unambiguous.
6. **Sign and encoding.** `-fsign` defaults to machine native (ASCII overpunch). This matters only when records are read or written byte-wise, for example fixture files prepared as EBCDIC or with mainframe sign nibbles. `hostsign: yes` accepts `F` packed signs in NUMERIC tests, mirroring IBM's tolerant handling. The collating sequence defaults to NATIVE (ASCII), so **string comparisons and SORT order on mixed letters and digits differ from EBCDIC**. That can flip `IF X > Y` on alphanumeric codes; consider `-fdefault-colseq=EBCDIC` when a finding depends on alphanumeric ordering.
7. **Invalid data.** IBM's own results vary with OPT/ARCH/NUMPROC on invalid data, so a finding that needs invalid numeric input as its witness is not portable. Require valid-data witnesses.
8. **Clock.** Set `COB_CURRENT_DATE` explicitly in full `YYYYMMDDHHMMSS` form and assert the ACCEPT result once in a smoke test, because of the doc typo.

Suggested flag baseline to approximate a default IBM Enterprise COBOL shop: `-std=ibm` (keeps arithmetic-osvs, 2-4-8 big-endian binary, move-ibm, hostsign) plus `-fbinary-truncate` (TRUNC(STD)). Optionally add `-fdefault-colseq=EBCDIC` for collation-sensitive checks. This is an inference from the config and IBM docs above and was not run.

### Gaps
- Not verified from a primary IBM page in this pass: the ROUNDED default MODE in Enterprise COBOL 6.x, and the NUMPROC(NOPFD/PFD) default and its interaction with GnuCOBOL. The IBM 6.4 Language Reference pages returned no body text.
- Not verified: whether GnuCOBOL 3.2 implements IBM's V5+ "ROUNDED with last +/−" pre-rounding.
- Not verified: whether `COB_CURRENT_DATE` also governs `FUNCTION CURRENT-DATE` in 3.2 (runtime.cfg only says "ACCEPT").
- Not read: the GnuCOBOL 3.2 NEWS/ChangeLog entries on arithmetic changes since 3.1.2. The gitgalaxy reproducer was run on 3.1.2.
- Not checked: `mvs.conf` vs `ibm.conf` differences, `-fsign=EBCDIC` details, and COMP-1/COMP-2 (hex vs IEEE float). IBM uses hexadecimal floating point by default; GnuCOBOL uses IEEE. This is a known difference from background knowledge, not cited here. It matters only if programs use COMP-1/COMP-2.
- gitgalaxy issue #4702 ("oracle policy: IBM is the reference, GnuCOBOL the instrument — audit register entries + z/OS calibration oracle") likely lists more discrepancies, but it was not fetched. — [gitgalaxy #4702](https://github.com/squid-protocol/gitgalaxy/issues/4702)

## 5. Other open-source COBOL corpora

### Takeaway
Few realistic, licensed banking batch corpora exist beyond CardDemo and CBSA. Usable additions:
- IBM DBB sample apps, such as the EPSMPMT mortgage-payment programs.
- X-COBOL (84 GitHub repos, about 1,255 files, on Zenodo).
- NIST CCVS85 (150 programs, a conformance suite rather than business code).
- OpenCBS (real defect patterns).
- Project CodeNet COBOL (322 tiny competitive-programming programs, not realistic).

### Cited Findings
- X-COBOL (2023): 84 COBOL repositories mined from GitHub (from 1,020 candidates; repos with fewer than 1 star dropped), with development metadata and about 1,255 COBOL files. Zenodo DOI 10.5281/zenodo.7968845. — [arXiv 2306.04892](https://arxiv.org/abs/2306.04892v1)
- OpenCBS (2022): COBOL defects benchmark reconstructed from forum posts. — [arXiv 2206.06260](https://arxiv.org/pdf/2206.06260)
- Open Mainframe Project `cobol-code-dataset` is described as production-use COBOL for LLM training. It is tiny (about 1 KB listed) with an "other" license. — [ecosyste.ms entry](https://awesome.ecosyste.ms/projects/github.com%2Fopenmainframeproject%2Fcobol-code-dataset)
- COBOL-Coder (2026) mined 40,829 unique COBOL files via the GitHub Search API. No public release was found. — [arXiv 2604.03986](https://arxiv.org/pdf/2604.03986)
- IBM Project CodeNet COBOL: 322 accepted programs (319 compile under GnuCOBOL), median 32 LOC. — [SEDCoT](https://arxiv.org/html/2607.04092)
- NIST CCVS85 (150 programs) and IBM DBB sample EPSMPMT (mortgage payment) were used as test material by gitgalaxy. — [gitgalaxy #4378](https://github.com/squid-protocol/gitgalaxy/issues/4378); [gitgalaxy #4287](https://github.com/squid-protocol/gitgalaxy/issues/4287)

### Inferences
- For the drift benchmark, IBM DBB samples (finance calculations, batch) and X-COBOL repos with banking themes are the most promising additional seeds. Licenses must be checked per repo.
- OpenCBS is best used to calibrate mutation-operator realism, not as seed programs.
- CodeNet is too small and too far from the domain.

### Gaps
- Not inspected: the X-COBOL Zenodo contents and licenses, the IBM DBB sample licenses, IBM GenApp (CICS insurance sample), and the Open Mainframe Project COBOL Programming Course labs.
- No other public banking-regulation-oriented COBOL corpus was found.
