# Stage 1 statistics: CTNNB1 exon 3 hotspot vs wild-type in TCGA-UCEC.
# Implements ANALYSIS_PLAN.md section 6.1 exactly; nothing here is chosen after seeing data.
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
suppressPackageStartupMessages(library(singscore))
inp <- snakemake@input; out <- snakemake@output
seed <- snakemake@config$seed
B <- 2000L        # bootstrap resamples for AUC CI
N_RAND <- 1000L   # random gene sets
MIN_HOT <- 15L    # minimum hotspot mutants for an informative control

sc  <- fread(inp$scores, sep = "\t")
grp <- fread(inp$groups, sep = "\t", na.strings = c("", "NA"))
cov <- fread(inp$coverage, sep = "\t")
gs  <- fread(inp$gene_sets, sep = "\t", colClasses = c(entrez = "character"))
expr <- readRDS(inp$expr)
d <- merge(sc, grp[, .(sample, subtype, histology, group, group_anyfilter)], by = "sample")
n_hot <- grp[group == "hotspot", .N]
msg("hotspot = %d, wild-type = %d", n_hot, grp[group == "wildtype", .N])

# ---- primary comparison + model adjusted for molecular subtype ----------------------------
primary_one <- function(dd) {
  r <- compare_two(dd[group == "hotspot", score], dd[group == "wildtype", score], B, seed)
  m <- dd[!is.na(subtype)][, hotspot := group == "hotspot"]
  fit <- lm(score ~ hotspot + subtype, data = m)
  co <- summary(fit)$coefficients["hotspotTRUE", ]
  ci <- confint(fit)["hotspotTRUE", ]
  cbind(r, lm_n = nrow(m), lm_coef = co[["Estimate"]], lm_ci_lo = ci[[1]], lm_ci_hi = ci[[2]],
        lm_p = co[["Pr(>|t|)"]])
}
prim <- d[group %in% c("hotspot", "wildtype"), primary_one(.SD), by = .(set, method)]
prim[, wilcox_p_holm := p.adjust(wilcox_p, "holm"), by = method]   # Holm across the 2 signatures
prim[, lm_p_holm := p.adjust(lm_p, "holm"), by = method]
prim[, role := fifelse(method == "singscore", "primary", "sensitivity")]
print(prim)

# ---- specificity null: expression-matched random gene sets (singscore) -------------------
ranked <- rankGenes(expr)
dec <- setNames(cut(rank(rowMeans(expr), ties.method = "first"), 10, labels = FALSE), rownames(expr))
sig_all <- intersect(unique(gs$entrez), rownames(expr))
pool_by_dec <- split(setdiff(rownames(expr), sig_all), dec[setdiff(rownames(expr), sig_all)])
sets <- lapply(split(gs$entrez, gs$set), function(x) intersect(x, rownames(expr)))
hot_i <- match(grp[group == "hotspot", sample], colnames(expr))
wt_i  <- match(grp[group == "wildtype", sample], colnames(expr))

set.seed(seed)   # random sets are drawn serially, so results do not depend on the core count
rand_sets <- lapply(sets, function(ids) {
  by_dec <- split(ids, dec[ids])
  lapply(seq_len(N_RAND), function(i)
    unlist(lapply(names(by_dec), function(k) sample(pool_by_dec[[k]], length(by_dec[[k]])))))
})
null <- rbindlist(lapply(names(rand_sets), function(s) {
  a <- unlist(parallel::mclapply(rand_sets[[s]], function(rs) {
    x <- score_singscore(ranked, rs); auc(x[hot_i], x[wt_i])
  }, mc.cores = snakemake@threads))
  data.table(set = s, iter = seq_along(a), auc = a)
}))
obs <- prim[method == "singscore", .(set, auc)]
emp <- null[obs, on = "set", .(null_median = median(x.auc), null_q95 = quantile(x.auc, 0.95),
                               empirical_p = (1 + sum(x.auc >= i.auc)) / (N_RAND + 1)), by = .EACHI]
print(emp)

