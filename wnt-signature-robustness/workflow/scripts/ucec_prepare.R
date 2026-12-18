# Stage 1 preparation: TCGA-UCEC expression + CTNNB1 group assignment.
# Implements ANALYSIS_PLAN.md sections 4 and 6.1 ("Groups").
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)
inp <- snakemake@input; out <- snakemake@output
qc <- list()

# ---- expression ----------------------------------------------------------------
rna <- fread(inp$rna, sep = "\t", quote = "")
stop_if(!all(c("Hugo_Symbol", "Entrez_Gene_Id") == names(rna)[1:2]),
        "unexpected first columns: %s", paste(names(rna)[1:2], collapse = ", "))
samples <- names(rna)[-(1:2)]
qc$rna_samples_in_file <- length(samples)
is_primary <- substr(samples, 14, 15) == "01"          # TCGA barcode sample type 01 = primary tumour
qc$rna_samples_not_primary <- sum(!is_primary)
samples <- samples[is_primary]
patients <- substr(samples, 1, 12)
stop_if(anyDuplicated(patients) > 0, "more than one primary tumour per patient")
msg("RNA: %d primary-tumour samples", length(samples))

# check the gene-set Entrez/symbol pairing against this file's own mapping
gs <- fread(inp$gene_sets, sep = "\t", colClasses = c(entrez = "character"))
map <- unique(rna[, .(Hugo_Symbol, Entrez_Gene_Id = as.character(Entrez_Gene_Id))])
chk <- merge(unique(gs[, .(symbol, entrez)]), map, by.x = "entrez", by.y = "Entrez_Gene_Id", all.x = TRUE)
chk[, ok := is.na(Hugo_Symbol) | Hugo_Symbol == symbol]
if (any(!chk$ok)) { print(chk[ok == FALSE]); stop("gene-set symbol/Entrez pairing disagrees with expression file") }
qc$signature_genes_missing_from_rna <- paste(chk[is.na(Hugo_Symbol), symbol], collapse = ";")

pe <- prep_expression(rna, "Entrez_Gene_Id", samples, clamp_negative = TRUE, log_transform = TRUE)
qc <- c(qc, setNames(pe$qc, paste0("expr_", names(pe$qc))))
expr <- pe$mat
msg("expression matrix: %d genes x %d samples", nrow(expr), ncol(expr))

# ---- clinical ------------------------------------------------------------------
pat <- read_cbio_clinical(inp$clin_patient)
smp <- read_cbio_clinical(inp$clin_sample)
for (col in c("PATIENT_ID", "SUBTYPE")) stop_if(!col %in% names(pat), "patient file lacks %s", col)
for (col in c("SAMPLE_ID", "CANCER_TYPE_DETAILED")) stop_if(!col %in% names(smp), "sample file lacks %s", col)
ann <- data.table(sample = samples, patient = patients)
ann <- merge(ann, pat[, .(patient = PATIENT_ID, subtype = SUBTYPE)], by = "patient", all.x = TRUE)
ann <- merge(ann, smp[, .(sample = SAMPLE_ID, histology = CANCER_TYPE_DETAILED)], by = "sample", all.x = TRUE)
print(ann[, .N, by = subtype][order(subtype)])
print(ann[, .N, by = histology][order(-N)])

# ---- MC3 mutations ------------------------------------------------------------
mc3_samples <- unique(substr(readLines(inp$mc3_samples), 1, 15))
ctn <- fread(inp$mc3_ctnnb1, sep = "\t", quote = "", colClasses = "character")
need <- snakemake@config$columns$mc3
stop_if(!all(need %in% names(ctn)), "MC3 lacks columns: %s", paste(setdiff(need, names(ctn)), collapse = ", "))
ctn <- ctn[, ..need]
ctn[, sample := substr(Tumor_Sample_Barcode, 1, 15)]
ctn <- ctn[sample %in% ann$sample]                        # UCEC primary tumours with RNA
msg("CTNNB1 MC3 calls in UCEC RNA samples: %d (in %d samples)", nrow(ctn), uniqueN(ctn$sample))
cat("\nTranscript_ID:\n"); print(ctn[, .N, by = Transcript_ID])
cat("\nFILTER:\n");        print(ctn[, .N, by = FILTER][order(-N)])
cat("\nVariant_Classification:\n"); print(ctn[, .N, by = Variant_Classification][order(-N)])

