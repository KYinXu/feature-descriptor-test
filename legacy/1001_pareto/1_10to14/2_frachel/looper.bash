#!/bin/sh

initial=1
final=9
step=1


id=$initial
while [ $id -le $final ] ; do
	
	if [ -d $id ] ; then
		rm -r $id
	fi
	mkdir $id
	
	cd ./$id
	pwd
	
	cp ../seqGen.fasta.$id ./seqGen.fasta.local
	cp ../proteus.sge ./
	qsub proteus.sge
	
	cd ..
	
	id=`expr $id + $step`

done
