# Stage 2 statistics: WNT signature pattern across PAM50 subtypes, TCGA-BRCA (discovery)
# vs METABRIC and SCAN-B (replication). Implements ANALYSIS_PLAN.md section 6.2 and the
# 2026-12-19 clarification (R2 threshold tau >= 4/6; epsilon^2 = H / (n - 1)).
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
inp <- snakemake@input; out <- snakemake@output
seed <- snakemake@config$seed
B <- 2000L
COHORTS <- c("tcga_brca", "metabric", "scanb")            # discovery first
REPL <- c("metabric", "scanb")
PRIMARY <- c("Basal", "Her2", "LumA", "LumB")
TAU_MIN <- 4 / 6                                            # at most one discordant pair of six

rd <- function(f) fread(f, sep = "\t", na.strings = c("", "NA"))
d <- rbindlist(lapply(COHORTS, function(k) {
  sc <- rd(inp[[paste0(k, "_scores")]]); sm <- rd(inp[[paste0(k, "_samples")]])
  stop_if(!setequal(sc$sample, sm$sample), "%s: scores and samples differ", k)
  merge(sc, sm[, .(sample, subtype)], by = "sample")[, cohort := k]
}))
cov <- rbindlist(lapply(COHORTS, function(k) rd(inp[[paste0(k, "_coverage")]])[, cohort := k]))
print(cov)
stop_if(!all(cov$evaluable), "a signature is below minimum coverage in some cohort (plan 3.3)")

# ---- descriptive: every subtype, including Normal-like, claudin-low, NC -------------------
med <- d[!is.na(subtype), .(n = .N, median = median(score), q1 = quantile(score, 0.25), q3 = quantile(score, 0.75)),
         by = .(cohort, set, method, subtype)]
med[, in_primary_analysis := subtype %in% PRIMARY]
setorder(med, cohort, set, method, -median)

dp <- d[subtype %in% PRIMARY]
print(dp[set == "hallmark" & method == "singscore", .N, by = .(cohort, subtype)][order(cohort, subtype)])

# ---- B1: Basal-like vs non-basal (LumA + LumB + Her2) ---------------------------------------
b1 <- dp[, compare_two(score[subtype == "Basal"], score[subtype != "Basal"], B, seed), by = .(cohort, set, method)]
b1[, p_holm := p.adjust(wilcox_p, "holm"), by = method]       # 2 signatures x 3 cohorts = 6 tests
b1[, ci_excludes_half := auc_ci_lo > 0.5 | auc_ci_hi < 0.5]
b1[, role := fifelse(method == "singscore", "primary", "sensitivity")]

# ---- B2: Kruskal-Wallis across the 4 subtypes --------------------------------------------
b2 <- dp[, {
  k <- kruskal.test(score, factor(subtype))
  list(n = .N, H = unname(k$statistic), df = unname(k$parameter), p = k$p.value, epsilon2 = unname(k$statistic) / (.N - 1))
}, by = .(cohort, set, method)]

# ---- B3: order of subtype medians + all 6 pairwise differences ------------------------------
pairs <- combn(PRIMARY, 2)
b3 <- dp[, rbindlist(lapply(seq_len(ncol(pairs)), function(j) {
  a <- score[subtype == pairs[1, j]]; b <- score[subtype == pairs[2, j]]
  w <- suppressWarnings(wilcox.test(a, b, conf.int = TRUE, exact = FALSE))
  data.table(subtype_a = pairs[1, j], subtype_b = pairs[2, j], n_a = length(a), n_b = length(b),
             hl_shift_a_minus_b = unname(w$estimate), hl_ci_lo = w$conf.int[1], hl_ci_hi = w$conf.int[2],
             wilcox_p = w$p.value)
})), by = .(cohort, set, method)]
b3[, p_bh := p.adjust(wilcox_p, "BH"), by = .(cohort, set, method)]

ord <- med[in_primary_analysis == TRUE, .(order = paste(subtype[order(-median)], collapse = " > ")),
           by = .(cohort, set, method)]

# ---- replication rules R1 and R2 ----------------------------------------------------------
medw <- dcast(med[in_primary_analysis == TRUE], set + method + subtype ~ cohort, value.var = "median")
rep <- rbindlist(lapply(REPL, function(k) {
  medw[, {
    tau <- cor(tcga_brca, get(k), method = "kendall")
    pr <- combn(4, 2)
    disc <- sum(sign(tcga_brca[pr[1, ]] - tcga_brca[pr[2, ]]) != sign(get(k)[pr[1, ]] - get(k)[pr[2, ]]))
    list(replication_cohort = k, kendall_tau = tau, discordant_pairs = disc)
  }, by = .(set, method)]
}))
disc_b1 <- b1[cohort == "tcga_brca", .(set, method, d_auc = auc, d_sig = p_holm < 0.05 & ci_excludes_half)]
rep_b1 <- b1[cohort %in% REPL, .(set, method, replication_cohort = cohort, r_auc = auc, r_lo = auc_ci_lo,
                                 r_hi = auc_ci_hi, r_p_holm = p_holm, r_excl = ci_excludes_half)]
rep <- merge(merge(rep, rep_b1, by = c("set", "method", "replication_cohort")), disc_b1, by = c("set", "method"))
rep[, R1 := fifelse(d_sig, sign(r_auc - 0.5) == sign(d_auc - 0.5) & r_excl & r_p_holm < 0.05,
                    !r_excl)]                                  # TCGA not significant -> "same conclusion"
rep[, R2 := kendall_tau >= TAU_MIN - 1e-12]
rep[, replicated := R1 & R2]
verdict <- rep[, .(n_replication_cohorts_ok = sum(replicated),
                   verdict = c("DOES NOT REPLICATE", "PARTIALLY REPLICATES", "REPLICATES")[sum(replicated) + 1]),
               by = .(set, method)]
verdict[, role := fifelse(method == "singscore", "primary", "sensitivity")]
print(rep); print(verdict)

# ---- agreement between the two signatures ---------------------------------------------------
wide <- dcast(d[method == "singscore"], cohort + sample + subtype ~ set, value.var = "score")
agr <- wide[, .(n = .N, spearman_rho = cor(hallmark, direct, method = "spearman")), by = cohort]
dirb1 <- dcast(b1[method == "singscore"], cohort ~ set, value.var = "auc")
agr <- merge(agr, dirb1[, .(cohort, b1_auc_hallmark = hallmark, b1_auc_direct = direct,
                            b1_same_direction = sign(hallmark - 0.5) == sign(direct - 0.5))], by = "cohort")
print(agr)

fwrite(med, out$medians, sep = "\t"); fwrite(b1, out$b1, sep = "\t"); fwrite(b2, out$b2, sep = "\t")
fwrite(b3, out$b3, sep = "\t"); fwrite(ord, out$order, sep = "\t"); fwrite(rep, out$replication, sep = "\t")
fwrite(verdict, out$verdict, sep = "\t"); fwrite(agr, out$agreement, sep = "\t")
msg("done")
