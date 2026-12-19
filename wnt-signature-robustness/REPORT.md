# Does a public WNT/β-catenin signature measure pathway activity in breast cancer?

**Project:** wnt-signature-robustness · **Written:** 2026-12-19 · **Plan:** [`ANALYSIS_PLAN.md`](ANALYSIS_PLAN.md)
(committed before any results were seen) · **Stage summaries:** [1](results/stage1/SUMMARY.md),
[2](results/stage2/SUMMARY.md), [3](results/stage3/SUMMARY.md)

## Answer in brief

> *Does a public WNT/CTNNB1 expression signature track genuine pathway activation, and does its
> pattern across breast cancer subtypes replicate between cohorts?*

1. **Part A (validity): yes, in endometrial cancer.** The MSigDB Hallmark WNT/β-catenin score is much
   higher in tumours with an activating CTNNB1 exon 3 mutation (AUC 0.92). This is not explained by
   molecular subtype, and random gene sets never do as well. Pre-registered verdict: **PASS**.
2. **Part B (replication): yes.** In breast cancer, the Hallmark score is highest in basal-like tumours,
   and this pattern is reproduced in a microarray cohort and a second RNA-seq cohort. Pre-registered
   verdict: **REPLICATES**.
3. **But the breast pattern is not β-catenin target-gene activity.**
   - Canonical β-catenin target genes give the **opposite** pattern: they are *lowest* in basal-like
     tumours, in all three cohorts. That includes the 4 target genes inside the Hallmark set itself.
   - The basal-high Hallmark signal comes from its other genes.
   - Random gene sets of the same size often show subtype differences as large as either signature.

**Bottom line.** The Hallmark score tracks β-catenin activation where the pathway is switched on
genetically (endometrium). A stable, replicated breast subtype pattern does not make it a breast
β-catenin biomarker. In breast cancer it should not be read as a measure of β-catenin
transcriptional activity.

---

## 1. What was done

| Step | Choice | Why |
|---|---|---|
| Signatures | **Hallmark WNT/β-catenin** (MSigDB 2026.2.Hs, 42 genes) and **9 direct β-catenin/TCF targets** (AXIN2, LGR5, NKD1, RNF43, ZNRF3, NOTUM, SP5, TCF7, LEF1), each with a PubMed-checked citation | The Hallmark set mixes pathway parts, Notch genes and others; a target-only list is the comparison |
| Positive control | TCGA-UCEC: 77 CTNNB1 exon 3 hotspot tumours vs 381 wild-type (MC3 calls, FILTER = PASS) | Breast cancers almost never carry CTNNB1 mutations, so the genetic control has to come from another tissue |
| Breast cohorts | TCGA-BRCA (discovery, RNA-seq, n = 945), METABRIC (microarray, n = 1,608), SCAN-B (RNA-seq, n = 3,052), using PAM50 Basal / Her2 / LumA / LumB | Three independent cohorts on two platforms |
| Scoring | **singscore** (primary); GSVA and mean z-score (sensitivity); each cohort scored separately | singscore is per-sample and rank-based, so it is comparable across platforms |
| Decisions | Fixed in advance: thresholds, corrections, verdict rules, failure criteria | So that results cannot steer the analysis |

Everything runs from one Snakemake workflow, in a pinned conda environment, on at most 4 cores. All
data are open-access processed files with recorded checksums and download dates (Section 6).

## 2. Part A: does the score rise when β-catenin is genetically activated? (Stage 1)

| Signature | AUC [95 % CI] | P1: separation | P2: not explained by subtype | P3: beats random gene sets | Verdict |
|---|---|---|---|---|---|
| Hallmark WNT/β-catenin | 0.917 [0.877–0.949] | ✔ Holm p 8.9e-31 | ✔ coef 0.068, Holm p 6.1e-44 | ✔ p 0.001 | **PASS** |
| Direct targets | 0.985 [0.975–0.992] | ✔ Holm p 8.1e-41 | ✔ coef 0.282, Holm p 6.5e-80 | ✔ p 0.001 | **PASS** |

AUC is the probability that a random mutant tumour scores higher than a random wild-type tumour
(0.5 = no difference). The direct-target set passed, so the control is informative.

- **Stable:** the result holds within the CN-low and MSI subtypes (Hallmark AUC 0.91 in each), in
  endometrioid tumours only, and when calls failing FILTER are included.
- **Carried by a minority of genes:** the genes that move most are DKK4, NOTUM, NKD1, SP5, DKK1 and
  AXIN2. Notch genes and MYC change little.
- **One exception:** LGR5 *falls* in mutant tumours (log2 fold change −0.80). It is the only direct
  target that does not rise.

![Stage 1 scores](results/stage1/fig_scores.png)

## 3. Part B: does the breast subtype pattern replicate? (Stage 2)

