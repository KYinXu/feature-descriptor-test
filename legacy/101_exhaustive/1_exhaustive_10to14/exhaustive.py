'''
Exhaustively generating all 1-point or 1/2-point mutations, insertions, deletions away from AMP sequences within specified length range

- on-the-fly generation of descriptors using bespoke descriptor generator
- on-the-fly Z-scoring and computation of distance to margin of previously trained classifier

'''

## imports
import os, re, sys, time
import random, math

import numpy as np
import numpy.matlib

import scipy.optimize
import scipy.stats

import pickle as pkl

from sklearn import svm
from sklearn import datasets
from sklearn.externals import joblib
from sklearn import cross_validation
from sklearn import grid_search
from sklearn import metrics

from propy import ProCheck
from propy import AAIndex
from propy.PyPro import GetProDes


## methods

# usage
def _usage():
	print 'USAGE: %s <seqFileAMP> <minLength> <maxLength> <svcPkl> <aaindex_path> <ZFile> <maxHamming>' % sys.argv[0]
	print '       <seqFileAMP>       = file holding AMP sequences: 2 col text file, col 1 = seq id, col 2 = peptide sequence as single letter aa code'
	print '       <minLength>        = minimum sequence length acceptable'
	print '       <maxLength>        = maximum sequence length acceptable'
	print '       <svcPkl>           = pickled previously trained svc classifier'
	print '       <aaindex_path>     = location of dirctory aaindex containing aaindex1, aaindex2, and aaindex3'
	print '       <ZFile>            = names, means, and stds of descriptors used by svc'
	print '       <maxHamming>       = {1,2}; maximum Hamming distance in mutation, insertion, or deletion space to consider'
	print '       <mutMask>          = {0,1} mask determining if mutations will be performed'
	print '       <insMask>          = {0,1} mask determining if insertions will be performed'
	print '       <delMask>          = {0,1} mask determining if deletions will be performed'
	
def unique(a):
	''' return the list with duplicate elements removed '''
	return list(set(a))

def intersect(a, b):
    ''' return the intersection of two lists '''
    return list(set(a) & set(b))

def union(a, b):
    ''' return the union of two lists '''
    return list(set(a) | set(b))

def descripGen_bespoke(proseq):
	
	v_lambda = 7		# no. of tiers in computation of PseAAC; must be shorter than minimum peptide length
	v_nlag = 30			# maximum aa sequence separation in computation of sequence-order features
	v_weight = 0.05		# weight allocated to tiered correlation descriptors in PseAAC; 0.05 recommended in [Chou, Current Proteomics, 2009, 6, 262-274]
	
	descNames = []
	descValues = np.empty([0,])
	
	if ProCheck.ProteinCheck(proseq) == 0:
		print("ERROR: protein sequence %s is invalid" % (proseq))
		sys.exit()
	
	seqLength = len(proseq)
	
	Des = GetProDes(proseq)
	
	# 1: netCharge
	chargeDict = {"A":0, "C":0, "D":-1, "E":-1, "F":0, "G":0, "H":1, "I":0, "K":1, "L":0, "M":0, "N":0, "P":0, "Q":0, "R":1, "S":0, "T":0, "V":0, "W":0, "Y":0}
	netCharge = sum([chargeDict[x] for x in proseq])
	
	descNames.append('netCharge')
	descValues = np.append(descValues,netCharge)
	
	# 2-6: FC, LW, DP, NK, AE
	dpc = Des.GetDPComp()
	for handle in ['FC', 'LW', 'DP', 'NK', 'AE']:
		descNames.append(handle)
		descValues = np.append(descValues,dpc[handle])
	
	# 7: pcMK
	pp = 'M'
	qq = 'K'
	Npp = sum([1 for x in proseq if x == pp])
	Nqq = sum([1 for x in proseq if x == qq])
	if Npp == 0:
		pc_pp_qq = 0
	else:
		pc_pp_qq = float(Npp) / float(Npp + Nqq)
	descNames.append('pc' + pp + qq)
	descValues = np.append(descValues,pc_pp_qq)
	
	# 8: _SolventAccessibilityD1025
	ctd = Des.GetCTD()
	for handle in ['_SolventAccessibilityD1025']:
		descNames.append(handle)
		descValues = np.append(descValues,ctd[handle])
	
	# 9-10: tau2_GRAR740104, tau4_GRAR740104
	prop = 'GRAR740104';
	AAP_dict = AAIndex.GetAAIndex23(prop, path = aaindex_path)
	
	socn_p = Des.GetSOCNp(maxlag = v_nlag, distancematrix = AAP_dict)
	
	for handle in ['tau2', 'tau4']:
		delta = float(handle[3:])
		if ( delta > (seqLength-1) ):
			value = 0
		else:
			value = socn_p[handle]/float(seqLength - delta)
		descNames.append(handle + "_" + prop)
		descValues = np.append(descValues,value)
			
	# 11-12: QSO50_GRAR740104, QSO29_GRAR740104
	prop = 'GRAR740104';
	AAP_dict = AAIndex.GetAAIndex23(prop, path = aaindex_path)
	
	qso_p = Des.GetQSOp(maxlag = v_nlag, weight = v_weight, distancematrix = AAP_dict)
	
	for handle in ['QSO50', 'QSO29']:
		descNames.append(handle + "_" + prop)
		descValues = np.append(descValues,qso_p[handle])
	
	return descNames, descValues




