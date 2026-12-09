# PYTHON 3 / CONDA

Stages 2 through 7 are ported to Python 3; no Python 2 and no system-wide propy
install is needed. The sequence generators in 101_exhaustive and 102_MC, and the
MATLAB in 1001_pareto, are not yet ported.

  conda env create -f environment.yml
  conda activate amps-py3

  cd 2_descriptors && python validate_port.py --n 20   # descriptors (seconds)
  cd .. && python validate_pipeline.py                 # stages 3-6a (minutes)

Both scripts regenerate output with the current code and compare it against the
artefacts committed from the original Python 2 run. All checks pass.

# -- Stage 2 (descriptor generation)

What the port consists of:

- 2_descriptors/propy3/  -- propy-1.0 vendored and ported to Python 3 (2to3 plus
  manual replacement of py2 `string` module calls). The two CTD group errors
  described under "PRE-REQ: propy" below are ALREADY APPLIED here, so the manual
  patching step is only needed if you install propy yourself for the py2 stages.
  Import works straight from the repo; `pip install -e 2_descriptors/propy3` is
  optional.

- propy3/propy/_py2compat.py -- Python 2 rounding semantics. propy rounds every
  descriptor, and py2 broke ties away from zero where py3 breaks them to even
  (round(15.625, 2) is 15.63 in py2, 15.62 in py3). Composition descriptors are
  ratios of small integers x 100, so exact midpoints are common: without this
  shim ~0.09% of descriptor values shift by one unit in the last decimal.

- descripGen{,_12,_14,_15}.py -- ported in place (the py2 originals are in git
  history). time.clock -> time.perf_counter; the text-mode seek/truncate
  trailing-comma trick replaced with buffered rows (py3 forbids nonzero
  end-relative seeks on text files); os.system("mv"/"cat"/"rm") replaced with
  pure python; and a `_fmt()` helper reproduces py2's 12-significant-digit
  str(float) so the generated CSVs stay comparable with the committed ones.

- descripGen_14.py additionally had a pre-existing py2 syntax error (`else` with
  no colon, line 137) and had therefore never run. Fixed.

Verification (validate_port.py):

  descripGen.py     286 AMPs  + 286 decoys x 1588 descriptors = 908,908 fields
                    -> 0 numeric differences vs descriptors_AMP/decoy.csv
  descripGen_12.py  286 AMPs x 12 descriptors
                    -> byte-for-byte identical to 7_predict/AMPs/descriptors.csv

One behavioural difference: the COLUMN ORDER of the 1588-descriptor table is not
the same as in the committed CSVs, because py3 dicts preserve insertion order
where py2 used hash order. The descriptor NAMES and VALUES are unchanged, and
applyFilter.py / predictSVC.py both look descriptors up by name, so this is
immaterial -- but if you regenerate one of descriptors_AMP.csv /
descriptors_decoy.csv you must regenerate the other too, since subsetSplit.py
requires its two inputs to have identical headers.

Argument signatures differ between the variants (unchanged by the port):

  python descripGen.py    <aaindexDir> <seqFile> <start> <stop>
  python descripGen_15.py <aaindexDir> <seqFile> <start> <stop>
  python descripGen_12.py <aaindexDir> <seqFile> <outputFolder> <start> <stop>
  python descripGen_14.py <aaindexDir> <seqFile> <outputFolder> <start> <stop>

Note that the 7_predict, 101_exhaustive and 102_MC sections below call
descripGen_12.py with the 4-argument form, which it does not accept.

The 12 descriptors of the published model, as emitted by descripGen_12.py:

  netCharge, FC, LW, DP, NK, AE, pcMK, _SolventAccessibilityD1025,
  tau2_GRAR740104, tau4_GRAR740104, QSO50_GRAR740104, QSO29_GRAR740104

# -- Stages 3-7

