# Descriptors kept by the L1-SVC filter

    dataset    published_286
    config     published-params
    run        runs/published_286__published-params

```
Training   the dataset's own 'train' split: 486 sequences (243 AMP / 243 decoy),
           1588 descriptors in
Curation   none declared; the dataset's partition is used as given
Held out   test -- the filter never sees it
Scored on  test
Filter     pipeline/filter_L1SVC.py, config published-params:
           seed=200184 alpha_MWU=1.0 rho_crit=0.95 tol=1E-4 maxIter=1E6
           n_CV=15 CVTestFraction=0.2 C in [1E-3, 1E1] over 15 points
           optFtol=1E-2 nDummy=10
```

## L1-SVC regularisation strength

    best C from the grid search  1.000000e-01
    C after Powell refinement    9.870336e-02

## How many descriptors came out

1588 descriptors in.

| variant | kept | held-out score | meaning |
|---|---:|---|---|
| filterOnly | 1329 | acc 0.9535 / MCC 0.9080 | survived the Mann-Whitney-U prefilter and collinearity pruning only (no L1 sparsity applied) |
| union_noflip | 369 | acc 0.9419 / MCC 0.8840 | selected by L1-SVC in >= 1 of the CV folds, sign-consistent |
| union_noflip_dummythresh | 12 | acc 0.9419 / MCC 0.8859 | selected in more folds than the best of the random dummy descriptors, sign-consistent |
| intersect_noflip | 12 | acc 0.9419 / MCC 0.8859 | selected in ALL CV folds, sign-consistent -- the variant the published model used |


## filterOnly -- 1329 of 1588 descriptors kept

survived the Mann-Whitney-U prefilter and collinearity pruning only (no L1 sparsity applied)

By descriptor family:

```
  MoreauBroto autocorrelation                    404
  dipeptide composition                          397
  pairwise composition N(i)/(N(i)+N(j))          257
  CTD (composition/transition/distribution)      132
  quasi-sequence-order                            74
  sequence-order coupling number                  46
  pseudo amino-acid composition                   11
  amino-acid composition                           4
  trivial physicochemical                          4
```

Full list (1329 names):