## main

# reading args and error checking

if len(sys.argv) != 11:
	_usage()
	sys.exit(-1)

seqFileAMP = str(sys.argv[1])
minLength = int(sys.argv[2])
maxLength = int(sys.argv[3])
svcPkl = str(sys.argv[4])
aaindex_path = str(sys.argv[5])
ZFile = str(sys.argv[6])
maxHamming = int(sys.argv[7])
mutMask = int(sys.argv[8])
insMask = int(sys.argv[9])
delMask = int(sys.argv[10])





# 0. PREAMBLE
resArray = ['A','C','D','E','F','G','H','I','K','L','M','N','P','Q','R','S','T','V','W','Y']
nRes = len(resArray)

if (maxHamming != 1) & (maxHamming != 2):
	print('ERROR: maxHamming = %d != {1,2}' % (maxHamming))
	sys.exit(-1)



# 1. LOADING AMP SEQUENCES
indices = []
seqs = []
with open(seqFileAMP,'r') as seqsFile:
	for line in seqsFile:
		a, b =line.split()
		a = int(a)
		b = str(b)
		indices.append(a)
		seqs.append(b)






# 2. LOADING Z-SCORING DATA AND CLASSIFIER

# - loading descriptor names, Z score means, and Z score stds
print('')
print('Loading descriptor list, means, and stds from %s...' % (ZFile))

with open(ZFile,'r') as fin:
	line = fin.readline()
	descriptors_select = line.strip().split(',')
	
	line = fin.readline()
	Z_means = line.strip().split(',')
	Z_means = [float(x) for x in Z_means]
	
	line = fin.readline()
	Z_stds = line.strip().split(',')
	Z_stds = [float(x) for x in Z_stds]

print('Loaded')
print('')



# - loading classifier
print('Loading classifier from %s...' % (svcPkl))

svc = joblib.load('svc.pkl')

print('Loaded')
print('')



# 3. EXHAUSTIVELY GENERATING ALL maxHamming-POINT MUTANTS (POINT MUTANTS AND INDELS) AWAY FROM LOADED AMPs IN LENGTH RANGE [minLength,maxLength]
print('Generating all up to %d-point mutants -- mutations, insertions, deletions -- from loaded AMPs in range [%d,%d] and writing novel samples to %s...' % (maxHamming,minLength,maxLength,'seqGen.txt'))
print('')

