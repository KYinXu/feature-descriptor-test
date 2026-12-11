% Add quotes to start and end of strings using awk or whatever

% Copy and paste into MATLAB

load seqs_decoy.mat


% subsampling down to K seqs = # AMPs

K=286;

idx_decoy_subsample = randperm(size(seqs_decoy,1),K);
idx_decoy_NOTsubsample = setdiff(1:1:size(seqs_decoy,1),idx_decoy_subsample);

seqs_decoy_subsample = seqs_decoy(idx_decoy_subsample);
seqs_decoy_NOTsubsample = seqs_decoy(idx_decoy_NOTsubsample);

sz_decoy_subsample=zeros(size(seqs_decoy_subsample,1),1);
for i=1:size(seqs_decoy_subsample,1)
sz_decoy_subsample(i) = size(seqs_decoy_subsample{i},2);
end

sz_decoy_NOTsubsample=zeros(size(seqs_decoy_NOTsubsample,1),1);
for i=1:size(seqs_decoy_NOTsubsample,1)
sz_decoy_NOTsubsample(i) = size(seqs_decoy_NOTsubsample{i},2);
end



% sorting

[~,idx]=sort(sz_decoy_subsample,'ascend');
seqs_decoy_subsample=seqs_decoy_subsample(idx);

[~,idx]=sort(sz_decoy_NOTsubsample,'ascend');
seqs_decoy_NOTsubsample=seqs_decoy_NOTsubsample(idx);


% printing

fid=fopen('seqs_decoy_subsample.txt','wt');
for i=1:size(seqs_decoy_subsample,1)
fprintf(fid,'%6d %s\n',i,seqs_decoy_subsample{i});
end
fclose(fid);

save seqs_decoy_subsample.mat seqs_decoy_subsample

fid=fopen('seqs_decoy_NOTsubsample.txt','wt');
for i=1:size(seqs_decoy_NOTsubsample,1)
fprintf(fid,'%6d %s\n',i,seqs_decoy_NOTsubsample{i});
end
fclose(fid);

save seqs_decoy_NOTsubsample.mat seqs_decoy_NOTsubsample