```
   length netCharge meanEisenbergHydrophobicity meanVdWVolume G I K F AA AR AN AD AC AE AQ AG AH
   AI AL AK AM AF AP AS AT AW AY AV RA RR RN RD RC RE RQ RG RH RI RL RK RM RF RP RS RT RW RY RV
   NA NR NN ND NC NE NQ NG NH NI NL NK NM NF NP NS NT NW NY NV DA DR DN DD DC DE DQ DG DH DI DL
   DK DM DF DP DS DT DW DY DV CA CR CN CD CC CE CG CH CI CL CK CM CF CP CS CT CW CY CV EA ER EN
   ED EC EE EQ EG EH EI EL EK EM EF EP ES ET EY EV QA QR QN QD QC QE QQ QG QH QI QL QK QM QF QP
   QS QT QW QY QV GA GR GN GD GC GE GQ GG GH GI GL GK GM GF GP GS GT GW GY GV HA HR HN HD HC HE
   HQ HG HH HI HL HK HM HF HP HS HT HW HY HV IA IR IN ID IC IE IQ IG IH II IL IK IM IF IP IS IT
   IW IY IV LA LR LN LD LC LE LQ LG LH LI LL LK LM LF LP LS LT LW LY LV KA KR KN KD KC KE KQ KG
   KH KI KL KK KM KF KP KS KT KW KY KV MA MR MN MD MC ME MQ MG MH MI ML MK MM MF MP MS MT MW MY
   MV FA FR FN FD FC FE FQ FG FH FI FL FK FM FF FP FS FT FW FY FV PA PR PN PD PC PE PQ PG PH PI
   PL PK PM PF PP PS PT PW PY PV SA SR SN SD SC SE SQ SG SH SI SL SK SM SF SP SS ST SW SY SV TA
   TR TN TD TC TE TQ TG TH TI TL TK TM TF TP TS TT TW TY TV WA WR WN WD WC WE WQ WG WH WI WL WK
   WM WF WP WS WT WW WY WV YA YR YN YD YE YQ YG YH YI YL YK YM YF YP YS YT YW YY YV VA VR VN VD
   VC VE VQ VG VH VI VL VK VM VF VP VS VT VW VY VV pcAC pcAD pcAE pcAF pcAG pcAH pcAI pcAK pcAL
   pcAM pcAN pcAP pcAQ pcAR pcAS pcAT pcAV pcAW pcAY pcCL pcDM pcEA pcED pcEF pcEG pcEH pcEI
   pcEK pcEL pcEN pcEP pcEQ pcER pcES pcET pcEV pcEW pcEY pcFA pcFC pcFD pcFE pcFG pcFH pcFI
   pcFK pcFL pcFM pcFN pcFP pcFQ pcFR pcFS pcFT pcFV pcFW pcFY pcGA pcGC pcGD pcGE pcGF pcGH
   pcGI pcGK pcGL pcGM pcGN pcGP pcGQ pcGR pcGS pcGT pcGV pcGW pcGY pcHE pcHK pcHL pcHY pcIA
   pcIC pcID pcIE pcIF pcIG pcIH pcIK pcIL pcIM pcIN pcIP pcIQ pcIR pcIS pcIT pcIV pcIW pcIY
   pcKA pcKC pcKD pcKE pcKF pcKG pcKH pcKI pcKL pcKM pcKN pcKP pcKQ pcKR pcKS pcKT pcKV pcKW
   pcKY pcLA pcLC pcLD pcLE pcLF pcLG pcLH pcLI pcLK pcLM pcLN pcLP pcLQ pcLR pcLS pcLT pcLV
   pcLW pcLY pcMK pcNA pcNC pcNE pcNF pcNH pcNI pcNK pcNL pcNM pcNP pcNR pcNS pcNT pcNV pcNY
   pcPA pcPC pcPD pcPE pcPF pcPG pcPH pcPI pcPK pcPL pcPM pcPN pcPQ pcPR pcPS pcPT pcPV pcPW
   pcPY pcQM pcRA pcRC pcRD pcRE pcRF pcRG pcRH pcRI pcRK pcRL pcRM pcRN pcRP pcRQ pcRS pcRT
   pcRV pcRW pcRY pcSA pcSC pcSD pcSE pcSF pcSG pcSH pcSI pcSK pcSL pcSM pcSN pcSP pcSQ pcSR
   pcST pcSV pcSW pcSY pcTA pcTC pcTD pcTE pcTF pcTG pcTH pcTI pcTK pcTL pcTM pcTN pcTP pcTQ
   pcTR pcTS pcTV pcTW pcTY pcVA pcVC pcVD pcVE pcVF pcVG pcVH pcVI pcVK pcVL pcVM pcVN pcVP
   pcVQ pcVR pcVS pcVT pcVW pcVY pcWF pcYA pcYE pcYK pcYP pcYR pcYS pcYT _PolarizabilityC1
   _PolarizabilityC2 _PolarizabilityC3 _SolventAccessibilityC1 _SolventAccessibilityC2
   _SolventAccessibilityC3 _SecondaryStrC1 _SecondaryStrC2 _SecondaryStrC3 _ChargeC1 _ChargeC2
   _ChargeC3 _PolarityC1 _PolarityC2 _PolarityC3 _NormalizedVDWVC1 _NormalizedVDWVC2
   _HydrophobicityC2 _HydrophobicityC3 _PolarizabilityT12 _PolarizabilityT13 _PolarizabilityT23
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
   _ChargeD2075 _ChargeD2100 _ChargeD3001 _ChargeD3025 _ChargeD3100 _PolarityD1001
   _PolarityD1025 _PolarityD1050 _PolarityD1075 _PolarityD1100 _PolarityD2001 _PolarityD2025
   _PolarityD2050 _PolarityD2075 _PolarityD2100 _PolarityD3001 _PolarityD3025 _PolarityD3050
   _PolarityD3075 _NormalizedVDWVD1001 _NormalizedVDWVD1025 _NormalizedVDWVD1050
   _NormalizedVDWVD1075 _NormalizedVDWVD1100 _NormalizedVDWVD2001 _NormalizedVDWVD2025
   _NormalizedVDWVD2050 _NormalizedVDWVD2075 _NormalizedVDWVD2100 _HydrophobicityD2001
   _HydrophobicityD2025 _HydrophobicityD2050 _HydrophobicityD2075 _HydrophobicityD2100
   _HydrophobicityD3001 _HydrophobicityD3025 _HydrophobicityD3050 _HydrophobicityD3075
   _HydrophobicityD3100 PAAC1 PAAC11 PAAC16 PAAC20 PAAC21 PAAC22 PAAC23 PAAC24 PAAC25 PAAC26
   PAAC27 MoreauBrotoAutop2_KYTJ820101 MoreauBrotoAutop5_KYTJ820101 MoreauBrotoAutop6_KYTJ820101
   MoreauBrotoAutop7_KYTJ820101 MoreauBrotoAutop8_KYTJ820101 MoreauBrotoAutop9_KYTJ820101
   MoreauBrotoAutop10_KYTJ820101 MoreauBrotoAutop11_KYTJ820101 MoreauBrotoAutop12_KYTJ820101
   MoreauBrotoAutop13_KYTJ820101 MoreauBrotoAutop14_KYTJ820101 MoreauBrotoAutop15_KYTJ820101
   MoreauBrotoAutop16_KYTJ820101 MoreauBrotoAutop17_KYTJ820101 MoreauBrotoAutop18_KYTJ820101
   MoreauBrotoAutop19_KYTJ820101 MoreauBrotoAutop20_KYTJ820101 MoreauBrotoAutop21_KYTJ820101
   MoreauBrotoAutop22_KYTJ820101 MoreauBrotoAutop23_KYTJ820101 MoreauBrotoAutop24_KYTJ820101
   MoreauBrotoAutop25_KYTJ820101 MoreauBrotoAutop26_KYTJ820101 MoreauBrotoAutop27_KYTJ820101
   MoreauBrotoAutop28_KYTJ820101 MoreauBrotoAutop29_KYTJ820101 MoreauBrotoAutop30_KYTJ820101
   MoreauBrotoAutop4_BHAR880101 MoreauBrotoAutop6_BHAR880101 MoreauBrotoAutop7_BHAR880101
   MoreauBrotoAutop8_BHAR880101 MoreauBrotoAutop9_BHAR880101 MoreauBrotoAutop10_BHAR880101
   MoreauBrotoAutop11_BHAR880101 MoreauBrotoAutop12_BHAR880101 MoreauBrotoAutop13_BHAR880101
   MoreauBrotoAutop14_BHAR880101 MoreauBrotoAutop15_BHAR880101 MoreauBrotoAutop16_BHAR880101
   MoreauBrotoAutop17_BHAR880101 MoreauBrotoAutop18_BHAR880101 MoreauBrotoAutop19_BHAR880101
   MoreauBrotoAutop20_BHAR880101 MoreauBrotoAutop21_BHAR880101 MoreauBrotoAutop22_BHAR880101
   MoreauBrotoAutop23_BHAR880101 MoreauBrotoAutop24_BHAR880101 MoreauBrotoAutop25_BHAR880101
   MoreauBrotoAutop26_BHAR880101 MoreauBrotoAutop27_BHAR880101 MoreauBrotoAutop28_BHAR880101
   MoreauBrotoAutop29_BHAR880101 MoreauBrotoAutop30_BHAR880101 MoreauBrotoAutop2_CHAM820101
   MoreauBrotoAutop4_CHAM820101 MoreauBrotoAutop6_CHAM820101 MoreauBrotoAutop7_CHAM820101
   MoreauBrotoAutop8_CHAM820101 MoreauBrotoAutop9_CHAM820101 MoreauBrotoAutop10_CHAM820101
   MoreauBrotoAutop11_CHAM820101 MoreauBrotoAutop12_CHAM820101 MoreauBrotoAutop13_CHAM820101
   MoreauBrotoAutop14_CHAM820101 MoreauBrotoAutop15_CHAM820101 MoreauBrotoAutop16_CHAM820101
   MoreauBrotoAutop17_CHAM820101 MoreauBrotoAutop18_CHAM820101 MoreauBrotoAutop19_CHAM820101
   MoreauBrotoAutop20_CHAM820101 MoreauBrotoAutop21_CHAM820101 MoreauBrotoAutop22_CHAM820101
   MoreauBrotoAutop23_CHAM820101 MoreauBrotoAutop24_CHAM820101 MoreauBrotoAutop25_CHAM820101
   MoreauBrotoAutop26_CHAM820101 MoreauBrotoAutop27_CHAM820101 MoreauBrotoAutop28_CHAM820101
   MoreauBrotoAutop29_CHAM820101 MoreauBrotoAutop30_CHAM820101 MoreauBrotoAutop2_CHAM820102
   MoreauBrotoAutop4_CHAM820102 MoreauBrotoAutop5_CHAM820102 MoreauBrotoAutop7_CHAM820102
   MoreauBrotoAutop8_CHAM820102 MoreauBrotoAutop9_CHAM820102 MoreauBrotoAutop10_CHAM820102
   MoreauBrotoAutop11_CHAM820102 MoreauBrotoAutop12_CHAM820102 MoreauBrotoAutop13_CHAM820102
   MoreauBrotoAutop14_CHAM820102 MoreauBrotoAutop15_CHAM820102 MoreauBrotoAutop16_CHAM820102
   MoreauBrotoAutop17_CHAM820102 MoreauBrotoAutop18_CHAM820102 MoreauBrotoAutop19_CHAM820102
   MoreauBrotoAutop20_CHAM820102 MoreauBrotoAutop21_CHAM820102 MoreauBrotoAutop22_CHAM820102
   MoreauBrotoAutop23_CHAM820102 MoreauBrotoAutop24_CHAM820102 MoreauBrotoAutop25_CHAM820102
   MoreauBrotoAutop26_CHAM820102 MoreauBrotoAutop27_CHAM820102 MoreauBrotoAutop28_CHAM820102
   MoreauBrotoAutop29_CHAM820102 MoreauBrotoAutop30_CHAM820102 MoreauBrotoAutop2_RADA880106
   MoreauBrotoAutop4_RADA880106 MoreauBrotoAutop5_RADA880106 MoreauBrotoAutop6_RADA880106
   MoreauBrotoAutop7_RADA880106 MoreauBrotoAutop8_RADA880106 MoreauBrotoAutop9_RADA880106
   MoreauBrotoAutop10_RADA880106 MoreauBrotoAutop11_RADA880106 MoreauBrotoAutop12_RADA880106
   MoreauBrotoAutop13_RADA880106 MoreauBrotoAutop14_RADA880106 MoreauBrotoAutop15_RADA880106
   MoreauBrotoAutop16_RADA880106 MoreauBrotoAutop17_RADA880106 MoreauBrotoAutop18_RADA880106
   MoreauBrotoAutop19_RADA880106 MoreauBrotoAutop20_RADA880106 MoreauBrotoAutop21_RADA880106
   MoreauBrotoAutop22_RADA880106 MoreauBrotoAutop23_RADA880106 MoreauBrotoAutop24_RADA880106
   MoreauBrotoAutop25_RADA880106 MoreauBrotoAutop26_RADA880106 MoreauBrotoAutop27_RADA880106
   MoreauBrotoAutop28_RADA880106 MoreauBrotoAutop29_RADA880106 MoreauBrotoAutop30_RADA880106
   MoreauBrotoAutop2_BIGC670101 MoreauBrotoAutop4_BIGC670101 MoreauBrotoAutop6_BIGC670101
   MoreauBrotoAutop7_BIGC670101 MoreauBrotoAutop8_BIGC670101 MoreauBrotoAutop9_BIGC670101
   MoreauBrotoAutop10_BIGC670101 MoreauBrotoAutop11_BIGC670101 MoreauBrotoAutop12_BIGC670101
   MoreauBrotoAutop13_BIGC670101 MoreauBrotoAutop14_BIGC670101 MoreauBrotoAutop15_BIGC670101
   MoreauBrotoAutop16_BIGC670101 MoreauBrotoAutop17_BIGC670101 MoreauBrotoAutop18_BIGC670101
   MoreauBrotoAutop19_BIGC670101 MoreauBrotoAutop20_BIGC670101 MoreauBrotoAutop21_BIGC670101
   MoreauBrotoAutop22_BIGC670101 MoreauBrotoAutop23_BIGC670101 MoreauBrotoAutop24_BIGC670101
   MoreauBrotoAutop25_BIGC670101 MoreauBrotoAutop26_BIGC670101 MoreauBrotoAutop27_BIGC670101
   MoreauBrotoAutop28_BIGC670101 MoreauBrotoAutop29_BIGC670101 MoreauBrotoAutop30_BIGC670101
   MoreauBrotoAutop2_CHAM810101 MoreauBrotoAutop5_CHAM810101 MoreauBrotoAutop6_CHAM810101
   MoreauBrotoAutop7_CHAM810101 MoreauBrotoAutop8_CHAM810101 MoreauBrotoAutop9_CHAM810101
   MoreauBrotoAutop10_CHAM810101 MoreauBrotoAutop11_CHAM810101 MoreauBrotoAutop12_CHAM810101
   MoreauBrotoAutop13_CHAM810101 MoreauBrotoAutop14_CHAM810101 MoreauBrotoAutop15_CHAM810101
   MoreauBrotoAutop16_CHAM810101 MoreauBrotoAutop17_CHAM810101 MoreauBrotoAutop18_CHAM810101
   MoreauBrotoAutop19_CHAM810101 MoreauBrotoAutop20_CHAM810101 MoreauBrotoAutop21_CHAM810101
   MoreauBrotoAutop22_CHAM810101 MoreauBrotoAutop23_CHAM810101 MoreauBrotoAutop24_CHAM810101
   MoreauBrotoAutop25_CHAM810101 MoreauBrotoAutop26_CHAM810101 MoreauBrotoAutop27_CHAM810101
   MoreauBrotoAutop28_CHAM810101 MoreauBrotoAutop29_CHAM810101 MoreauBrotoAutop30_CHAM810101
   MoreauBrotoAutop1_DAYM780201 MoreauBrotoAutop4_DAYM780201 MoreauBrotoAutop5_DAYM780201
   MoreauBrotoAutop7_DAYM780201 MoreauBrotoAutop8_DAYM780201 MoreauBrotoAutop9_DAYM780201
   MoreauBrotoAutop10_DAYM780201 MoreauBrotoAutop11_DAYM780201 MoreauBrotoAutop12_DAYM780201
   MoreauBrotoAutop13_DAYM780201 MoreauBrotoAutop14_DAYM780201 MoreauBrotoAutop15_DAYM780201
   MoreauBrotoAutop16_DAYM780201 MoreauBrotoAutop17_DAYM780201 MoreauBrotoAutop18_DAYM780201
   MoreauBrotoAutop19_DAYM780201 MoreauBrotoAutop20_DAYM780201 MoreauBrotoAutop21_DAYM780201
   MoreauBrotoAutop22_DAYM780201 MoreauBrotoAutop23_DAYM780201 MoreauBrotoAutop24_DAYM780201
   MoreauBrotoAutop25_DAYM780201 MoreauBrotoAutop26_DAYM780201 MoreauBrotoAutop27_DAYM780201
   MoreauBrotoAutop28_DAYM780201 MoreauBrotoAutop29_DAYM780201 MoreauBrotoAutop30_DAYM780201
   MoreauBrotoAutop2_WOLS870101 MoreauBrotoAutop5_WOLS870101 MoreauBrotoAutop6_WOLS870101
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
   MoreauBrotoAutop2_WOLS870103 MoreauBrotoAutop5_WOLS870103 MoreauBrotoAutop7_WOLS870103
   MoreauBrotoAutop8_WOLS870103 MoreauBrotoAutop9_WOLS870103 MoreauBrotoAutop10_WOLS870103
   MoreauBrotoAutop11_WOLS870103 MoreauBrotoAutop12_WOLS870103 MoreauBrotoAutop13_WOLS870103
   MoreauBrotoAutop14_WOLS870103 MoreauBrotoAutop15_WOLS870103 MoreauBrotoAutop16_WOLS870103
   MoreauBrotoAutop17_WOLS870103 MoreauBrotoAutop18_WOLS870103 MoreauBrotoAutop19_WOLS870103
   MoreauBrotoAutop20_WOLS870103 MoreauBrotoAutop21_WOLS870103 MoreauBrotoAutop22_WOLS870103
   MoreauBrotoAutop23_WOLS870103 MoreauBrotoAutop24_WOLS870103 MoreauBrotoAutop25_WOLS870103
   MoreauBrotoAutop26_WOLS870103 MoreauBrotoAutop27_WOLS870103 MoreauBrotoAutop28_WOLS870103
   MoreauBrotoAutop29_WOLS870103 MoreauBrotoAutop30_WOLS870103 MoreauBrotoAutop1_ZIMJ680104
   MoreauBrotoAutop3_ZIMJ680104 MoreauBrotoAutop4_ZIMJ680104 MoreauBrotoAutop6_ZIMJ680104
   MoreauBrotoAutop7_ZIMJ680104 MoreauBrotoAutop8_ZIMJ680104 MoreauBrotoAutop9_ZIMJ680104
   MoreauBrotoAutop10_ZIMJ680104 MoreauBrotoAutop11_ZIMJ680104 MoreauBrotoAutop12_ZIMJ680104
   MoreauBrotoAutop13_ZIMJ680104 MoreauBrotoAutop14_ZIMJ680104 MoreauBrotoAutop15_ZIMJ680104
   MoreauBrotoAutop16_ZIMJ680104 MoreauBrotoAutop17_ZIMJ680104 MoreauBrotoAutop18_ZIMJ680104
   MoreauBrotoAutop19_ZIMJ680104 MoreauBrotoAutop20_ZIMJ680104 MoreauBrotoAutop21_ZIMJ680104
   MoreauBrotoAutop22_ZIMJ680104 MoreauBrotoAutop23_ZIMJ680104 MoreauBrotoAutop24_ZIMJ680104
   MoreauBrotoAutop25_ZIMJ680104 MoreauBrotoAutop26_ZIMJ680104 MoreauBrotoAutop27_ZIMJ680104
   MoreauBrotoAutop28_ZIMJ680104 MoreauBrotoAutop29_ZIMJ680104 MoreauBrotoAutop30_ZIMJ680104
   MoreauBrotoAutop2_FAUJ880111 MoreauBrotoAutop3_FAUJ880111 MoreauBrotoAutop4_FAUJ880111
   MoreauBrotoAutop6_FAUJ880111 MoreauBrotoAutop7_FAUJ880111 MoreauBrotoAutop8_FAUJ880111
   MoreauBrotoAutop9_FAUJ880111 MoreauBrotoAutop10_FAUJ880111 MoreauBrotoAutop11_FAUJ880111
   MoreauBrotoAutop12_FAUJ880111 MoreauBrotoAutop13_FAUJ880111 MoreauBrotoAutop14_FAUJ880111
   MoreauBrotoAutop15_FAUJ880111 MoreauBrotoAutop16_FAUJ880111 MoreauBrotoAutop17_FAUJ880111
   MoreauBrotoAutop18_FAUJ880111 MoreauBrotoAutop19_FAUJ880111 MoreauBrotoAutop20_FAUJ880111
   MoreauBrotoAutop21_FAUJ880111 MoreauBrotoAutop22_FAUJ880111 MoreauBrotoAutop23_FAUJ880111
   MoreauBrotoAutop24_FAUJ880111 MoreauBrotoAutop25_FAUJ880111 MoreauBrotoAutop26_FAUJ880111
   MoreauBrotoAutop27_FAUJ880111 MoreauBrotoAutop28_FAUJ880111 MoreauBrotoAutop29_FAUJ880111
   MoreauBrotoAutop30_FAUJ880111 MoreauBrotoAutop1_FAUJ880112 MoreauBrotoAutop3_FAUJ880112
   MoreauBrotoAutop5_FAUJ880112 MoreauBrotoAutop8_FAUJ880112 MoreauBrotoAutop9_FAUJ880112
   MoreauBrotoAutop10_FAUJ880112 MoreauBrotoAutop11_FAUJ880112 MoreauBrotoAutop12_FAUJ880112
   MoreauBrotoAutop13_FAUJ880112 MoreauBrotoAutop14_FAUJ880112 MoreauBrotoAutop15_FAUJ880112
   MoreauBrotoAutop16_FAUJ880112 MoreauBrotoAutop17_FAUJ880112 MoreauBrotoAutop18_FAUJ880112
   MoreauBrotoAutop19_FAUJ880112 MoreauBrotoAutop20_FAUJ880112 MoreauBrotoAutop21_FAUJ880112
   MoreauBrotoAutop22_FAUJ880112 MoreauBrotoAutop23_FAUJ880112 MoreauBrotoAutop24_FAUJ880112
   MoreauBrotoAutop25_FAUJ880112 MoreauBrotoAutop26_FAUJ880112 MoreauBrotoAutop27_FAUJ880112
   MoreauBrotoAutop28_FAUJ880112 MoreauBrotoAutop29_FAUJ880112 MoreauBrotoAutop30_FAUJ880112
   MoreauBrotoAutop2_VHEG790101 MoreauBrotoAutop4_VHEG790101 MoreauBrotoAutop6_VHEG790101
   MoreauBrotoAutop8_VHEG790101 MoreauBrotoAutop9_VHEG790101 MoreauBrotoAutop10_VHEG790101
   MoreauBrotoAutop11_VHEG790101 MoreauBrotoAutop12_VHEG790101 MoreauBrotoAutop13_VHEG790101
   MoreauBrotoAutop14_VHEG790101 MoreauBrotoAutop15_VHEG790101 MoreauBrotoAutop16_VHEG790101
   MoreauBrotoAutop17_VHEG790101 MoreauBrotoAutop18_VHEG790101 MoreauBrotoAutop19_VHEG790101
   MoreauBrotoAutop20_VHEG790101 MoreauBrotoAutop21_VHEG790101 MoreauBrotoAutop22_VHEG790101
   MoreauBrotoAutop23_VHEG790101 MoreauBrotoAutop24_VHEG790101 MoreauBrotoAutop25_VHEG790101
   MoreauBrotoAutop26_VHEG790101 MoreauBrotoAutop27_VHEG790101 MoreauBrotoAutop28_VHEG790101
   MoreauBrotoAutop29_VHEG790101 MoreauBrotoAutop30_VHEG790101 tau1_SchneiderWrede
   tau2_SchneiderWrede tau3_SchneiderWrede tau4_SchneiderWrede tau5_SchneiderWrede
   tau6_SchneiderWrede tau7_SchneiderWrede tau8_SchneiderWrede tau9_SchneiderWrede
   tau10_SchneiderWrede tau11_SchneiderWrede tau12_SchneiderWrede tau13_SchneiderWrede
   tau14_SchneiderWrede tau15_SchneiderWrede tau16_SchneiderWrede tau17_SchneiderWrede
   tau18_SchneiderWrede tau19_SchneiderWrede tau20_SchneiderWrede tau21_SchneiderWrede
   tau22_SchneiderWrede tau23_SchneiderWrede QSO1_SchneiderWrede QSO2_SchneiderWrede
   QSO8_SchneiderWrede QSO10_SchneiderWrede QSO11_SchneiderWrede QSO12_SchneiderWrede
   QSO14_SchneiderWrede QSO16_SchneiderWrede QSO17_SchneiderWrede QSO20_SchneiderWrede
   QSO21_SchneiderWrede QSO22_SchneiderWrede QSO23_SchneiderWrede QSO24_SchneiderWrede
   QSO25_SchneiderWrede QSO26_SchneiderWrede QSO27_SchneiderWrede QSO28_SchneiderWrede
   QSO29_SchneiderWrede QSO30_SchneiderWrede QSO31_SchneiderWrede QSO32_SchneiderWrede
   QSO33_SchneiderWrede QSO34_SchneiderWrede QSO35_SchneiderWrede QSO36_SchneiderWrede
   QSO37_SchneiderWrede tau1_GRAR740104 tau2_GRAR740104 tau3_GRAR740104 tau4_GRAR740104
   tau5_GRAR740104 tau6_GRAR740104 tau7_GRAR740104 tau8_GRAR740104 tau9_GRAR740104
   tau10_GRAR740104 tau11_GRAR740104 tau12_GRAR740104 tau13_GRAR740104 tau14_GRAR740104
   tau15_GRAR740104 tau16_GRAR740104 tau17_GRAR740104 tau18_GRAR740104 tau19_GRAR740104
   tau20_GRAR740104 tau21_GRAR740104 tau22_GRAR740104 tau24_GRAR740104 QSO1_GRAR740104
   QSO2_GRAR740104 QSO3_GRAR740104 QSO4_GRAR740104 QSO5_GRAR740104 QSO6_GRAR740104
   QSO7_GRAR740104 QSO8_GRAR740104 QSO9_GRAR740104 QSO10_GRAR740104 QSO11_GRAR740104
   QSO12_GRAR740104 QSO13_GRAR740104 QSO14_GRAR740104 QSO15_GRAR740104 QSO16_GRAR740104
   QSO17_GRAR740104 QSO18_GRAR740104 QSO19_GRAR740104 QSO20_GRAR740104 QSO21_GRAR740104
   QSO22_GRAR740104 QSO23_GRAR740104 QSO24_GRAR740104 QSO25_GRAR740104 QSO26_GRAR740104
   QSO27_GRAR740104 QSO28_GRAR740104 QSO29_GRAR740104 QSO30_GRAR740104 QSO31_GRAR740104
   QSO32_GRAR740104 QSO33_GRAR740104 QSO34_GRAR740104 QSO35_GRAR740104 QSO36_GRAR740104
   QSO37_GRAR740104 QSO38_GRAR740104 QSO39_GRAR740104 QSO40_GRAR740104 QSO41_GRAR740104
   QSO42_GRAR740104 QSO43_GRAR740104 QSO44_GRAR740104 QSO45_GRAR740104 QSO48_GRAR740104
   QSO50_GRAR740104
```