| Signature | Basal-like vs rest AUC: TCGA-BRCA / METABRIC / SCAN-B | Subtype order | Verdict |
|---|---|---|---|
| Hallmark WNT/β-catenin | **0.81** [0.78–0.84] / **0.70** [0.66–0.74] / **0.79** [0.77–0.82] | Basal > LumA > Her2 > LumB in all three | **REPLICATES** |
| Direct targets | **0.33** [0.28–0.38] / **0.34** [0.30–0.38] / **0.38** [0.35–0.41] | LumA highest, Basal lowest in all three | **REPLICATES** |

- **Opposite directions:** the two signatures replicate, but point opposite ways.
- **Weak agreement:** the two scores correlate weakly across tumours (Spearman ρ 0.18–0.30).
- **Pre-specified reading:** the plan said in advance that if the Hallmark pattern replicates but the
  direct-target pattern differs, the Hallmark pattern is *not driven by canonical β-catenin target
  genes*. That applies.

Two qualifications:
- **The direct-target verdict depends on a clarification** made before the Stage 2 data were
  downloaded (R2 = at most one of six subtype pairs swapped).
  - Under the plan's literal "τ ≥ 0.67" it would be PARTIALLY REPLICATES. One near-tied pair (Her2 vs
    LumB) swaps in SCAN-B.
  - The basal-like-lowest result does not depend on this; the Hallmark verdict is not affected.
- **Normal-like tumours have the highest Hallmark median in all three cohorts.** They were excluded
  from the tests, so this is descriptive. It suggests normal breast tissue or stroma adds to the score.

![Stage 2 effect sizes](results/stage2/fig_b1_auc.png)

## 4. How far can these verdicts be trusted? (Stage 3, descriptive)

| Check | Endometrium (Part A) | Breast (Part B) |
|---|---|---|
| Three scoring methods | Same conclusion with all three | Same direction and significance with all three, in every cohort |
| Leave one gene out | No gene changes the conclusion | No gene changes the conclusion (largest AUC change 0.10) |
| Random gene sets (1,000, expression-matched) | No random set matched either signature (p = 0.001) | **Hallmark:** p = 0.032 / 0.090 / 0.018. **Direct:** p = 0.18 / 0.15 / 0.24 |
| Hallmark partition | Every part rises; the 4 target genes most (AUC 0.98) | 4 target genes: **basal-low** (0.33 / 0.35 / 0.45). Other 25 genes: **basal-high** (0.89 / 0.77 / 0.83). Notch genes: weakly basal-high (0.60–0.64) |

**What this adds:**
- **The endometrial result is a specific pathway effect.** It holds whatever method or gene subset is used.
- **The breast results are stable but only weakly specific.** Basal-like and luminal tumours differ in
  thousands of genes, so random gene sets of the same size often separate them almost as well.
  - The Hallmark difference is larger than about 91–98 % of random sets.
  - The direct-target difference is matched by 15–24 % of random sets. So its basal-low pattern
    mostly reflects general basal-versus-luminal biology, not β-catenin.
- **The partition explains the opposite directions.** The Hallmark score's own target genes agree
  with the direct-target set. Its basal-high signal comes from the other genes.
  - The partition was fixed by overlap with the 9-gene list, not by biology. The "other 25" include
    DKK1 and DKK4, which are WNT-responsive in endometrium.
  - They also include cell-cycle and chromatin genes (SKP2, CCND2, HDAC2). These may explain the
    basal-high score in highly proliferative basal-like tumours. That is a hypothesis, not tested here.

![Hallmark partition](results/stage3/fig_partition.png)

## 5. What this means, and what it does not

**It means:**
- A gene-set score can pass a genetic positive control in one tissue and still mean something
  different in another. Validity does not transfer automatically between tissues.
- Replication across cohorts shows a pattern is *stable*. It does not show that the pattern reflects
  the biology the gene set is named after. A specificity check (here, random gene sets) is needed
  as well.
- In bulk breast tumour data, a high Hallmark WNT score in basal-like tumours is not evidence of
  higher β-catenin transcriptional activity.

**It does not mean:**
- That β-catenin signalling is unimportant in basal-like or triple-negative breast cancer.
  - The pre-specified hypothesis came from immunohistochemistry: nuclear and cytoplasmic β-catenin
    is enriched in these tumours (Khramtsov et al. 2010; Geyer et al. 2011).
  - Bulk expression neither confirms nor refutes that finding. It may miss signalling confined to a
    subpopulation of tumour cells.
- That the direct-target list is a validated breast biomarker. Its basal-low pattern was not specific
  either.

**Next steps this suggests (not done here):**
- A breast-specific ground truth: for example, nuclear β-catenin immunohistochemistry, tumours with
  WNT-pathway gene alterations, or expression changes after WNT stimulation in breast cells.
