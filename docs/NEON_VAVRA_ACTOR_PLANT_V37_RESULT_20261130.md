# V37b — seasonal change in recorded consumer weights and within-taxon plant allocation
30 November 2026. Vavra & Guiden (2025), DOI 10.1002/ecs2.70178, Figshare 10.6084/m9.figshare.25620519.v2. Same previously opened forest experiment, no independent confirmation. Pre-effect V37 lock a5ad2a225c73f8f87dfb886284cc8c76303ddbdd. Initial run validated full source counts but stopped because local variable b overwrote second phase count map in dec(). Renamed within-component variable only, commit b8e9711ff68020d25efb2330ffc3c4a29465924a; no design or support criterion changed. Exact rational identities checked in completed run 46280281143, job 141400653154, artifact 15317527106, reported ZIP SHA256 c2208dc616a8b7dc97bf9edb2ff7f5ea3549f4dd5e3ea70c8b1d44851e68781e. Source checksums revalidated using V5 reader. All 504 taxon×plant×plot×session cells and 168 tray totals reconcile, total 259 handled seed records, 14 plots, four sessions, all V36 totals reproduced. Not distinct observed individuals. Complete result receipt from stdout; ZIP bytes not independently verified.

## Observed interaction counts
| Session | Actor | ACSA | LON | TSCA |
|---|---|---:|---:|---:|
| 10 | Peromyscus spp. | 19 | 42 | 5 |
| 10 | Tamias striatus | 0 | 0 | 0 |
| 10 | Tamiasciurus hudsonicus | 18 | 0 | 1 |
| 12 | Peromyscus spp. | 32 | 46 | 10 |
| 12 | Tamias striatus | 1 | 0 | 0 |
| 12 | Tamiasciurus hudsonicus | 2 | 0 | 0 |
| 1 | Peromyscus spp. | 1 | 9 | 3 |
| 1 | Tamias striatus | 0 | 0 | 0 |
| 1 | Tamiasciurus hudsonicus | 5 | 0 | 0 |
| 4 | Peromyscus spp. | 18 | 11 | 0 |
| 4 | Tamias striatus | 0 | 0 | 0 |
| 4 | Tamiasciurus hudsonicus | 36 | 0 | 0 |

## All locked decomposition contrasts
All changes and component bounds below in percentage points of recorded handled-seed composition. C = change in interaction-weighted taxon shares, B = change in recorded plant composition conditional on taxon. For zero-handling taxon-months, range over the three vertices of each unknown plant simplex; bounds are exact descriptive identification intervals, not CIs. C+B equals ΔP at each vertex. Count change = intensity term + mean total*C + mean total*B. Dominance refers to absolute component magnitudes within this specific symmetric accounting, not a biological cause.

| Session | Plant | ΔP | C | B | Larger absolute contribution |
|---|---|---:|---:|---:|---|
| 10→12 | ACSA | -5.07 | -12.87 to -12.32 | 7.25 to 7.80 | actor_weight |
| 10→12 | LON | 1.14 | 11.04 to 11.59 | -10.46 to -9.91 | actor_weight |
| 10→12 | TSCA | 3.93 | 1.27 to 1.82 | 2.11 to 2.66 | within_actor |
| 12→1 | ACSA | -5.13 | 19.09 to 19.64 | -24.77 to -24.22 | within_actor |
| 12→1 | LON | -0.55 | -15.42 to -14.87 | 14.32 to 14.87 | actor_weight |
| 12→1 | TSCA | 5.68 | -4.77 to -4.22 | 9.89 to 10.44 | within_actor |
| 1→4 | ACSA | 49.74 | 17.98 to 17.98 | 31.77 to 31.77 | within_actor |
| 1→4 | LON | -33.08 | -14.79 to -14.79 | -18.28 to -18.28 | within_actor |
| 1→4 | TSCA | -16.67 | -3.19 to -3.19 | -13.48 to -13.48 | within_actor |
| 12→4 | ACSA | 44.62 | 26.45 to 27.00 | 17.61 to 18.16 | actor_weight |
| 12→4 | LON | -33.63 | -24.04 to -23.49 | -10.13 to -9.58 | actor_weight |
| 12→4 | TSCA | -10.99 | -3.51 to -2.96 | -8.03 to -7.48 | within_actor |

December→April, maple share 38.46→83.08%, net +44.62pp. Actor weight component +26.45–27.00pp (59.29 to 60.52% of share change), within-taxon +17.61–18.16pp; joint endpoints sum to observed change. Maple count 35→54: intensity −15.8, C +20.63–21.06, B +13.74–14.17. Each possible assignment sums to +19. The one December chipmunk handling and no April handling causes the modest interval width; no imputed chipmunk preference. Observed maple-count change by taxon: mouse −14, chipmunk −1, red squirrel +34. January→April, maple share increase +49.74pp is instead larger within-taxon component +31.77pp vs actor weights +17.98pp. October→December and December→January C and B oppose each other for maple. Thus relative contribution differs by contrast and plant. These are descriptive estimates from observed counts, not decomposition of animal density or direct seasonal causality.

## Spatial support and interpretation
Across four locked contrasts and three taxa, only October→December Peromyscus has >=3 common active plots (three): maple share +6.50pp on those common plots. December→April Peromyscus pooled maple share 36.36→62.07%, but only two common active plots (+14.53pp there), red squirrel one common active plot (maple only both sessions), chipmunk none. January→April mouse change is based on one common active plot. No robust repeated-plot evidence of seasonal within-individual preference plasticity; no individual IDs. Observed taxon shares are interaction weights and may reflect abundance, activity, selection, observation, habitat use, site/individual turnover, or finite seed depletion. Neither decomposition is a causal effect. No direct realized caching, recruitment, or natural seed availability measurement. Same single forest, annual cycle, prior published seasonal differences, no meta-analysis, no new independent validation or significance test. V36 failed forecast remains unchanged. Avoid further subsetting this small cohort; next priority independently measured multi-taxon multi-plant resource use with repeated plots/years and natural seed supply, not claiming generalized dominance. Schneider file still absent. No merge/submission.