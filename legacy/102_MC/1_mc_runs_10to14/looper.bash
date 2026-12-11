#!/bin/sh

initial=1
final=10
step=1


id=$initial
while [ $id -le $final ] ; do
	
	cd ./$id
	pwd
	
	qsub serial.sge
	
	cd ..
	
	id=`expr $id + $step`

done