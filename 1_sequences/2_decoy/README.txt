% Add quotes to start and end of strings

% copy and paste into MATLAB

seqs={...};


% removing duplicates

X=unique(seqs);


% removing unknowns

for i=1:size(X,1)
flag(i) = ~logical(size(strfind(X{i},'?'),1));
end
X=X(flag);

clear flag

for i=1:size(X,1)
flag(i) = ~logical(size(strfind(X{i},'U'),1));
end
X=X(flag);

clear flag

for i=1:size(X,1)
flag(i) = ~logical(size(strfind(X{i},'O'),1));
end
X=X(flag);

clear flag


% removing long outliers
szThresh=60;

for i=1:size(X,1)
if length(X{i}) <= szThresh
flag(i)=logical(1);
else
flag(i)=logical(0);
end
end
X=X(flag);

clear flag


% sorting

for i=1:size(X,1)
sz(i)=size(X{i},2);
end
[~,idx]=sort(sz,'ascend');
X=X(idx);


% printing

fid=fopen('seqs_decoy.txt','wt');
for i=1:size(X,1)
fprintf(fid,'%6d %s\n',i,X{i});
end
fclose(fid);

seqs_decoy = X;
save seqs_decoy.mat seqs_decoy

