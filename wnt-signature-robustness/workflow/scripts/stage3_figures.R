# Stage 3 figures (static PNG). Same palette and theme as Stages 1-2: validated categorical slots
# blue #257de0, orange #f47230, aqua #00b894; text inks #191919 / #666666.
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
suppressPackageStartupMessages({ library(ggplot2) })
inp <- snakemake@input; out <- snakemake@output
INK <- "#191919"; INK2 <- "#666666"; GRID <- "#e8e8e8"; MUTED <- "#a6a6a6"
COH <- c(ucec = "TCGA-UCEC\nhotspot vs wild-type (P1)", tcga_brca = "TCGA-BRCA\nbasal-like vs rest (B1)",
         metabric = "METABRIC\nbasal-like vs rest (B1)", scanb = "SCAN-B\nbasal-like vs rest (B1)")
SET_LAB <- c(hallmark = "Hallmark WNT/\u03b2-catenin", direct = "Direct targets")
theme_set(theme_minimal(base_size = 11) + theme(
  text = element_text(colour = INK), axis.text = element_text(colour = INK2),
  plot.subtitle = element_text(colour = INK2, size = 9.5), plot.caption = element_text(colour = INK2, size = 8),
  panel.grid.major = element_line(colour = GRID, linewidth = 0.3), panel.grid.minor = element_blank(),
  strip.text = element_text(colour = INK, face = "bold", hjust = 0), legend.position = "top"))
rd <- function(f) fread(f, sep = "\t", na.strings = c("", "NA"))
fmt_p <- function(p) ifelse(p < 1e-3, formatC(p, format = "e", digits = 1), formatC(p, format = "f", digits = 3))

# 1. random gene-set null for B1 -------------------------------------------------------------
nul <- rd(inp$null); emp <- rd(inp$null_summary)
add_labels <- function(x) x[, `:=`(coh = factor(COH[cohort], levels = COH[-1]),
                                   set_lab = factor(SET_LAB[set], levels = SET_LAB))]
add_labels(nul); add_labels(emp)
rng <- nul[, .(lo = min(auc), hi = max(auc)), by = .(cohort, set)]
emp <- merge(emp, rng, by = c("cohort", "set"))
emp[, right := (observed_auc - pmin(lo, observed_auc)) / (pmax(hi, observed_auc) - pmin(lo, observed_auc)) > 0.5]
emp[, lab := sprintf("observed %.2f\nrandom median %.2f\nempirical p %s", observed_auc, null_median, fmt_p(empirical_p))]
p1 <- ggplot(nul, aes(auc)) +
  geom_histogram(binwidth = 0.01, fill = "#257de0", colour = "white", linewidth = 0.2) +
  geom_vline(xintercept = 0.5, colour = INK2, linewidth = 0.3, linetype = "dashed") +
  geom_vline(data = emp, aes(xintercept = observed_auc), colour = "#f47230", linewidth = 0.8) +
  geom_label(data = emp, aes(x = observed_auc, y = Inf, label = lab, hjust = ifelse(right, 1.05, -0.05)),
             vjust = 1.1, size = 2.8, colour = INK, lineheight = 0.95, fill = "white", border.colour = NA,
             label.padding = unit(0.15, "lines")) +
  facet_grid(set_lab ~ coh, scales = "free_x") +
  scale_y_continuous(expand = expansion(mult = c(0, 0.45))) +
  labs(x = "AUC, basal-like vs rest, of a random gene set", y = "random gene sets",
       title = "Would any gene set of this size show the basal-like difference?",
       subtitle = "1,000 random gene sets per panel, each signature gene replaced by a gene of the same mean-expression decile",
       caption = "Orange line: the real signature. Dashed line: AUC 0.5 (no difference). Empirical p counts random sets at least as extreme in the observed direction.") +
  theme(strip.text.y = element_text(angle = 0, hjust = 0))
ggsave(out$null, p1, width = 10.5, height = 5.2, dpi = 200, bg = "white")

# 2. Hallmark partition ---------------------------------------------------------------------
pt <- rd(inp$partition)
PART_LAB <- c("Hallmark (all 42)" = "Hallmark, all 42 genes", "H-target" = "H-target: AXIN2, LEF1, NKD1, TCF7",
              "H-Notch" = "H-Notch: 13 Notch-pathway genes", "H-other" = "H-other: remaining 25 genes",
              "Direct targets (all 9)" = "Direct targets, all 9 genes")
pt[, part_lab := factor(PART_LAB[part], levels = rev(PART_LAB))]
pt[, kind := factor(fcase(part == "Hallmark (all 42)", "Hallmark, full set", part == "Direct targets (all 9)", "Direct targets, full set",
                          default = "Hallmark, one part"), levels = c("Hallmark, full set", "Hallmark, one part", "Direct targets, full set"))]
pt[, coh := factor(COH[cohort], levels = COH)]
p2 <- ggplot(pt, aes(auc, part_lab, colour = kind)) +
  geom_vline(xintercept = 0.5, colour = INK2, linewidth = 0.4) +
  geom_linerange(aes(xmin = auc_ci_lo, xmax = auc_ci_hi), linewidth = 2) +
  geom_point(size = 2.8, stroke = 0) +
  facet_wrap(~ coh, nrow = 1) +
  scale_colour_manual(values = c("Hallmark, full set" = "#257de0", "Hallmark, one part" = "#00b894",
                                 "Direct targets, full set" = "#f47230"), name = NULL) +
  scale_x_continuous(limits = c(0, 1), breaks = c(0, 0.5, 1)) +
  labs(x = "AUC (0.5 = no difference; > 0.5 = first group higher)", y = NULL,
       title = "Which part of the Hallmark set carries each result?",
       subtitle = "Each part scored on its own with singscore",
       caption = "Point: AUC; bar: 95% bootstrap CI. Descriptive only (no tests).")
ggsave(out$partition, p2, width = 11, height = 3.8, dpi = 200, bg = "white")

# 3. leave-one-gene-out ------------------------------------------------------------------------
loo <- rd(inp$loo)
loo[, coh := factor(COH[cohort], levels = COH)]
loo[, set_lab := factor(SET_LAB[set], levels = rev(SET_LAB))]
full <- unique(loo[, .(coh, set_lab, auc_all)])
top <- loo[, .SD[which.max(abs(delta))], by = .(coh, set_lab)]
top[, lab := sprintf("without %s", symbol)]
set.seed(1)
p3 <- ggplot(loo, aes(auc, set_lab)) +
  geom_vline(xintercept = 0.5, colour = INK2, linewidth = 0.4) +
  geom_point(position = position_jitter(width = 0, height = 0.12, seed = 1), colour = "#257de0",
             size = 1.6, alpha = 0.6, stroke = 0) +
  geom_point(data = full, aes(auc_all, set_lab), shape = 124, size = 7, colour = INK) +
  geom_label(data = top, aes(label = lab, hjust = ifelse(auc > 0.5, 1, 0)), vjust = -0.9, size = 2.7, colour = INK,
             fill = "white", border.colour = NA, label.padding = unit(0.1, "lines")) +
  facet_wrap(~ coh, nrow = 1) +
  scale_x_continuous(limits = c(0, 1), breaks = c(0, 0.5, 1)) +
  labs(x = "AUC with one gene left out", y = NULL,
       title = "Does any single gene drive a result?",
       subtitle = "Each dot: the signature re-scored without one of its genes. Black tick: all genes.",
       caption = "The gene whose removal changes the AUC most is labelled.")
ggsave(out$loo, p3, width = 11, height = 3.4, dpi = 200, bg = "white")
msg("done")
