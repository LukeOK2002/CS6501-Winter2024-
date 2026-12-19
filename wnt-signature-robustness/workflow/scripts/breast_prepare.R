# Stage 2 preparation for one breast cohort (tcga_brca, metabric or scanb).
# Implements ANALYSIS_PLAN.md sections 3.3 (gene matching) and 4 (pre-processing).
# Output: expression matrix (rows = Entrez IDs for signature genes), per-sample subtype table, QC.
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
inp <- snakemake@input; out <- snakemake@output
cohort <- snakemake@params$cohort
PRIMARY <- c("Basal", "Her2", "LumA", "LumB")
gs <- fread(inp$gene_sets, sep = "\t", colClasses = c(entrez = "character"))
sig <- unique(gs[, .(entrez, symbol)])
qc <- list(cohort = cohort)
mapping <- NULL

summ <- function(m) { q <- quantile(m, c(0, 0.01, 0.5, 0.99, 1), na.rm = TRUE); paste(names(q), signif(q, 4), collapse = " ") }

if (cohort == "tcga_brca") {
  # ---- TCGA-BRCA PanCanAtlas: same rules as TCGA-UCEC -----------------------------------
  rna <- fread(inp$rna, sep = "\t", quote = "")
  stop_if(!all(c("Hugo_Symbol", "Entrez_Gene_Id") == names(rna)[1:2]), "unexpected first columns")
  samples <- names(rna)[-(1:2)]
  qc$samples_in_file <- length(samples)
  samples <- samples[substr(samples, 14, 15) == "01"]
  stop_if(anyDuplicated(substr(samples, 1, 12)) > 0, "more than one primary tumour per patient")
  pe <- prep_expression(rna, "Entrez_Gene_Id", samples, clamp_negative = TRUE, log_transform = TRUE)
  pat <- read_cbio_clinical(inp$clin_patient)
  stop_if(!all(c("PATIENT_ID", "SUBTYPE") %in% names(pat)), "patient file lacks PATIENT_ID/SUBTYPE")
  ann <- data.table(sample = samples, patient = substr(samples, 1, 12))
  ann <- merge(ann, pat[, .(patient = PATIENT_ID, subtype_raw = SUBTYPE)], by = "patient", all.x = TRUE)
  ann[, subtype := c(BRCA_LumA = "LumA", BRCA_LumB = "LumB", BRCA_Her2 = "Her2",
                     BRCA_Basal = "Basal", BRCA_Normal = "Normal")[subtype_raw]]
  ann[, platform := "Illumina HiSeq RNA-seq (RSEM, EB++)"]

} else if (cohort == "metabric") {
  # ---- METABRIC: Illumina HT-12 log2 intensities as deposited --------------------------------
  rna <- fread(inp$rna, sep = "\t", quote = "")
  stop_if(!all(c("Hugo_Symbol", "Entrez_Gene_Id") == names(rna)[1:2]), "unexpected first columns")
  samples <- names(rna)[-(1:2)]
  qc$samples_in_file <- length(samples)
  pat <- read_cbio_clinical(inp$clin_patient)
  stop_if(!all(c("PATIENT_ID", "CLAUDIN_SUBTYPE") %in% names(pat)), "patient file lacks CLAUDIN_SUBTYPE")
  smp <- read_cbio_clinical(inp$clin_sample)
  stop_if(!all(smp$SAMPLE_ID == smp$PATIENT_ID), "METABRIC SAMPLE_ID != PATIENT_ID")
  ann <- merge(data.table(sample = samples), pat[, .(sample = PATIENT_ID, subtype_raw = CLAUDIN_SUBTYPE)],
               by = "sample", all.x = TRUE)
  qc$samples_without_subtype <- ann[is.na(subtype_raw), .N]
  ann <- ann[!is.na(subtype_raw)]            # plan 4: samples with expression and a CLAUDIN_SUBTYPE call
  ann[, subtype := subtype_raw]              # values: Basal Her2 LumA LumB Normal claudin-low NC
  ann[, platform := "Illumina HT-12 v3 microarray"]
  pe <- prep_expression(rna, "Entrez_Gene_Id", ann$sample, clamp_negative = FALSE, log_transform = FALSE)

} else if (cohort == "scanb") {
  # ---- SCAN-B GSE96058: log2(FPKM + 0.1) on gene symbols ------------------------------------
  sm <- rbindlist(lapply(c(inp$series_1, inp$series_2), function(f) {
    x <- strsplit(readLines(gzfile(f)), "\t", fixed = TRUE)
    tags <- vapply(x, `[`, "", 1)                    # NA for blank lines; which() drops them
    get_row <- function(tag) lapply(x[which(tags == tag)], function(r) gsub('"', "", r[-1]))
    title <- get_row("!Sample_title")[[1]]
    ch <- get_row("!Sample_characteristics_ch1")
    stop_if(any(lengths(ch) != length(title)), "%s: a characteristics row does not have one value per sample", basename(f))
    field <- function(name) {
      hit <- Filter(function(r) all(startsWith(r, paste0(name, ": "))), ch)
      stop_if(length(hit) != 1, "series matrix %s: field '%s' found %d times", basename(f), name, length(hit))
      sub(paste0("^", name, ": "), "", hit[[1]])
    }
    data.table(sample = title, subtype_raw = field(snakemake@config$columns$scanb_subtype_field),
               platform = field(snakemake@config$columns$scanb_platform_field))
  }))
  qc$series_matrix_samples <- nrow(sm)
  is_rep <- grepl(snakemake@config$columns$scanb_replicate_pattern, sm$sample)
  qc$technical_replicates_dropped <- sum(is_rep)
  ann <- sm[!is_rep]
  stop_if(anyDuplicated(ann$sample) > 0, "duplicate SCAN-B sample titles")
  ann[, subtype := subtype_raw]

  rna <- fread(cmd = paste("gzip -cd", shQuote(inp$rna)), sep = ",", header = TRUE)
  setnames(rna, 1, "symbol")
  qc$samples_in_file <- ncol(rna) - 1
  stop_if(!all(ann$sample %in% names(rna)), "series-matrix samples missing from expression file: %s",
          paste(head(setdiff(ann$sample, names(rna))), collapse = ", "))
  extra <- setdiff(names(rna)[-1], sm$sample)
  stop_if(length(extra) > 0, "expression columns not in the series matrices: %s", paste(head(extra), collapse = ", "))
  pe <- prep_expression(rna, "symbol", ann$sample, clamp_negative = FALSE, log_transform = FALSE)

  # signature genes: match on symbol; if absent, use an NCBI synonym only if exactly one is present
  gi <- fread(cmd = paste("gzip -cd", shQuote(inp$gene_info)), sep = "\t", quote = "",
              select = c("GeneID", "Symbol", "Synonyms"), colClasses = "character")
  rn <- rownames(pe$mat)
  mapping <- rbindlist(lapply(seq_len(nrow(sig)), function(i) {
    e <- sig$entrez[i]; s <- sig$symbol[i]
    if (s %in% rn) return(data.table(entrez = e, symbol = s, matched_row = s, rule = "symbol"))
    syn <- setdiff(unlist(strsplit(gi[GeneID == e, Synonyms], "|", fixed = TRUE)), "-")
    hit <- intersect(syn, rn)
    if (length(hit) == 1) return(data.table(entrez = e, symbol = s, matched_row = hit, rule = "NCBI synonym"))
    data.table(entrez = e, symbol = s, matched_row = NA_character_,
               rule = sprintf("not found (%d synonyms present)", length(hit)))
  }))
  print(mapping[rule != "symbol"])
  m <- mapping[!is.na(matched_row)]
  idx <- match(m$matched_row, rn)
  stop_if(anyDuplicated(idx) > 0, "two signature genes map to the same SCAN-B row")
  rn[idx] <- m$entrez                    # signature rows renamed to Entrez; others keep symbols
  rownames(pe$mat) <- rn
  stop_if(anyDuplicated(rn) > 0, "duplicate row names after renaming")
}

