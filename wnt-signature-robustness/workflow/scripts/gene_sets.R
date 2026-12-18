# Build the two gene sets fixed in ANALYSIS_PLAN.md section 3 and check them.
source(file.path(snakemake@scriptdir, "common.R"))
start_log(snakemake)

set_name <- snakemake@config$msigdb$gene_set
sym <- read_gmt_set(snakemake@input$gmt_symbols, set_name)
ent <- read_gmt_set(snakemake@input$gmt_entrez, set_name)
msg("%s: %d symbols, %d Entrez IDs", set_name, length(sym), length(ent))

# The 42 genes written into the plan before any data were seen.
planned <- c("ADAM17","AXIN1","AXIN2","CCND2","CSNK1E","CTNNB1","CUL1","DKK1","DKK4","DLL1",
             "DVL2","FRAT1","FZD1","FZD8","GNAI1","HDAC11","HDAC2","HDAC5","HEY1","HEY2",
             "JAG1","JAG2","KAT2A","LEF1","MAML1","MYC","NCOR2","NCSTN","NKD1","NOTCH1",
             "NOTCH4","NUMB","PPARD","PSEN2","PTCH1","RBPJ","SKP2","TCF7","TP53","WNT1",
             "WNT5B","WNT6")
stop_if(!setequal(sym, planned), "Hallmark set differs from the plan: %s",
        paste(setdiff(union(sym, planned), intersect(sym, planned)), collapse = ", "))
stop_if(length(sym) != length(ent), "symbol and Entrez GMTs have different lengths")

# Both MSigDB files list genes in the same (alphabetical-by-symbol) order; we pair them by
# position here and the pairing is checked against the expression files' own
# Hugo_Symbol/Entrez_Gene_Id columns in the cohort preparation step.
notch <- c("ADAM17","DLL1","HEY1","HEY2","JAG1","JAG2","MAML1","NCSTN","NOTCH1","NOTCH4",
           "NUMB","PSEN2","RBPJ")
dt_dir <- fread(snakemake@input$direct, sep = "\t", quote = "")
stop_if(nrow(dt_dir) != 9, "expected 9 direct targets, found %d", nrow(dt_dir))

hall <- data.table(set = "hallmark", symbol = sym, entrez = ent)
hall[, partition := fifelse(symbol %in% dt_dir$symbol, "H-target",
                     fifelse(symbol %in% notch, "H-Notch", "H-other"))]
dirt <- data.table(set = "direct", symbol = dt_dir$symbol, entrez = as.character(dt_dir$entrez_id),
                   partition = NA_character_)
out <- rbind(hall, dirt)
print(out[, .N, by = .(set, partition)])
msg("overlap between sets: %s", paste(intersect(hall$symbol, dirt$symbol), collapse = ", "))
fwrite(out, snakemake@output[[1]], sep = "\t")
