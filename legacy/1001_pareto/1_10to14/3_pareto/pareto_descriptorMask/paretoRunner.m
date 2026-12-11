function paretoRunner

fin=fopen('seqGen_distToMargin_homologyAMP.txt','rt');
T=textscan(fin,'%*d %*f %*f %*d %s','headerlines',1);
seqs=T{1};
fclose(fin);

fin=fopen('seqGen_distToMargin_homologyAMP.txt','rt');
T=textscan(fin,'%*d %f %*f %*d %*s','headerlines',1);
distToMargin=T{1};
fclose(fin);

fin=fopen('seqGen_distToMargin_homologyAMP.txt','rt');
T=textscan(fin,'%*d %*f %f %*d %*s','headerlines',1);
minHomologyAMP=T{1};
fclose(fin);

fin=fopen('seqGen_distToMargin_homologyAMP.txt','rt');
T=textscan(fin,'%*d %*f %*f %d %*s','headerlines',1);
minHomologyAMP_index=T{1};
fclose(fin);

fin=fopen('seqGen_fracHel.txt','rt');
T=textscan(fin,'%*d %f %*s %*s','headerlines',1);
fracHel=T{1};
fclose(fin);


nSeqs = length(seqs);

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