# protein position: VEP format "33/781", "32-37/781" or "?-35/781"
pp <- sub("/.*$", "", ctn$Protein_position)
ctn[, aa_start := suppressWarnings(as.integer(sub("-.*$", "", pp)))]
ctn[, aa_end   := suppressWarnings(as.integer(sub("^.*-", "", pp)))]
ctn[is.na(aa_start), aa_start := aa_end]; ctn[is.na(aa_end), aa_end := aa_start]

nonsilent <- c("Missense_Mutation", "Nonsense_Mutation", "Frame_Shift_Del", "Frame_Shift_Ins",
               "In_Frame_Del", "In_Frame_Ins", "Splice_Site", "Translation_Start_Site", "Nonstop_Mutation")
ctn[, is_nonsilent := Variant_Classification %in% nonsilent]
ctn[, is_hotspot := Variant_Classification %in% c("Missense_Mutation", "In_Frame_Del", "In_Frame_Ins") &
        !is.na(aa_start) & aa_start <= 45 & aa_end >= 32]
ctn[, is_pass := FILTER == "PASS"]

# position rule vs exon annotation (plan: position wins; disagreements logged)
cat("\nEXON field of hotspot calls:\n"); print(ctn[is_hotspot == TRUE, .N, by = EXON])
qc$hotspot_calls_not_exon3 <- ctn[is_hotspot == TRUE & EXON != "3/15", .N]
cat("\nAll non-silent CTNNB1 calls (HGVSp, FILTER, hotspot?):\n")
print(ctn[is_nonsilent == TRUE, .N, by = .(HGVSp_Short, FILTER, is_hotspot)][order(-is_hotspot, -N)], nrows = 500)

per <- ctn[, .(hot_pass = any(is_hotspot & is_pass), hot_any = any(is_hotspot),
               nonsilent_any = any(is_nonsilent),
               calls = paste0(HGVSp_Short, "[", FILTER, "]", collapse = ";")), by = sample]
ann <- merge(ann, per, by = "sample", all.x = TRUE)
ann[, in_mc3 := sample %in% mc3_samples]
for (v in c("hot_pass", "hot_any", "nonsilent_any")) ann[is.na(get(v)), (v) := FALSE]

ann[, group := fcase(
  !in_mc3,                    "excluded_no_mc3",
  hot_pass,                   "hotspot",
  !nonsilent_any,             "wildtype",
  hot_any,                    "excluded_hotspot_failed_filter",
  default =                   "excluded_other_ctnnb1")]
ann[, group_anyfilter := fcase(
  !in_mc3,                    "excluded_no_mc3",
  hot_any,                    "hotspot",
  !nonsilent_any,             "wildtype",
  default =                   "excluded_other_ctnnb1")]
cat("\nGroups (primary definition):\n");      print(ann[, .N, by = group][order(-N)])
cat("\nGroups (any FILTER, sensitivity):\n"); print(ann[, .N, by = group_anyfilter][order(-N)])
cat("\nHotspot vs wild-type by subtype:\n")
print(ann[group %in% c("hotspot", "wildtype"), table(subtype, group, useNA = "ifany")])

qc$n_hotspot <- ann[group == "hotspot", .N]
qc$n_wildtype <- ann[group == "wildtype", .N]
stop_if(!identical(sort(ann$sample), sort(colnames(expr))), "annotation and expression samples differ")

# ---- write ----------------------------------------------------------------------
setorder(ann, sample)
fwrite(ann[, .(sample, patient, subtype, histology, in_mc3, group, group_anyfilter,
               ctnnb1_calls = calls)], out$groups, sep = "\t")
fwrite(ctn[order(sample)], out$calls, sep = "\t")
fwrite(data.table(metric = names(qc), value = vapply(qc, as.character, "")), out$qc, sep = "\t")
saveRDS(expr[, ann$sample], out$expr)
msg("done")
