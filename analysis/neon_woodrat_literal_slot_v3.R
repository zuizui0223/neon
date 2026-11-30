# Read stored R matrix/frame slots without invoking missing package methods.
# Use literal attributes only; fail closed on structure or author roster mismatch.
x<-readRDS("input/ps_rarF_Bigtrnl_29Nov23.rds")
stopifnot(identical(as.character(attr(x,"class")),"phyloseq"))
plain<-function(y,newclass=NULL){
  a<-attributes(y); cat("source attrs",paste(names(a),collapse=","),"storage",typeof(y),"\n")
  # Drop class, then reconstruct only standard R attributes from the same object.
  if(!is.null(a$dim)){
    dd<-a$dim; dn<-a$dimnames
    attributes(y)<-NULL
    stopifnot(length(y)==prod(dd))
    return(matrix(y,nrow=dd[1],ncol=dd[2],dimnames=dn))
  }
  if(!is.null(a$names)&&!is.null(a$row.names)){
    nn<-a$names; rn<-a$row.names
    attributes(y)<-NULL
    stopifnot(typeof(y)=="list",length(y)==length(nn))
    attributes(y)<-list(names=nn,row.names=rn,class="data.frame")
    return(y)
  }
  stop("unsupported literal slot structure")
}
z<-attr(x,"otu_table")
orientation<-attr(z,"taxa_are_rows")
stopifnot(is.logical(orientation),length(orientation)==1)
ot<-plain(z)
if(orientation)ot<-t(ot)
tx<-plain(attr(x,"tax_table"))
md<-plain(attr(x,"sam_data"),"data.frame")
cat("literal matrix dimensions",dim(ot),dim(tx),dim(md),"\n")
stopifnot(!anyDuplicated(rownames(md)),!anyDuplicated(rownames(ot)),!anyDuplicated(rownames(tx)))
stopifnot(setequal(rownames(ot),rownames(md)),setequal(colnames(ot),rownames(tx)))
md<-md[rownames(ot),,drop=FALSE];tx<-tx[colnames(ot),,drop=FALSE]
stopifnot(all(c("Spec","Phylo_Code","Site","Month","Year","County","Animal_ID","Date") %in% names(md)),"Family" %in% colnames(tx))
stopifnot(all(is.finite(ot)),all(ot>=0),all(ot==round(ot)),all(rowSums(ot)>0))
fam<-as.character(tx[,"Family"]);stopifnot(all(!is.na(fam)),all(nzchar(fam)))
mat<-t(rowsum(t(ot),fam,reorder=TRUE));stopifnot(all(rowSums(mat)==rowSums(ot)))
tab<-table(md$Phylo_Code);pops<-names(tab)[tab>2&names(tab)!=""]
keep<-md$Phylo_Code%in%pops
ww<-which(md$Site=="White Water")
b17<-which(md$Month=="November"&md$Year==2019&md$Phylo_Code=="B17")
keep[setdiff(ww,b17)]<-FALSE
keep[which(md$County=="Monroe"&md$Year==2017)]<-FALSE
before<-md[keep,,drop=FALSE]
stopifnot(length(unique(before$Phylo_Code))==57,length(unique(before$Spec))==13)
keep[md$Animal_ID%in%c("MSB:Mamm:322261","MSB:Mamm:322268")]<-FALSE
wwdates<-as.Date(as.character(md$Date[ww]),format="%m/%d/%y")
stopifnot(!anyNA(wwdates),length(unique(wwdates))==13)
cat("AUDIT: full",nrow(md),"original OTUs",ncol(ot),"families",ncol(mat),"pop samples",sum(keep),"pop count",length(unique(md$Phylo_Code[keep])),"Whitewater",length(ww),"surveys",length(unique(wwdates)),"reads",range(rowSums(ot)),"\n")
print(table(md$Spec[keep]));print(table(wwdates))
dir.create("build",showWarnings=FALSE)
write.csv(data.frame(sample_key=rownames(md),md,author_pop_keep=keep,check.names=FALSE),"build/metadata.csv",row.names=FALSE)
write.csv(data.frame(sample_key=rownames(mat),mat,check.names=FALSE),"build/family_reads.csv",row.names=FALSE)