# ---- common checks and output ------------------------------------------------------------
expr <- pe$mat
qc <- c(qc, setNames(pe$qc, paste0("expr_", names(pe$qc))))
qc$value_quantiles <- summ(expr)
ann[, in_primary_analysis := subtype %in% PRIMARY]
qc$n_primary_analysis <- ann[in_primary_analysis == TRUE, .N]
cat("\nSubtype counts:\n"); print(ann[, .N, by = .(subtype_raw, subtype)][order(subtype)])
if (cohort == "scanb") { cat("\nPlatform x subtype:\n"); print(ann[, table(platform, subtype)]) }
cat("\nQC:\n"); str(qc)
stop_if(!identical(sort(ann$sample), sort(colnames(expr))), "annotation and expression samples differ")
setorder(ann, sample)
saveRDS(expr[, ann$sample], out$expr)
fwrite(ann[, .(sample, subtype_raw, subtype, in_primary_analysis, platform)], out$samples, sep = "\t")
fwrite(data.table(metric = names(qc), value = vapply(qc, as.character, "")), out$qc, sep = "\t")
if (!is.null(mapping)) fwrite(mapping, out$mapping, sep = "\t") else
  fwrite(data.table(entrez = sig$entrez, symbol = sig$symbol, matched_row = sig$entrez, rule = "Entrez ID"), out$mapping, sep = "\t")
msg("done")