# ---- pre-registered decision -------------------------------------------------------------
dec_tab <- merge(prim[method == "singscore"], emp, by = "set")
dec_tab <- merge(dec_tab, cov[, .(set, n_found, evaluable)], by = "set")
dec_tab[, P1 := auc >= 0.70 & auc_ci_lo > 0.50 & wilcox_p_holm < 0.05]
dec_tab[, P2 := lm_coef > 0 & lm_p_holm < 0.05]
dec_tab[, P3 := empirical_p < 0.05]
dec_tab[, verdict := fifelse(!(P1 & P2), "FAIL", fifelse(P3, "PASS", "NOT SPECIFIC"))]
control_pass <- dec_tab[set == "direct", verdict == "PASS" & evaluable]
dec_tab[, final := fcase(
  !evaluable,                          "NOT EVALUABLE (gene coverage below minimum)",
  n_pos < MIN_HOT,                     "INCONCLUSIVE (fewer than 15 hotspot mutants)",
  set == "hallmark" & !control_pass,   "INCONCLUSIVE (direct-target control did not pass)",
  default =                            verdict)]
dec_tab <- dec_tab[, .(set, n_genes = n_found, n_hotspot = n_pos, n_wildtype = n_neg,
                       auc, auc_ci_lo, auc_ci_hi, wilcox_p_holm, lm_coef, lm_p_holm,
                       empirical_p, P1, P2, P3, verdict, final)]
print(dec_tab)

# ---- descriptive analyses -----------------------------------------------------------------
safe_compare <- function(pos, neg) {
  if (length(pos) < 2 || length(neg) < 2) return(data.table(n_pos = length(pos), n_neg = length(neg)))
  compare_two(pos, neg, B, seed)
}
ss <- d[method == "singscore"]
desc <- list()
strata <- ss[group == "hotspot" & !is.na(subtype), .N, by = .(subtype, set)][N >= 10 | subtype %in% c("UCEC_CN_LOW", "UCEC_MSI"), unique(subtype)]
for (st in strata) desc[[st]] <- ss[subtype == st & group %in% c("hotspot", "wildtype"),
  cbind(analysis = "within subtype", subset = st,
        safe_compare(score[group == "hotspot"], score[group == "wildtype"])), by = set]
desc$endo <- ss[histology == "Uterine Endometrioid Carcinoma" & group %in% c("hotspot", "wildtype"),
  cbind(analysis = "histology", subset = "Uterine Endometrioid Carcinoma",
        safe_compare(score[group == "hotspot"], score[group == "wildtype"])), by = set]
desc$anyf <- ss[group_anyfilter %in% c("hotspot", "wildtype"),
  cbind(analysis = "mutation definition", subset = "any FILTER",
        safe_compare(score[group_anyfilter == "hotspot"], score[group_anyfilter == "wildtype"])), by = set]
desc <- rbindlist(desc, fill = TRUE)
print(desc)

# per-gene differences (log2 scale), BH across all signature genes
sym <- unique(gs[, .(entrez, symbol)])
memb <- gs[, .(sets = paste(sort(unique(set)), collapse = "+"), partition = partition[set == "hallmark"][1]),
           by = .(entrez, symbol)]
genes <- memb[entrez %in% rownames(expr)]
genes[, c("mean_hotspot", "mean_wildtype", "wilcox_p") := {
  x <- expr[entrez, ]
  list(mean(x[hot_i]), mean(x[wt_i]), suppressWarnings(wilcox.test(x[hot_i], x[wt_i], exact = FALSE)$p.value))
}, by = entrez]
genes[, log2fc := mean_hotspot - mean_wildtype]
genes[, p_bh := p.adjust(wilcox_p, "BH")]
setorder(genes, -log2fc)
print(genes)

# leave-one-gene-out AUC (singscore)
loo <- rbindlist(lapply(names(sets), function(s) rbindlist(lapply(sets[[s]], function(g) {
  x <- score_singscore(ranked, setdiff(sets[[s]], g))
  data.table(set = s, dropped = g, auc = auc(x[hot_i], x[wt_i]))
}))))
loo <- merge(loo, sym, by.x = "dropped", by.y = "entrez")
loo <- merge(loo, obs[, .(set, auc_all = auc)], by = "set")
loo[, delta := auc - auc_all]
setorder(loo, set, delta)

# ---- write -----------------------------------------------------------------------------
fwrite(prim, out$primary, sep = "\t")
fwrite(null, out$null, sep = "\t")
fwrite(dec_tab, out$decision, sep = "\t")
fwrite(desc, out$descriptive, sep = "\t")
fwrite(genes, out$genes, sep = "\t")
fwrite(loo, out$loo, sep = "\t")
msg("done")
