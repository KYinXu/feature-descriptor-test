#!/bin/bash

# script to compute (i) distance to margin & P(+1), (ii) AMP homology, and (iii) fractional helicity for all sequences listed in sequences.txt


# pre-processing input file containing one sequence per line into required two column format
infile="sequences.txt"
awk '{printf("%6d %s\n",NR,$1)}' $infile > seqs.txt


# generating descriptors and computing dtm [INPUT: seqs.txt, OUTPUT: sequences_dtm.txt]

# - descriptors
seqFile='seqs.txt'
nSeq=`wc -l seqs.txt | awk '{print $1}'`
descripGenPyFile="../2_descriptors/descripGen_12.py"
aaindexDir="../2_descriptors/aaindex"
python $descripGenPyFile $aaindexDir $seqFile 1 $nSeq

# - dtm
predictPyFile="../7_predict/predictSVC.py"
descFile="descriptors.csv"
ZFile="../4_filter_L1SVC/Z_score_mean_std__intersect_noflip.csv"
svcPkl="../6a_linearSVC/intersect_noflip/svc.pkl"
cp $svcPkl""* ./
python $predictPyFile $descFile $ZFile $svcPkl
rm descriptors_PREDICTIONS.csv

# - post-processing
awk -F ',' '{if (NR>1) {printf("%9d %12.2f %12.5e\n",$1,$3,$5)}}' descriptors_PREDICTIONS_unsorted.csv > descriptors_PREDICTIONS_unsorted.txt
awk 'BEGIN { OFS=" "} FNR==NR { a[(FNR"")] = $0; next } { print a[(FNR"")], $2 }' descriptors_PREDICTIONS_unsorted.txt seqs.txt > TMP.txt
awk 'BEGIN {printf("      seq distToMargin        P(+1) seq\n")} {print $0}' TMP.txt > sequences_dtm_UNSORTED.txt

awk '{if(NR==1) {print $0}}' sequences_dtm_UNSORTED.txt > sequences_dtm.txt
awk '{if(NR>1) {print $0}}' sequences_dtm_UNSORTED.txt | sort -k4 >> sequences_dtm.txt

# - cleaning up
rm ./svc.pkl*
rm seqs.txt
rm descriptors_PREDICTIONS_unsorted.csv
rm descriptors_PREDICTIONS_unsorted.txt
rm TMP.txt



# computing homology to closest AMP [INPUT: sequences_dtm.txt, OUTPUT: sequences_dtm_homol.txt]

mlbHomologyCalculatorFilePath="../1001_pareto"
mlbHomologyCalculatorFile="homologyCalculator.m"

seqfile="sequences_dtm.txt"

AMPFilePath="../2_descriptors"
AMPFile="seqs_AMP.txt"

cp $mlbHomologyCalculatorFilePath/$mlbHomologyCalculatorFile ./
cp $AMPFilePath/$AMPFile ./

matlab -nodesktop -nodisplay -r "homologyCalculator('$seqfile','$AMPFile','BLOSUM50'); quit"

rm ./$mlbHomologyCalculatorFile
rm ./$AMPFile

mv seqGen_distToMargin_homologyAMP.txt sequences_dtm_homol.txt



# computing factional helicity [INPUT: sequences_dtm_homol.txt, OUTPUT: sequences_fracHel.txt, sequences_dtm_homol_fracHel.txt, sequences_dtm_homol_fracHel.txt]

