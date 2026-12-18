# Shared helpers. Every rule here implements a decision fixed in ANALYSIS_PLAN.md;
# the section number is given next to each one.

suppressPackageStartupMessages({
  library(data.table)
})

# ---- logging -------------------------------------------------------------
start_log <- function(sm) {
  if (length(sm@log) > 0) {
    con <- file(sm@log[[1]], open = "wt")
    sink(con); sink(con, type = "message")
  }
  options(width = 160, warn = 1)
  msg("rule %s started", sm@rule)
}
msg <- function(fmt, ...) message(format(Sys.time(), "%H:%M:%S"), " | ", sprintf(fmt, ...))
stop_if <- function(cond, fmt, ...) if (isTRUE(cond)) stop(sprintf(fmt, ...), call. = FALSE)

# ---- reading -------------------------------------------------------------
# cBioPortal clinical files start with 4 metadata lines beginning with '#'.
read_cbio_clinical <- function(path) {
  x <- readLines(path)
  x <- x[!startsWith(x, "#")]
  fread(text = paste(x, collapse = "\n"), sep = "\t", quote = "",
        na.strings = c("", "NA", "[Not Available]", "[Not Applicable]", "[Unknown]"))
}

read_gmt_set <- function(path, set_name) {
  for (ln in readLines(path)) {
    f <- strsplit(ln, "\t", fixed = TRUE)[[1]]
    if (f[1] == set_name) return(f[-(1:2)])
  }
  stop("gene set ", set_name, " not found in ", path)
}

# ---- expression pre-processing (plan section 4) -----------------------------
# dt: data.table with an ID column (Entrez) and one column per sample.
prep_expression <- function(dt, id_col, sample_cols, clamp_negative, log_transform,
                            max_missing = 0.20) {
  qc <- list(rows_in = nrow(dt))
  ids <- as.character(dt[[id_col]])
  keep <- !is.na(ids) & ids != "" & ids != "NA"
  qc$rows_no_id <- sum(!keep)
  m <- as.matrix(dt[keep, ..sample_cols])
  storage.mode(m) <- "double"
  ids <- ids[keep]

  frac_na <- rowMeans(is.na(m))
  qc$genes_dropped_missing <- sum(frac_na > max_missing)
  m <- m[frac_na <= max_missing, , drop = FALSE]; ids <- ids[frac_na <= max_missing]
  qc$values_imputed <- sum(is.na(m))
  if (qc$values_imputed > 0) {
    med <- apply(m, 1, median, na.rm = TRUE)
    idx <- which(is.na(m), arr.ind = TRUE)
    m[idx] <- med[idx[, 1]]
  }
  qc$negative_values_set_to_0 <- 0L
  if (clamp_negative) {
    qc$negative_values_set_to_0 <- sum(m < 0)
    m[m < 0] <- 0
  }
  if (log_transform) m <- log2(m + 1)

  # duplicate IDs: keep the row with the highest mean expression
  mu <- rowMeans(m)
  o <- order(ids, -mu)
  m <- m[o, , drop = FALSE]; ids <- ids[o]
  first <- !duplicated(ids)
  qc$duplicate_rows_dropped <- sum(!first)
  m <- m[first, , drop = FALSE]; rownames(m) <- ids[first]
  qc$genes_out <- nrow(m); qc$samples_out <- ncol(m)
  list(mat = m, qc = qc)
}

# ---- scoring (plan section 5) ------------------------------------------------
score_singscore <- function(ranked, ids) {
  singscore::simpleScore(ranked, upSet = ids, centerScore = TRUE)$TotalScore
}
score_zmean <- function(mat, ids) {
  sub <- mat[ids, , drop = FALSE]
  s <- apply(sub, 1, sd)
  sub <- sub[s > 0, , drop = FALSE]          # a constant gene cannot be z-scored
  z <- (sub - rowMeans(sub)) / apply(sub, 1, sd)
  list(score = colMeans(z), dropped_constant = names(s)[s == 0])
}

# ---- statistics (plan section 6.1) ---------------------------------------------
# AUC = P(random positive > random negative) + 0.5 * P(tie) = Mann-Whitney U / (n1 * n0)
auc <- function(pos, neg) {
  r <- rank(c(pos, neg))
  n1 <- length(pos); n0 <- length(neg)
  (sum(r[seq_len(n1)]) - n1 * (n1 + 1) / 2) / (n1 * n0)
}
boot_auc_ci <- function(pos, neg, B, seed) {
  set.seed(seed)
  b <- vapply(seq_len(B), function(i)
    auc(sample(pos, replace = TRUE), sample(neg, replace = TRUE)), numeric(1))
  unname(quantile(b, c(0.025, 0.975)))
}
compare_two <- function(pos, neg, B, seed) {
  w <- suppressWarnings(wilcox.test(pos, neg, conf.int = TRUE, exact = FALSE))
  ci <- boot_auc_ci(pos, neg, B, seed)
  data.table(n_pos = length(pos), n_neg = length(neg),
             median_pos = median(pos), median_neg = median(neg),
             auc = auc(pos, neg), auc_ci_lo = ci[1], auc_ci_hi = ci[2],
             hl_shift = unname(w$estimate), hl_ci_lo = w$conf.int[1], hl_ci_hi = w$conf.int[2],
             wilcox_p = w$p.value)
}
