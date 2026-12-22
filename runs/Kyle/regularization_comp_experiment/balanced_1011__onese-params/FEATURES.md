# Descriptors kept by the L1-SVC filter

    dataset    balanced_1011
    config     onese-params
    run        runs/balanced_1011__onese-params

```
Training   the dataset's own 'train' split: 1700 sequences (841 AMP / 859 decoy),
           1588 descriptors in
Curation   against datasets/_holdout/sanity_test.csv
           (see curation/REMOVED_SEQUENCES.txt in this run)
Held out   validation -- the filter never sees it
Scored on  validation
Metrics    accuracy reported at threshold 0 (SVC decision boundary),
           the convention of the PNAS 2016 paper and of the Python 2
           pipeline's model_metrics_*.csv. The full 101-threshold
           sweep is in each variant's threshold_metrics.csv.
Filter     pipeline/filter_L1SVC.py, config onese-params:
           seed=200184 alpha_MWU=1.0 rho_crit=0.95 tol=1E-4 maxIter=1E6
           n_CV=15 CVTestFraction=0.2 C in [1E-3, 1E1] over 40 points
           optFtol=1E-2 nDummy=10
```

## L1-SVC regularisation strength

    best C from the grid search  1.701254e-02
    C after Powell refinement    1.701254e-02

## How many descriptors came out

1588 descriptors in.

| variant | kept | held-out score (threshold 0) | meaning |
|---|---:|---|---|
| filterOnly | 1329 | acc 0.9433 / MCC 0.8867 | survived the Mann-Whitney-U prefilter and collinearity pruning only (no L1 sparsity applied) |
| union_noflip | 265 | acc 0.9433 / MCC 0.8867 | selected by L1-SVC in >= 1 of the CV folds, sign-consistent |
| union_noflip_dummythresh | 127 | acc 0.9200 / MCC 0.8413 | selected in more folds than the best of the random dummy descriptors, sign-consistent |
| intersect_noflip | 26 | acc 0.9100 / MCC 0.8205 | selected in ALL CV folds, sign-consistent -- the variant the published model used |


## filterOnly -- 1329 of 1588 descriptors kept

survived the Mann-Whitney-U prefilter and collinearity pruning only (no L1 sparsity applied)

By descriptor family:

```
  MoreauBroto autocorrelation                    406
  dipeptide composition                          400
  pairwise composition N(i)/(N(i)+N(j))          256
  CTD (composition/transition/distribution)      130
  quasi-sequence-order                            66
  sequence-order coupling number                  50
  pseudo amino-acid composition                   11
  amino-acid composition                           6
  trivial physicochemical                          4
```

Full list (1329 names):