# - computing fractional helicity using proteus
matlab -nodesktop -nodisplay -r "fin=fopen('./sequences_dtm_homol.txt','rt'); T=textscan(fin,'%*d %*f %*f %*d %s','headerlines',1); seqs=T{1}; fclose(fin); N = length(seqs); data = cell(0,1); for ii=1:N data(ii).Header = int2str(ii); data(ii).Sequence = seqs{ii}; end; fastawrite('sequences_dtm_homol.fasta',data); quit"
mkdir proteus
cd proteus
cp -r /Users/alf/Desktop/alf/Applications/proteus/proteus/* ./
cp ../sequences_dtm_homol.fasta ./
sh run_proteus sequences_dtm_homol.fasta -m psipred > sequences_dtm_homol.proteus
cp ./sequences_dtm_homol.proteus ../
cd ..
rm -r proteus

# - post-processing
awk 'BEGIN{ii=1; printf("%9s %8s %s %s\n","index","fracHel","seq","secStruct")} {b = "PSIPRED:"; if ($1 == b) {getline x; split(x,x_split," "); seq = x_split[3]; nRes = length(seq); getline y; split(y,y_split," "); ss = y_split[3]; countH = split(ss,ss_split,"H"); countH = countH - 1; fracHel = countH/nRes; printf("%9d %8.3f %s %s\n",ii,fracHel,seq,ss); ii=ii+1;}}' sequences_dtm_homol.proteus > sequences_fracHel.txt
awk '{if (NR>1) {printf("%9d %12.2f %14.2f %9d\n",$1,$2,$3,$4)}}' sequences_dtm_homol.txt > TMP.txt
awk '{if (NR>1) {printf("%8.3f %s\n",$2,$3)}}' sequences_fracHel.txt > TMP2.txt
awk 'BEGIN { OFS=""; printf("    index distToMargin minHomologyAMP AMP index fracHel seq\n"); } FNR==NR { a[(FNR"")] = $0; next } { print a[(FNR"")], $0 }' TMP.txt TMP2.txt > sequences_dtm_homol_fracHel.txt

# - cleaning up
rm ./sequences_dtm_homol.fasta
rm ./sequences_dtm_homol.proteus
rm ./TMP.txt ./TMP2.txt



# collating {dtm,Phit,homologyAMP,fracHel} [INPUT: sequences_dtm.txt, sequences_dtm_homol_fracHel.txt OUTPUT: sequences_dtm_Phit_homol_fracHel.txt]

echo "    index      seq distToMargin        P(+1) minHomologyAMP AMP index fracHel seq" > sequences_dtm_Phit_homol_fracHel.txt

awk '{if (NR>1) {printf("%9d\n",$1)}}' sequences_dtm_homol_fracHel.txt > TMP.txt
awk '{if (NR>1) {printf("%8d\n",$1)}}' sequences_dtm.txt > TMP2.txt
awk 'FNR==NR { a[(FNR"")] = $0; next } { print a[(FNR"")], $0 }' TMP.txt TMP2.txt > TMP3.txt

awk '{if (NR>1) {printf("%12.2f\n",$2)}}' sequences_dtm_homol_fracHel.txt > TMP4.txt
awk 'FNR==NR { a[(FNR"")] = $0; next } { print a[(FNR"")], $0 }' TMP3.txt TMP4.txt > TMP5.txt

awk '{if (NR>1) {printf("%12.5e\n",$3)}}' sequences_dtm.txt > TMP6.txt
awk 'FNR==NR { a[(FNR"")] = $0; next } { print a[(FNR"")], $0 }' TMP5.txt TMP6.txt > TMP7.txt

awk '{if (NR>1) {printf("%14.2f %9d %7.3f %s\n",$3,$4,$5,$6)}}' sequences_dtm_homol_fracHel.txt > TMP8.txt
awk 'FNR==NR { a[(FNR"")] = $0; next } { print a[(FNR"")], $0 }' TMP7.txt TMP8.txt >> sequences_dtm_Phit_homol_fracHel.txt

rm ./TMP.txt ./TMP2.txt ./TMP3.txt ./TMP4.txt ./TMP5.txt ./TMP6.txt ./TMP7.txt ./TMP8.txt


# terminal clean up [DELETING ALL FILES EXCEPT descriptors.csv AND sequences_dtm_Phit_homol_fracHel.txt re-sorted into original ordering provided in input file]

awk '{if (NR>1) {print $0}}' sequences_dtm_Phit_homol_fracHel.txt | sort -k2 -n | awk 'BEGIN {print("     idx distToMargin        P(+1) minHomologyAMP  AMPindex fracHel seq")} {printf("%8d %12.2f %12.5e %14.2f %9d %7.3f %s\n",$2,$3,$4,$5,$6,$7,$8)}' > TMP.txt

rm sequences_dtm_homol_fracHel.txt sequences_dtm_homol.txt sequences_dtm_Phit_homol_fracHel.txt sequences_dtm_UNSORTED.txt sequences_dtm.txt sequences_fracHel.txt
mv TMP.txt sequences_dtm_Phit_homol_fracHel.txt
