# Stage 2 figures (static PNG). Validated categorical slots: blue #257de0, orange #f47230,
# aqua #00b894 (first three: pass all-pairs CVD checks); text inks #191919 / #666666.
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
suppressPackageStartupMessages({ library(ggplot2) })
inp <- snakemake@input; out <- snakemake@output
INK <- "#191919"; INK2 <- "#666666"; GRID <- "#e8e8e8"; MUTED <- "#a6a6a6"
COH <- c(tcga_brca = "TCGA-BRCA (discovery)", metabric = "METABRIC (replication)", scanb = "SCAN-B (replication)")
COL_COH <- setNames(c("#257de0", "#f47230", "#00b894"), COH)
SET_LAB <- c(hallmark = "Hallmark WNT/\u03b2-catenin", direct = "Direct targets")
COL_SET <- setNames(c("#257de0", "#f47230"), SET_LAB)
PRIMARY <- c("Basal", "Her2", "LumA", "LumB")
SUB_ORDER <- c(PRIMARY, "Normal", "claudin-low", "NC")
theme_set(theme_minimal(base_size = 11) + theme(
  text = element_text(colour = INK), axis.text = element_text(colour = INK2),
  plot.subtitle = element_text(colour = INK2, size = 9.5), plot.caption = element_text(colour = INK2, size = 8),
  panel.grid.major = element_line(colour = GRID, linewidth = 0.3), panel.grid.minor = element_blank(),
  strip.text = element_text(colour = INK, face = "bold", hjust = 0), legend.position = "top"))
rd <- function(f) fread(f, sep = "\t", na.strings = c("", "NA"))
fmt_p <- function(p) ifelse(p < 1e-3, formatC(p, format = "e", digits = 1), formatC(p, format = "f", digits = 3))

d <- rbindlist(lapply(names(COH), function(k)
  merge(rd(inp[[paste0(k, "_scores")]]), rd(inp[[paste0(k, "_samples")]])[, .(sample, subtype)], by = "sample")[, cohort := k]))
d <- d[method == "singscore" & !is.na(subtype)]
d[, coh := factor(COH[cohort], levels = COH)]
d[, set_lab := factor(SET_LAB[set], levels = SET_LAB)]
d[, subtype := factor(subtype, levels = intersect(SUB_ORDER, unique(subtype)))]
d[, role := factor(fcase(subtype == "Basal", "Basal-like", subtype %in% PRIMARY, "Non-basal (LumA, LumB, Her2)",
                         default = "Descriptive only"), levels = c("Basal-like", "Non-basal (LumA, LumB, Her2)", "Descriptive only"))]
b1 <- rd(inp$b1)

# 1. score distributions by subtype --------------------------------------------------------
lab <- b1[method == "singscore", .(coh = factor(COH[cohort], levels = COH), set_lab = factor(SET_LAB[set], levels = SET_LAB),
                                   lab = sprintf("Basal vs non-basal AUC %.2f [%.2f\u2013%.2f]", auc, auc_ci_lo, auc_ci_hi))]
n_lab <- d[, .N, by = .(coh, set_lab, subtype)]
p1 <- ggplot(d, aes(subtype, score)) +
  geom_point(aes(colour = role), position = position_jitter(width = 0.2, height = 0, seed = 1),
             size = 0.6, alpha = 0.35, stroke = 0) +
  geom_boxplot(fill = NA, outlier.shape = NA, width = 0.55, linewidth = 0.45, colour = INK) +
  geom_text(data = n_lab, aes(subtype, -Inf, label = N), vjust = -0.5, size = 2.6, colour = INK2) +
  geom_text(data = lab, aes(x = 0.5, y = Inf, label = lab), hjust = 0, vjust = 1.3, size = 2.9, colour = INK) +
  facet_grid(coh ~ set_lab, scales = "free", space = "free_x") +
  scale_colour_manual(values = c("Basal-like" = "#f47230", "Non-basal (LumA, LumB, Her2)" = "#257de0",
                                 "Descriptive only" = MUTED), name = NULL) +
  scale_y_continuous(expand = expansion(mult = c(0.12, 0.2))) +
  scale_x_discrete(labels = c("claudin-low" = "Claudin-\nlow", "Normal" = "Normal-\nlike")) +
  guides(colour = guide_legend(override.aes = list(size = 3, alpha = 1))) +
  labs(x = "PAM50 subtype", y = "singscore",
       title = "WNT signature scores across breast cancer subtypes",
       subtitle = "Normal-like, METABRIC claudin-low and NC are shown but excluded from the pre-registered tests",
       caption = "Numbers under boxes: tumours per subtype. AUC = P(random basal-like tumour scores higher than random non-basal); 95% bootstrap CI.") +
  theme(strip.text.y = element_text(angle = 0, hjust = 0))