```
   length netCharge meanEisenbergHydrophobicity meanVdWVolume R G I L K F AA AR AN AD AC AE AQ
   AG AH AI AL AK AM AF AP AS AT AW AY AV RA RR RN RD RC RE RQ RG RH RI RL RK RM RF RP RS RT RW
   RY RV NA NR NN ND NC NE NQ NG NH NI NL NK NM NF NP NS NT NW NY NV DA DR DN DD DC DE DQ DG DH
   DI DL DK DM DF DP DS DT DW DY DV CA CR CN CD CC CE CQ CG CH CI CL CK CM CF CP CS CT CW CY CV
   EA ER EN ED EC EE EQ EG EH EI EL EK EM EF EP ES ET EW EY EV QA QR QN QD QC QE QQ QG QH QI QL
   QK QM QF QP QS QT QW QY QV GA GR GN GD GC GE GQ GG GH GI GL GK GM GF GP GS GT GW GY GV HA HR
   HN HD HC HE HQ HG HH HI HL HK HM HF HP HS HT HW HY HV IA IR IN ID IC IE IQ IG IH II IL IK IM
   IF IP IS IT IW IY IV LA LR LN LD LC LE LQ LG LH LI LL LK LM LF LP LS LT LW LY LV KA KR KN KD
   KC KE KQ KG KH KI KL KK KM KF KP KS KT KW KY KV MA MR MN MD MC ME MQ MG MH MI ML MK MM MF MP
   MS MT MW MY MV FA FR FN FD FC FE FQ FG FH FI FL FK FM FF FP FS FT FW FY FV PA PR PN PD PC PE
   PQ PG PH PI PL PK PM PF PP PS PT PW PY PV SA SR SN SD SC SE SQ SG SH SI SL SK SM SF SP SS ST
   SW SY SV TA TR TN TD TC TE TQ TG TH TI TL TK TM TF TP TS TT TW TY TV WA WR WN WD WC WE WQ WG
   WH WI WL WK WM WF WP WS WT WW WY WV YA YR YN YD YC YE YQ YG YH YI YL YK YM YF YP YS YT YW YY
   YV VA VR VN VD VC VE VQ VG VH VI VL VK VM VF VP VS VT VW VY VV pcAC pcAD pcAE pcAF pcAG pcAH
   pcAI pcAK pcAL pcAM pcAN pcAP pcAQ pcAR pcAS pcAT pcAV pcAW pcAY pcCK pcDF pcDK pcDV pcEA
   pcED pcEF pcEH pcEI pcEK pcEN pcEP pcEQ pcER pcES pcET pcEV pcEW pcEY pcFA pcFC pcFD pcFE
   pcFG pcFH pcFI pcFK pcFL pcFM pcFN pcFP pcFQ pcFR pcFS pcFT pcFV pcFW pcFY pcGA pcGC pcGD
   pcGE pcGF pcGH pcGI pcGK pcGL pcGM pcGN pcGP pcGQ pcGR pcGS pcGT pcGV pcGW pcGY pcHK pcIA
   pcIC pcID pcIE pcIF pcIG pcIH pcIK pcIL pcIM pcIN pcIP pcIQ pcIR pcIS pcIT pcIV pcIW pcIY
   pcKA pcKC pcKD pcKE pcKF pcKG pcKH pcKI pcKL pcKM pcKN pcKP pcKQ pcKR pcKS pcKT pcKV pcKW
   pcKY pcLA pcLC pcLD pcLE pcLF pcLG pcLH pcLI pcLK pcLM pcLN pcLP pcLQ pcLR pcLS pcLT pcLV
   pcLW pcLY pcMK pcNA pcNC pcND pcNE pcNF pcNH pcNI pcNK pcNL pcNM pcNP pcNQ pcNR pcNS pcNT
   pcNV pcNW pcNY pcPA pcPC pcPD pcPE pcPF pcPG pcPH pcPI pcPK pcPL pcPM pcPN pcPQ pcPR pcPS
   pcPT pcPV pcPW pcPY pcQK pcRA pcRC pcRD pcRE pcRF pcRG pcRH pcRI pcRK pcRL pcRM pcRN pcRP
   pcRQ pcRS pcRT pcRV pcRW pcRY pcSA pcSC pcSD pcSE pcSF pcSG pcSH pcSI pcSK pcSL pcSM pcSN
   pcSP pcSQ pcSR pcST pcSV pcSW pcSY pcTA pcTC pcTD pcTE pcTF pcTG pcTH pcTI pcTK pcTL pcTM
   pcTN pcTP pcTQ pcTR pcTS pcTV pcTW pcTY pcVA pcVC pcVD pcVE pcVF pcVG pcVH pcVI pcVK pcVL
   pcVM pcVN pcVP pcVQ pcVR pcVS pcVT pcVW pcVY pcWY pcYA pcYK pcYP pcYR pcYT pcYW
   _PolarizabilityC1 _PolarizabilityC2 _PolarizabilityC3 _SolventAccessibilityC1
   _SolventAccessibilityC3 _SecondaryStrC1 _SecondaryStrC2 _SecondaryStrC3 _ChargeC1 _ChargeC2
   _PolarityC2 _PolarityC3 _NormalizedVDWVC1 _NormalizedVDWVC2 _HydrophobicityC2
   _HydrophobicityC3 _PolarizabilityT12 _PolarizabilityT13 _PolarizabilityT23
   _SolventAccessibilityT12 _SolventAccessibilityT13 _SolventAccessibilityT23 _SecondaryStrT12
   _SecondaryStrT13 _SecondaryStrT23 _ChargeT12 _ChargeT13 _ChargeT23 _PolarityT12 _PolarityT13
   _PolarityT23 _NormalizedVDWVT12 _NormalizedVDWVT13 _NormalizedVDWVT23 _HydrophobicityT12
   _HydrophobicityT13 _HydrophobicityT23 _PolarizabilityD1001 _PolarizabilityD1025
   _PolarizabilityD1050 _PolarizabilityD1075 _PolarizabilityD1100 _PolarizabilityD2001
   _PolarizabilityD2025 _PolarizabilityD2050 _PolarizabilityD2075 _PolarizabilityD2100
   _PolarizabilityD3001 _PolarizabilityD3025 _PolarizabilityD3050 _PolarizabilityD3075
   _PolarizabilityD3100 _SolventAccessibilityD1001 _SolventAccessibilityD1025
   _SolventAccessibilityD1050 _SolventAccessibilityD1075 _SolventAccessibilityD1100
   _SolventAccessibilityD2001 _SolventAccessibilityD2025 _SolventAccessibilityD2050
   _SolventAccessibilityD2075 _SolventAccessibilityD2100 _SolventAccessibilityD3001
   _SolventAccessibilityD3025 _SolventAccessibilityD3050 _SolventAccessibilityD3075
   _SolventAccessibilityD3100 _SecondaryStrD1001 _SecondaryStrD1025 _SecondaryStrD1050
   _SecondaryStrD1075 _SecondaryStrD1100 _SecondaryStrD2001 _SecondaryStrD2025
   _SecondaryStrD2050 _SecondaryStrD2075 _SecondaryStrD2100 _SecondaryStrD3001
   _SecondaryStrD3025 _SecondaryStrD3050 _SecondaryStrD3075 _SecondaryStrD3100 _ChargeD1001
   _ChargeD1025 _ChargeD1050 _ChargeD1075 _ChargeD1100 _ChargeD2001 _ChargeD2025 _ChargeD2050
   _ChargeD2075 _ChargeD2100 _ChargeD3025 _ChargeD3075 _ChargeD3100 _PolarityD1001
   _PolarityD1025 _PolarityD1050 _PolarityD1075 _PolarityD1100 _PolarityD2001 _PolarityD2025
   _PolarityD2050 _PolarityD2075 _PolarityD2100 _PolarityD3001 _PolarityD3025 _PolarityD3050
   _PolarityD3075 _PolarityD3100 _NormalizedVDWVD1001 _NormalizedVDWVD1025 _NormalizedVDWVD1050
   _NormalizedVDWVD1075 _NormalizedVDWVD1100 _NormalizedVDWVD2001 _NormalizedVDWVD2025
   _NormalizedVDWVD2050 _NormalizedVDWVD2075 _NormalizedVDWVD2100 _HydrophobicityD2001
   _HydrophobicityD2025 _HydrophobicityD2050 _HydrophobicityD2075 _HydrophobicityD2100
   _HydrophobicityD3001 _HydrophobicityD3025 _HydrophobicityD3050 _HydrophobicityD3075
   _HydrophobicityD3100 PAAC1 PAAC15 PAAC16 PAAC20 PAAC21 PAAC22 PAAC23 PAAC24 PAAC25 PAAC26
   PAAC27 MoreauBrotoAutop2_KYTJ820101 MoreauBrotoAutop5_KYTJ820101 MoreauBrotoAutop6_KYTJ820101
   MoreauBrotoAutop7_KYTJ820101 MoreauBrotoAutop8_KYTJ820101 MoreauBrotoAutop9_KYTJ820101
   MoreauBrotoAutop10_KYTJ820101 MoreauBrotoAutop11_KYTJ820101 MoreauBrotoAutop12_KYTJ820101
   MoreauBrotoAutop13_KYTJ820101 MoreauBrotoAutop14_KYTJ820101 MoreauBrotoAutop15_KYTJ820101
   MoreauBrotoAutop16_KYTJ820101 MoreauBrotoAutop17_KYTJ820101 MoreauBrotoAutop18_KYTJ820101
   MoreauBrotoAutop19_KYTJ820101 MoreauBrotoAutop20_KYTJ820101 MoreauBrotoAutop21_KYTJ820101
   MoreauBrotoAutop22_KYTJ820101 MoreauBrotoAutop23_KYTJ820101 MoreauBrotoAutop24_KYTJ820101
   MoreauBrotoAutop25_KYTJ820101 MoreauBrotoAutop26_KYTJ820101 MoreauBrotoAutop27_KYTJ820101
   MoreauBrotoAutop28_KYTJ820101 MoreauBrotoAutop29_KYTJ820101 MoreauBrotoAutop30_KYTJ820101
   MoreauBrotoAutop3_BHAR880101 MoreauBrotoAutop5_BHAR880101 MoreauBrotoAutop6_BHAR880101
   MoreauBrotoAutop7_BHAR880101 MoreauBrotoAutop8_BHAR880101 MoreauBrotoAutop9_BHAR880101
   MoreauBrotoAutop10_BHAR880101 MoreauBrotoAutop11_BHAR880101 MoreauBrotoAutop12_BHAR880101
   MoreauBrotoAutop13_BHAR880101 MoreauBrotoAutop14_BHAR880101 MoreauBrotoAutop15_BHAR880101
   MoreauBrotoAutop16_BHAR880101 MoreauBrotoAutop17_BHAR880101 MoreauBrotoAutop18_BHAR880101
   MoreauBrotoAutop19_BHAR880101 MoreauBrotoAutop20_BHAR880101 MoreauBrotoAutop21_BHAR880101
   MoreauBrotoAutop22_BHAR880101 MoreauBrotoAutop23_BHAR880101 MoreauBrotoAutop24_BHAR880101
   MoreauBrotoAutop25_BHAR880101 MoreauBrotoAutop26_BHAR880101 MoreauBrotoAutop27_BHAR880101
   MoreauBrotoAutop28_BHAR880101 MoreauBrotoAutop29_BHAR880101 MoreauBrotoAutop30_BHAR880101
   MoreauBrotoAutop1_CHAM820101 MoreauBrotoAutop5_CHAM820101 MoreauBrotoAutop7_CHAM820101
   MoreauBrotoAutop8_CHAM820101 MoreauBrotoAutop9_CHAM820101 MoreauBrotoAutop10_CHAM820101
   MoreauBrotoAutop11_CHAM820101 MoreauBrotoAutop12_CHAM820101 MoreauBrotoAutop13_CHAM820101
   MoreauBrotoAutop14_CHAM820101 MoreauBrotoAutop15_CHAM820101 MoreauBrotoAutop16_CHAM820101
   MoreauBrotoAutop17_CHAM820101 MoreauBrotoAutop18_CHAM820101 MoreauBrotoAutop19_CHAM820101
   MoreauBrotoAutop20_CHAM820101 MoreauBrotoAutop21_CHAM820101 MoreauBrotoAutop22_CHAM820101
   MoreauBrotoAutop23_CHAM820101 MoreauBrotoAutop24_CHAM820101 MoreauBrotoAutop25_CHAM820101
   MoreauBrotoAutop26_CHAM820101 MoreauBrotoAutop27_CHAM820101 MoreauBrotoAutop28_CHAM820101
   MoreauBrotoAutop29_CHAM820101 MoreauBrotoAutop30_CHAM820101 MoreauBrotoAutop2_CHAM820102
   MoreauBrotoAutop4_CHAM820102 MoreauBrotoAutop6_CHAM820102 MoreauBrotoAutop7_CHAM820102
   MoreauBrotoAutop8_CHAM820102 MoreauBrotoAutop9_CHAM820102 MoreauBrotoAutop10_CHAM820102
   MoreauBrotoAutop11_CHAM820102 MoreauBrotoAutop12_CHAM820102 MoreauBrotoAutop13_CHAM820102
   MoreauBrotoAutop14_CHAM820102 MoreauBrotoAutop15_CHAM820102 MoreauBrotoAutop16_CHAM820102
   MoreauBrotoAutop17_CHAM820102 MoreauBrotoAutop18_CHAM820102 MoreauBrotoAutop19_CHAM820102
   MoreauBrotoAutop20_CHAM820102 MoreauBrotoAutop21_CHAM820102 MoreauBrotoAutop22_CHAM820102
   MoreauBrotoAutop23_CHAM820102 MoreauBrotoAutop24_CHAM820102 MoreauBrotoAutop25_CHAM820102
   MoreauBrotoAutop26_CHAM820102 MoreauBrotoAutop27_CHAM820102 MoreauBrotoAutop28_CHAM820102
   MoreauBrotoAutop29_CHAM820102 MoreauBrotoAutop30_CHAM820102 MoreauBrotoAutop2_RADA880106
   MoreauBrotoAutop4_RADA880106 MoreauBrotoAutop5_RADA880106 MoreauBrotoAutop7_RADA880106
   MoreauBrotoAutop8_RADA880106 MoreauBrotoAutop9_RADA880106 MoreauBrotoAutop10_RADA880106
   MoreauBrotoAutop11_RADA880106 MoreauBrotoAutop12_RADA880106 MoreauBrotoAutop13_RADA880106
   MoreauBrotoAutop14_RADA880106 MoreauBrotoAutop15_RADA880106 MoreauBrotoAutop16_RADA880106
   MoreauBrotoAutop17_RADA880106 MoreauBrotoAutop18_RADA880106 MoreauBrotoAutop19_RADA880106
   MoreauBrotoAutop20_RADA880106 MoreauBrotoAutop21_RADA880106 MoreauBrotoAutop22_RADA880106
   MoreauBrotoAutop23_RADA880106 MoreauBrotoAutop24_RADA880106 MoreauBrotoAutop25_RADA880106
   MoreauBrotoAutop26_RADA880106 MoreauBrotoAutop27_RADA880106 MoreauBrotoAutop28_RADA880106
   MoreauBrotoAutop29_RADA880106 MoreauBrotoAutop30_RADA880106 MoreauBrotoAutop1_BIGC670101
   MoreauBrotoAutop3_BIGC670101 MoreauBrotoAutop5_BIGC670101 MoreauBrotoAutop7_BIGC670101
   MoreauBrotoAutop8_BIGC670101 MoreauBrotoAutop9_BIGC670101 MoreauBrotoAutop10_BIGC670101
   MoreauBrotoAutop11_BIGC670101 MoreauBrotoAutop12_BIGC670101 MoreauBrotoAutop13_BIGC670101
   MoreauBrotoAutop14_BIGC670101 MoreauBrotoAutop15_BIGC670101 MoreauBrotoAutop16_BIGC670101
   MoreauBrotoAutop17_BIGC670101 MoreauBrotoAutop18_BIGC670101 MoreauBrotoAutop19_BIGC670101
   MoreauBrotoAutop20_BIGC670101 MoreauBrotoAutop21_BIGC670101 MoreauBrotoAutop22_BIGC670101
   MoreauBrotoAutop23_BIGC670101 MoreauBrotoAutop24_BIGC670101 MoreauBrotoAutop25_BIGC670101
   MoreauBrotoAutop26_BIGC670101 MoreauBrotoAutop27_BIGC670101 MoreauBrotoAutop28_BIGC670101
   MoreauBrotoAutop29_BIGC670101 MoreauBrotoAutop30_BIGC670101 MoreauBrotoAutop2_CHAM810101
   MoreauBrotoAutop4_CHAM810101 MoreauBrotoAutop6_CHAM810101 MoreauBrotoAutop7_CHAM810101
   MoreauBrotoAutop8_CHAM810101 MoreauBrotoAutop9_CHAM810101 MoreauBrotoAutop10_CHAM810101
   MoreauBrotoAutop11_CHAM810101 MoreauBrotoAutop12_CHAM810101 MoreauBrotoAutop13_CHAM810101
   MoreauBrotoAutop14_CHAM810101 MoreauBrotoAutop15_CHAM810101 MoreauBrotoAutop16_CHAM810101
   MoreauBrotoAutop17_CHAM810101 MoreauBrotoAutop18_CHAM810101 MoreauBrotoAutop19_CHAM810101
   MoreauBrotoAutop20_CHAM810101 MoreauBrotoAutop21_CHAM810101 MoreauBrotoAutop22_CHAM810101
   MoreauBrotoAutop23_CHAM810101 MoreauBrotoAutop24_CHAM810101 MoreauBrotoAutop25_CHAM810101
   MoreauBrotoAutop26_CHAM810101 MoreauBrotoAutop27_CHAM810101 MoreauBrotoAutop28_CHAM810101
   MoreauBrotoAutop29_CHAM810101 MoreauBrotoAutop30_CHAM810101 MoreauBrotoAutop1_DAYM780201
   MoreauBrotoAutop5_DAYM780201 MoreauBrotoAutop7_DAYM780201 MoreauBrotoAutop8_DAYM780201
   MoreauBrotoAutop9_DAYM780201 MoreauBrotoAutop10_DAYM780201 MoreauBrotoAutop11_DAYM780201
   MoreauBrotoAutop12_DAYM780201 MoreauBrotoAutop13_DAYM780201 MoreauBrotoAutop14_DAYM780201
   MoreauBrotoAutop15_DAYM780201 MoreauBrotoAutop16_DAYM780201 MoreauBrotoAutop17_DAYM780201
   MoreauBrotoAutop18_DAYM780201 MoreauBrotoAutop19_DAYM780201 MoreauBrotoAutop20_DAYM780201
   MoreauBrotoAutop21_DAYM780201 MoreauBrotoAutop22_DAYM780201 MoreauBrotoAutop23_DAYM780201
   MoreauBrotoAutop24_DAYM780201 MoreauBrotoAutop25_DAYM780201 MoreauBrotoAutop26_DAYM780201
   MoreauBrotoAutop27_DAYM780201 MoreauBrotoAutop28_DAYM780201 MoreauBrotoAutop29_DAYM780201
   MoreauBrotoAutop30_DAYM780201 MoreauBrotoAutop1_WOLS870101 MoreauBrotoAutop2_WOLS870101
   MoreauBrotoAutop3_WOLS870101 MoreauBrotoAutop5_WOLS870101 MoreauBrotoAutop6_WOLS870101
   MoreauBrotoAutop7_WOLS870101 MoreauBrotoAutop8_WOLS870101 MoreauBrotoAutop9_WOLS870101
   MoreauBrotoAutop10_WOLS870101 MoreauBrotoAutop11_WOLS870101 MoreauBrotoAutop12_WOLS870101
   MoreauBrotoAutop13_WOLS870101 MoreauBrotoAutop14_WOLS870101 MoreauBrotoAutop15_WOLS870101
   MoreauBrotoAutop16_WOLS870101 MoreauBrotoAutop17_WOLS870101 MoreauBrotoAutop18_WOLS870101
   MoreauBrotoAutop19_WOLS870101 MoreauBrotoAutop20_WOLS870101 MoreauBrotoAutop21_WOLS870101
   MoreauBrotoAutop22_WOLS870101 MoreauBrotoAutop23_WOLS870101 MoreauBrotoAutop24_WOLS870101
   MoreauBrotoAutop25_WOLS870101 MoreauBrotoAutop26_WOLS870101 MoreauBrotoAutop27_WOLS870101
   MoreauBrotoAutop28_WOLS870101 MoreauBrotoAutop29_WOLS870101 MoreauBrotoAutop30_WOLS870101
   MoreauBrotoAutop1_WOLS870102 MoreauBrotoAutop3_WOLS870102 MoreauBrotoAutop6_WOLS870102
   MoreauBrotoAutop7_WOLS870102 MoreauBrotoAutop8_WOLS870102 MoreauBrotoAutop9_WOLS870102
   MoreauBrotoAutop10_WOLS870102 MoreauBrotoAutop11_WOLS870102 MoreauBrotoAutop12_WOLS870102
   MoreauBrotoAutop13_WOLS870102 MoreauBrotoAutop14_WOLS870102 MoreauBrotoAutop15_WOLS870102
   MoreauBrotoAutop16_WOLS870102 MoreauBrotoAutop17_WOLS870102 MoreauBrotoAutop18_WOLS870102
   MoreauBrotoAutop19_WOLS870102 MoreauBrotoAutop20_WOLS870102 MoreauBrotoAutop21_WOLS870102
   MoreauBrotoAutop22_WOLS870102 MoreauBrotoAutop23_WOLS870102 MoreauBrotoAutop24_WOLS870102
   MoreauBrotoAutop25_WOLS870102 MoreauBrotoAutop26_WOLS870102 MoreauBrotoAutop27_WOLS870102
   MoreauBrotoAutop28_WOLS870102 MoreauBrotoAutop29_WOLS870102 MoreauBrotoAutop30_WOLS870102
   MoreauBrotoAutop1_WOLS870103 MoreauBrotoAutop3_WOLS870103 MoreauBrotoAutop6_WOLS870103
   MoreauBrotoAutop7_WOLS870103 MoreauBrotoAutop8_WOLS870103 MoreauBrotoAutop9_WOLS870103
   MoreauBrotoAutop10_WOLS870103 MoreauBrotoAutop11_WOLS870103 MoreauBrotoAutop12_WOLS870103
   MoreauBrotoAutop13_WOLS870103 MoreauBrotoAutop14_WOLS870103 MoreauBrotoAutop15_WOLS870103
   MoreauBrotoAutop16_WOLS870103 MoreauBrotoAutop17_WOLS870103 MoreauBrotoAutop18_WOLS870103
   MoreauBrotoAutop19_WOLS870103 MoreauBrotoAutop20_WOLS870103 MoreauBrotoAutop21_WOLS870103
   MoreauBrotoAutop22_WOLS870103 MoreauBrotoAutop23_WOLS870103 MoreauBrotoAutop24_WOLS870103
   MoreauBrotoAutop25_WOLS870103 MoreauBrotoAutop26_WOLS870103 MoreauBrotoAutop27_WOLS870103
   MoreauBrotoAutop28_WOLS870103 MoreauBrotoAutop29_WOLS870103 MoreauBrotoAutop30_WOLS870103
   MoreauBrotoAutop1_ZIMJ680104 MoreauBrotoAutop3_ZIMJ680104 MoreauBrotoAutop4_ZIMJ680104
   MoreauBrotoAutop6_ZIMJ680104 MoreauBrotoAutop7_ZIMJ680104 MoreauBrotoAutop8_ZIMJ680104
   MoreauBrotoAutop9_ZIMJ680104 MoreauBrotoAutop10_ZIMJ680104 MoreauBrotoAutop11_ZIMJ680104
   MoreauBrotoAutop12_ZIMJ680104 MoreauBrotoAutop13_ZIMJ680104 MoreauBrotoAutop14_ZIMJ680104
   MoreauBrotoAutop15_ZIMJ680104 MoreauBrotoAutop16_ZIMJ680104 MoreauBrotoAutop17_ZIMJ680104
   MoreauBrotoAutop18_ZIMJ680104 MoreauBrotoAutop19_ZIMJ680104 MoreauBrotoAutop20_ZIMJ680104
   MoreauBrotoAutop21_ZIMJ680104 MoreauBrotoAutop22_ZIMJ680104 MoreauBrotoAutop23_ZIMJ680104
   MoreauBrotoAutop24_ZIMJ680104 MoreauBrotoAutop25_ZIMJ680104 MoreauBrotoAutop26_ZIMJ680104
   MoreauBrotoAutop27_ZIMJ680104 MoreauBrotoAutop28_ZIMJ680104 MoreauBrotoAutop29_ZIMJ680104
   MoreauBrotoAutop30_ZIMJ680104 MoreauBrotoAutop1_FAUJ880111 MoreauBrotoAutop3_FAUJ880111
   MoreauBrotoAutop4_FAUJ880111 MoreauBrotoAutop6_FAUJ880111 MoreauBrotoAutop7_FAUJ880111
   MoreauBrotoAutop8_FAUJ880111 MoreauBrotoAutop9_FAUJ880111 MoreauBrotoAutop10_FAUJ880111
   MoreauBrotoAutop11_FAUJ880111 MoreauBrotoAutop12_FAUJ880111 MoreauBrotoAutop13_FAUJ880111
   MoreauBrotoAutop14_FAUJ880111 MoreauBrotoAutop15_FAUJ880111 MoreauBrotoAutop16_FAUJ880111
   MoreauBrotoAutop17_FAUJ880111 MoreauBrotoAutop18_FAUJ880111 MoreauBrotoAutop19_FAUJ880111
   MoreauBrotoAutop20_FAUJ880111 MoreauBrotoAutop21_FAUJ880111 MoreauBrotoAutop22_FAUJ880111
   MoreauBrotoAutop23_FAUJ880111 MoreauBrotoAutop24_FAUJ880111 MoreauBrotoAutop25_FAUJ880111
   MoreauBrotoAutop26_FAUJ880111 MoreauBrotoAutop27_FAUJ880111 MoreauBrotoAutop28_FAUJ880111
   MoreauBrotoAutop29_FAUJ880111 MoreauBrotoAutop30_FAUJ880111 MoreauBrotoAutop1_FAUJ880112
   MoreauBrotoAutop3_FAUJ880112 MoreauBrotoAutop5_FAUJ880112 MoreauBrotoAutop8_FAUJ880112
   MoreauBrotoAutop10_FAUJ880112 MoreauBrotoAutop11_FAUJ880112 MoreauBrotoAutop12_FAUJ880112
   MoreauBrotoAutop13_FAUJ880112 MoreauBrotoAutop14_FAUJ880112 MoreauBrotoAutop15_FAUJ880112
   MoreauBrotoAutop16_FAUJ880112 MoreauBrotoAutop17_FAUJ880112 MoreauBrotoAutop18_FAUJ880112
   MoreauBrotoAutop19_FAUJ880112 MoreauBrotoAutop20_FAUJ880112 MoreauBrotoAutop21_FAUJ880112
   MoreauBrotoAutop22_FAUJ880112 MoreauBrotoAutop23_FAUJ880112 MoreauBrotoAutop24_FAUJ880112
   MoreauBrotoAutop25_FAUJ880112 MoreauBrotoAutop26_FAUJ880112 MoreauBrotoAutop27_FAUJ880112
   MoreauBrotoAutop28_FAUJ880112 MoreauBrotoAutop29_FAUJ880112 MoreauBrotoAutop30_FAUJ880112
   MoreauBrotoAutop1_VHEG790101 MoreauBrotoAutop3_VHEG790101 MoreauBrotoAutop5_VHEG790101
   MoreauBrotoAutop6_VHEG790101 MoreauBrotoAutop7_VHEG790101 MoreauBrotoAutop8_VHEG790101
   MoreauBrotoAutop9_VHEG790101 MoreauBrotoAutop10_VHEG790101 MoreauBrotoAutop11_VHEG790101
   MoreauBrotoAutop12_VHEG790101 MoreauBrotoAutop13_VHEG790101 MoreauBrotoAutop14_VHEG790101
   MoreauBrotoAutop15_VHEG790101 MoreauBrotoAutop16_VHEG790101 MoreauBrotoAutop17_VHEG790101
   MoreauBrotoAutop18_VHEG790101 MoreauBrotoAutop19_VHEG790101 MoreauBrotoAutop20_VHEG790101
   MoreauBrotoAutop21_VHEG790101 MoreauBrotoAutop22_VHEG790101 MoreauBrotoAutop23_VHEG790101
   MoreauBrotoAutop24_VHEG790101 MoreauBrotoAutop25_VHEG790101 MoreauBrotoAutop26_VHEG790101
   MoreauBrotoAutop27_VHEG790101 MoreauBrotoAutop28_VHEG790101 MoreauBrotoAutop29_VHEG790101
   MoreauBrotoAutop30_VHEG790101 tau1_SchneiderWrede tau2_SchneiderWrede tau3_SchneiderWrede
   tau4_SchneiderWrede tau5_SchneiderWrede tau6_SchneiderWrede tau7_SchneiderWrede
   tau8_SchneiderWrede tau9_SchneiderWrede tau10_SchneiderWrede tau11_SchneiderWrede
   tau12_SchneiderWrede tau13_SchneiderWrede tau14_SchneiderWrede tau15_SchneiderWrede
   tau16_SchneiderWrede tau17_SchneiderWrede tau18_SchneiderWrede tau19_SchneiderWrede
   tau20_SchneiderWrede tau21_SchneiderWrede tau22_SchneiderWrede tau23_SchneiderWrede
   tau26_SchneiderWrede tau29_SchneiderWrede tau30_SchneiderWrede QSO1_SchneiderWrede
   QSO8_SchneiderWrede QSO10_SchneiderWrede QSO11_SchneiderWrede QSO12_SchneiderWrede
   QSO14_SchneiderWrede QSO16_SchneiderWrede QSO17_SchneiderWrede QSO20_SchneiderWrede
   QSO21_SchneiderWrede QSO22_SchneiderWrede QSO23_SchneiderWrede QSO24_SchneiderWrede
   QSO25_SchneiderWrede QSO26_SchneiderWrede QSO27_SchneiderWrede QSO28_SchneiderWrede
   QSO29_SchneiderWrede QSO30_SchneiderWrede QSO31_SchneiderWrede QSO32_SchneiderWrede
   QSO33_SchneiderWrede QSO34_SchneiderWrede QSO35_SchneiderWrede QSO36_SchneiderWrede
   QSO38_SchneiderWrede tau1_GRAR740104 tau2_GRAR740104 tau3_GRAR740104 tau4_GRAR740104
   tau5_GRAR740104 tau6_GRAR740104 tau7_GRAR740104 tau8_GRAR740104 tau9_GRAR740104
   tau10_GRAR740104 tau11_GRAR740104 tau12_GRAR740104 tau13_GRAR740104 tau14_GRAR740104
   tau15_GRAR740104 tau16_GRAR740104 tau17_GRAR740104 tau18_GRAR740104 tau19_GRAR740104
   tau20_GRAR740104 tau24_GRAR740104 tau25_GRAR740104 tau27_GRAR740104 tau28_GRAR740104
   QSO1_GRAR740104 QSO2_GRAR740104 QSO3_GRAR740104 QSO4_GRAR740104 QSO5_GRAR740104
   QSO6_GRAR740104 QSO7_GRAR740104 QSO8_GRAR740104 QSO9_GRAR740104 QSO10_GRAR740104
   QSO11_GRAR740104 QSO12_GRAR740104 QSO13_GRAR740104 QSO14_GRAR740104 QSO15_GRAR740104
   QSO16_GRAR740104 QSO17_GRAR740104 QSO18_GRAR740104 QSO19_GRAR740104 QSO20_GRAR740104
   QSO21_GRAR740104 QSO22_GRAR740104 QSO23_GRAR740104 QSO24_GRAR740104 QSO25_GRAR740104
   QSO26_GRAR740104 QSO27_GRAR740104 QSO28_GRAR740104 QSO29_GRAR740104 QSO30_GRAR740104
   QSO31_GRAR740104 QSO32_GRAR740104 QSO33_GRAR740104 QSO34_GRAR740104 QSO35_GRAR740104
   QSO36_GRAR740104 QSO37_GRAR740104 QSO39_GRAR740104 QSO40_GRAR740104 QSO41_GRAR740104
```


