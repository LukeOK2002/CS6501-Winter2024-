# Score every sample of one cohort with both signatures and all three methods
# (ANALYSIS_PLAN.md section 5), and record gene coverage (section 3.3).
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
suppressPackageStartupMessages({ library(singscore); library(GSVA); library(BiocParallel) })

expr <- readRDS(snakemake@input$expr)
gs <- fread(snakemake@input$gene_sets, sep = "\t", colClasses = c(entrez = "character"))
min_cov <- c(hallmark = 34L, direct = 7L)               # plan 3.3

cov <- gs[, .(n_set = .N, n_found = sum(entrez %in% rownames(expr)),
              missing = paste(symbol[!entrez %in% rownames(expr)], collapse = ";")), by = set]
cov[, evaluable := n_found >= min_cov[set]]
print(cov)
sets <- lapply(split(gs$entrez, gs$set), function(x) intersect(x, rownames(expr)))

msg("singscore: ranking %d genes x %d samples", nrow(expr), ncol(expr))
ranked <- rankGenes(expr)
res <- list()
zdrop <- list()
for (s in names(sets)) {
  res[[paste0(s, "_singscore")]] <- data.table(sample = colnames(expr), set = s, method = "singscore",
                                               score = score_singscore(ranked, sets[[s]]))
  z <- score_zmean(expr, sets[[s]])
  zdrop[[s]] <- paste(z$dropped_constant, collapse = ";")
  res[[paste0(s, "_zmean")]] <- data.table(sample = colnames(expr), set = s, method = "zmean", score = z$score)
}
cov[, zmean_dropped_constant := unlist(zdrop[set])]

msg("GSVA with %d threads", snakemake@threads)
bp <- if (snakemake@threads > 1) MulticoreParam(workers = snakemake@threads) else SerialParam()
es <- gsva(gsvaParam(expr, sets, kcdf = "Gaussian", minSize = 1), verbose = FALSE, BPPARAM = bp)
for (s in rownames(es))
  res[[paste0(s, "_gsva")]] <- data.table(sample = colnames(es), set = s, method = "gsva", score = es[s, ])

scores <- rbindlist(res)
print(scores[, .(n = .N, mean = mean(score), sd = sd(score)), by = .(set, method)])
fwrite(scores, snakemake@output$scores, sep = "\t")
fwrite(cov, snakemake@output$coverage, sep = "\t")
msg("done")