ggsave(out$subtypes, p1, width = 10, height = 9, dpi = 200, bg = "white")

# 2. B1 effect sizes, all methods ---------------------------------------------------------
f <- copy(b1)
f[, coh := factor(COH[cohort], levels = rev(COH))]
f[, set_lab := factor(SET_LAB[set], levels = SET_LAB)]
f[, method_lab := factor(c(singscore = "singscore (primary)", gsva = "GSVA", zmean = "mean z-score")[method],
                         levels = c("singscore (primary)", "GSVA", "mean z-score"))]
p2 <- ggplot(f, aes(auc, coh, colour = set_lab)) +
  geom_vline(xintercept = 0.5, colour = INK2, linewidth = 0.4) +
  geom_linerange(aes(xmin = auc_ci_lo, xmax = auc_ci_hi), linewidth = 2, position = position_dodge(0.6)) +
  geom_point(size = 2.8, position = position_dodge(0.6), stroke = 0) +
  facet_wrap(~ method_lab, nrow = 1) +
  scale_colour_manual(values = COL_SET, name = NULL) +
  scale_x_continuous(limits = c(0, 1), breaks = c(0, 0.25, 0.5, 0.75, 1)) +
  labs(x = "AUC, basal-like vs non-basal (0.5 = no difference; > 0.5 = basal-like higher)", y = NULL,
       title = "Is the basal-like difference reproduced in every cohort?",
       caption = "Point: AUC; bar: 95% bootstrap CI.")
ggsave(out$b1, p2, width = 10, height = 3.8, dpi = 200, bg = "white")

# 3. subtype order: within-cohort standardised medians ---------------------------------------
z <- d[subtype %in% PRIMARY]
z[, zscore := (score - mean(score)) / sd(score), by = .(cohort, set)]
zm <- z[, .(median_z = median(zscore)), by = .(coh, set_lab, subtype)]
zm[, subtype := factor(subtype, levels = PRIMARY)]
ends <- zm[subtype == "LumB"]
# push line-end labels apart (minimum vertical gap) so they never overlap
ends[, label_y := {
  o <- order(median_z); y <- median_z[o]; gap <- 0.09 * diff(range(zm$median_z))
  for (i in seq_along(y)[-1]) y[i] <- max(y[i], y[i - 1] + gap)
  y[order(o)]
}, by = set_lab]
p3 <- ggplot(zm, aes(subtype, median_z, colour = coh, group = coh)) +
  geom_hline(yintercept = 0, colour = INK2, linewidth = 0.3) +
  geom_line(linewidth = 0.8) + geom_point(size = 2.6, stroke = 0) +
  geom_text(data = ends, aes(y = label_y, label = sub(" \\(.*", "", coh)), hjust = -0.15, size = 3, colour = INK, show.legend = FALSE) +
  facet_wrap(~ set_lab) +
  scale_colour_manual(values = COL_COH, name = NULL) +
  scale_x_discrete(expand = expansion(add = c(0.4, 1.3))) +
  labs(x = "PAM50 subtype", y = "median score (z-scored within cohort)",
       title = "Subtype pattern in each cohort",
       subtitle = "Scores standardised within each cohort so the three platforms share one scale")
ggsave(out$order, p3, width = 9, height = 4.5, dpi = 200, bg = "white")
msg("done")