## union_noflip -- 265 of 1588 descriptors kept

selected by L1-SVC in >= 1 of the CV folds, sign-consistent

By descriptor family:

```
  dipeptide composition                          108
  MoreauBroto autocorrelation                     66
  pairwise composition N(i)/(N(i)+N(j))           32
  CTD (composition/transition/distribution)       26
  quasi-sequence-order                            16
  sequence-order coupling number                  13
  pseudo amino-acid composition                    2
  amino-acid composition                           1
  trivial physicochemical                          1
```

Full list (265 names):

```
   netCharge K AR AE AI AF AY RA RE RQ RK RS RY NQ NH NI NP NW DR DD DC DI DP DS CA CR CN CG CF
   CS EA EG EI ES EW EY EV QC QL QK QP QS QY QV GA GD GI GK GF HR HD HQ HH HK HW HY IH IS IY LE
   LQ LH LK LP LS LW LY LV KI KL KM KP KS KY KV MC MG FN FI FT FY FV PR PS PT SC SM SY TC TI TK
   TF TP TS WL WY YA YR YC YG YH YF YS YW YV VR VG VH VF VP pcEA pcED pcEK pcEN pcES pcEV pcEW
   pcFK pcKE pcKT pcKV pcLT pcMK pcNA pcRC pcRF pcRG pcRK pcRW pcSG pcTA pcTC pcTG pcTK pcTN
   pcVG pcVK pcVL pcYK pcYR pcYT pcYW _SolventAccessibilityC1 _SolventAccessibilityC3
   _PolarizabilityT13 _ChargeT12 _ChargeT13 _ChargeT23 _PolarizabilityD1100 _PolarizabilityD3001
   _PolarizabilityD3025 _SolventAccessibilityD1025 _SolventAccessibilityD2025
   _SolventAccessibilityD2075 _SecondaryStrD2050 _SecondaryStrD3001 _SecondaryStrD3100
   _ChargeD1075 _ChargeD3100 _PolarityD1025 _PolarityD3075 _NormalizedVDWVD2075
   _NormalizedVDWVD2100 _HydrophobicityD2025 _HydrophobicityD2050 _HydrophobicityD3025
   _HydrophobicityD3050 _HydrophobicityD3100 PAAC22 PAAC27 MoreauBrotoAutop10_KYTJ820101
   MoreauBrotoAutop13_KYTJ820101 MoreauBrotoAutop16_KYTJ820101 MoreauBrotoAutop3_BHAR880101
   MoreauBrotoAutop6_BHAR880101 MoreauBrotoAutop7_BHAR880101 MoreauBrotoAutop9_BHAR880101
   MoreauBrotoAutop25_BHAR880101 MoreauBrotoAutop29_BHAR880101 MoreauBrotoAutop30_BHAR880101
   MoreauBrotoAutop5_CHAM820101 MoreauBrotoAutop8_CHAM820101 MoreauBrotoAutop30_CHAM820101
   MoreauBrotoAutop2_CHAM820102 MoreauBrotoAutop13_CHAM820102 MoreauBrotoAutop19_CHAM820102
   MoreauBrotoAutop21_CHAM820102 MoreauBrotoAutop25_CHAM820102 MoreauBrotoAutop26_CHAM820102
   MoreauBrotoAutop28_CHAM820102 MoreauBrotoAutop5_RADA880106 MoreauBrotoAutop12_RADA880106
   MoreauBrotoAutop13_RADA880106 MoreauBrotoAutop25_RADA880106 MoreauBrotoAutop7_CHAM810101
   MoreauBrotoAutop8_CHAM810101 MoreauBrotoAutop10_CHAM810101 MoreauBrotoAutop11_CHAM810101
   MoreauBrotoAutop16_CHAM810101 MoreauBrotoAutop19_CHAM810101 MoreauBrotoAutop20_CHAM810101
   MoreauBrotoAutop21_CHAM810101 MoreauBrotoAutop22_CHAM810101 MoreauBrotoAutop24_CHAM810101
   MoreauBrotoAutop12_DAYM780201 MoreauBrotoAutop13_DAYM780201 MoreauBrotoAutop25_DAYM780201
   MoreauBrotoAutop26_DAYM780201 MoreauBrotoAutop28_DAYM780201 MoreauBrotoAutop29_DAYM780201
   MoreauBrotoAutop2_WOLS870101 MoreauBrotoAutop6_WOLS870101 MoreauBrotoAutop7_WOLS870101
   MoreauBrotoAutop9_WOLS870101 MoreauBrotoAutop10_WOLS870101 MoreauBrotoAutop13_WOLS870101
   MoreauBrotoAutop20_WOLS870101 MoreauBrotoAutop28_WOLS870101 MoreauBrotoAutop29_WOLS870101
   MoreauBrotoAutop30_WOLS870101 MoreauBrotoAutop8_WOLS870102 MoreauBrotoAutop14_WOLS870102
   MoreauBrotoAutop18_WOLS870102 MoreauBrotoAutop20_WOLS870102 MoreauBrotoAutop22_WOLS870102
   MoreauBrotoAutop26_WOLS870103 MoreauBrotoAutop27_WOLS870103 MoreauBrotoAutop9_ZIMJ680104
   MoreauBrotoAutop12_ZIMJ680104 MoreauBrotoAutop23_ZIMJ680104 MoreauBrotoAutop16_FAUJ880112
   MoreauBrotoAutop18_FAUJ880112 MoreauBrotoAutop19_FAUJ880112 MoreauBrotoAutop24_FAUJ880112
   MoreauBrotoAutop26_FAUJ880112 MoreauBrotoAutop23_VHEG790101 tau2_SchneiderWrede
   tau9_SchneiderWrede tau11_SchneiderWrede QSO11_SchneiderWrede QSO22_SchneiderWrede
   QSO24_SchneiderWrede QSO25_SchneiderWrede QSO26_SchneiderWrede QSO27_SchneiderWrede
   QSO28_SchneiderWrede tau2_GRAR740104 tau3_GRAR740104 tau4_GRAR740104 tau7_GRAR740104
   tau8_GRAR740104 tau9_GRAR740104 tau12_GRAR740104 tau13_GRAR740104 tau20_GRAR740104
   tau24_GRAR740104 QSO3_GRAR740104 QSO4_GRAR740104 QSO7_GRAR740104 QSO11_GRAR740104
   QSO23_GRAR740104 QSO27_GRAR740104 QSO28_GRAR740104 QSO29_GRAR740104 QSO31_GRAR740104
```


