function homologyCalculator(seqsFile,seqsAMPFile,distType)

% loading candidate sequences
fin=fopen(seqsFile,'rt');
    T=textscan(fin,'%d %f %f %s','headerlines',1);
fclose(fin);
seqs=T{4};
distToMargin = T{2};

[~,idx_unique,~] = unique(seqs);
seqs = seqs(idx_unique);
distToMargin = distToMargin(idx_unique);

nSeqs = length(seqs);


% loading AMP sequences
fin=fopen(seqsAMPFile,'rt');
    T=textscan(fin,'%d %s');
fclose(fin);
seqs_AMP=T{2};

nSeqs_AMP = length(seqs_AMP);


% computing minimum distance of each candidate sequence in seqs to known AMP in seqs_AMP 
minHomologyAMP = nan(nSeqs,1);
minHomologyAMP_index = nan(nSeqs,1);
parfor ii=1:nSeqs
    homologyAMP = nan(nSeqs_AMP,1);
    for jj=1:nSeqs_AMP
        [~,seqPair] = nwalign(seqs{ii},seqs_AMP{jj},'Alphabet','AA','ScoringMatrix','BLOSUM50');
        seqPair=seqPair([1;3],:);
        if strcmp(distType,'BLOSUM50')
            homologyAMP(jj) = seqpdist(seqPair,'Alphabet','AA','ScoringMatrix','BLOSUM50');
        elseif strcmp(distType,'Hamming')
            homologyAMP(jj) = sum(aa2int(seqPair(1,:)) ~= aa2int(seqPair(2,:)));
        else
            error('distType = %s unrecognized; aborting.',distType);
        end
    end
    [minVal, minIdx] = min(homologyAMP);
    minHomologyAMP(ii) = minVal;
    minHomologyAMP_index(ii) = minIdx;
    
    fprintf('Analyzed seq %d of %d for minimum AMP homology\n',ii,nSeqs);
end


% writing results to file
fout = fopen('seqGen_distToMargin_homologyAMP.txt','wt');
fprintf(fout,'%9s %12s %14s %9s %s\n','index','distToMargin','minHomologyAMP','AMP index','seq');
for ii=1:nSeqs
    fprintf(fout,'%9d %12.2f %14.2f %9d %s\n',ii,distToMargin(ii),minHomologyAMP(ii),minHomologyAMP_index(ii),seqs{ii});
end
fclose(fout);