## union_noflip -- 369 of 1588 descriptors kept

selected by L1-SVC in >= 1 of the CV folds, sign-consistent

By descriptor family:

```
  dipeptide composition                          174
  MoreauBroto autocorrelation                     89
  pairwise composition N(i)/(N(i)+N(j))           42
  CTD (composition/transition/distribution)       34
  quasi-sequence-order                            17
  sequence-order coupling number                  10
  amino-acid composition                           1
  pseudo amino-acid composition                    1
  trivial physicochemical                          1
```

Full list (369 names):

```
   netCharge K AA AR AD AC AE AH AP AS AW AY RA RC RE RG RH RI RK RT RY NH NK NT NY NV DR DD DC
   DQ DG DK DP DW DY CA CC CE CI CL CK CF CS CT CV ED EC EQ EI EL EF ES QA QE QQ QI QL QK QF QP
   QT QY QV GA GR GC GI GK GF GS GT GW GV HA HN HD HC HG HI HK HF HS HY HV IA IN IE IG IH IM IS
   IW LA LD LE LQ LI LK LP LS LT LW KC KQ KH KI KL KK KF KP KT KV MR MD MC MQ MG MH MI ML MF MS
   MY MV FC FE FH FI FL FK FF FP FV PR PN PE PQ PI PL PK SE SG SH SK SF SS TN TE TQ TG TI TK TV
   WN WC WH WL WP WW YA YD YE YH YL YK YM YF YW VE VG VH VF VS VT VW VY pcAH pcAK pcCL pcEA pcEF
   pcEH pcEP pcEQ pcGA pcGE pcGI pcGL pcGS pcGY pcHL pcKA pcKE pcKI pcKL pcKV pcLG pcLK pcMK
   pcPL pcPR pcPT pcPV pcRI pcSG pcTG pcTH pcTK pcTN pcTP pcTS pcVG pcVK pcWF pcYA pcYK pcYP
   pcYT _SolventAccessibilityC3 _ChargeC3 _SolventAccessibilityT13 _SecondaryStrT13 _ChargeT13
   _PolarizabilityD1025 _PolarizabilityD1075 _PolarizabilityD1100 _PolarizabilityD2025
   _PolarizabilityD2100 _PolarizabilityD3075 _SolventAccessibilityD1025
   _SolventAccessibilityD2050 _SolventAccessibilityD2075 _SolventAccessibilityD3001
   _SolventAccessibilityD3050 _SecondaryStrD1100 _SecondaryStrD2001 _SecondaryStrD2025
   _SecondaryStrD3100 _ChargeD1001 _ChargeD1025 _ChargeD1075 _ChargeD2025 _ChargeD2100
   _PolarityD1025 _PolarityD2001 _PolarityD2100 _PolarityD3050 _PolarityD3075
   _NormalizedVDWVD1025 _HydrophobicityD2025 _HydrophobicityD2100 _HydrophobicityD3025 PAAC22
   MoreauBrotoAutop2_KYTJ820101 MoreauBrotoAutop10_KYTJ820101 MoreauBrotoAutop15_KYTJ820101
   MoreauBrotoAutop22_KYTJ820101 MoreauBrotoAutop24_KYTJ820101 MoreauBrotoAutop27_KYTJ820101
   MoreauBrotoAutop28_KYTJ820101 MoreauBrotoAutop29_KYTJ820101 MoreauBrotoAutop30_KYTJ820101
   MoreauBrotoAutop7_BHAR880101 MoreauBrotoAutop13_BHAR880101 MoreauBrotoAutop15_BHAR880101
   MoreauBrotoAutop17_BHAR880101 MoreauBrotoAutop22_BHAR880101 MoreauBrotoAutop24_BHAR880101
   MoreauBrotoAutop25_BHAR880101 MoreauBrotoAutop30_BHAR880101 MoreauBrotoAutop2_CHAM820101
   MoreauBrotoAutop7_CHAM820101 MoreauBrotoAutop13_CHAM820101 MoreauBrotoAutop21_CHAM820101
   MoreauBrotoAutop25_CHAM820101 MoreauBrotoAutop26_CHAM820101 MoreauBrotoAutop2_CHAM820102
   MoreauBrotoAutop13_CHAM820102 MoreauBrotoAutop19_CHAM820102 MoreauBrotoAutop26_CHAM820102
   MoreauBrotoAutop29_CHAM820102 MoreauBrotoAutop30_CHAM820102 MoreauBrotoAutop12_RADA880106
   MoreauBrotoAutop13_RADA880106 MoreauBrotoAutop17_RADA880106 MoreauBrotoAutop30_RADA880106
   MoreauBrotoAutop2_BIGC670101 MoreauBrotoAutop26_BIGC670101 MoreauBrotoAutop8_CHAM810101
   MoreauBrotoAutop12_CHAM810101 MoreauBrotoAutop15_CHAM810101 MoreauBrotoAutop18_CHAM810101
   MoreauBrotoAutop19_CHAM810101 MoreauBrotoAutop21_CHAM810101 MoreauBrotoAutop22_CHAM810101
   MoreauBrotoAutop29_CHAM810101 MoreauBrotoAutop13_DAYM780201 MoreauBrotoAutop17_DAYM780201
   MoreauBrotoAutop18_DAYM780201 MoreauBrotoAutop26_DAYM780201 MoreauBrotoAutop28_DAYM780201
   MoreauBrotoAutop29_DAYM780201 MoreauBrotoAutop6_WOLS870101 MoreauBrotoAutop8_WOLS870101
   MoreauBrotoAutop9_WOLS870101 MoreauBrotoAutop13_WOLS870101 MoreauBrotoAutop14_WOLS870101
   MoreauBrotoAutop20_WOLS870101 MoreauBrotoAutop27_WOLS870101 MoreauBrotoAutop28_WOLS870101
   MoreauBrotoAutop14_WOLS870102 MoreauBrotoAutop20_WOLS870102 MoreauBrotoAutop21_WOLS870102
   MoreauBrotoAutop23_WOLS870102 MoreauBrotoAutop25_WOLS870102 MoreauBrotoAutop26_WOLS870102
   MoreauBrotoAutop7_WOLS870103 MoreauBrotoAutop16_WOLS870103 MoreauBrotoAutop24_WOLS870103
   MoreauBrotoAutop25_WOLS870103 MoreauBrotoAutop26_WOLS870103 MoreauBrotoAutop29_WOLS870103
   MoreauBrotoAutop30_WOLS870103 MoreauBrotoAutop1_ZIMJ680104 MoreauBrotoAutop16_ZIMJ680104
   MoreauBrotoAutop19_ZIMJ680104 MoreauBrotoAutop24_ZIMJ680104 MoreauBrotoAutop25_ZIMJ680104
   MoreauBrotoAutop26_ZIMJ680104 MoreauBrotoAutop27_ZIMJ680104 MoreauBrotoAutop16_FAUJ880111
   MoreauBrotoAutop29_FAUJ880111 MoreauBrotoAutop12_FAUJ880112 MoreauBrotoAutop14_FAUJ880112
   MoreauBrotoAutop21_FAUJ880112 MoreauBrotoAutop25_FAUJ880112 MoreauBrotoAutop27_FAUJ880112
   MoreauBrotoAutop29_FAUJ880112 MoreauBrotoAutop30_FAUJ880112 MoreauBrotoAutop13_VHEG790101
   MoreauBrotoAutop28_VHEG790101 MoreauBrotoAutop29_VHEG790101 tau6_SchneiderWrede
   tau13_SchneiderWrede QSO11_SchneiderWrede QSO26_SchneiderWrede QSO28_SchneiderWrede
   QSO29_SchneiderWrede tau2_GRAR740104 tau4_GRAR740104 tau7_GRAR740104 tau8_GRAR740104
   tau12_GRAR740104 tau13_GRAR740104 tau17_GRAR740104 tau18_GRAR740104 QSO4_GRAR740104
   QSO7_GRAR740104 QSO13_GRAR740104 QSO14_GRAR740104 QSO15_GRAR740104 QSO18_GRAR740104
   QSO23_GRAR740104 QSO27_GRAR740104 QSO28_GRAR740104 QSO29_GRAR740104 QSO33_GRAR740104
   QSO48_GRAR740104 QSO50_GRAR740104
```