- Comparisons *within* a subtype rather than between subtypes, to avoid global subtype differences.
- Single-cell or spatial data, to separate tumour cells from normal and stromal cells.

## 6. Reproducibility and provenance

**Rerun.** `micromamba create -f environment.yml && snakemake --cores 4` from the project folder
(details in [`README.md`](README.md)). The workflow downloads the data, verifies it, then runs every
stage.

**Re-run check (2026-12-19).** Every analysis step was re-run from the downloaded data (17 jobs,
19 minutes on 4 cores).
- **Tables:** every results table came out byte-identical to the committed version.
- **Figures:** three differed only in the random horizontal spread of dots and the order of two
  legend rows. Fixing a seed and the legend order made all 10 figures byte-identical between runs.

**Software.** R 4.5.3, singscore 1.30.0, GSVA 2.4.9, GSEABase 1.72.0, data.table 1.18.6.1,
ggplot2 4.0.5, Snakemake 9.27.2, Python 3.12.16. The exact build lock is in `environment.lock.txt`.
Seed 20261218.

**Data.** All open access and processed. Raw data are not in git.

| Data | Version | Downloaded (UTC) | Integrity |
|---|---|---|---|
| TCGA-UCEC, TCGA-BRCA PanCanAtlas expression + clinical | cBioPortal datahub commit `d5f07cd` | 2026-12-18 / 19 | sha256 matched |
| METABRIC expression + clinical | cBioPortal datahub commit `d5f07cd` | 2026-12-19 | sha256 matched |
| TCGA MC3 public MAF | v0.2.8, GDC `1c8cfe5f-e52d-41ba-94da-f15ea1337efc` | 2026-12-18 | md5 matched |
| MSigDB Hallmark gene sets | 2026.2.Hs | 2026-12-18 | sha256 matched |
| SCAN-B GSE96058 series matrices | GEO | 2026-12-19 | sha256 matched |
| SCAN-B GSE96058 expression | GEO | 2026-12-19 | size matched; sha256 recorded (none published) |
| NCBI `Homo_sapiens.gene_info.gz` | daily file, synonyms only (none were needed) | 2026-12-19 | sha256 recorded |

Every URL, size, checksum and download time is in [`results/download_manifest.tsv`](results/download_manifest.tsv).

## 7. Changes to the plan, and corrections

All changes are in the plan's deviations log, with date and reason.

| When | What | Effect on verdicts |
|---|---|---|
| Stage 1, after results | Tumours without a subtype label excluded from the adjusted model only (n = 452 of 458); found because of a reading bug | None (coefficient 0.0664 → 0.0681) |
| Stage 2, before data | R2 implemented as "at most one swapped pair" (τ ≥ 4/6); the literal 0.67 contradicted the plan's own parenthesis. ε² = H/(n − 1) | Direct-target verdict would be PARTIALLY REPLICATES under the literal reading. Hallmark unaffected |
| Stage 3, before computing | Direction-aware empirical p for B1; definitions for the partition and leave-one-out | Descriptive only |

Correction: the Stage 2 summary first gave one CI bound as 0.85 instead of 0.84 (0.8447). It was fixed
in Stage 3; no verdict involved.

## 8. Limitations
- **Bulk tissue.** Scores mix tumour, stromal and immune cells; the Normal-like observation suggests this matters.
- **Mutation as ground truth.** Wild-type endometrial tumours may activate the pathway by other routes,
  which makes the control conservative. And the control is in endometrium, not breast.
- **No ground truth in breast.** Stage 2 can show stability, not correctness.
- **Classifier and platform.** PAM50 calls come from each study's own pipeline. METABRIC is a
  microarray cohort, where low-abundance targets (LGR5, SP5, NOTUM) sit near background. SCAN-B mixes
  two sequencers (2,969 HiSeq, 304 NextSeq), which was not adjusted for.
- **Direct-target list.** Three genes (LGR5, RNF43, ZNRF3) have only indirect evidence in the cited
  abstracts, and LGR5 behaved against expectation in endometrium.
- **Partition by list, not biology** (Section 4).

## 9. Where to find things

| What | File |
|---|---|
| Pre-registered plan and deviations | `ANALYSIS_PLAN.md` |
| Stage 1 verdict / all tests | `results/stage1/decision.tsv`, `primary_tests.tsv` |
| Stage 2 verdict / replication | `results/stage2/verdict.tsv`, `replication.tsv`, `b1_basal_vs_rest.tsv` |
| Stage 3 robustness | `results/stage3/*.tsv` |
| Per-tumour scores | `results/scores/{cohort}_scores.tsv` |
| Gene sets with partition | `results/gene_sets.tsv`, `config/direct_targets.tsv` |
| Workflow and scripts | `workflow/Snakefile`, `workflow/scripts/` |
