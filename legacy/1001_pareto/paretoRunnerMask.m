function paretoRunnerMask(maskMargin)

fin=fopen('./pareto_all.txt','rt');
T=textscan(fin,'%*d %f %f %d %f %s','headerlines',1);
fclose(fin);

distToMargin = T{1};
minHomologyAMP = T{2};
minHomologyAMP_index = T{3};
fracHel = T{4};
seqs = T{5};


% -- loading descriptors

fin=fopen('./pareto_all_DESCRIPTORS_12.csv','rt');
U=textscan(fin,'%*d%f%f%f%f%f%f%f%f%f%f%f%f','headerlines',1,'Delimiter',',');
fclose(fin);

descArray = cat(2,U{1},U{2},U{3},U{4},U{5},U{6},U{7},U{8},U{9},U{10},U{11},U{12});


% -- loading training data descriptors and computing max and min

UU = readtable('training_weights.csv');
descName = UU.Properties.VariableNames;
descName = descName';

VV = readtable('data_TRAIN.csv');
trainingDescriptors = [];
for ii = 1:length(descName)
    trainingDescriptors = cat(2,trainingDescriptors,eval(['VV.',descName{ii}]));
end

descMin = min(trainingDescriptors,[],1)';
descMax = max(trainingDescriptors,[],1)';

descMaxThresh = [descMax + maskMargin*(descMax-descMin)]';
descMinThresh = [descMin - maskMargin*(descMax-descMin)]';


% -- computing mask

maxViolation = any((descArray > repmat(descMaxThresh,size(descArray,1),1))==1,2);
minViolation = any((descArray < repmat(descMinThresh,size(descArray,1),1))==1,2);

mask = ~any(cat(2,maxViolation,minViolation)==1,2);


% -- applying mask

distToMargin = distToMargin(mask);
minHomologyAMP = minHomologyAMP(mask);
minHomologyAMP_index = minHomologyAMP_index(mask);
fracHel = fracHel(mask);
seqs = seqs(mask);

nSeqs = length(seqs);


% -- pareto analysis

paretoBool = paretofront([-distToMargin minHomologyAMP -fracHel]);
paretoIndex = find(paretoBool==1);

save pareto.mat distToMargin minHomologyAMP minHomologyAMP_index fracHel seqs paretoIndex

fout = fopen('pareto_all.txt','wt');
fprintf(fout,'%9s %12s %14s %9s %12s %s\n','index','distToMargin','minHomologyAMP','AMP index','fracHel','seq');
for ii=1:nSeqs
   fprintf(fout,'%9d %12.2f %14.2f %9d %12.3f %s\n',ii,distToMargin(ii),minHomologyAMP(ii),minHomologyAMP_index(ii),fracHel(ii),seqs{ii});
end
fclose(fout);

fout = fopen('pareto_frontier.txt','wt');
fprintf(fout,'%9s %12s %14s %9s %12s %s\n','index','distToMargin','minHomologyAMP','AMP index','fracHel','seq');
for ii=1:length(paretoIndex)
    fprintf(fout,'%9d %12.2f %14.2f %9d %12.3f %s\n',paretoIndex(ii),distToMargin(paretoIndex(ii)),minHomologyAMP(paretoIndex(ii)),minHomologyAMP_index(paretoIndex(ii)),fracHel(paretoIndex(ii)),seqs{paretoIndex(ii)});
end
fclose(fout);


figure;
fsize=16;
scatter3(minHomologyAMP,distToMargin,fracHel,25,'k','x')
hold on
scatter3(minHomologyAMP(paretoIndex),distToMargin(paretoIndex),fracHel(paretoIndex),85,'r')
hold off

xlabel('minHomologyAMP (BLOSUM50) ','fontsize',fsize);
ylabel('distToMargin ','fontsize',fsize);
zlabel('fracHel ','fontsize',fsize);

set(gcf,'color','w');
set(gca,'fontsize',fsize);

saveas(gcf,'pareto','fig');
%saveas(gcf,'pareto','jpg');
