# Exploratory within known seed-hoarders: are torpor and coarse diet breadth
# negatively associated after mass, caching class and ancestry?
# No seasonal plasticity, no absence-of-hoarding or climate inference.
# Complete non-imputed reported traits only. 20 fixed posterior trees.
suppressPackageStartupMessages(library(ape))
d<-read.csv("input/traits.csv",stringsAsFactors=FALSE,na.strings=c("NA","NaN",""))
stopifnot(nrow(d)==166,!anyDuplicated(d$source_name))
dc<-c("det_inv","det_vend","det_vect","det_vfish","det_vunk","det_scav","det_fruit","det_nect","det_seed","det_plantother")
need<-c("hibernation_torpor","adult_mass_g","det_diet_breadth_n","det_seed","phylacine_binomial",dc)
stopifnot(all(need%in%names(d)))
d$complete<-complete.cases(d[,need])
summary_groups<-function(dat) {
 a<-aggregate(cbind(n=rep(1,nrow(dat)),breadth=dat$det_diet_breadth_n,seed=dat$det_seed,mass=log10(dat$adult_mass_g),effective_diet=dat$effective_diet)~hibernation_torpor+strategy,dat,FUN=sum)
 for(k in c("breadth","seed","mass","effective_diet"))a[[k]]<-a[[k]]/a$n
 a
}
dd<-d[d$complete,];stopifnot(nrow(dd)>=100,all(dd$hibernation_torpor%in%c(0,1)),all(dd$adult_mass_g>0))
A<-as.matrix(dd[,dc]);stopifnot(all(A>=0),all(A<=100),all(rowSums(A)>0))
# Use author breadth definition; audit exact match to >=20% across 10 categories.
breadth_check<-rowSums(A>=20);cat("BREADTH_AUDIT",sum(breadth_check==dd$det_diet_breadth_n),nrow(dd),"sumrange",range(rowSums(A)),"\n")
stopifnot(all(breadth_check==dd$det_diet_breadth_n))
P<-A/rowSums(A);H<- -rowSums(ifelse(P>0,P*log(pmax(P,1e-300)),0))
dd$effective_diet<-exp(H);dd$log_mass<-log10(dd$adult_mass_g);dd$strategy<-factor(dd$strategy,levels=c("L","S","SL"));dd$torpor<-dd$hibernation_torpor
dd$genus<-sub("[ _].*$","",dd$phylacine_binomial)
dd$tip<-gsub(" ","_",trimws(dd$phylacine_binomial))
stopifnot(!anyDuplicated(dd$tip))
cat("COMPLETE",nrow(dd),"torpor",table(dd$torpor),"\n")
print(summary_groups(dd));print(table(dd$family,dd$torpor));print(table(dd$strategy,dd$torpor))
# Primary models use same roster for all outcomes and predictors.
env<-new.env();nm<-load("input/tree_mammal_n100_phylacine.rda",envir=env)
is_tree_list<-function(x)is.list(x)&&length(x)>=100&&all(vapply(x[1:3],inherits,logical(1),"phylo"))
hits<-nm[vapply(nm,function(k)is_tree_list(get(k,envir=env)),logical(1))]
stopifnot(length(hits)==1)
trees<-get(hits[1],envir=env);stopifnot(length(trees)==100)
idx<-seq(1,96,by=5)
# literal normalization spaces -> underscores. No grafting, no guessed synonyms.
for(i in idx)stopifnot(!anyDuplicated(trees[[i]]$tip.label))
common<-Reduce(intersect,lapply(trees[idx],function(t)gsub(" ","_",t$tip.label)))
lost<-dd$source_name[!dd$tip%in%common]
dd<-dd[dd$tip%in%common,];stopifnot(nrow(dd)>=100,sum(dd$torpor==1)>=10,sum(dd$torpor==0)>=10)
cat("TREE_MATCH",nrow(dd),"excluded",paste(lost,collapse=" | "),"\n")
write.csv(summary_groups(dd),"build/strategy_groups.csv",row.names=FALSE)
# R's linear GLS approximation to count/continuous summaries. 95% t intervals
# conditional on a fixed covariance matrix; no independent posterior-tree tests.
# Profile lambda in [0,1] optional sensitivity; no climate confounder adjustment.
form<-~torpor+log_mass+strategy
X<-model.matrix(form,dd);stopifnot(qr(X)$rank==ncol(X))
fit<-function(y,V,lambda) {
 W<-V*lambda;diag(W)<-diag(V)
 R<-chol(W)
 Xi<-forwardsolve(t(R),X);yi<-forwardsolve(t(R),y)
 b<-qr.solve(Xi,yi);e<-yi-Xi%*%b
 rss<-sum(e^2);n<-length(y);k<-length(b)
 stopifnot(rss>0)
 covb<-solve(crossprod(Xi))*rss/(n-k)
 se<-sqrt(diag(covb));crit<-qt(.975,n-k)
 j<-match("torpor",colnames(X));jj<-match("strategySL",colnames(X));js<-match("strategyS",colnames(X))
 data.frame(lambda=lambda,estimate=b[j],se=se[j],lower=b[j]-crit*se[j],upper=b[j]+crit*se[j],strategyS=b[js],strategySL=b[jj],loglik_profile=-(n*log(rss/n)+2*sum(log(diag(R))))/2)
}
Y<-list(breadth=dd$det_diet_breadth_n,log_effective_diet=log(dd$effective_diet),seed_percent=dd$det_seed)
rr<-list()
for(i in idx){
 t<-trees[[i]];t$tip.label<-gsub(" ","_",t$tip.label)
 t<-keep.tip(t,dd$tip)
 V<-vcv.phylo(t)[dd$tip,dd$tip,drop=FALSE]
 stopifnot(all(is.finite(V)),all(diag(V)>0),max(abs(V-t(V)))<1e-8)
 V<-V/mean(diag(V))
 for(nm in names(Y)){
   y<-Y[[nm]]
   for(l in c(0,.5,1)){
     f<-fit(y,V,l);rr[[length(rr)+1]]<-cbind(tree=i,response=nm,model="fixed",f)
   }
   opt<-optimize(function(l)-fit(y,V,l)$loglik_profile,c(0,1))
   ll<-c(0,opt$minimum,1);l<-ll[which.max(sapply(ll,function(z)fit(y,V,z)$loglik_profile))]
   rr[[length(rr)+1]]<-cbind(tree=i,response=nm,model="profile",fit(y,V,l))
 }
}
r<-do.call(rbind,rr)
write.csv(r,"build/pgls_fits.csv",row.names=FALSE)
for(nm in names(Y)){
 for(m in c("fixed0","fixed.5","fixed1","profile")){
  z<-r[r$response==nm & if(m=="profile")r$model=="profile" else r$model=="fixed" & abs(r$lambda-as.numeric(sub("fixed","",m)))<1e-9,]
  stopifnot(nrow(z)==length(idx))
  cat("SUMMARY",nm,m,"n",nrow(dd),"beta_median",median(z$estimate),"range",range(z$estimate),"CI_excludes_zero_negative",sum(z$upper<0),"CI_excludes_zero_positive",sum(z$lower>0),"lambda_median",median(z$lambda),"median_lower_upper",median(z$lower),median(z$upper),"\n")
 }
}
# Family/genus FE alternative (not phylogenetic substitute); only report
# identifiable torpor effects and residual df, with ordinary conditional intervals.
fe<-list()
for(nm in names(Y)){
  dd$y<-Y[[nm]]
  for(g in c("family","genus")){
    m<-lm(as.formula(paste("y~torpor+log_mass+strategy+factor(",g,")")),dd)
    co<-coef(summary(m));if("torpor"%in%rownames(co)&&df.residual(m)>0){
      b<-co["torpor",1];se<-co["torpor",2];crit<-qt(.975,df.residual(m))
      fe[[length(fe)+1]]<-data.frame(response=nm,group=g,n=nrow(dd),df=df.residual(m),estimate=b,lower=b-crit*se,upper=b+crit*se,informative_groups=sum(tapply(dd$torpor,dd[[g]],function(x)length(unique(x))>1)))
    }
  }
}
fe<-do.call(rbind,fe);write.csv(fe,"build/fixed_effects.csv",row.names=FALSE);print(fe)
# Group means for each torpor status pooled across cache labels, for descriptive interpretation.
print(aggregate(cbind(det_diet_breadth_n,effective_diet,det_seed)~torpor,dd,mean))
cat("ROSTER",nrow(dd),"known_torpor",sum(dd$torpor==1),"families",length(unique(dd$family)),"genera",length(unique(dd$genus)),"\n")
write.csv(data.frame(n_exact=166,n_complete=sum(d$complete),n_tree_matched=nrow(dd),torpor_n=sum(dd$torpor==1),n_families=length(unique(dd$family)),n_genera=length(unique(dd$genus)),breadth_match=sum(breadth_check==d$det_diet_breadth_n[d$complete])), "build/roster.csv",row.names=FALSE)
