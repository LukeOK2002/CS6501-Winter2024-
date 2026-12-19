# wnt-signature-robustness

Does a public WNT/β-catenin expression signature track genuine pathway activation, and does
its pattern across breast cancer subtypes replicate between cohorts?

The full pre-registered design (gene sets, comparisons, statistics, failure criteria) is in
[`ANALYSIS_PLAN.md`](ANALYSIS_PLAN.md). It was committed before any results were inspected.

**Start with [`REPORT.md`](REPORT.md)** for the answer. In short: the Hallmark score passes a
genetic positive control in endometrial cancer, and its breast subtype pattern replicates in three
cohorts. But in breast cancer it does not reflect β-catenin target-gene activity.

## Status

| Stage | What | State |
|---|---|---|
| 0 | Environment, verified data sources, analysis plan | done |
| 1 | Positive control: CTNNB1 exon 3 hotspot vs wild-type in TCGA-UCEC | done: both signatures PASS ([summary](results/stage1/SUMMARY.md)) |
| 2 | Breast subtype pattern: TCGA-BRCA → METABRIC, SCAN-B | done: both signatures REPLICATE, in opposite directions ([summary](results/stage2/SUMMARY.md)) |
| 3 | Robustness (methods, leave-one-gene-out, random gene sets, Hallmark partition) | done: Stage 1 robust; breast patterns stable but only weakly specific ([summary](results/stage3/SUMMARY.md)) |
| 4 | Write-up | done: [`REPORT.md`](REPORT.md) |

## Layout

```
REPORT.md                 final write-up (read this first)
ANALYSIS_PLAN.md          pre-registered plan
environment.yml           conda environment, pinned versions
environment.lock.txt      exact linux-64 build lock (URLs + md5)
config/config.yaml        every data URL, version, size, checksum; cores; seed
config/direct_targets.tsv direct β-catenin target genes with PubMed citations
workflow/                 Snakefile and scripts (bash for downloads, R for analysis)
data/                     downloaded data (git-ignored)
results/                  tables, figures, download manifest (committed)
```

## Reproduce

```bash
# 1. install micromamba (or use conda/mamba) and create the environment
micromamba create -f environment.yml          # or, exact builds: micromamba create -n wnt-sig -f environment.lock.txt
micromamba activate wnt-sig
# 2. run (from this folder; never more than 4 cores)
snakemake --cores 4
```

Besides the conda environment, the bash steps use standard tools present on any Linux/macOS
system (`awk`, `gzip`, `sort`, `md5sum`, `sha256sum`).

Downloads are verified against published checksums (GDC md5, cBioPortal datahub Git-LFS sha256)
or checksums recorded on first download (MSigDB, GEO). The date and checksum of every download
is written to `results/download_manifest.tsv`.

## Data sources (all open access, processed)

| Data | Source | Size |
|---|---|---|
| MSigDB Hallmark gene sets, release 2026.2.Hs | data.broadinstitute.org | 49 KB |
| TCGA-UCEC, TCGA-BRCA PanCanAtlas expression + clinical | cBioPortal datahub @ `d5f07cd` | 133 MB + 155 MB |
| TCGA MC3 mutations v0.2.8 (public MAF) | GDC `1c8cfe5f-e52d-41ba-94da-f15ea1337efc` | 753 MB |
| METABRIC expression + clinical | cBioPortal datahub @ `d5f07cd` | 690 MB |
| SCAN-B GSE96058 expression + series matrices | NCBI GEO | 592 MB |
| NCBI `Homo_sapiens.gene_info.gz` (SCAN-B symbol synonyms only; regenerated daily, checksum recorded) | ftp.ncbi.nlm.nih.gov | 5 MB |

Not usable (checked 2026-12-18): cBioPortal's bulk download bucket
(`cbioportal-datahub.s3.amazonaws.com`) returns *Access Denied*; the datahub's UCEC
`data_mutations.txt` returns 404 from the GitHub LFS media server. MC3 from GDC is used instead.