Verification against the committed py2 artefacts (validate_pipeline.py):

  3_split        data_ALL.csv / data_TRAIN.csv / data_TEST.csv  byte-identical
  4_filter_L1SVC intersect_noflip               12 descriptors, same names/order
                 union_noflip_dummythresh       12 descriptors, same names/order
                 filterOnly                     1329 descriptors, same names/order
  5_filterApply  data_TEST_appliedFILTERandZ    max |delta| 5e-12
  6a_linearSVC   C_opt                          1.267285e-02 (py2: 1.2672853e-02)
                 training_weights.csv           agree to 12 significant digits
                 sorted_test_instances.csv      0/86 class disagreements,
                                                distToMargin max |delta| 1e-11
                 threshold_metrics.csv          accuracy 0.941860, MCC 0.885880
                 AUROC                          0.981
  7_predict      descriptors_PREDICTIONS.csv    0/286 class disagreements

Two outputs do not reproduce exactly, neither of them a port defect:

- P(-1) / P(+1) in sorted_test_instances.csv differ by up to 1e-2.
  SVC(probability=True) fits Platt scaling with libsvm's own internal 5-fold
  cross-validation, whose fold assignment is not reproducible across the libsvm
  revisions bundled with scikit-learn 0.19 and 1.x. The decision function is
  unaffected (1e-11), so every predicted class and every threshold metric
  matches.

- union_noflip selects 367 descriptors where the py2 run selected 372. That
  variant keeps anything selected in at least 1 of 15 CV folds, so it tracks the
  exact liblinear L1 solution at large C, which differs slightly between
  liblinear versions (visible in CValGridSearch.csv from C ~ 0.05 upwards:
  nnz_mean 91.0 vs 90.87). intersect_noflip -- the published model -- requires
  selection in ALL 15 folds and is stable: the same 12 descriptors.

Changes required beyond 2to3:

- subsetSplit.py: py2 random.shuffle() semantics (py2shuffle). Python 3's
  shuffle() draws indices with _randbelow() instead of int(random()*(i+1)),
  consuming the Mersenne Twister stream differently, so the same seed gave a
  DIFFERENT train/test partition. Restoring py2's index arithmetic reproduces
  the published split byte-for-byte. The generator itself is identical across
  py2/py3 for an integer seed.

- All stages: open_w() / _ByteTextFile. The scripts build CSV rows as "field,"
  and then drop the final comma with seek(-1, os.SEEK_END) + truncate(), which
  py3 forbids on text files. Opening in binary mode restores py2's byte-stream
  behaviour, so the ~40 call sites are untouched.

- scikit-learn >= 0.18 API: sklearn.externals.joblib -> joblib,
  sklearn.cross_validation / sklearn.grid_search -> sklearn.model_selection,
  clf.grid_scores_ -> clf.cv_results_, max_iter coerced to int.
  StratifiedShuffleSplit now takes n_splits and needs .split(X, y); the splits
  are materialised once into a list so the `for idx_train, idx_validate in
  crossVal` loops are unchanged. The folds are IDENTICAL to the old
  cross_validation implementation for the same random_state -- stage 4's CV
  accuracies match the py2 run to 15 significant digits.

- scipy: optimize.minimize passes x as a 1-element ndarray where it used to
  pass a float, so objFun() and C_opt coerce with float(np.ravel(x)[0]).

- numpy 2: np.trapz -> np.trapezoid (aliased); float() no longer accepts a
  size-1 1-D array (filter_L1SVC.py:745).

- linearSVC.py: nPoints/2 was py2 floor division and is used as a linspace
  sample count, so it becomes nPoints//2. This is the one place in stages 3-7
  where integer division mattered; every other division in these scripts
  already had an explicit float() around it.

- predictSVC.py: load_svc(). The committed svc.pkl was written by
  scikit-learn 0.19 via sklearn.externals.joblib and references modules that no
  longer exist (sklearn.svm.classes), with fitted attributes since renamed
  (n_support_ -> _n_support, probA_/probB_ -> _probA/_probB). load_svc()
  aliases the old module paths and maps the attributes, then validates: the
  reconstructed classifier reproduces the committed distances-from-margin to
  5e-12 and disagrees on none of the 286 predicted classes. A classifier
  trained by the ported linearSVC.py loads through the same call with no
  aliasing.

