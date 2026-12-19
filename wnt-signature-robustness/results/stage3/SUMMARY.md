# Stage 3: robustness (descriptive, no pass/fail)

Run 2026-12-19. Follows `ANALYSIS_PLAN.md` section 6.3, plus the Stage 3 clarification in the
deviations log. That clarification was committed in `33e7468` **before any Stage 3 computation**.
None of these analyses changes a Stage 1 or Stage 2 verdict. They show how far each verdict can be trusted.
Numbers come from the TSV files in this folder.

## The four checks

| # | Check | Result in one line |
|---|---|---|
| 1 | Do the three scoring methods agree? | Yes. Spearman 0.76–0.98, and all 24 conclusions match singscore. |
| 2 | Does any single gene drive a result? | No. The largest AUC change from dropping one gene is 0.10, and no conclusion flips. |
| 3 | Would random gene sets show the breast differences? | **Often.** Hallmark is in the top 2–9 % of random sets. The direct-target "basal-low" result is ordinary for random sets. |
| 4 | Which part of the Hallmark set carries each result? | Breast basal-high: **H-other** (25 genes). The 4 target genes in the Hallmark set are **basal-low**, like the direct-target set. |

## 1. Method agreement
- Spearman correlation between methods, per cohort and signature: 0.76 (SCAN-B Hallmark,
  singscore vs z-mean) to 0.98 (UCEC direct, singscore vs z-mean).
- **UCEC:** P1 is met by all three methods for both signatures. AUCs: Hallmark 0.92 / 0.82 / 0.82;
  direct targets 0.98 / 0.98 / 0.98 (singscore / GSVA / z-mean).
- **Breast:** B1 has the same direction and significance with every method in every cohort:
  Hallmark basal-like higher, direct targets basal-like lower.

## 2. Leave-one-gene-out (singscore)

| Cohort | Hallmark AUC: all genes (range when one is dropped) | Direct AUC: all genes (range) |
|---|---|---|
| UCEC (P1) | 0.917 (0.875–0.925) | 0.985 (0.980–0.985) |
| TCGA-BRCA (B1) | 0.813 (0.774–0.842) | 0.325 (0.239–0.428) |
| METABRIC (B1) | 0.704 (0.661–0.744) | 0.340 (0.308–0.409) |
| SCAN-B (B1) | 0.794 (0.742–0.824) | 0.381 (0.310–0.479) |

- No single gene moves an AUC across 0.70 (P1) or across 0.5 (B1).
- The direct-target set is the most sensitive, as expected with only 9 genes. Dropping LGR5 makes it
  more basal-low; dropping RNF43 or SP5 makes it less so.
- In breast, dropping WNT6, SKP2 or DKK1 lowers the Hallmark AUC the most. These genes push the
  score up in basal-like tumours.
- The UCEC results are identical to Stage 1's own leave-one-out (largest difference 0).

## 3. Random gene-set null for B1 (singscore, 1,000 expression-matched sets)

| Cohort | Signature | Observed AUC | Random median | Middle 95 % of random AUCs | Empirical p |
|---|---|---|---|---|---|
| TCGA-BRCA | Hallmark | 0.81 | 0.45 | 0.10–0.82 | 0.032 |
| METABRIC | Hallmark | 0.70 | 0.45 | 0.16–0.77 | 0.090 |
| SCAN-B | Hallmark | 0.79 | 0.42 | 0.13–0.76 | 0.018 |
| TCGA-BRCA | Direct | 0.33 | 0.54 | 0.16–0.89 | 0.180 |
| METABRIC | Direct | 0.34 | 0.50 | 0.23–0.79 | 0.149 |
| SCAN-B | Direct | 0.38 | 0.51 | 0.18–0.80 | 0.238 |

**What this shows.**
- Basal-like and luminal tumours differ in thousands of genes. So even a random gene set of the
  same size often separates them strongly, in one direction or the other.
- **Hallmark:** its basal-high difference is larger than in 91–98 % of random sets. That is unusual,
  but not exceptional. In METABRIC, about 1 random set in 11 does as well.
- **Direct targets:** their basal-low difference is something 15–24 % of random 9-gene sets also show.
  The Stage 2 finding is real (significant, replicated), but it is **not specific to β-catenin target genes**.
- **Compare UCEC (Stage 1):** there, *no* random set matched either signature (empirical p = 0.001).
  The CTNNB1-mutant comparison is a specific pathway effect. The breast subtype comparison mostly is not.
- For orientation only (Stage 3 has no pass/fail): with Stage 1's P3 cut-off of 0.05, the Hallmark
  result would count as specific in TCGA-BRCA and SCAN-B but not in METABRIC. The direct-target result
  would count as specific in none.

## 4. Hallmark partition (singscore; AUC with 95 % bootstrap CI)

| Part | UCEC: hotspot vs WT | TCGA-BRCA: basal vs rest | METABRIC | SCAN-B |
|---|---|---|---|---|
| Hallmark, all 42 | 0.92 [0.88–0.95] | 0.81 [0.78–0.84] | 0.70 [0.66–0.74] | 0.79 [0.77–0.82] |
| H-target (AXIN2, LEF1, NKD1, TCF7) | 0.98 [0.97–0.99] | **0.33** [0.29–0.38] | **0.35** [0.31–0.40] | **0.45** [0.41–0.48] |
| H-Notch (13 genes) | 0.63 [0.56–0.69] | 0.60 [0.55–0.65] | 0.64 [0.60–0.68] | 0.63 [0.60–0.66] |
| H-other (25 genes) | 0.88 [0.83–0.93] | **0.89** [0.87–0.92] | **0.77** [0.73–0.80] | **0.83** [0.81–0.85] |
| Direct targets, all 9 | 0.98 [0.98–0.99] | 0.33 [0.28–0.38] | 0.34 [0.30–0.38] | 0.38 [0.35–0.41] |

- **In UCEC, every part rises with CTNNB1 hotspot mutation.** The 4 target genes rise most.
- **In breast, the parts split.**
  - The 4 β-catenin target genes inside the Hallmark set are *lower* in basal-like tumours, just like
    the separate direct-target set.
  - The basal-high Hallmark signal comes from H-other, helped a little by H-Notch.
- This directly supports the Stage 2 conclusion: the Hallmark basal-high pattern is **not** driven by
  canonical β-catenin target genes.
- **Caveat on the partition:** it was fixed by overlap with my 9-gene list, not by biology. H-other
  includes DKK1 and DKK4, which are known WNT-responsive genes. They were among the strongest
  responders in UCEC (Stage 1: DKK4 +9.1, DKK1 +4.1 log2 fold change). So "H-other" is not
  "unrelated to WNT". It means "not in my target list". It also holds cell-cycle and chromatin genes
  (e.g. SKP2, CCND2, HDAC2), which are plausible reasons for a basal-high score in highly
  proliferative basal-like tumours. That last point is a hypothesis; Stage 3 did not test it.

## What Stage 3 adds to Stages 1–2
1. **Stage 1 holds up completely.** Every method, every leave-one-out version and every part of the
   Hallmark set shows higher scores in CTNNB1-mutant endometrial tumours. Random sets never match it.
2. **Stage 2's replication is real, but its meaning is weak.** Both breast patterns are stable across
   methods and genes. But both are of a size that random genes often reach. The basal-low direct-target
   pattern in particular says more about basal vs luminal biology in general than about β-catenin.
3. **The Hallmark score means different things in different tissues.** In endometrium it follows
   β-catenin target genes. In breast it follows other genes in the set, and its target-gene part points
   the opposite way.