## union_noflip_dummythresh -- 127 of 1588 descriptors kept

selected in more folds than the best of the random dummy descriptors, sign-consistent

By descriptor family:

```
  dipeptide composition                           54
  MoreauBroto autocorrelation                     25
  pairwise composition N(i)/(N(i)+N(j))           17
  CTD (composition/transition/distribution)       13
  quasi-sequence-order                             8
  sequence-order coupling number                   7
  amino-acid composition                           1
  pseudo amino-acid composition                    1
  trivial physicochemical                          1
```

Full list (127 names):

```
   netCharge K AF RY NQ NH NI NW DR DI DP CR CF CS EY EV QL QK QP QS QV GA GK HD HQ HY IH LE LK
   LP LS LW KL KM KP KS KV MC FI FV PR PS PT SC SY TC TI TF TP WL WY YA YW VR VH VF pcEA pcEV
   pcKV pcMK pcNA pcRC pcRG pcRW pcTA pcTC pcTG pcTK pcTN pcVK pcYK pcYT pcYW
   _SolventAccessibilityC1 _SolventAccessibilityC3 _PolarizabilityT13 _ChargeT12 _ChargeT13
   _ChargeT23 _SolventAccessibilityD2075 _SecondaryStrD3001 _SecondaryStrD3100 _PolarityD1025
   _PolarityD3075 _HydrophobicityD2025 _HydrophobicityD3025 PAAC22 MoreauBrotoAutop10_KYTJ820101
   MoreauBrotoAutop6_BHAR880101 MoreauBrotoAutop25_BHAR880101 MoreauBrotoAutop30_BHAR880101
   MoreauBrotoAutop30_CHAM820101 MoreauBrotoAutop13_CHAM820102 MoreauBrotoAutop25_CHAM820102
   MoreauBrotoAutop28_CHAM820102 MoreauBrotoAutop25_RADA880106 MoreauBrotoAutop10_CHAM810101
   MoreauBrotoAutop11_CHAM810101 MoreauBrotoAutop21_CHAM810101 MoreauBrotoAutop24_CHAM810101
   MoreauBrotoAutop28_DAYM780201 MoreauBrotoAutop29_DAYM780201 MoreauBrotoAutop2_WOLS870101
   MoreauBrotoAutop7_WOLS870101 MoreauBrotoAutop13_WOLS870101 MoreauBrotoAutop29_WOLS870101
   MoreauBrotoAutop8_WOLS870102 MoreauBrotoAutop26_WOLS870103 MoreauBrotoAutop23_ZIMJ680104
   MoreauBrotoAutop18_FAUJ880112 MoreauBrotoAutop26_FAUJ880112 MoreauBrotoAutop23_VHEG790101
   tau9_SchneiderWrede tau11_SchneiderWrede QSO11_SchneiderWrede QSO28_SchneiderWrede
   tau2_GRAR740104 tau3_GRAR740104 tau4_GRAR740104 tau9_GRAR740104 tau12_GRAR740104
   QSO3_GRAR740104 QSO4_GRAR740104 QSO7_GRAR740104 QSO27_GRAR740104 QSO28_GRAR740104
   QSO29_GRAR740104
```


