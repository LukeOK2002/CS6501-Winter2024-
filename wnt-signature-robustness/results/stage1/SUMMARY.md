# Stage 1: positive control in TCGA-UCEC

Run 2026-12-18. Decisions follow `ANALYSIS_PLAN.md` section 6.1; numbers come from the TSV
files in this folder (`decision.tsv` is the pre-registered verdict).

## Verdict

| Signature | Genes found | AUC [95 % CI] | Holm p | Subtype-adjusted coef (Holm p) | Random-set empirical p | P1 | P2 | P3 | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Hallmark WNT/β-catenin | 42/42 | 0.917 [0.877–0.949] | 8.9e-31 | 0.068 (6.1e-44) | 0.001* | ✔ | ✔ | ✔ | **PASS** |
| Direct targets | 9/9 | 0.985 [0.975–0.992] | 8.1e-41 | 0.282 (6.5e-80) | 0.001* | ✔ | ✔ | ✔ | **PASS** |

\* 1/1001, the smallest value possible with 1,000 random sets: no random set reached the observed
AUC (largest random AUC: 0.80 Hallmark, 0.83 direct).

The direct-target control passed, so the positive control is informative, and the Hallmark result
stands as a PASS.

## Groups (from MC3 v0.2.8 + PanCanAtlas expression)

| Group | n | Rule |
|---|---|---|
| Exon 3 hotspot | 77 | missense/in-frame call overlapping codons 32–45, FILTER = PASS |
| Wild-type | 381 | in MC3, no non-silent CTNNB1 call |
| Excluded: hotspot only with non-PASS FILTER | 24 | mostly `wga` (DNA whole-genome amplified before sequencing) |
| Excluded: other CTNNB1 mutation only | 31 | e.g. E334K, R587Q: scattered positions; 30 of 31 in POLE or MSI (hypermutated) tumours |
| Excluded: no MC3 data | 14 | RNA but no exome calls |

All 106 hotspot calls are on ENST00000349496 and annotated `EXON 3/15`, so the position rule and
the exon annotation agree. Hotspot mutants are concentrated in CN-low tumours (51 of 77), as expected.

## Sensitivity and descriptive results (no pass/fail)

- **Within subtype:** Hallmark AUC 0.91 in CN-low (51 vs 78) and 0.91 in MSI (14 vs 119). Not explained by subtype.
- **Endometrioid only:** Hallmark AUC 0.91; direct 0.98.
- **Any FILTER** (101 hotspot): Hallmark 0.92; direct 0.99. Excluding `wga` calls did not change the answer.
- **Scoring method:** the direct-target AUC is about 0.98 with every method. The Hallmark AUC is
  0.92 with singscore but 0.82 with GSVA and 0.82 with mean z-score. All are above 0.70, but the
  Hallmark signal depends more on the method, because only a minority of its 42 genes move.
- **Genes that move most** (log2 fold change, hotspot − wild-type): DKK4 +9.1, NOTUM +6.3, NKD1 +4.4,
  SP5 +4.2, DKK1 +4.1, AXIN2 +2.7, WNT6 +2.6, LEF1 +2.3, RNF43 +1.8, ZNRF3 +1.6, TCF7 +1.4.
  Notch-pathway genes change little (all |log2FC| < 0.9); CTNNB1 itself (+0.14), AXIN1, DVL2
  and **MYC** (−0.11, not significant) barely change.
- **LGR5 goes the other way:** it is lower in hotspot tumours (log2FC −0.80, BH p = 0.001). It is the only
  direct target that does not rise, and it is one of the three genes whose citation gives only
  indirect evidence.
- **Leave-one-gene-out:** Hallmark AUC stays between 0.875 (without DKK4) and 0.925; direct
  between 0.980 and 0.985. No single gene carries the result.

## What this does and does not show

- In endometrial cancer, both signatures rise strongly in tumours with an activating CTNNB1 mutation,
  beyond what molecular subtype or random gene sets explain. So both scores do track genetically
  driven β-catenin activation in this tissue.
- The Hallmark signal is carried by a minority of its genes: canonical targets (NKD1, AXIN2, LEF1,
  TCF7) plus DKK1/DKK4/WNT6. Stage 3's pre-registered partition will show how much comes from the
  4 genes it shares with the direct-target list. Note that DKK1 and DKK4 sit in the "H-other" part of
  that partition, as fixed in the plan, even though they behave like targets here.
- Endometrium is not breast. Whether the score means the same thing in breast tumours, where CTNNB1 is
  rarely mutated, is the question for Stage 2.

## Pipeline issues found and fixed during the run
1. `config/direct_targets.tsv`: rows with an empty last column had lost their trailing tab. `NA` was
   added (format only; same genes and citations).
2. Called `rankData()` instead of singscore's `rankGenes()`.
3. A length mismatch in the decision code (`fcase`).
4. Empty subtype cells were read as text rather than missing, so 6 unlabelled tumours entered the
   adjusted model. Fixed, and logged in the plan's deviations table; verdicts unchanged.
