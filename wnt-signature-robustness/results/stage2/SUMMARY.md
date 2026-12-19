# Stage 2: breast cancer subtype pattern and replication

Run 2026-12-19. Decisions follow `ANALYSIS_PLAN.md` section 6.2, plus the clarification logged on
2026-12-19 (R2 threshold τ ≥ 4/6; ε² = H/(n − 1)). That clarification was committed in `ab6e94c`
**before any Stage 2 data were downloaded**. Numbers come from the TSV files in this folder.

## Pre-registered verdict (singscore)

| Signature | Basal vs non-basal AUC: TCGA / METABRIC / SCAN-B | Subtype order (all 3 cohorts) | R1 + R2 in METABRIC, SCAN-B | Verdict |
|---|---|---|---|---|
| Hallmark WNT/β-catenin | **0.81** [0.78–0.84] / **0.70** [0.66–0.74] / **0.79** [0.77–0.82] | Basal > LumA > Her2 > LumB (identical, τ = 1) | ✔ ✔ | **REPLICATES** |
| Direct targets | **0.33** [0.28–0.38] / **0.34** [0.30–0.38] / **0.38** [0.35–0.41] | LumA highest, Basal lowest (τ = 1 and 0.67) | ✔ ✔ | **REPLICATES** |

All six B1 tests are significant after Holm correction (largest p = 1.5e-12).

**The two signatures replicate in opposite directions.** The Hallmark score is *highest* in
basal-like tumours; the direct-target score is *lowest* in basal-like tumours. This holds in every
cohort and with every scoring method (GSVA and mean z-score give the same verdicts and directions).
Across tumours the two scores correlate only weakly (Spearman ρ = 0.18 TCGA, 0.25 METABRIC, 0.30 SCAN-B).

**Pre-registered interpretation (plan 6.2):** "If the Hallmark subtype pattern replicates but the
direct-target pattern differs, the conclusion is that the Hallmark pattern is **not driven by
canonical β-catenin target genes**." That is the case here.

## Details

**Tumours in the pre-registered tests** (Basal / Her2 / LumA / LumB):
TCGA-BRCA 171 / 78 / 499 / 197 (n = 945); METABRIC 209 / 224 / 700 / 475 (n = 1,608);
SCAN-B 339 / 327 / 1,657 / 729 (n = 3,052, technical replicates removed).

**Size of the subtype effect (B2, ε²):** Hallmark 0.27 / 0.15 / 0.25; direct targets 0.08 / 0.05 / 0.06.
Subtype explains much more of the variation in the Hallmark score than in the direct-target score.

**How the R2 clarification affects the verdicts:**
- **Hallmark:** not affected, because τ = 1 in both replication cohorts.
- **Direct targets:** in SCAN-B, one pair is swapped (Her2 vs LumB), giving τ = 4/6 = 0.667. Under
  the clarified rule this passes. Under the literal "≥ 0.67" it would fail, and the verdict would be
  **PARTIALLY REPLICATES**. The same is true for GSVA and z-mean, where METABRIC has the one swapped pair.
  The Her2 and LumB direct-target scores are close (shifts below 0.01) and point different ways in
  different cohorts: TCGA −0.005 (BH p = 0.30), METABRIC −0.008 (p = 0.005), SCAN-B +0.007 (p = 0.002).
  So the direct-target *verdict* depends on the clarification. The *conclusion* that basal-like tumours
  are lowest does not: B1 passes in every cohort and method.

**Descriptive, not tested:** Normal-like tumours have the *highest* median Hallmark score in all three
cohorts (TCGA 0.172 vs basal 0.164; METABRIC 0.156 vs 0.152; SCAN-B 0.254 vs 0.252). PAM50
Normal-like calls often reflect samples rich in normal breast tissue and stroma. This suggests part of
the Hallmark score may come from non-tumour cells. It is a hypothesis, not a pre-registered result.

## What this means

- Stage 1 showed that both scores rise with genetically driven β-catenin activation in endometrial cancer.
- In breast cancer, the two scores disagree about which subtype has the most pathway activity. The
  Hallmark "basal-like is highest" pattern is robust and replicates, but the genes that respond most
  directly to β-catenin do not share it.
- So a reproducible Hallmark pattern is not, on its own, evidence of higher β-catenin
  *transcriptional activity* in basal-like tumours. Replication shows a pattern is stable; it does not
  show the pattern means what the gene set's name says.

## Open questions for Stage 3 (pre-registered, descriptive)
1. Which part of the Hallmark set carries the basal-like signal: H-target (AXIN2, LEF1, NKD1, TCF7),
   H-Notch, or H-other?
2. Is the basal-vs-rest difference larger than random gene sets of the same size show? Basal-like
   tumours differ from luminal tumours in thousands of genes.
3. Leave-one-gene-out for B1: does any single gene drive either pattern?

## Limitations specific to this stage
- SCAN-B combines two sequencers (HiSeq 2000: 2,969 tumours; NextSeq 500: 304). The plan does not
  adjust for this. singscore is computed within each sample, which limits the effect but does not remove it.
- Each study assigned PAM50 subtypes with its own pipeline. I used the labels as deposited, so some
  disagreement between cohorts may come from how subtypes were called rather than from biology.
- The breast cohorts have no "ground truth" for β-catenin activity. Stage 2 can show whether a
  pattern is stable, but not which signature is right.

## Pipeline issues found and fixed during the run
1. SCAN-B series matrices contain blank lines, which my parser turned into an empty "row". That made
   a field look duplicated. Fixed by selecting rows with `which()` and requiring one value per sample.
2. Figure labels overlapped (x-axis; line ends). Fixed.
