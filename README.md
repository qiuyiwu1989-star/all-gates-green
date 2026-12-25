# All Gates Green: data and gate code

Companion material for Yiwu Qiu, *All Gates Green: What Automated Checks Catch and Miss in an LLM Engine for Early-Stage Product Innovation* (2026), [arXiv:2612.40769](https://arxiv.org/abs/2612.40769).

The paper studies a 36-step LLM engine that turns a short brief into a product-innovation report. Automated checks, called gates, guard each step. Two finished reports had passed every blocking gate that ran and still contained 46 errors by the engine's own records.

![One wrong figure passes every gate](figures/figure4.svg)

## Try it

Python 3.9 or later, no packages, no network, no API key.

```bash
python3 demo.py
```

Runs five gates before and after repair on a small invented example.

```bash
python3 test_gates.py
```

Checks that each repaired gate fails on its fault and passes on clean input. Two tests record gaps that are still open.

```bash
python3 verify_paper.py
```

Recomputes the main numbers of Section 5 from `data/` and compares them with the text.

## Contents

| Path | What it is |
|---|---|
| `data/06_audit.csv` | All 59 flagged claims with the value that contradicts them, type, severity, origin and decision: 46 accepted, 13 not |
| `data/01` to `05`, `07` | Aggregate results behind the tables and figures: run logs, fault injection, script re-execution, novelty searches, repairs |
| `data/08`, `data/09` | Refused attempts to run a script (Section 5.5) and detection after the engine was repaired (Section 5.6) |
| `data/10` | The novelty step of R2 repeated once with the repaired search prompt (Section 5.6) |
| `gates/before.py`, `gates/after.py` | The five gates whose defects the paper describes, condensed from the engine |
| `example/toy_run.py` | The invented example used by the demo and the tests |
| `analysis/` | The scripts used for the paper, for reading. They need the engine and its run records and do not run from this repository |
| `figures/` | The four figures of the paper |

## What you can and cannot check

You can recompute the totals, inspect and dispute every audit decision, and see exactly why the defective gates passed. You cannot rerun the engine or repeat the fault injection on the original reports. The run records contain text from third-party web pages and patents that we may not redistribute, and the engine is not open source.

The audit was done by language models, not by a human panel (Sections 4.2 and 7). If you disagree with a decision in `06_audit.csv`, please open an issue and quote the row.

Reports and word lists are in Chinese. Audit claims are translated and shortened.

## Licence

Code: MIT (`LICENSE`). Contents of `data/` and `figures/`: CC BY 4.0.
