# Stage 1 figures (static PNG). Colours: validated categorical slots 1-3 of the reference
# palette (blue #257de0, orange #f47230, aqua #00b894); text inks #191919 / #666666.
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
suppressPackageStartupMessages({ library(ggplot2); library(patchwork) })
inp <- snakemake@input; out <- snakemake@output

INK <- "#191919"; INK2 <- "#666666"; GRID <- "#e8e8e8"
COL_GROUP <- c("Wild-type" = "#257de0", "Exon 3 hotspot" = "#f47230")
COL_SET <- c("Hallmark only" = "#257de0", "Direct only" = "#f47230", "Both sets" = "#00b894")
SET_LAB <- c(hallmark = "Hallmark WNT/\u03b2-catenin (42 genes)", direct = "Direct targets (9 genes)")
theme_set(theme_minimal(base_size = 11) + theme(
  text = element_text(colour = INK), axis.text = element_text(colour = INK2),
  plot.subtitle = element_text(colour = INK2, size = 9.5), plot.caption = element_text(colour = INK2, size = 8),
  panel.grid.major = element_line(colour = GRID, linewidth = 0.3), panel.grid.minor = element_blank(),
  strip.text = element_text(colour = INK, face = "bold", hjust = 0), legend.position = "top"))

sc  <- fread(inp$scores, sep = "\t")[method == "singscore"]
grp <- fread(inp$groups, sep = "\t", na.strings = c("", "NA"))
dec <- fread(inp$decision, sep = "\t")
d <- merge(sc, grp, by = "sample")[group %in% c("hotspot", "wildtype")]
d[, g := factor(fifelse(group == "hotspot", "Exon 3 hotspot", "Wild-type"), levels = names(COL_GROUP))]
d[, set_lab := factor(SET_LAB[set], levels = SET_LAB)]
n_lab <- d[, .N, by = .(set_lab, g)]
fmt_p <- function(p) ifelse(p < 1e-3, formatC(p, format = "e", digits = 1), formatC(p, format = "f", digits = 3))
ann <- dec[, .(set_lab = factor(SET_LAB[set], levels = SET_LAB),
               lab = sprintf("AUC %.2f [%.2f\u2013%.2f]\nHolm p %s \u00b7 %s", auc, auc_ci_lo, auc_ci_hi,
                             fmt_p(wilcox_p_holm), final))]

# 1. score distributions ------------------------------------------------------------------
p1 <- ggplot(d, aes(g, score, colour = g)) +
  geom_point(position = position_jitter(width = 0.18, height = 0, seed = 1), size = 1.1, alpha = 0.55, stroke = 0) +
  geom_boxplot(fill = NA, outlier.shape = NA, width = 0.45, linewidth = 0.5, colour = INK) +
  geom_text(data = n_lab, aes(g, -Inf, label = paste0("n = ", N)), vjust = -0.6, size = 3.2, colour = INK2, inherit.aes = FALSE) +
  geom_text(data = ann, aes(x = 0.5, y = Inf, label = lab), hjust = 0, vjust = 1.2, size = 3, colour = INK, inherit.aes = FALSE) +
  facet_wrap(~ set_lab, scales = "free_y") +
  scale_colour_manual(values = COL_GROUP, guide = "none") +
  scale_y_continuous(expand = expansion(mult = c(0.12, 0.25))) +
  labs(x = NULL, y = "singscore (higher = signature genes ranked higher)",
       title = "Positive control: WNT signature scores in TCGA-UCEC by CTNNB1 status",
       subtitle = "Primary tumours; hotspot = codons 32\u201345, FILTER PASS; wild-type = no non-silent CTNNB1 call",
       caption = "Boxes: median and IQR. AUC = P(random hotspot tumour scores higher than random wild-type); 95% bootstrap CI.")
ggsave(out$scores, p1, width = 8.5, height = 5, dpi = 200, bg = "white")

