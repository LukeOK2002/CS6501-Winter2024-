# Analysis plan: wnt-signature-robustness

**Status:** pre-registered. Written and committed on 2026-12-18 **before any expression
values, signature scores or mutation-by-expression results were inspected.**
Only file headers, sample counts per clinical subtype and gene-set contents had been looked at
(needed to verify that sources and column names exist).
Any later change to this plan is recorded, with date and reason, in [Deviations](#9-deviations-log).

---

## 1. Question

> Does a public WNT/β-catenin (CTNNB1) expression signature track genuine pathway activation,
> and does its pattern across breast cancer subtypes replicate between cohorts?

This breaks into two testable parts:

| Part | Test | Why this test |
|---|---|---|
| **A. Validity** | Does the signature score rise in tumours where the pathway is *known* to be switched on genetically? | A score that cannot separate tumours with a CTNNB1-activating mutation from wild-type is not measuring β-catenin activity. This is a **positive control**. |
| **B. Replication** | Is the breast-cancer subtype pattern of the score the same in three independent cohorts? | A pattern seen in one cohort only may be chance, platform or cohort artefact. |

Breast cancers almost never carry CTNNB1 mutations, so there is no genetic positive control inside
breast cancer. The positive control is therefore run in **endometrial cancer (TCGA-UCEC)**, where
CTNNB1 exon 3 hotspot mutations are common, especially in the copy-number-low (endometrioid) group
(Kandoth et al. 2013, PMID 23636398). The limitation that a control in endometrium might not
transfer to breast is acknowledged up front (Section 8).

---

## 2. Data (all open-access, processed)

Exact URLs, file sizes, checksums and the pinned datahub commit are in `config/config.yaml`.
Download dates are written automatically to `results/download_manifest.tsv`. Raw data are never
committed to git.

| Cohort | Role | Expression | Subtype / annotation | Source |
|---|---|---|---|---|
| TCGA-UCEC (PanCanAtlas) | Positive control | RNA-seq RSEM, batch-corrected (PanCanAtlas EB++), gene level | `SUBTYPE` (UCEC_CN_LOW / CN_HIGH / MSI / POLE); `CANCER_TYPE_DETAILED` (histology) | cBioPortal datahub, commit `d5f07cd` |
| TCGA mutations | Defines mutant / wild-type | MC3 public MAF v0.2.8 | `Hugo_Symbol`, `Variant_Classification`, `Protein_position`, `HGVSp_Short`, `EXON`, `FILTER`, `Tumor_Sample_Barcode` | GDC file `1c8cfe5f-e52d-41ba-94da-f15ea1337efc` (md5 published) |
| TCGA-BRCA (PanCanAtlas) | Breast discovery | RNA-seq RSEM, batch-corrected | `SUBTYPE` (PAM50: BRCA_LumA / LumB / Her2 / Basal / Normal) | cBioPortal datahub |
| METABRIC | Breast replication 1 | Illumina HT-12 microarray, gene level | `CLAUDIN_SUBTYPE` (PAM50 + claudin-low) | cBioPortal datahub |
| SCAN-B (GSE96058) | Breast replication 2 | RNA-seq, gene level, "transformed" values as deposited | `pam50 subtype` in GEO series-matrix characteristics | NCBI GEO |

Why these: TCGA, METABRIC and SCAN-B are the three largest open breast cohorts with published PAM50
calls. METABRIC is a microarray cohort and SCAN-B is an RNA-seq cohort, so replication in both
tests robustness to *platform* as well as to *cohort*.

---

## 3. Gene sets (fixed now)

### 3.1 Main signature: MSigDB Hallmark WNT/β-catenin signalling
`HALLMARK_WNT_BETA_CATENIN_SIGNALING`, MSigDB release **2026.2.Hs** (Liberzon et al. 2015,
PMID 26771021). 42 genes, matched by Entrez Gene ID:

ADAM17 AXIN1 AXIN2 CCND2 CSNK1E CTNNB1 CUL1 DKK1 DKK4 DLL1 DVL2 FRAT1 FZD1 FZD8 GNAI1 HDAC11
HDAC2 HDAC5 HEY1 HEY2 JAG1 JAG2 KAT2A LEF1 MAML1 MYC NCOR2 NCSTN NKD1 NOTCH1 NOTCH4 NUMB PPARD
PSEN2 PTCH1 RBPJ SKP2 TCF7 TP53 WNT1 WNT5B WNT6

**Known concern (stated before seeing data):** this set is not a pure list of β-catenin
*target* genes. It mixes pathway components (CTNNB1, AXIN1, DVL2, FZD1/8, WNTs), Notch-pathway
genes and others (TP53, MYC, HDACs). That is why a second, target-only set is used.

Pre-specified partition of the Hallmark set (used only in Stage 3, Section 6.3):
- **H-target** (overlap with direct-target list): AXIN2, LEF1, NKD1, TCF7
- **H-Notch** (Notch ligands/receptors/processing/effectors, by gene function): ADAM17, DLL1, HEY1, HEY2, JAG1, JAG2, MAML1, NCSTN, NOTCH1, NOTCH4, NUMB, PSEN2, RBPJ
- **H-other**: the remaining 25 genes

### 3.2 Second signature: direct β-catenin/TCF target genes
Nine genes, each with a primary citation checked against PubMed on 2026-12-18.
Full table with DOIs: `config/direct_targets.tsv`.

| Gene | Entrez | Evidence stated in the cited abstract | Strength | PMID |
|---|---|---|---|---|
| AXIN2 | 8313 | Tcf/LEF sites in promoter/intron required for β-catenin induction (Jho 2002) | Direct | 11809808 |
| LGR5 | 8549 | Selected from a panel of intestinal Wnt target genes (Barker 2007) | Indirect | 17934449 |
| NKD1 | 85407 | β-catenin antisense lowers NKD1 mRNA in colon cancer cells (Yan 2001) | Direct | 11752446 |
| RNF43 | 54894 | Negative-feedback regulator of Wnt signalling (Hao 2012; Koo 2012) | Indirect | 22575959 |
| ZNRF3 | 84133 | Negative-feedback regulator of Wnt signalling (Hao 2012) | Indirect | 22575959 |
| NOTUM | 147111 | dnTCF4 lowers NOTUM; β-catenin/TCF bound to promoter by ChIP (Torisu 2008) | Direct | 18429952 |
| SP5 | 389058 | WNT target gene induced by WNT in human pluripotent stem cells (Huggins 2017) | Induction | 29044119 |
| TCF7 | 6932 | Target gene of β-catenin/Tcf4 in intestinal epithelium (Roose 1999) | Direct | 10489374 |
| LEF1 | 51176 | Wnt-3A/β-catenin activates the LEF1 promoter via a Wnt-responsive element (Filali 2002) | Direct | 12052822 |

"Indirect" means the abstract does not itself show transcriptional induction by β-catenin; the
full texts should be read to confirm. Four genes (AXIN2, LEF1, NKD1, TCF7) are in both sets, so
the two scores are not fully independent; the overlap is reported.

### 3.3 Gene matching and coverage rules
- TCGA and METABRIC: match on `Entrez_Gene_Id`. SCAN-B (symbols only): match on gene symbol; if a
  signature symbol is absent, use an NCBI Gene synonym only if exactly one synonym is present.
- Duplicate rows for one gene: keep the row with the highest mean expression.
- Score with the genes present. **Minimum coverage:** Hallmark ≥ 34/42 genes, direct targets
  ≥ 7/9 genes. Below this the signature is "not evaluable" in that cohort.
- No signature gene is removed because of low expression or because of how it behaves.

---

## 4. Pre-processing (fixed now)

| Step | Rule | Why |
|---|---|---|
| Samples, TCGA | Primary tumours only (barcode sample type `01`), one per patient | Metastases/normals would mix biology |
| Samples, SCAN-B | Drop technical replicates (title ending `repl`, 136 columns) | Avoid counting a tumour twice |
| Samples, METABRIC | All samples with expression and a `CLAUDIN_SUBTYPE` call | |
| TCGA scale | Values < 0 set to 0 (count reported), then log2(x + 1) | EB++ correction can create small negatives; log scale for GSVA/z-scores |
| METABRIC scale | log2 intensities as deposited | Already log scale |
| SCAN-B scale | "transformed" values as deposited (scale verified from GEO description at Stage 2) | |
| Missing values | Drop genes with > 20 % missing in a cohort; impute remaining NAs with the gene's cohort median | Rank-based scores need complete samples |
| Cohorts | Always scored **separately**; never merged | Platforms and normalisations differ |

---

## 5. Scoring methods

| Method | Role | Notes |
|---|---|---|
| **singscore** (Foroutan et al. 2018, PMID 30400809) | **Primary** | Single-sample, rank-based: each tumour's score depends only on its own expression profile, so it is not affected by which other samples are in the cohort, and is comparable across platforms. Unidirectional, `centerScore = TRUE`. |
| GSVA (Hänzelmann et al. 2013, PMID 23323831) | Sensitivity | `kcdf = "Gaussian"` (log-scale data), default parameters. Score depends on the cohort. |
| Mean z-score | Sensitivity | z-score each gene across samples within the cohort, average over signature genes. Simplest possible method. |

All randomness uses seed `20261218`. At most 4 cores.

---

## 6. Stages, comparisons and statistics

Two signatures × the primary method give the **confirmatory** tests. Everything else is
**descriptive / sensitivity** and is labelled as such.

### 6.1 Stage 1: positive control (TCGA-UCEC)

**Groups**
- **Hotspot mutant:** a CTNNB1 call with `Variant_Classification` ∈ {Missense_Mutation,
  In_Frame_Del, In_Frame_Ins} whose protein position overlaps **codons 32–45** (D32, S33, G34,
  I35, H36, S37, T41, S45: the GSK3β/CK1α phosphorylation sites and β-TrCP binding motif encoded
  by exon 3), with `FILTER == "PASS"`. The `EXON` field is expected to read `3/15` on the MAF's
  transcript. Any disagreement between position and exon number is logged, and the position rule
  wins.
- **Wild-type:** sample present in the MC3 MAF with **no** non-silent CTNNB1 call of any FILTER
  status (non-silent = Missense, Nonsense, Frame_Shift_Del/Ins, In_Frame_Del/Ins, Splice_Site,
  Translation_Start_Site, Nonstop). Silent and non-coding calls do not count.
- **Excluded:** tumours with only non-hotspot CTNNB1 changes (e.g. scattered passenger mutations
  in POLE/MSI hypermutated tumours), or a hotspot call that fails FILTER. Counts are reported.
- **Requirement:** ≥ 15 hotspot mutants with RNA data, otherwise Stage 1 is "inconclusive".

**Primary analysis** (per signature, singscore)
1. Wilcoxon rank-sum test, mutant vs wild-type, two-sided. Holm correction across the 2 signatures.
2. Effect size **AUC** = probability a random mutant scores higher than a random wild-type
   (0.5 = no separation, 1 = perfect), with a 95 % CI from 2,000 bootstrap resamples within groups.
   Hodges–Lehmann shift with 95 % CI.
3. **Confounding by molecular subtype:** hotspot mutations cluster in CN-low endometrioid tumours,
   which differ from other tumours in many ways. Linear model
   `score ~ hotspot + SUBTYPE`; report the hotspot coefficient, 95 % CI and p (Holm across 2 signatures).
4. **Specificity null:** 1,000 random gene sets with the same number of genes, each signature gene
   replaced by a random non-signature gene from the same mean-expression decile. Empirical
   p = (1 + #random AUC ≥ observed) / 1,001. Done for singscore only.

**Pre-specified decision for each signature**

| Criterion | Requirement |
|---|---|
| P1: separation | AUC ≥ 0.70 **and** bootstrap 95 % CI lower bound > 0.50 **and** Holm-adjusted Wilcoxon p < 0.05 |
| P2: not explained by subtype | Hotspot coefficient > 0 with Holm-adjusted p < 0.05 |
| P3: specific to the gene set | Empirical p < 0.05 against random gene sets |

- **PASS** = P1 and P2 and P3.
- **NOT SPECIFIC** = P1 and P2 pass, P3 fails: the difference is real but random genes show it too.
- **FAIL** = P1 or P2 fails.
- **Control validity:** the direct-target set is expected to PASS. If it does not, the positive
  control itself is in doubt (mutation calls, sample size or biology), and the Hallmark result is
  reported as **inconclusive**, not as a failure of the Hallmark set.

**Descriptive:** subtype-stratified AUCs (CN_LOW and MSI; others only if ≥ 10 mutants);
endometrioid-histology-only analysis; FILTER-agnostic mutant definition; per-gene log2 fold change
with BH-adjusted Wilcoxon p (expected up: AXIN2, NKD1, NOTUM, LGR5, SP5, RNF43, ZNRF3; no
expectation for Notch genes); leave-one-gene-out AUCs; GSVA and mean z-score versions.

### 6.2 Stage 2: breast cancer subtypes (TCGA-BRCA, METABRIC, SCAN-B)

**Subtypes in the primary analysis:** Basal-like, HER2-enriched, Luminal A, Luminal B.
Normal-like is reported descriptively only, because it often reflects low tumour content rather
than a tumour type. METABRIC claudin-low and "NC" samples are reported descriptively only, because
claudin-low is not a PAM50 class in the other cohorts.

**Pre-specified hypothesis** (from the literature, not from our data): Basal-like tumours have the
highest WNT score. Basis: nuclear/cytoplasmic β-catenin is enriched in basal-like and triple-negative
cancers (Khramtsov et al. 2010, PMID 20395444; Geyer et al. 2011, PMID 21076461).

**Primary analysis** (each cohort separately, singscore)
- **B1:** Basal-like vs non-basal (LumA + LumB + Her2): Wilcoxon two-sided, AUC with bootstrap
  95 % CI. Holm correction over 2 signatures × 3 cohorts = 6 tests.
- **B2:** Kruskal–Wallis across the 4 subtypes, with effect size ε².
- **B3:** order of the 4 subtype medians; all 6 pairwise Hodges–Lehmann differences with
  BH-adjusted Wilcoxon p.

**Pre-specified replication rule** (TCGA-BRCA = discovery; METABRIC, SCAN-B = replication)

| Criterion | Requirement in a replication cohort |
|---|---|
| R1: direction | B1 AUC on the same side of 0.5 as in TCGA **and** its 95 % CI excludes 0.5 **and** Holm p < 0.05 |
| R2: pattern | Kendall's τ between the TCGA and replication-cohort orders of the 4 subtype medians ≥ 0.67 (at most 1 of 6 pairs swapped) |

- **REPLICATES** = R1 and R2 in both METABRIC and SCAN-B.
- **PARTIALLY REPLICATES** = R1 and R2 in exactly one of them.
- **DOES NOT REPLICATE** = otherwise.
- If B1 in TCGA itself is not significant, R1 is assessed as "same conclusion": also not significant in
  the replication cohort (AUC 95 % CI including 0.5).

**Agreement between the two signatures:** within each cohort, Spearman correlation between
Hallmark and direct-target scores, and whether B1 has the same direction for both. If the Hallmark
subtype pattern replicates but the direct-target pattern differs, the conclusion is that the
Hallmark pattern is **not driven by canonical β-catenin target genes**.

### 6.3 Stage 3: robustness (descriptive, no pass/fail)
1. Method agreement: singscore vs GSVA vs mean z-score (Spearman), and whether B1/P1 conclusions change.
2. Leave-one-gene-out for P1 (UCEC) and B1 (each breast cohort).
3. Expression-matched random gene-set null for B1 in each breast cohort (as in 6.1, step 4).
   Basal-like tumours differ from luminal tumours in thousands of genes, so this asks whether *any*
   gene set of this size would show the same difference.
4. Hallmark partition (H-target / H-Notch / H-other, Section 3.1): which part drives each result.

### 6.4 Stage 4: write-up
Short report answering Part A and Part B using only the pre-specified decisions above, followed by
the sensitivity results.

---

## 7. What counts as failure (summary)

| Question | Failure |
|---|---|
| Does the Hallmark signature track genuine β-catenin activation? | Hallmark **FAIL** in Stage 1 (P1 or P2 fails) while the direct-target set passes. A NOT SPECIFIC result is a partial failure. |
| Does the subtype pattern replicate? | **DOES NOT REPLICATE** under Section 6.2. |
| Is the experiment itself informative? | Direct-target set does not PASS in Stage 1 → positive control inconclusive. Coverage below the Section 3.3 minimum → cohort not evaluable. |

All outcomes, including negative ones, will be reported. Gene sets, thresholds and group definitions
will not be changed after results are seen. If a change is unavoidable (e.g. a column turns out to
be coded differently), it goes in the deviations log with the reason, and results are shown under
both the original and the changed rule where possible.

---

## 8. Known limitations (stated in advance)
- **Bulk tissue:** expression comes from a mix of tumour, stroma and immune cells. A WNT score can
  rise because of stromal content rather than tumour-cell β-catenin activity.
- **Mutation as a proxy:** wild-type tumours can still activate the pathway by other routes (e.g. APC,
  RNF43, RSPO changes, ligand overexpression). This makes the positive control conservative.
- **Tissue transfer:** a signature that passes in endometrium may still behave differently in breast.
- **Different PAM50 implementations** across cohorts; part of any disagreement may come from the
  classifier rather than the biology.
- **Platform:** METABRIC is microarray. Low-abundance genes (e.g. LGR5, SP5, NOTUM) may sit near
  background.

---

## 9. Deviations log
| Date | Change | Reason |
|---|---|---|
| 2026-12-18 | **Clarification (Stage 1, 6.1 step 3).** The plan did not say how tumours without a `SUBTYPE` call are handled in the adjusted model. They are excluded from that model only (complete-case; n = 452 of 458). | A reading bug first kept the 6 unlabelled tumours as an extra "subtype" level (n = 458). Found after results were seen, so it is recorded here. Hotspot coefficient 0.0664 → 0.0681 (Hallmark), 0.2798 → 0.2819 (direct); P2 and both verdicts unchanged under either handling. |
| 2026-12-19 | **Clarification (Stage 2, 6.2), written before any Stage 2 data were downloaded.** (a) R2 reads "τ ≥ 0.67 (at most 1 of 6 pairs swapped)", but one swapped pair gives τ = 4/6 = 0.667 < 0.67, so the two halves disagree. The parenthesis states the intent; R2 is implemented as τ ≥ 4/6, i.e. at most one discordant pair. (b) The Kruskal–Wallis effect size ε² is computed as H / (n − 1). | Numerical inconsistency and an undefined formula in the plan, both found while coding Stage 2. |
| 2026-12-19 | **Clarification (Stage 3, 6.3), written after Stage 2 results were seen and before any Stage 3 computation.** (a) *Random-set null for B1:* B1 AUCs can lie below 0.5, so the empirical p counts random sets at least as extreme **in the observed direction**: (1 + #random AUC ≥ observed) / 1,001 if the observed AUC > 0.5, (1 + #random AUC ≤ observed) / 1,001 if < 0.5. Everything else as in 6.1 step 4: deciles of mean expression over all tumours in the cohort's matrix, replacement genes drawn from genes in neither signature, 1,000 sets, seed 20261218, singscore only. The null median and 2.5–97.5 % range are also reported. (b) *Leave-one-gene-out:* singscore; report the AUC without each gene and flag a gene whose removal moves the AUC across 0.70 (P1) or across 0.5 (B1). (c) *Hallmark partition:* each part scored with singscore; P1 AUC in UCEC and B1 AUC in each breast cohort, with bootstrap 95 % CI; no tests, no correction. (d) *Method agreement:* Spearman between each pair of methods over all scored tumours in each cohort; P1 for GSVA and z-mean uses the Stage 1 P1 thresholds (Holm within method), B1 by method as already computed in Stage 2. | The plan's Stage 3 text does not define these details. They are fixed here before running so that the descriptive results cannot steer them. |

---

## 10. Software
Pinned in `environment.yml` (exact build lock in `environment.lock.txt`): R 4.5.3,
Bioconductor singscore 1.30.0, GSVA 2.4.9, GSEABase 1.72.0, data.table 1.18.6.1,
ggplot2 4.0.5, Snakemake 9.27.2, Python 3.12.16.

## 11. Key references
- Barker N et al. 2007 Nature 449:1003. PMID 17934449
- Curtis C et al. 2012 Nature 486:346 (METABRIC). PMID 22522925
- Brueffer C et al. 2018 JCO Precis Oncol 2 (SCAN-B, GSE96058). PMID 32913985
- Ellrott K et al. 2018 Cell Syst 6:271 (MC3 mutation calls). PMID 29596782
- Filali M et al. 2002 J Biol Chem 277:33398. PMID 12052822
- Foroutan M et al. 2018 BMC Bioinformatics 19:404 (singscore). PMID 30400809
- Geyer FC et al. 2011 Mod Pathol 24:209. PMID 21076461
- Hänzelmann S et al. 2013 BMC Bioinformatics 14:7 (GSVA). PMID 23323831
- Hao HX et al. 2012 Nature 485:195. PMID 22575959
- Huggins IJ et al. 2017 Nat Commun 8:1034. PMID 29044119
- Jho EH et al. 2002 Mol Cell Biol 22:1172. PMID 11809808
- Kandoth C et al. (TCGA) 2013 Nature 497:67 (endometrial carcinoma). PMID 23636398
- Khramtsov AI et al. 2010 Am J Pathol 176:2911. PMID 20395444
- Koo BK et al. 2012 Nature 488:665. PMID 22895187
- Liberzon A et al. 2015 Cell Syst 1:417 (MSigDB Hallmarks). PMID 26771021
- Parker JS et al. 2009 J Clin Oncol 27:1160 (PAM50). PMID 19204204
- Roose J et al. 1999 Science 285:1923. PMID 10489374
- Torisu Y et al. 2008 Cancer Sci 99:1139. PMID 18429952
- Yan D et al. 2001 PNAS 98:14973. PMID 11752446