Note that numeric text output from stages 3-7 now carries full double precision
(Python 3's repr) rather than py2's 12 significant digits, so these files are
numerically equal to the committed ones but not byte-identical. The descriptor
generators in stage 2 deliberately keep the py2 formatting (see _fmt above).


#---

# PRE-REQ: propy

&&& propy contains errors in CTD descriptor calculations &&&

-> Must manually modify propy-1.0/src/propy/CTD.py to contain correct aa's in each group
   as per A_Li et al. [PROFEAT] (2006); appears to be an error in transcribing the aa 	
   groups for polarity, and a missing entry for C in the Li paper

tar -zxf propy-1.0.tar.gz

cd propy-1.0


-> Manually repair ./propy-1.0/src/propy/CTD.py

1. The line

_NormalizedVDWV={'1':'GASTPD','2':'NVEQIL','3':'MHKFRYW'}

should read

_NormalizedVDWV={'1':'GASTPDC','2':'NVEQIL','3':'MHKFRYW'}

The source of this error -- omitting the C residue in Group 1 -- appears to be a typo in Table 2 of Li et al. "PROFEAT: a web server for computing structural and physicochemical features of proteins and peptides from amino acid sequence" W32–W37 Nucleic Acids Research, 2006, Vol. 34 (doi:10.1093/nar/gkl305)

2. The line

_Polarity={'1':'LIFWCMVY','2':'CPNVEQIL','3':'KMHFRYW'}

should read

_Polarity={'1':'LIFWCMVY','2':'PATGS','3':'HQRKNED'}

The source of this error appears to be an error in mistakenly transcribing Groups 2 & 3 from _Polarizability.


python setup.py install

#---

# 1_sequences

# See READMEs therein

#---

# 2_descriptors

cd ./2_descriptors/

-> Copy in seqs_AMP.txt, seqs_decoy_subsample.txt, and seqs_decoy_NOTsubsample.txt

python descripGen.py "./aaindex/" "./seqs_AMP.txt" 1 286
mv descriptors.csv descriptors_AMP.csv

python descripGen.py "./aaindex/" "./seqs_decoy_subsample.txt" 1 286
mv descriptors.csv descriptors_decoy_subsample.csv

	python descripGen.py "./aaindex/" "./seqs_decoy_NOTsubsample.txt" 1 2685
	mv descriptors.csv descriptors_decoy_NOTsubsample.csv


#---

# 3_split

cd ../3_split/

cp ../2_descriptors/descriptors_AMP.csv ./
cp ../2_descriptors/descriptors_decoy_subsample.csv ./

python subsetSplit.py 200184 85 "descriptors_AMP.csv" 1 "descriptors_decoy_subsample.csv" -1


#---

# 4_filter_L1SVC

cd ../4_filter_L1SVC/

cp ../3_split/data_TRAIN.csv ./

infile="data_TRAIN.csv"
seed=200184
alpha_MWU=1.0
rho_crit=0.95
svc_tol=1E-4
svc_maxIter=1E6
n_CV=15
CVTestFraction=0.2
Cmin=1E-3
Cmax=1E1
nC=15
optFtol=1E-2
nDummy=10

python filter_L1SVC.py $infile $seed $alpha_MWU $rho_crit $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol $nDummy

#---

# 5_filterApply

cd ../5_filterApply/

if [ -d intersect_noflip ] ; then rm -r intersect_noflip; fi
mkdir intersect_noflip
cd intersect_noflip
cp ../../3_split/data_TEST.csv ./
cp ../../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv ./
python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__intersect_noflip.csv"
cd ..

if [ -d union_noflip ] ; then rm -r union_noflip; fi
mkdir union_noflip
cd union_noflip
cp ../../3_split/data_TEST.csv ./
cp ../../4_filter_L1SVC/Z_score_mean_std__union_noflip.csv ./
python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__union_noflip.csv"
cd ..

if [ -d union_noflip_dummythresh ] ; then rm -r union_noflip_dummythresh; fi
mkdir union_noflip_dummythresh
cd union_noflip_dummythresh
cp ../../3_split/data_TEST.csv ./
cp ../../4_filter_L1SVC/Z_score_mean_std__union_noflip_dummythresh.csv ./
python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__union_noflip_dummythresh.csv"
cd ..

if [ -d filterOnly ] ; then rm -r filterOnly; fi
mkdir filterOnly
cd filterOnly
cp ../../3_split/data_TEST.csv ./
cp ../../4_filter_L1SVC/Z_score_mean_std__filterOnly.csv ./
python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__filterOnly.csv"
cd ..


#---

# 6a_linearSVC

cd ../6a_linearSVC/

seed=200184
svc_tol=1E-4
svc_maxIter=1E7
n_CV=15
CVTestFraction=0.2
Cmin=1E-4
Cmax=1E3
nC=20
optFtol=1E-2

if [ -d intersect_noflip ] ; then rm -r intersect_noflip; fi
mkdir intersect_noflip
cd intersect_noflip
cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__intersect_noflip.csv ./
cp ../../5_filterApply/intersect_noflip/data_TEST_appliedFILTERandZ.csv ./
trainingData="data_TRAIN_FILTERandZ__intersect_noflip.csv"
testData="data_TEST_appliedFILTERandZ.csv"
python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
cd ..

if [ -d union_noflip ] ; then rm -r union_noflip; fi
mkdir union_noflip
cd union_noflip
cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__union_noflip.csv ./
cp ../../5_filterApply/union_noflip/data_TEST_appliedFILTERandZ.csv ./
trainingData="data_TRAIN_FILTERandZ__union_noflip.csv"
testData="data_TEST_appliedFILTERandZ.csv"
python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
cd ..

if [ -d union_noflip_dummythresh ] ; then rm -r union_noflip_dummythresh; fi
mkdir union_noflip_dummythresh
cd union_noflip_dummythresh
cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__union_noflip_dummythresh.csv ./
cp ../../5_filterApply/union_noflip_dummythresh/data_TEST_appliedFILTERandZ.csv ./
trainingData="data_TRAIN_FILTERandZ__union_noflip_dummythresh.csv"
testData="data_TEST_appliedFILTERandZ.csv"
python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
cd ..

if [ -d filterOnly ] ; then rm -r filterOnly; fi
mkdir filterOnly
cd filterOnly
cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__filterOnly.csv ./
cp ../../5_filterApply/filterOnly/data_TEST_appliedFILTERandZ.csv ./
trainingData="data_TRAIN_FILTERandZ__filterOnly.csv"
testData="data_TEST_appliedFILTERandZ.csv"
python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
cd ..

#---

# 7_predict

cd ../7_predict/

# copy in sequences to test
seqFile='seqs.txt'
nSeq=40

# generate descriptors
python ../2_descriptors/descripGen_12.py "../2_descriptors/aaindex/" $seqFile 1 $nSeq
descFile='descriptors.csv'

# copy in Z-scoring file used to select and Z-score descriptors
cp ../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv ./
ZFile='Z_score_mean_std__intersect_noflip.csv'

# copy in pickled classifier of choice
cp ../6a_linearSVC/intersect_noflip/svc.pkl* ./
svcPkl='svc.pkl'


python predictSVC.py $descFile $ZFile $svcPkl


#---

# 101_exhaustive

# exhaustively generating all n-point mutations away from AMP sequences within specified length range to fully sample sequence space proximate to known good AMPs

cd ../101_exhaustive

cp ../2_descriptors/seqs_AMP.txt ./
cp ../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv ./
cp ../6a_linearSVC/intersect_noflip/svc.pkl* ./
cp -r ../2_descriptors/aaindex ./

python exhaustive.py 'seqs_AMP.txt' 10 14 'svc.pkl' './aaindex/' 'Z_score_mean_std__intersect_noflip.csv' 1 1 0 0
mv seqGen.txt seqGen_1mut_10to14.txt

python exhaustive.py 'seqs_AMP.txt' 20 25 'svc.pkl' './aaindex/' 'Z_score_mean_std__intersect_noflip.csv' 1 1 0 0
mv seqGen.txt seqGen_1mut_20to25.txt

#---

# 102_MC

# perform MC searches with and without detailed balance (i.e., log_g_ratios) biasing on distance from margin and starting from different initial seeds

cd ../102_MC

cp ../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv ./
cp ../6a_linearSVC/intersect_noflip/svc.pkl* ./
cp -r ../2_descriptors/aaindex ./


# - 1_MC_runs_10to14

cd ./1_MC_runs_10to14

# -- run
#-> setup and run on cluster 1-10 each initialized from a different randomly selected AMP within specified length range by modifying serial.sge

# -- collate
cat ./1/seqGen.txt ./2/seqGen.txt ./3/seqGen.txt ./4/seqGen.txt ./5/seqGen.txt ./6/seqGen.txt ./7/seqGen.txt ./8/seqGen.txt ./9/seqGen.txt ./10/seqGen.txt > seqGen_TMP.txt
awk 'BEGIN {ii=0} { if (NR == 1) { print $0 } else { if ($1 ~ /[[:digit:]]/) { printf("%9d %12.2f %12.5e %s\n",ii,$2,$3,$4); ii=ii+1 } } }' seqGen_TMP.txt > seqGen.txt

skip=10
awk 'NR == 1 || NR % '$skip' == 0' seqGen_TMP.txt > seqGen_TMP_thin.txt
awk 'BEGIN {ii=0} { if (NR == 1) { print $0 } else { if ($1 ~ /[[:digit:]]/) { printf("%9d %12.2f %12.5e %s\n",ii,$2,$3,$4); ii=ii+1 } } }' seqGen_TMP_thin.txt > seqGen_thin.txt

rm seqGen_TMP.txt
rm seqGen_TMP_thin.txt


# - 2_MC_runs_20to25

cd ./2_MC_runs_20to25

# -- run
#-> setup and run on cluster 1-10 each initialized from a different randomly selected AMP within specified length range by modifying serial.sge

# -- collate
cat ./1/seqGen.txt ./2/seqGen.txt ./3/seqGen.txt ./4/seqGen.txt ./5/seqGen.txt ./6/seqGen.txt ./7/seqGen.txt ./8/seqGen.txt ./9/seqGen.txt ./10/seqGen.txt > seqGen_TMP.txt
awk 'BEGIN {ii=0} { if (NR == 1) { print $0 } else { if ($1 ~ /[[:digit:]]/) { printf("%9d %12.2f %12.5e %s\n",ii,$2,$3,$4); ii=ii+1 } } }' seqGen_TMP.txt > seqGen.txt

skip=10
awk 'NR == 1 || NR % '$skip' == 0' seqGen_TMP.txt > seqGen_TMP_thin.txt
awk 'BEGIN {ii=0} { if (NR == 1) { print $0 } else { if ($1 ~ /[[:digit:]]/) { printf("%9d %12.2f %12.5e %s\n",ii,$2,$3,$4); ii=ii+1 } } }' seqGen_TMP_thin.txt > seqGen_thin.txt

rm seqGen_TMP.txt
rm seqGen_TMP_thin.txt


#---

# 1001_Pareto

# concern is that rather than discovering a super-AMP peptide, we are so far outside the region of sequence space applicability of the model that we are predicting junk

# perhaps we want to balance the two concerns of far from margin but within closely related sequence space of known good candidates

# Pareto plot of (i) distFromMargin and (ii) homology to closest AMP to identify optimal frontier candidates

# will also reveal sequences "discovered" that are AMPs in the database


# 10to14

cd ./1_10to14

# - collating sequences from exhaustive and MC sampling

cat ../../101_exhaustive/1_exhaustive_10to14/seqGen_1mut_10to14.txt ../../102_MC/1_MC_runs_10to14/seqGen.txt > seqGen_TMP.txt
awk 'BEGIN {ii=0} { if (NR == 1) { print $0 } else { if ($1 ~ /[[:digit:]]/) { printf("%9d %12.2f %12.5e %s\n",ii,$2,$3,$4); ii=ii+1 } } }' seqGen_TMP.txt > seqGen.txt
rm seqGen_TMP.txt


# - computing AMP homology
#-> 16h for 121000 sequences on single core of mrl cluster

cd ./1_homology

cp ../seqGen.txt ./
cp ../../../2_descriptors/seqs_AMP.txt ./
cp ../../homologyCalculator.m ./

>> parpool('local',3)
>> homologyCalculator('seqGen.txt','seqs_AMP.txt','BLOSUM50')
>> parpool(close)
OR
-> run on cluster using matlab_homology_serial.sge


# - computing fractional helicity
#-> 1h for 1000 sequences on single core of mrl cluster

cd ../2_fracHel

>> fin=fopen('../1_homology/seqGen_distToMargin_homologyAMP.txt','rt');
>> T=textscan(fin,'%*d %*f %*f %*d %s','headerlines',1);
>> seqs=T{1};
>> fclose(fin);

>> N = length(seqs);
>> data = cell(0,1);
>> for ii=1:N
data(ii).Header = int2str(ii);
data(ii).Sequence = seqs{ii};
end

>> fastawrite('seqGen.fasta',data);

>> fastawrite('seqGen.fasta.1',data(1:20000));
>> fastawrite('seqGen.fasta.2',data(20001:40000));
>> fastawrite('seqGen.fasta.3',data(40001:60000));
>> fastawrite('seqGen.fasta.4',data(60001:80000));
>> fastawrite('seqGen.fasta.5',data(80001:100000));
>> fastawrite('seqGen.fasta.6',data(100001:120000));
>> fastawrite('seqGen.fasta.7',data(120001:140000));
>> fastawrite('seqGen.fasta.8',data(140001:160000));
>> fastawrite('seqGen.fasta.9',data(160001:178453));


#-> for each block of fasta file
mkdir proteus
cd proteus
cp -r /Users/alf/Desktop/alf/Applications/proteus/proteus/* ./
cp ../seqGen.fasta ./
sh run_proteus seqGen.fasta -m psipred > seqGen.proteus
cp ./seqGen.proteus ../
cd ..
rm -r proteus
OR
-> run on cluster using looper.bash and proteus.sge


#-> collating blocks of seqGen.proteus.X into seqGen.proteus
if [ -e seqGen.proteus ] ; then
rm seqGen.proteus
fi
touch seqGen.proteus

initial=1
final=9
step=1

id=$initial
while [ $id -le $final ] ; do
    cat ./$id/seqGen.proteus.local >> seqGen.proteus
    id=`expr $id + $step`
done


#-> extracting fractional helicity from seqGen.proteus
awk 'BEGIN{ii=1; printf("%9s %8s %s %s\n","index","fracHel","seq","secStruct")} {b = "PSIPRED:"; if ($1 == b) {getline x; split(x,x_split," "); seq = x_split[3]; nRes = length(seq); getline y; split(y,y_split," "); ss = y_split[3]; countH = split(ss,ss_split,"H"); countH = countH - 1; fracHel = countH/nRes; printf("%9d %8.3f %s %s\n",ii,fracHel,seq,ss); ii=ii+1;}}' seqGen.proteus > seqGen_fracHel.txt


# - pareto

cd ../3_pareto

cp ../../paretoRunner.m ./
cp ../../paretofront.m ./
cp ../../paretofront.mexmaci64 ./

cp ../1_homology/seqGen_distToMargin_homologyAMP.txt ./
cp ../2_fracHel/seqGen_fracHel.txt ./

>> paretoRunner

#-> total candidates = 178453
#--> of which exhaustive candidates = 10359
#---> seqs_AMP index 2-43 considered => total of 543 residues x 19 point mutations + 42 AMPs = 10359 seqs 
#--> of which MC candidates = 178453 - 10359 = 168094


# - pareto_descriptorMask (can be used to eliminate seqs with descriptors outside range used in training)

cd ./pareto_descriptorMask

# -- computing bagged descriptors of data in pareto_all.txt

cp ../pareto_all.txt ./

awk '{if (NR > 1) {printf("%9d %s\n",$1,$6)}}' pareto_all.txt > pareto_all_SEQS.txt

seqFile='pareto_all_SEQS.txt'
nSeq=` wc -l $seqFile | cut -d " " -f 3`
python ../../../../2_descriptors/descripGen_12.py "../../../../2_descriptors/aaindex/" $seqFile 1 $nSeq
mv descriptors.csv pareto_all_DESCRIPTORS_12.csv


# -- copying in (i) bagged descriptor names and weights, and (ii) all-descriptor data to permit computation of [min,max] of each bagged descriptor in training data

cp ../../../../6a_linearSVC/intersect_noflip/training_weights.csv ./
cp ../../../../3_split/data_TRAIN.csv ./


# -- performing Pareto analysis on only those sequences with all descriptors within [descMin - maskMargin*(descMax-descMin), descMax + maskMargin*(descMax-descMin)] of minimum and maximum descriptor values in training data

cp ../../../paretoRunnerMask.m ./
cp ../../../paretoRunner.m ./
cp ../../../paretofront.m ./
cp ../../../paretofront.mexmaci64 ./

>> maskMargin = 0.10
>> paretoRunnerMask(maskMargin)


# 20to25

cd ./1_20to25

# - collating sequences from exhaustive and MC sampling

cat ../../101_exhaustive/2_exhaustive_20to25/seqGen_1mut_20to25.txt ../../102_MC/2_MC_runs_20to25/seqGen.txt > seqGen_TMP.txt
awk 'BEGIN {ii=0} { if (NR == 1) { print $0 } else { if ($1 ~ /[[:digit:]]/) { printf("%9d %12.2f %12.5e %s\n",ii,$2,$3,$4); ii=ii+1 } } }' seqGen_TMP.txt > seqGen.txt
rm seqGen_TMP.txt


# - computing AMP homology
#-> 16h for 121000 sequences on single core of mrl cluster

cd ./1_homology

cp ../seqGen.txt ./
cp ../../../2_descriptors/seqs_AMP.txt ./
cp ../../homologyCalculator.m ./

>> parpool('local',3)
>> homologyCalculator('seqGen.txt','seqs_AMP.txt','BLOSUM50')
>> parpool(close)
OR
-> run on cluster using matlab_homology_serial.sge


# - computing fractional helicity
#-> 1h for 1000 sequences on single core of mrl cluster

cd ../2_fracHel

>> fin=fopen('../1_homology/seqGen_distToMargin_homologyAMP.txt','rt');
>> T=textscan(fin,'%*d %*f %*f %*d %s','headerlines',1);
>> seqs=T{1};
>> fclose(fin);

>> N = length(seqs);
>> data = cell(0,1);
>> for ii=1:N
data(ii).Header = int2str(ii);
data(ii).Sequence = seqs{ii};
end

>> fastawrite('seqGen.fasta',data);

>> fastawrite('seqGen.fasta.1',data(1:27000));
>> fastawrite('seqGen.fasta.2',data(27001:54000));
>> fastawrite('seqGen.fasta.3',data(54001:81000));
>> fastawrite('seqGen.fasta.4',data(81001:108000));
>> fastawrite('seqGen.fasta.5',data(108001:135000));
>> fastawrite('seqGen.fasta.6',data(135001:162000));
>> fastawrite('seqGen.fasta.7',data(162001:189000));
>> fastawrite('seqGen.fasta.8',data(189001:216000));
>> fastawrite('seqGen.fasta.9',data(216001:242110));


#-> for each block of fasta file
mkdir proteus
cd proteus
cp -r /Users/alf/alf/applications/proteus/proteus/* ./
cp ../seqGen.fasta ./
sh run_proteus seqGen.fasta.X -m psipred > seqGen.proteus.X
cp ./seqGen.proteus ../
cd ..
rm -r proteus
OR
-> run on cluster using looper.bash and proteus.sge


#-> collating blocks of seqGen.proteus.X into seqGen.proteus
if [ -e seqGen.proteus ] ; then
rm seqGen.proteus
fi
touch seqGen.proteus

initial=1
final=9
step=1

id=$initial
while [ $id -le $final ] ; do
    cat ./$id/seqGen.proteus.local >> seqGen.proteus
    id=`expr $id + $step`
done


#-> extracting fractional helicity from seqGen.proteus
awk 'BEGIN{ii=1; printf("%9s %8s %s %s\n","index","fracHel","seq","secStruct")} {b = "PSIPRED:"; if ($1 == b) {getline x; split(x,x_split," "); seq = x_split[3]; nRes = length(seq); getline y; split(y,y_split," "); ss = y_split[3]; countH = split(ss,ss_split,"H"); countH = countH - 1; fracHel = countH/nRes; printf("%9d %8.3f %s %s\n",ii,fracHel,seq,ss); ii=ii+1;}}' seqGen.proteus > seqGen_fracHel.txt


# - pareto

cd ../3_pareto

cp ../../paretoRunner.m ./
cp ../../paretofront.m ./
cp ../../paretofront.mexmaci64 ./

cp ../1_homology/seqGen_distToMargin_homologyAMP.txt ./
cp ../2_fracHel/seqGen_fracHel.txt ./

>> paretoRunner

#-> total candidates = 242110
#--> of which exhaustive candidates = 10359
#---> seqs_AMP index 82-157 considered => total of 1741 residues x 19 point mutations + 76 AMPs = 33155 seqs
#--> of which MC candidates = 242110 - 33155 = 208955


# - pareto_descriptorMask (can be used to eliminate seqs with descriptors outside range used in training)

cd ./pareto_descriptorMask

# -- computing bagged descriptors of data in pareto_all.txt

cp ../pareto_all.txt ./

awk '{if (NR > 1) {printf("%9d %s\n",$1,$6)}}' pareto_all.txt > pareto_all_SEQS.txt

seqFile='pareto_all_SEQS.txt'
nSeq=` wc -l $seqFile | cut -d " " -f 3`
python ../../../../2_descriptors/descripGen_12.py "../../../../2_descriptors/aaindex/" $seqFile 1 $nSeq
mv descriptors.csv pareto_all_DESCRIPTORS_12.csv


# -- copying in (i) bagged descriptor names and weights, and (ii) all-descriptor data to permit computation of [min,max] of each bagged descriptor in training data

cp ../../../../6a_linearSVC/intersect_noflip/training_weights.csv ./
cp ../../../../3_split/data_TRAIN.csv ./


# -- performing Pareto analysis on only those sequences with all descriptors within [descMin - maskMargin*(descMax-descMin), descMax + maskMargin*(descMax-descMin)] of minimum and maximum descriptor values in training data

cp ../../../paretoRunnerMask.m ./
cp ../../../paretoRunner.m ./
cp ../../../paretofront.m ./
cp ../../../paretofront.mexmaci64 ./

>> maskMargin = 0.10
>> paretoRunnerMask(maskMargin)


#---

# 10001_dtm_Phit_homol_fracHel

# utility code to quickly compute (i) dist to margin, (ii) AMP homology, and (iii) fractional helicity for small numbers of sequences

# edit and run script

./dtm_Phit_homol_helicity.bash