with open("seqGen.txt",'w') as fout:
	
	# writing headers
	print('%9s %8s %12s %s' % ('seq', 'distToMargin', 'P(+1)', 'seq'))
	fout.write('%9s %8s %12s %s\n' % ('seq', 'distToMargin', 'P(+1)', 'seq'))
	
	# generating all {1,2}-point insertions, deletions and mutants
	for ii in range(0,len(seqs)):
		
		seq = seqs[ii]
		m = len(seq)
		
		if m == minLength:
			insFlag = 1
			mutFlag = 1
			delFlag = 0
		elif m == maxLength:
			insFlag = 0
			mutFlag = 1
			delFlag = 1
		elif ( ( m > minLength ) & ( m < maxLength ) ):
			insFlag = 1
			mutFlag = 1
			delFlag = 1
		else:
			continue
		
		if mutMask == 0:
			mutFlag = 0
		if insMask == 0:
			insFlag = 0
		if delMask == 0:
			delFlag = 0
		
		
		# sequence itself
		seq_new = seq
		
		descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
		if descNames != descriptors_select:							# check names match ZFile
			print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
			print descNames
			print "\n"
			print('       are not equal to those contained in %s:\n' % (ZFile))
			print descriptors_select
			print "\n"
			sys.exit(-1)
		descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
		distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
		classProb = svc.predict_proba(descValues_Z)
		print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
		fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
		
		
		
		# deletions
		if delFlag == 1:
			
			# 1-point
			if maxHamming >= 1:
				if (m-1) > 0:
					for pp in range(0,m):
						seq_new = seq[:pp] + seq[pp+1:]
					
						descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
						if descNames != descriptors_select:							# check names match ZFile
							print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
							print descNames
							print "\n"
							print('       are not equal to those contained in %s:\n' % (ZFile))
							print descriptors_select
							print "\n"
							sys.exit(-1)
						descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
						distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
						classProb = svc.predict_proba(descValues_Z)
						#print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
						fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
			
			# 2-point
			if maxHamming >= 2:
				if (m-2) > 0:
					for pp in range(0,m):
						for qq in range(pp+1,m):
					
							seq_new = seq[:pp] + seq[pp+1:qq] + seq[qq+1:]
					
							descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
							if descNames != descriptors_select:							# check names match ZFile
								print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
								print descNames
								print "\n"
								print('       are not equal to those contained in %s:\n' % (ZFile))
								print descriptors_select
								print "\n"
								sys.exit(-1)
							descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
							distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
							classProb = svc.predict_proba(descValues_Z)
							#print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
							fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
		
		
		
		# mutations
		if mutFlag == 1:
			
			# 1-point
			if maxHamming >= 1:
				for pp in range(0,m):
					for res in resArray:
						if res != seq[pp]:
							seq_new = seq[:pp] + res + seq[pp+1:]
						
							descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
							if descNames != descriptors_select:							# check names match ZFile
								print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
								print descNames
								print "\n"
								print('       are not equal to those contained in %s:\n' % (ZFile))
								print descriptors_select
								print "\n"
								sys.exit(-1)
							descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
							distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
							classProb = svc.predict_proba(descValues_Z)
							#print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
							fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
			
			# 2-point
			if maxHamming >= 2:
				for pp in range(0,m):
					for qq in range(pp+1,m):
						for res_pp in resArray:
							for res_qq in resArray:
								if ( (res_pp != seq[pp]) | (res_qq != seq[qq]) ):
									seq_new = seq[:pp] + res_pp + seq[pp+1:qq] + res_qq + seq[qq+1:]
								
									descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
									if descNames != descriptors_select:							# check names match ZFile
										print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
										print descNames
										print "\n"
										print('       are not equal to those contained in %s:\n' % (ZFile))
										print descriptors_select
										print "\n"
										sys.exit(-1)
									descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
									distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
									classProb = svc.predict_proba(descValues_Z)
									#print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
									fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
		
		
		
		# insertions
		if insFlag == 1:				
			
			# 1-point
			if maxHamming >= 1:
				for pp in range(0,m+1):
					for res in resArray:
						seq_new = seq[:pp] + res + seq[pp:]
					
						descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
						if descNames != descriptors_select:							# check names match ZFile
							print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
							print descNames
							print "\n"
							print('       are not equal to those contained in %s:\n' % (ZFile))
							print descriptors_select
							print "\n"
							sys.exit(-1)
						descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
						distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
						classProb = svc.predict_proba(descValues_Z)
						#print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
						fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
					
			# 2-point
			if maxHamming >= 2:
				for pp in range(0,m+1):
					for qq in range(pp,m+1):
						for res_pp in resArray:
							for res_qq in resArray:
								seq_new = seq[:pp] + res_pp + seq[pp:qq] + res_qq + seq[qq:]
							
								descNames, descValues = descripGen_bespoke(seq_new)			# generating descriptors for seq
								if descNames != descriptors_select:							# check names match ZFile
									print('ERROR: descriptors returned by hard-coded function descripGen_bespoke:\n')
									print descNames
									print "\n"
									print('       are not equal to those contained in %s:\n' % (ZFile))
									print descriptors_select
									print "\n"
									sys.exit(-1)
								descValues_Z = np.divide((descValues - Z_means), Z_stds)	# Z-scoring descriptors
								distToMargin = svc.decision_function(descValues_Z)			# computing distance to margin
								classProb = svc.predict_proba(descValues_Z)
								#print('%9d %12.2f %12.5e %s' % (ii+1, distToMargin, classProb[0,1], seq_new))
								fout.write('%9d %12.2f %12.5e %s\n' % (ii+1, distToMargin, classProb[0,1], seq_new))
			

print('DONE!')
print('')