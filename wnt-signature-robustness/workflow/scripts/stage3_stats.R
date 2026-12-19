# Stage 3: robustness (descriptive, no pass/fail). Implements ANALYSIS_PLAN.md section 6.3 and
# the 2026-12-19 Stage 3 clarification in the deviations log:
#   1. method agreement   2. leave-one-gene-out   3. random gene-set null for B1   4. Hallmark partition
# UCEC: P1 comparison (CTNNB1 exon 3 hotspot vs wild-type). Breast: B1 (basal-like vs LumA+LumB+Her2).
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
suppressPackageStartupMessages(library(singscore))
inp <- snakemake@input; out <- snakemake@output
seed <- snakemake@config$seed
B <- 2000L; N_RAND <- 1000L
COHORTS <- c("ucec", "tcga_brca", "metabric", "scanb")
BREAST <- c("tcga_brca", "metabric", "scanb")
PRIMARY <- c("Basal", "Her2", "LumA", "LumB")
rd <- function(f) fread(f, sep = "\t", na.strings = c("", "NA"))

gs <- fread(inp$gene_sets, sep = "\t", colClasses = c(entrez = "character"))
sym <- unique(gs[, .(entrez, symbol)])
part_of <- gs[set == "hallmark", setNames(partition, entrez)]

# positive / negative samples for each cohort's comparison
groups <- function(k) {
  if (k == "ucec") {
    g <- rd(inp$ucec_groups)
    return(list(comparison = "P1", pos = g[group == "hotspot", sample], neg = g[group == "wildtype", sample]))
  }
  s <- rd(inp[[paste0(k, "_samples")]])[subtype %in% PRIMARY]
  list(comparison = "B1", pos = s[subtype == "Basal", sample], neg = s[subtype != "Basal", sample])
}

part_res <- list(); loo_res <- list(); null_res <- list(); null_obs <- list()
for (k in COHORTS) {
  msg("---- %s ----", k)
  expr <- readRDS(inp[[paste0(k, "_expr")]])
  g <- groups(k)
  pos_i <- match(g$pos, colnames(expr)); neg_i <- match(g$neg, colnames(expr))
  stop_if(anyNA(c(pos_i, neg_i)), "%s: samples missing from expression matrix", k)
  msg("%s: %s, %d positive vs %d negative", k, g$comparison, length(pos_i), length(neg_i))
  ranked <- rankGenes(expr)

  sets <- lapply(split(gs$entrez, gs$set), function(x) intersect(x, rownames(expr)))
  parts <- lapply(split(gs[set == "hallmark", entrez], gs[set == "hallmark", partition]),
                  function(x) intersect(x, rownames(expr)))

  # check: full-set singscores reproduce the scores used in Stages 1-2
  sc <- rd(inp[[paste0(k, "_scores")]])[method == "singscore"]
  for (s in names(sets)) {
    x <- setNames(score_singscore(ranked, sets[[s]]), colnames(expr))
    ref <- sc[set == s][match(colnames(expr), sample), score]
    stop_if(max(abs(x - ref)) > 1e-9, "%s/%s: recomputed singscore differs from stored scores", k, s)
  }

  # 4. Hallmark partition (plus the two full signatures for reference)
  all_sets <- c(list(`Hallmark (all 42)` = sets$hallmark, `Direct targets (all 9)` = sets$direct), parts)
  part_res[[k]] <- rbindlist(lapply(names(all_sets), function(p) {
    x <- score_singscore(ranked, all_sets[[p]])
    cbind(cohort = k, comparison = g$comparison, part = p, n_genes = length(all_sets[[p]]),
          genes = paste(sym[match(all_sets[[p]], entrez), symbol], collapse = ";"),
          compare_two(x[pos_i], x[neg_i], B, seed))
  }))

  # 2. leave-one-gene-out
  loo_res[[k]] <- rbindlist(lapply(names(sets), function(s) {
    full <- { x <- score_singscore(ranked, sets[[s]]); auc(x[pos_i], x[neg_i]) }
    rbindlist(lapply(sets[[s]], function(id) {
      x <- score_singscore(ranked, setdiff(sets[[s]], id))
      data.table(cohort = k, comparison = g$comparison, set = s, dropped = id, auc = auc(x[pos_i], x[neg_i]), auc_all = full)
    }))
  }))

  # 3. expression-matched random gene-set null (breast cohorts; UCEC was done in Stage 1)
  if (k %in% BREAST) {
    dec <- setNames(cut(rank(rowMeans(expr), ties.method = "first"), 10, labels = FALSE), rownames(expr))
    sig_all <- intersect(unique(gs$entrez), rownames(expr))
    pool <- setdiff(rownames(expr), sig_all)
    pool_by_dec <- split(pool, dec[pool])
    set.seed(seed)        # drawn serially, so results do not depend on the core count
    rand_sets <- lapply(sets, function(ids) {
      by_dec <- split(ids, dec[ids])
      lapply(seq_len(N_RAND), function(i)
        unlist(lapply(names(by_dec), function(d) sample(pool_by_dec[[d]], length(by_dec[[d]])))))
    })
    null_res[[k]] <- rbindlist(lapply(names(rand_sets), function(s) {
      a <- unlist(parallel::mclapply(rand_sets[[s]], function(rs) {
        x <- score_singscore(ranked, rs); auc(x[pos_i], x[neg_i])
      }, mc.cores = snakemake@threads))
      data.table(cohort = k, set = s, iter = seq_along(a), auc = a)
    }))
    null_obs[[k]] <- rbindlist(lapply(names(sets), function(s) {
      x <- score_singscore(ranked, sets[[s]])
      data.table(cohort = k, set = s, n_genes = length(sets[[s]]), observed_auc = auc(x[pos_i], x[neg_i]))
    }))
    msg("%s: random null done", k)
  }
  rm(expr, ranked); invisible(gc())
}

