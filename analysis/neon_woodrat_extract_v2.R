# Weinstein et al 2025 DOI 10.1073/pnas.2413556122; source-pinned schema extraction.
# Author population filter reproduced before ecological comparisons.
suppressPackageStartupMessages(library(phyloseq))
d<-readRDS("input/ps_rarF_Bigtrnl_29Nov23.rds")
md<-data.frame(sample_data(d),stringsAsFactors=FALSE)
ot<-as(otu_table(d),"matrix")
if(taxa_are_rows(d)) ot<-t(ot)
tx<-as(tax_table(d),"matrix")
stopifnot(!anyDuplicated(rownames(md)),!anyDuplicated(rownames(ot)),!anyDuplicated(rownames(tx)))
stopifnot(setequal(rownames(ot),rownames(md)),setequal(colnames(ot),rownames(tx)))
md<-md[rownames(ot),,drop=FALSE]; tx<-tx[colnames(ot),,drop=FALSE]
stopifnot(all(c("Spec","Phylo_Code","Site","Month","Year","County","Animal_ID","Date") %in% names(md)), "Family" %in% colnames(tx))
stopifnot(all(is.finite(ot)),all(ot>=0),all(ot==round(ot)),all(rowSums(ot)>0))
fam<-as.character(tx[,"Family"]); stopifnot(all(!is.na(fam)),all(nzchar(fam)))
# Multiple columns with same family (if any) are summed; verify total reads.
mat<-t(rowsum(t(ot),fam,reorder=TRUE));stopifnot(all(rowSums(mat)==rowSums(ot)))
tab<-table(md$Phylo_Code); pops<-names(tab)[tab>2 & names(tab)!=""]
keep<-md$Phylo_Code %in% pops
ww<-which(md$Site=="White Water")
b17<-which(md$Month=="November" & md$Year==2019 & md$Phylo_Code=="B17")
keep[setdiff(ww,b17)]<-FALSE
keep[which(md$County=="Monroe" & md$Year==2017)]<-FALSE
before<-md[keep,,drop=FALSE]
stopifnot(length(unique(before$Phylo_Code))==57,length(unique(before$Spec))==13)
keep[md$Animal_ID %in% c("MSB:Mamm:322261","MSB:Mamm:322268")]<-FALSE
wwdates<-as.Date(as.character(md$Date[ww]),format="%m/%d/%y")
stopifnot(!anyNA(wwdates),length(unique(wwdates))==13)
cat("AUDIT: full sample count",nrow(md),"original OTUs",ncol(ot),"family count",ncol(mat),"pop samples",sum(keep),"pop count",length(unique(md$Phylo_Code[keep])),"Whitewater samples",length(ww),"surveys",length(unique(wwdates)),"reads range",range(rowSums(ot)),"\n")
cat("MD columns:",paste(names(md),collapse=" | "),"\n")
print(table(md$Spec[keep]))
print(table(wwdates))
print(table(md$Month[ww],md$Year[ww]))
print(table(md$Phylo_Code[keep]))
dir.create("build",showWarnings=FALSE)
write.csv(data.frame(sample_key=rownames(md),md,author_pop_keep=keep,check.names=FALSE),"build/metadata.csv",row.names=FALSE)
write.csv(data.frame(sample_key=rownames(mat),mat,check.names=FALSE),"build/family_reads.csv",row.names=FALSE)