## intersect_noflip -- 26 of 1588 descriptors kept

selected in ALL CV folds, sign-consistent -- the variant the published model used

By descriptor family:

```
  dipeptide composition                            8
  pairwise composition N(i)/(N(i)+N(j))            4
  CTD (composition/transition/distribution)        3
  MoreauBroto autocorrelation                      3
  quasi-sequence-order                             3
  sequence-order coupling number                   3
  pseudo amino-acid composition                    1
  trivial physicochemical                          1
```

Descriptors, with the Z-scoring statistics from the training split:

```
  descriptor                                     mean              std
  netCharge                                 2.6023529        3.3108725
  QK                                       0.20893529        1.0758508
  QS                                           0.0956       0.77419723
  QV                                       0.14891765       0.94405477
  GK                                       0.95865294        2.3201371
  LK                                        1.7457706        3.8508203
  LW                                       0.40087647        1.8081223
  SC                                           0.0575       0.52117078
  VH                                       0.10542353       0.74234976
  pcKV                                     0.49795167       0.39282817
  pcMK                                     0.17339978       0.31966669
  pcRW                                     0.44212656       0.45651933
  pcYW                                     0.30396078       0.42539257
  _SolventAccessibilityC3                  0.19300706       0.12141233
  _SolventAccessibilityD2075                58.741734        23.319301
  _HydrophobicityD2025                      26.246323         23.30988
  PAAC22                                    6.6590547        2.1663677
  MoreauBrotoAutop30_BHAR880101         -0.0075041176       0.20598657
  MoreauBrotoAutop11_CHAM810101           -0.13766294       0.89962601
  MoreauBrotoAutop29_DAYM780201          0.0026935294       0.20752607
  tau2_GRAR740104                            10332.78         2718.262
  tau3_GRAR740104                           8658.0659        2610.3416
  tau4_GRAR740104                           8339.2243        2860.6562
  QSO3_GRAR740104                       3.6058824e-07    9.1070736e-07
  QSO27_GRAR740104                        0.059133492      0.021066845
  QSO29_GRAR740104                        0.055171623      0.017917889
```


## Comparison with the published 12-descriptor model

The published model (286 AMP + 286 decoy, intersect_noflip) kept these 12.
A tick is this run's variant keeping the same descriptor.

| descriptor | filterOnly | union | union_dummythresh | intersect |
|---|---|---|---|---|
| netCharge | yes | yes | yes | yes |
| FC | yes | no | no | no |
| LW | yes | yes | yes | yes |
| DP | yes | yes | yes | no |
| NK | yes | no | no | no |
| AE | yes | yes | no | no |
| pcMK | yes | yes | yes | yes |
| _SolventAccessibilityD1025 | yes | yes | no | no |
| tau2_GRAR740104 | yes | yes | yes | yes |
| tau4_GRAR740104 | yes | yes | yes | yes |
| QSO50_GRAR740104 | no | no | no | no |
| QSO29_GRAR740104 | yes | yes | yes | yes |

- `union_noflip` retains 9 of the published 12 and adds 256 the published model did not use.
- `union_noflip_dummythresh` retains 7 of the published 12 and adds 120 the published model did not use.
- `intersect_noflip` retains 6 of the published 12 and adds 20 the published model did not use.

