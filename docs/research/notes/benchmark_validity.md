# Benchmark validity when one model family builds both the benchmark and the detector

Scope: the plan's recall benchmark (seeded operator mutants plus real regulation-change pairs, equivalent-mutant filtering by differential execution, dev/test seeds, frozen detector, pre-registered gates), judged against 2014-2026 evidence. Research date 2026-12-08.

## 1. Are mutants valid proxies for real faults, and how should the mutant set be built?

### Takeaway
Classic operator mutants are a partial but real proxy. About 73% of real Java faults couple to standard mutants. The correlation with real-fault detection weakens a lot once test-suite size is controlled, and redundant or equivalent mutants inflate scores unless removed. LLM-generated mutants couple to real bugs about 1.3-2x more often than rule-based ones, but they are more often equivalent, duplicate or non-compiling, and in a Claude-only setup they bring self-bias back. Seeded, rule-based operators are the right core for this plan. They need subsumption and duplicate pruning, a reported equivalence rate, and a separate real-fault set, because mutants alone cannot establish "real-world" recall.

### Cited Findings
- Just et al. (FSE 2014, 357 real Defects4J faults, 5 Java programs, about 230,000 mutants): a coupling effect exists for 73% of real faults with commonly used operators. About 10% of real faults would need new or stronger operators, and about 17% are not coupled to any mutant. — [Just et al. 2014 PDF](https://people.cs.umass.edu/%7Erjust/publ/mutants_real_faults_fse_2014.pdf); [abstract](https://homes.cs.washington.edu/~mernst/pubs/mutation-effectiveness-fse2014-abstract.html)
- Breakdown of the 357 faults: 262 coupled, 25 needing stronger operators, 7 needing new operators, 63 not coupled. — as summarized in [arXiv 2104.02517](https://arxiv.org/pdf/2104.02517)
- Papadakis, Shin, Yoo, Bae (ICSE 2018, CoreBench C and Defects4J Java): once test-suite size is controlled, all correlations between mutation score and real-fault detection are weak. Choosing suites by higher mutation score still significantly improves fault detection over random suites of the same size. — [IEEE 8453121](https://ieeexplore.ieee.org/document/8453121); [core.ac.uk PDF](https://core.ac.uk/download/154760839.pdf)
- Petrović, Ivanković, Fraser, Just (ICSE 2021, Google, about 15M mutants): an analysis of past fixes of high-priority faults gives evidence that mutants are coupled with real faults ("had mutation testing been used for the changes introducing the faults, it would have reported a live mutant"). The search excerpts gave no exact percentage. — [arXiv 2103.07189](https://www.arxiv.org/pdf/2103.07189)
- Chekam, Papadakis, Le Traon, Harman (ICSE 2017): the "clean program assumption" (coverage is the same on faulty and fixed versions) does not hold; the differences are statistically significant. Strong mutation had the highest fault revelation of the four criteria. Fault revelation rises significantly only at high coverage levels. — [Chekam ICSE17 PDF](https://discovery.ucl.ac.uk/10058915/7/Chekam_ICSE17.pdf)
- Papadakis, Henard, Harman (ISSTA 2016): fewer than 5% of mutants are subsuming; about 95% are subsumed by another mutant. Subsumed (redundant) mutants "artificially inflate" apparent fault-detection ability. 68% of the recent ISSTA/FSE/ICSE papers they surveyed were exposed to this threat. They recommend removing subsumed mutants before experiments. — [ISSTA16 PDF](https://discovery-pp.ucl.ac.uk/1508136/1/ISSTA16.pdf); [ORBilu](https://orbilu.uni.lu/handle/10993/28927)
- Trivial Compiler Equivalence (Papadakis, Jia, Harman, Le Traon, ICSE 2015): comparing compiled binaries removed more than 7% of all mutants as equivalent and 21% as duplicates, on large real C programs. TCE found about 30% of all equivalent mutants. A journal extension reports about one third in C and about half in Java. — [ICSE15 PDF](https://orbilu.uni.lu/bitstream/10993/20289/1/ICSE15.pdf); [extension](https://orbilu.uni.lu/bitstream/10993/31623/1/07882714.pdf)
- Extended operator sets matter. "Assessing and Improving the Mutation Testing Practice of PIT" (Laurent et al.) reports that the extended mutants encode faults that PIT's default operators miss in 11%-62% of Java classes, and are 23%, 12% and 7% more effective than the mutants of PIT, Major and muJava. Kintis et al. (EMSE 2017) found that PIT's research version finds 6% more Defects4J faults than the other tools combined. — [arXiv 1601.02351](https://arxiv.org/pdf/1601.02351); search summary of Kintis et al. via [UCD repository](https://researchrepository.ucd.ie/rest/bitstreams/22815/retrieve)
- Sample size: Gopinath et al. (ISSRE 2015) use Tchebysheff's inequality to show that a constant random sample of mutants (about 1,000) estimates the full mutation score with good accuracy, whatever the program size. Note that this concerns estimating a score, not per-class detector recall. — [ISSRE15 PDF](https://www.cefns.nau.edu/~adg326/issre15.pdf)
- LLM mutants versus rule-based ones (Wang, Chen, Deng, Lin, Harman, Papadakis, Zhang, TOSEM 2025; 851 real Java bugs from Defects4J 2.0 plus 246 ConDefects bugs from after the cutoff; more than 701,400 mutants):

  | Metric | PIT | Major | Best LLM approach |
  |---|---|---|---|
  | Real-bug coupling | 23.5% | 38.9% | 52.0% (LLMorpheus, DeepSeek-V3) |
  | Real-bug detection | 40.1% | 66.9% | 91.1% (LLMut, DeepSeek) |
  | Mean Ochiai similarity to real bugs | 23.0% | 35.5% | 59.8% |

  The costs: compilability 99.9% (rule-based) against 67.2% (LLM), duplicates 0% against 9.4%, equivalent mutants 1.1% against 4.7%, with LLM approaches ranging 3.1%-10.6%. The paper's text and tables disagree slightly; for example, its RQ1 text gives PIT coupling as 17.9% and Major as 42.7%. — [arXiv 2406.09843v5](https://arxiv.org/html/2406.09843v5)
- LLMorpheus (TSE 2025): of the surviving mutants from one model, about 80% reflected behavioural differences and 20% were equivalent. — as summarized in search results citing [arXiv 2406.09843](https://arxiv.org/html/2406.09843v4)
- Meta ACH (Foster et al., FSE 2025 companion): LLM-generated mutants that simulate privacy faults guide test generation. 10,795 Android Kotlin classes produced 9,095 mutants and 571 privacy-hardening tests; a different paper version reports 4,660 candidate mutants. The mutants were not validated against real-fault coupling. — [arXiv 2501.12862](https://arxiv.org/html/2501.12862v1)

### Inferences
- Applied to six regulatory drift classes, standard operators map naturally onto D1 (stale threshold: constant replacement), D5 (boundary: relational operator replacement, ROR) and D2 (missing check: statement or conditional deletion). D3 (contradiction), D4 (stale reference data) and D6 (dead compliance code) are not standard operators. The plan needs custom, domain-specific operators for them, and these have no published coupling evidence. Per-class recall for D3, D4 and D6 is therefore the least externally valid number.
- Even in the best case, about 17-27% of real faults do not couple to simple mutants (Just 2014). A detector tuned to operator mutants can reach 0.80 "recall" while missing the uncoupled real-world shape: multi-site changes, changes inside copybooks, and a rule that is re-implemented differently. Higher-order (multi-location) mutants and real regulation-change pairs are the main defence against this.
- Differential execution on "targeted inputs" is test-based equivalence. It labels "not observable under these inputs" as equivalent, so some mutants that are behaviourally real but weakly tested get dropped. That biases the remaining set toward easy-to-observe drift. A TCE-style check on compiled `cobc` output would also flag duplicates and true equivalents cheaply. Report both counts per class, as the plan already intends.
- Report the subsumption-reduced set alongside the raw set (ISSTA 2016). Otherwise D1/D5 constant and ROR clusters at one site will inflate recall. Concretely: one mutant per site and class, or deduplication by differential-output signature on the targeted inputs.
- Do not let Claude generate the mutants, as the plan already decides. The LLM-mutant realism gains come with an equivalence rate 3-10x higher, and in a Claude-only loop they reintroduce self-bias (section 2). If more realism is wanted, take LLM mutants from a different family (for example DeepSeek or GPT) and keep them as a separate, labelled stratum.

### Gaps
- No coupling or validity study of mutants for COBOL, or for regulatory/business-rule faults specifically. All the coupling evidence is from Java and C.
- Not retrieved: Offutt & Pan's constraint-based equivalent-mutant detection, and the higher-order mutant literature (Jia & Harman's "subtle" HOMs). I found no figures on them to cite.
- No published operator-mix recommendation for per-class detector recall (as opposed to test adequacy) was found.

## 2. Contamination and self-evaluation bias when the same model builds and solves the benchmark

### Takeaway
There is direct evidence that LLMs favour their own outputs, both as judges and as benchmark generators. Self-recognition is the mechanism, and it rises to over 90% after light fine-tuning. The plan's design choices cut the main channels: a seeded script places mutants instead of Claude choosing them, everything is committed before the detector exists, and detection runs offline. One channel remains. Claude wrote the seed programs, the operators and the detector, so it shares a "style prior" with the benchmark. Mitigations: third-party seed code (CardDemo/CBSA rather than Claude-written programs), a benchmark stratum from a different model family, and blinding the detector to anything that names the operator.

### Cited Findings
- Panickssery, Bowman, Feng (NeurIPS 2024 oral): GPT-3.5 Turbo, GPT-4 and Llama 2 disproportionately favour their own summaries over those of other LLMs and humans, while human annotators rate them equal. All three identify their own outputs at over 50% accuracy without fine-tuning; GPT-3.5 and Llama 2 exceed 90% after fine-tuning on 500 examples. Self-preference strength correlates linearly with self-recognition. — [arXiv 2404.13076](https://arxiv.org/abs/2404.13076v1); [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2024/file/7f1f0218e45f5414c79c0679633e47bc-Paper-Conference.pdf)
- "Do LLM Evaluators Prefer Themselves for a Reason?" (2025): much self-preference matches objectively better outputs. Harmful self-preference persists where the model is wrong as a generator. Long chain-of-thought before the verdict reduces it. — [arXiv 2504.03846](https://arxiv.org/html/2504.03846v3)
- Xu, Agrawal, Zouhar, Freitag, Deutsch, "When LLMs Benchmark Themselves" (arXiv 2509.26600; EMNLP 2026): LLM-generated benchmarks systematically favour the generating model. The bias comes from both the generated test data (LLM-as-testset) and the LLM-as-evaluator method, and combining them amplifies it. It is strongest for frontier models and depends on the model's generation ability in the source language. Low diversity of the generated sources contributes, and raising diversity reduces part of the bias. The abstract gives no effect sizes, and the evidence is machine translation only. — [arXiv 2509.26600](https://arxiv.org/abs/2509.26600v1); [ACL Anthology](https://aclanthology.org/2026.emnlp-main.629)
- SILENCER (arXiv 2505.20738): estimates each generator's self-bias from its agreement with an ensembled benchmark and down-weights biased generators. The authors report improved agreement with human-annotated benchmarks. — [ar5iv 2505.20738](https://ar5iv.labs.arxiv.org/html/2505.20738)
- Contamination: HumanEval, MBPP, GSM8K and MATH are reported as contaminated. Codeforces and Project Euler pass rates track GitHub popularity and release date, which is evidence of contamination. Canary strings (as in BIG-bench) only work if trainers filter on them and are easily removed. — [contamination detection survey, arXiv 2404.00699](https://arxiv.org/pdf/2404.00699); [Data Contamination Through the Lens of Time, arXiv 2310.10628](https://arxiv.org/pdf/2310.10628); [How Can I Publish My LLM Benchmark, arXiv 2505.18102](https://arxiv.org/html/2505.18102v6)
- Mitigation by post-cutoff data: the TOSEM 2025 LLM-mutation study added 246 ConDefects bugs from March-June 2024 specifically "to limit data leakage". — [arXiv 2406.09843v5](https://arxiv.org/html/2406.09843v5)
- Leakage in ML-based science: at least 294 papers across 17 fields were affected; there is an eight-type leakage taxonomy. "Model info sheets" (21 questions) are proposed to justify freedom from leakage. In one reanalysis, fixing leakage removed the advantage of complex models over logistic regression. — [Kapoor & Narayanan, Patterns 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856); [project page](https://reproducible.cs.princeton.edu/)

### Inferences
- For this plan, the self-bias channels, from strongest to weakest:
  1. Claude-written seed programs. The detector "recognizes" idioms it would itself write, and planted constants stand out against Claude's own conventions.
  2. Custom operators for D3, D4 and D6 that Claude designed. The detector may encode the same mental model of what "contradiction" looks like.
  3. Leakage of operator vocabulary into the detector's prompts or tools, such as class names that mirror operator names.
  4. Pretraining contamination of CardDemo, a public GitHub repo from 2022 or later, which is likely in Claude's training data. That inflates knowledge of the original code, which makes deviations easier to spot. It is a bias in the detector's favour.
- The previous project's failure ("LLM-judged plausibility benchmark, wrong labels after the official run") is the LLM-as-evaluator channel that Xu et al. identify. Replacing judgment with execution-verified mutants removes it. The real regulation-change pairs, though, still need a ground-truth label of "what the new rule requires". If Claude writes that label, the channel reopens. The label should be pinned to clause text and a GnuCOBOL execution oracle, not to Claude's reading.
- Concrete mitigations:
  - (a) Build seeds only from third-party code (CardDemo/CBSA) plus mechanically inserted rule sites, never Claude-authored COBOL. If Claude must write seed programs, keep a separate stratum and report recall per stratum.
  - (b) Hash-commit and timestamp the mutation script, seeds and mutant list before the detector code exists, as planned. Also record the detector's git SHA at freeze.
  - (c) Strip mutation comments and normalize formatting after mutation, so that sequence-area columns 1-6 and 73-80, whitespace and case conventions do not reveal the edited line. An offline session with only MCP tools does not prevent this textual leak.
  - (d) Add a held-out stratum built by a different family, for example GPT or DeepSeek mutants on the same seeds, labelled and scored separately. A large recall gap between Claude-built and other-built strata is a direct measure of self-bias.
  - (e) Add a canary GUID to benchmark files so that future training contamination can be detected, accepting that canaries are a weak control.

### Gaps
- I found no study measuring self-bias specifically for code fault-injection benchmarks, where one LLM writes both the bugs and the bug-finder. The evidence comes from summarization and machine translation, so the size of the effect for code is unknown.
- No quantitative effect size for the "LLM-as-testset" bias was available from the abstract of Xu et al.

## 3. Pre-registration, blinding, gate thresholds and confidence intervals for small per-class counts

### Takeaway
SE has a working registered-report model: MSR since 2020, plus ESEM, ICSME and the EMSE journal. Stage 1 is a protocol review with in-principle acceptance; at Stage 2, reviewers check adherence and accept negative results. The plan's freeze-then-test structure matches it. The numeric gates are the weak point. With n=15 per class, a point-estimate gate of ≥0.60 passes a detector whose true recall is 0.50 about 30% of the time. The exact 95% interval around 9/15 spans 0.32-0.84. Use either larger per-class n (≥30-40) or a lower-confidence-bound gate.

### Cited Findings
- Registered reports came to SE at MSR 2020. ESEM and ICSME followed, with EMSE running Stage 2. The goals are to prevent HARKing and to give early feedback on study design. Stage 1 in-principle acceptance is followed by Stage 2 review of adherence to the protocol and justification of deviations; negative results are acceptable. — [EMSE registered reports](https://emsejournal.github.io/registered_reports); [MSR 2023 RR track](https://conf.researchr.org/track/msr-2023/msr-2023-registered-reports); [ESEM 2024 RR track](https://conf.researchr.org/track/esem-2024/esem-2024-registered-reports); [Ernst & Baldassarre editorial, arXiv 2302.03649](https://arxiv.org/abs/2302.03649v1)
- Model info sheets for leakage are a reproducibility-checklist analogue for ML-based science. — [Kapoor & Narayanan](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856)
- Computed here: exact Clopper-Pearson intervals from beta quantiles and Wilson score intervals, two-sided 95%, using scipy. The method is standard; the numbers below are my own computation, not taken from a source.

  | k/n | Clopper-Pearson 95% | Wilson 95% |
  |---|---|---|
  | 9/15 (0.60) | 0.323-0.837 | 0.357-0.802 |
  | 12/15 (0.80) | 0.519-0.957 | 0.548-0.930 |
  | 15/15 | 0.782-1 | |
  | 18/30 (0.60) | 0.406-0.773 | |
  | 24/30 (0.80) | 0.614-0.923 | |
  | 72/90 (0.80) | 0.702-0.877 | |
  | 80/100 | 0.708-0.873 | |
  | 160/200 | 0.738-0.853 | |

- Computed here: probability that a point-estimate gate "recall ≥ 0.60" passes, given the true recall p:

  | n | Pass at p=0.80 | Pass at p=0.70 | Pass at p=0.50 | Pass at p=0.40 |
  |---|---|---|---|---|
  | 15 | 0.982 | 0.869 | 0.304 | 0.095 |
  | 20 | 0.99 | 0.887 | 0.252 | 0.057 |
  | 30 | 0.997 | 0.916 | 0.181 | 0.021 |
  | 40 | 0.999 | 0.937 | 0.134 | 0.008 |
  | 60 | 1.0 | 0.964 | 0.078 | 0.001 |

- Computed here: hits needed for a one-sided 95% Clopper-Pearson lower bound ≥ 0.60: 13/15 (0.867), 17/20 (0.85), 23/30 (0.767), 37/50 (0.74).
- Computed here: "zero findings on benign edits" with 0 false positives in n benign edits bounds the false-positive rate (one-sided 95% upper) at 0.139 for n=20, 0.058 for n=50, 0.030 for n=100, and 0.010 for n=300. This matches the rule of three, 3/n.

### Inferences
- The per-class gate as written (≥ 0.60 point estimate, n ≥ 15) has about a 30% false-pass rate against a detector at 0.50 recall. That is weak evidence for a per-class claim. Two options:
  - (a) Raise the per-class n to ≥ 30-40. At n=40, a 0.50 detector passes 13% of the time.
  - (b) Keep n=15 but state the gate as a lower bound. For example, "one-sided 95% CP lower bound ≥ 0.40" needs about 10/15. A lower bound ≥ 0.60 needs 13/15 and is very strict.
  Either way, pre-register which interval method is used (Clopper-Pearson is conservative, Wilson is less so) and report intervals, not only point estimates.
- Overall recall at 0.80 with n≈90-100 has a CI of about ±0.08. A "≥ 0.80" point gate passes about half the time for a detector whose true recall is exactly 0.80. Decide in advance whether the gate is a point estimate or a bound.
- The benign-edit gate ("zero findings") is meaningful only with enough benign edits. 20 benign MO-0 edits support at most "FP rate < 14%". At least 100 are needed to claim < 3%. Pre-register the benign count and the diversity of benign operators: renames, reformatting, comment edits, and semantics-preserving restructuring.
- The paired comparison (sweep alone against sweep+Claude on the same mutants) should use McNemar's exact test on discordant pairs, which is standard for paired binary outcomes. Its power depends only on the number of discordant pairs, so pre-register a minimum effect, for example at least 10 discordant pairs favouring sweep+Claude.
- The rule "Dev seed, at most 3 recorded changes, then freeze" is a good practice that matches registered-report Stage 1 and 2. Additions: publish (commit) the analysis script and gates with a hash before generating test-seed mutants, and record every deviation in the style of Stage 2.
- Blinding: whoever (or whichever session) does error analysis on dev should not see test-seed mutants. The test seed should be generated only after the freeze commit. Since the script is deterministic, committing the seed value early is acceptable only if no session can run the script before the freeze. A safer approach is to derive the test seed from a value that does not exist until after the freeze, such as the hash of the freeze commit or a future public randomness beacon.

### Gaps
- I found no SE-specific guidance on gate thresholds for per-class detector recall. Thresholds of 0.60 and 0.80 are conventions, not evidence-based.
- No retrieved source on McNemar power for this design. The recommendation above rests on standard statistics, not a cited SE paper.

## 4. External benchmarks for code-versus-regulation or code-versus-specification compliance

### Takeaway
A small, very recent set of code-level regulatory-compliance benchmarks exists. All of it is privacy law (GDPR and similar) on Android or Java, not banking or COBOL. These benchmarks are useful only as an external sanity check that the method transfers, and LLMs score very poorly on them. The closest domain analogue for rule-logic bugs is the tax-software metamorphic-testing work. There is no public COBOL regulatory-drift benchmark.

### Cited Findings
- GDPR-Bench-Android (arXiv 2511.00619, Nov 2025): 1,951 manually annotated violation instances from 15 open-source repositories, covering 23 GDPR articles at file, module and line level. It includes a Formal-AST rule-based baseline and evaluates eight LLMs. On the multi-label task, the best Macro-F1 is 5.75% (Claude Sonnet 4.5) and the best Macro-Precision is 7.10% (RAG). — [arXiv 2511.00619](https://arxiv.org/html/2511.00619v1)
- CompliBench (arXiv 2511.00624, Nov 2025): links Android code to articles of LGPD, PDPA and PIPEDA, with commit, file and line anchors. — [arXiv 2511.00624](https://arxiv.org/html/2511.00624v1)
- PrivacyPR: 4,131 real pull requests used to evaluate AI agents' detection of GDPR and privacy defects, by reintroducing each historical defect. Found only through a secondary news summary and not verified. — [CASRAI summary](https://casrai.org/news/privacypr-benchmark-privacy-aware-code-review-agents-2026)
- GDPR consent-violation reasoning (arXiv 2512.22789) is another automated-reasoning compliance work. — [arXiv 2512.22789](https://arxiv.org/pdf/2512.22789)

### Inferences
- Running the detector's method (not its COBOL tools) on GDPR-Bench-Android would be a weak external-validity check, since the language, regulation type and fault type all differ. The better use of these benchmarks is methodological: they use real, manually annotated violations with line anchors, the design the plan's real-change pairs should copy.
- The very low LLM scores on real compliance violations (single-digit Macro-F1) contrast sharply with what planted-mutant benchmarks usually yield. This supports the concern that mutant recall will overstate real-world performance.

### Gaps
- I did not search for requirements-to-code traceability benchmarks (such as CoEST datasets), so there are no citations for them here.
- Found no banking, KYC/AML or credit-card regulatory compliance benchmark at code level, and nothing for COBOL.

## 5. Real-fault alternatives: datasets of real regulatory or business-rule bugs

### Takeaway
Real business-rule faults are documented mainly in case studies, not curated Defects4J-style datasets. US tax-preparation software (OpenTaxSolver-based metamorphic testing) has documented real legal-rule bugs, including "missing eligibility conditions in updated versions". That is exactly the drift pattern. Large public-sector failures such as Michigan's MiDAS show the stakes, but they give no code-level ground truth. The plan's real regulation-change pairs (the RBI 2022 to 2025 directions) are its strongest validity component and should be expanded and reported separately.

### Cited Findings
- Tizpaz-Niari et al., "Metamorphic Testing and Debugging of Tax Preparation Software" (ICSE SEIS 2023, pp. 138-149): metamorphic relations derived with legal and tax experts from IRS Publication 596 (EITC), Schedule 8812 and Form 8863, applied to open-source tax software. They found bugs ranging from non-robust corner cases (returns near zero) to "missing eligibility conditions in updated software versions". — [arXiv 2205.04998](https://arxiv.org/abs/2205.04998v2); [CU record](https://vivo.colorado.edu/display/pubid_357318)
- Follow-ups: "Metamorphic Debugging for Accountable Software" (2024) extends the approach to a poverty-management system. An ICSE 2026 paper (Gogani-Khiabani, Trivedi, Saha, Tizpaz-Niari) argues that pairwise metamorphic testing misses systematic errors, such as a flat rate applied to all incomes, and uses an LLM agent to derive properties from legal text. Few-shot LLM generation of metamorphic specifications from tax law shows "potential and limitations". — [arXiv 2409.16140](https://arxiv.org/abs/2409.16140v2); [arXiv 2311.11979](https://arxiv.org/pdf/2311.11979)
- Michigan MiDAS: a state review found that 93% of auto-adjudicated unemployment fraud determinations from October 2013 to August 2015 were wrong. Of about 22,000 cases reviewed, 1,462 were upheld. Consultant reports point to problems converting data from a 30-year-old legacy mainframe system, which the agency has not confirmed. A class settlement was $20M. — [Michigan Public](https://www.michiganpublic.org/politics-government/2016-12-16/state-review-93-of-state-unemployment-fraud-findings-were-wrong); [GovTech](https://www.govtech.com/data/Michigan-Integrated-Data-Automated-System-Experiences-93-Percent-Error-Rate-During-Nearly-Two-Years-of-Operation.html); [Ford School explainer](https://stpp.fordschool.umich.edu/sites/stpp/files/2024-08/stpp-midas-explainer.pdf)

### Inferences
- The tax-software line of work gives a template for a non-mutant external test: (i) take the real version history of an open-source rules engine across a legal change (for example OpenTaxSolver across tax years); (ii) treat "old-year logic under new-year rules" as drift; (iii) use metamorphic relations or the official worked examples as the oracle. This is the same shape as the plan's regulation-change pairs, but the code is third-party. That removes the "Claude wrote the seed" channel.
- Candidate real-change sources the plan could add, all real rule changes with public numeric parameters that make D1/D5 ground truth objective: yearly tax-bracket or threshold updates in OpenTaxSolver or IRS-published worked examples, RBI/FEMA limit changes, and statutory interest-rate caps. These are inferences and were not checked against data.
- Report real-change recall as a separate headline next to mutant recall, never pooled. Its n will be small (likely below 30), so report exact intervals and treat it as an external-validity check, not a gate.

### Gaps
- Found no curated, Defects4J-style dataset of real regulatory or business-rule bugs with reproducible code, in COBOL or any other language.
- Not retrieved: Robodebt (Australia), the UK Post Office Horizon case and other benefit-system failures, and whether any has a code-level artefact. Horizon and Robodebt are well known, but I did not verify that any code-level material is public.