# 2. by molecular subtype (shows the confounding structure) ---------------------------------
ds <- d[!is.na(subtype)]
ds[, subtype := sub("^UCEC_", "", subtype)]
n2 <- ds[, .N, by = .(set_lab, subtype, g)]
p2 <- ggplot(ds, aes(subtype, score, colour = g)) +
  geom_point(position = position_jitterdodge(jitter.width = 0.15, dodge.width = 0.7, seed = 1),
             size = 1, alpha = 0.55, stroke = 0) +
  geom_boxplot(aes(group = interaction(subtype, g)), position = position_dodge(0.7), fill = NA,
               outlier.shape = NA, width = 0.55, linewidth = 0.45, colour = INK) +
  geom_text(data = n2, aes(subtype, -Inf, label = N, group = g), position = position_dodge(0.7),
            vjust = -0.5, size = 2.8, colour = INK2, inherit.aes = FALSE) +
  facet_wrap(~ set_lab, scales = "free_y") +
  scale_colour_manual(values = COL_GROUP, name = NULL) +
  scale_y_continuous(expand = expansion(mult = c(0.12, 0.05))) +
  labs(x = "TCGA molecular subtype", y = "singscore", title = "Scores within each molecular subtype",
       caption = "Numbers under boxes: tumours per group.") +
  guides(colour = guide_legend(override.aes = list(size = 3, alpha = 1)))
ggsave(out$subtype, p2, width = 9, height = 5, dpi = 200, bg = "white")

# 3. random gene-set null ---------------------------------------------------------------
nul <- fread(inp$null, sep = "\t")
nul[, set_lab := factor(SET_LAB[set], levels = SET_LAB)]
obs <- dec[, .(set_lab = factor(SET_LAB[set], levels = SET_LAB), auc,
               lab = sprintf("observed %.2f\nempirical p %s", auc, fmt_p(empirical_p)))]
p3 <- ggplot(nul, aes(auc)) +
  geom_histogram(binwidth = 0.01, fill = "#257de0", colour = "white", linewidth = 0.2) +
  geom_vline(data = obs, aes(xintercept = auc), colour = INK, linewidth = 0.6) +
  geom_text(data = obs, aes(x = auc, y = Inf, label = lab), hjust = 1.05, vjust = 1.3, size = 3, colour = INK) +
  facet_wrap(~ set_lab) +
  labs(x = "AUC (hotspot vs wild-type) of a random gene set", y = "random gene sets",
       title = "Is the separation specific to the signature genes?",
       subtitle = "1,000 random gene sets of the same size, each gene matched on mean expression decile")
ggsave(out$null, p3, width = 8.5, height = 4, dpi = 200, bg = "white")

# 4. per-gene differences -----------------------------------------------------------------
ge <- fread(inp$genes, sep = "\t")
ge[, membership := factor(fcase(sets == "direct+hallmark", "Both sets", sets == "direct", "Direct only",
                                default = "Hallmark only"), levels = names(COL_SET))]
ge[, sig := factor(fifelse(p_bh < 0.05, "BH-adjusted p < 0.05", "not significant"),
                   levels = c("BH-adjusted p < 0.05", "not significant"))]
ge[, symbol := factor(symbol, levels = rev(ge[order(-log2fc), symbol]))]
p4 <- ggplot(ge, aes(log2fc, symbol, colour = membership, shape = sig)) +
  geom_vline(xintercept = 0, colour = INK2, linewidth = 0.4) +
  geom_point(size = 2.6, stroke = 0.9) +
  scale_colour_manual(values = COL_SET, name = NULL) +
  scale_shape_manual(values = c("BH-adjusted p < 0.05" = 16, "not significant" = 1), name = NULL) +
  guides(colour = guide_legend(order = 1), shape = guide_legend(order = 2)) +
  labs(x = "log2 fold change, hotspot vs wild-type (difference of mean log2 expression)", y = NULL,
       title = "Which genes move with CTNNB1 hotspot mutation?") +
  theme(panel.grid.major.y = element_blank(), legend.box = "vertical", legend.spacing.y = unit(0, "pt"),
        legend.margin = margin(0, 0, 0, 0), axis.text.y = element_text(size = 8))
ggsave(out$genes, p4, width = 6.5, height = 9, dpi = 200, bg = "white")
msg("done")