## union_noflip_dummythresh -- 12 of 1588 descriptors kept

selected in more folds than the best of the random dummy descriptors, sign-consistent

By descriptor family:

```
  dipeptide composition                            5
  quasi-sequence-order                             2
  sequence-order coupling number                   2
  CTD (composition/transition/distribution)        1
  pairwise composition N(i)/(N(i)+N(j))            1
  trivial physicochemical                          1
```

Descriptors, with the Z-scoring statistics from the training split:

```
  descriptor                                     mean              std
  netCharge                                 2.6378601        3.0952849
  AE                                       0.27421811         1.092126
  NK                                      0.089670782       0.52782485
  DP                                      0.039855967       0.44069177
  LW                                       0.35306584        1.7096398
  FC                                      0.053230453       0.45345911
  pcMK                                     0.19883922       0.34417849
  _SolventAccessibilityD1025                22.538636        13.133106
  tau2_GRAR740104                           10231.198         2766.676
  tau4_GRAR740104                           8135.8111        2510.1269
  QSO29_GRAR740104                        0.052896767      0.017881214
  QSO50_GRAR740104                       0.0022305802     0.0051980427
```


## intersect_noflip -- 12 of 1588 descriptors kept

selected in ALL CV folds, sign-consistent -- the variant the published model used

