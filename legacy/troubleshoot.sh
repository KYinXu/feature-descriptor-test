#!/bin/bash
set -e

source activate AMPenv


# -----
# 4_filter_L1SVC
# -----

cd ./4_filter_L1SVC/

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


# # -----
# # 5_filterApply
# # -----

# cd ../5_filterApply/

# if [ -d intersect_noflip ] ; then rm -r intersect_noflip; fi
# mkdir intersect_noflip
# cd intersect_noflip
# cp ../../3_split/data_TEST.csv ./
# cp ../../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv ./
# python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__intersect_noflip.csv"
# cd ..

# if [ -d union_noflip ] ; then rm -r union_noflip; fi
# mkdir union_noflip
# cd union_noflip
# cp ../../3_split/data_TEST.csv ./
# cp ../../4_filter_L1SVC/Z_score_mean_std__union_noflip.csv ./
# python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__union_noflip.csv"
# cd ..

# if [ -d union_noflip_dummythresh ] ; then rm -r union_noflip_dummythresh; fi
# mkdir union_noflip_dummythresh
# cd union_noflip_dummythresh
# cp ../../3_split/data_TEST.csv ./
# cp ../../4_filter_L1SVC/Z_score_mean_std__union_noflip_dummythresh.csv ./
# python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__union_noflip_dummythresh.csv"
# cd ..

# if [ -d filterOnly ] ; then rm -r filterOnly; fi
# mkdir filterOnly
# cd filterOnly
# cp ../../3_split/data_TEST.csv ./
# cp ../../4_filter_L1SVC/Z_score_mean_std__filterOnly.csv ./
# python ../applyFilter.py "data_TEST.csv" "Z_score_mean_std__filterOnly.csv"
# cd ..


# # -----
# # 6a_linearSVC
# # -----

# cd ./6a_linearSVC/

# seed=200184
# svc_tol=1E-4
# svc_maxIter=1E7
# n_CV=15
# CVTestFraction=0.2
# Cmin=1E-4
# Cmax=1E3
# nC=20
# optFtol=1E-2

# if [ -d intersect_noflip ] ; then rm -r intersect_noflip; fi
# mkdir intersect_noflip
# cd intersect_noflip
# cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__intersect_noflip.csv ./
# cp ../../5_filterApply/intersect_noflip/data_TEST_appliedFILTERandZ.csv ./
# trainingData="data_TRAIN_FILTERandZ__intersect_noflip.csv"
# testData="data_TEST_appliedFILTERandZ.csv"
# python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
# cd ..

# if [ -d union_noflip ] ; then rm -r union_noflip; fi
# mkdir union_noflip
# cd union_noflip
# cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__union_noflip.csv ./
# cp ../../5_filterApply/union_noflip/data_TEST_appliedFILTERandZ.csv ./
# trainingData="data_TRAIN_FILTERandZ__union_noflip.csv"
# testData="data_TEST_appliedFILTERandZ.csv"
# python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
# cd ..

# if [ -d union_noflip_dummythresh ] ; then rm -r union_noflip_dummythresh; fi
# mkdir union_noflip_dummythresh
# cd union_noflip_dummythresh
# cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__union_noflip_dummythresh.csv ./
# cp ../../5_filterApply/union_noflip_dummythresh/data_TEST_appliedFILTERandZ.csv ./
# trainingData="data_TRAIN_FILTERandZ__union_noflip_dummythresh.csv"
# testData="data_TEST_appliedFILTERandZ.csv"
# python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
# cd ..

# if [ -d filterOnly ] ; then rm -r filterOnly; fi
# mkdir filterOnly
# cd filterOnly
# cp ../../4_filter_L1SVC/data_TRAIN_FILTERandZ__filterOnly.csv ./
# cp ../../5_filterApply/filterOnly/data_TEST_appliedFILTERandZ.csv ./
# trainingData="data_TRAIN_FILTERandZ__filterOnly.csv"
# testData="data_TEST_appliedFILTERandZ.csv"
# python ../linearSVC.py $trainingData $testData $seed $svc_tol $svc_maxIter $n_CV $CVTestFraction $Cmin $Cmax $nC $optFtol
# cd ..


# # # -----

# # 7_predict

# cd ./7_predict/

# # copy in sequences to test
# seqFile='seqs.txt'
# nSeq=40

# # generate descriptors
# python ../2_descriptors/descripGen.py "../2_descriptors/aaindex/" $seqFile 1 $nSeq
# descFile='descriptors.csv'

# # copy in Z-scoring file used to select and Z-score descriptors
# cp ../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv ./
# ZFile='Z_score_mean_std__intersect_noflip.csv'

# # copy in pickled classifier of choice
# cp ../6a_linearSVC/intersect_noflip/svc.pkl* ./
# svcPkl='svc.pkl'


# python predictSVC.py $descFile $ZFile $svcPkl




source deactivate