# ---- 4. partition table ----------------------------------------------------------------------
part <- rbindlist(part_res)
print(part[, .(cohort, part, n_genes, auc, auc_ci_lo, auc_ci_hi)])

# ---- 2. leave-one-gene-out table + summary ---------------------------------------------------
loo <- rbindlist(loo_res)
loo <- merge(loo, sym, by.x = "dropped", by.y = "entrez", sort = FALSE)
loo[, partition := fifelse(set == "hallmark", part_of[dropped], NA_character_)]
loo[, delta := auc - auc_all]
loo[, crosses := fifelse(comparison == "P1", (auc_all >= 0.70) != (auc >= 0.70),
                         sign(auc_all - 0.5) != sign(auc - 0.5))]
setorder(loo, cohort, set, delta)
loo_sum <- loo[, .(n_genes = .N, auc_all = auc_all[1], auc_min = min(auc), gene_min = symbol[which.min(auc)],
                   auc_max = max(auc), gene_max = symbol[which.max(auc)],
                   largest_abs_delta = max(abs(delta)), n_crossing = sum(crosses)),
               by = .(cohort, comparison, set)]
print(loo_sum)

# ---- 3. random-null summary (direction-aware empirical p) --------------------------------------
nul <- rbindlist(null_res)
emp <- nul[rbindlist(null_obs), on = .(cohort, set), .(
  n_genes = i.n_genes, observed_auc = i.observed_auc,
  null_median = median(x.auc), null_q025 = quantile(x.auc, 0.025), null_q975 = quantile(x.auc, 0.975),
  direction = fifelse(i.observed_auc > 0.5, "basal-like higher", "basal-like lower"),
  empirical_p = fifelse(i.observed_auc > 0.5, (1 + sum(x.auc >= i.observed_auc)) / (N_RAND + 1),
                                              (1 + sum(x.auc <= i.observed_auc)) / (N_RAND + 1)),
  pct_random_same_side_of_half = fifelse(i.observed_auc > 0.5, mean(x.auc > 0.5), mean(x.auc < 0.5))),
  by = .EACHI]
# observed AUC here must equal the Stage 2 B1 AUC
b1 <- rd(inp$b1)
chk <- merge(emp, b1[method == "singscore", .(cohort, set, auc)], by = c("cohort", "set"))
stop_if(chk[, max(abs(observed_auc - auc))] > 1e-12, "observed AUC differs from Stage 2 B1")
print(emp)

# ---- 1. method agreement -----------------------------------------------------------------------
sc_all <- rbindlist(lapply(COHORTS, function(k) rd(inp[[paste0(k, "_scores")]])[, cohort := k]))
wide <- dcast(sc_all, cohort + set + sample ~ method, value.var = "score")
mpairs <- list(c("singscore", "gsva"), c("singscore", "zmean"), c("gsva", "zmean"))
agree <- wide[, rbindlist(lapply(mpairs, function(m)
  data.table(method_a = m[1], method_b = m[2], n = .N,
             spearman_rho = cor(get(m[1]), get(m[2]), method = "spearman")))), by = .(cohort, set)]
print(agree)

prim1 <- rd(inp$stage1_primary)
concl <- rbind(
  prim1[, .(cohort = "ucec", comparison = "P1", set, method, auc, auc_ci_lo, auc_ci_hi, p_holm = wilcox_p_holm,
            conclusion = fifelse(auc >= 0.70 & auc_ci_lo > 0.50 & wilcox_p_holm < 0.05, "P1 met", "P1 not met"))],
  b1[, .(cohort, comparison = "B1", set, method, auc, auc_ci_lo, auc_ci_hi, p_holm,
         conclusion = fcase(p_holm < 0.05 & auc_ci_lo > 0.5, "basal-like higher",
                            p_holm < 0.05 & auc_ci_hi < 0.5, "basal-like lower",
                            default = "no clear difference"))])
concl[, same_as_singscore := conclusion == conclusion[method == "singscore"], by = .(cohort, set)]
setorder(concl, cohort, set, method)
print(concl)

fwrite(agree, out$agreement, sep = "\t"); fwrite(concl, out$conclusions, sep = "\t")
fwrite(loo, out$loo, sep = "\t"); fwrite(loo_sum, out$loo_summary, sep = "\t")
fwrite(nul, out$null, sep = "\t"); fwrite(emp, out$null_summary, sep = "\t")
fwrite(part, out$partition, sep = "\t")
msg("done")