By descriptor family:

```
  dipeptide composition                            5
  quasi-sequence-order                             2
  sequence-order coupling number                   2
  CTD (composition/transition/distribution)        1
  pairwise composition N(i)/(N(i)+N(j))            1
  trivial physicochemical                          1
```

Descriptors, with the Z-scoring statistics from the training split:

```
  descriptor                                     mean              std
  netCharge                                 2.6378601        3.0952849
  AE                                       0.27421811         1.092126
  NK                                      0.089670782       0.52782485
  DP                                      0.039855967       0.44069177
  LW                                       0.35306584        1.7096398
  FC                                      0.053230453       0.45345911
  pcMK                                     0.19883922       0.34417849
  _SolventAccessibilityD1025                22.538636        13.133106
  tau2_GRAR740104                           10231.198         2766.676
  tau4_GRAR740104                           8135.8111        2510.1269
  QSO29_GRAR740104                        0.052896767      0.017881214
  QSO50_GRAR740104                       0.0022305802     0.0051980427
```


## Comparison with the published 12-descriptor model

The published model (286 AMP + 286 decoy, intersect_noflip) kept these 12.
A tick is this run's variant keeping the same descriptor.

| descriptor | filterOnly | union | union_dummythresh | intersect |
|---|---|---|---|---|
| netCharge | yes | yes | yes | yes |
| FC | yes | yes | yes | yes |
| LW | yes | yes | yes | yes |
| DP | yes | yes | yes | yes |
| NK | yes | yes | yes | yes |
| AE | yes | yes | yes | yes |
| pcMK | yes | yes | yes | yes |
| _SolventAccessibilityD1025 | yes | yes | yes | yes |
| tau2_GRAR740104 | yes | yes | yes | yes |
| tau4_GRAR740104 | yes | yes | yes | yes |
| QSO50_GRAR740104 | yes | yes | yes | yes |
| QSO29_GRAR740104 | yes | yes | yes | yes |

- `union_noflip` retains 12 of the published 12 and adds 357 the published model did not use.
- `union_noflip_dummythresh` retains 12 of the published 12 and adds 0 the published model did not use.
- `intersect_noflip` retains 12 of the published 12 and adds 0 the published model did not use.

