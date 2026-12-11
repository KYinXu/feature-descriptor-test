load seqs_AMP.mat
load seqs_decoy.mat

% checking for duplicate sequences

for ii=1:length(seqs_AMP)
    for jj=1:length(seqs_decoy)
        if strcmp(seqs_AMP{ii},seqs_decoy{jj})
            fprintf('Uh oh: ii = %d, jj = %d\n',ii,jj)
        end
    end
end