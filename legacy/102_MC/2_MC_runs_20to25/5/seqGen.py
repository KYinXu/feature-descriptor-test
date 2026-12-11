'''
Monte-Carlo sampling of sequence space employing distance from margin as an effective (-E)

- performs random mutation, insertion, and deletions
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
	print 'USAGE: %s <seq> <minLength> <maxLength> <svcPkl> <aaindex_path> <ZFile> <nTrials> <T> <seed>' % sys.argv[0]
	print '       <seq>              = initial sequence as aa single letter codes'
	print '       <minLength>        = minimum sequence length acceptable'
	print '       <maxLength>        = maximum sequence length acceptable'
	print '       <svcPkl>           = pickled previously trained svc classifier'
	print '       <aaindex_path>     = location of dirctory aaindex containing aaindex1, aaindex2, and aaindex3'
	print '       <ZFile>            = names, means, and stds of descriptors used by svc'
	print '       <nTrials>          = # MC steps to perform'
	print '       <T>                = effective temperature for MCMC acceptance where distFromMargin = (-E)'
	print '       <seed>             = rng seed'
	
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



def seqPerturb(seq,minLength,maxLength,insCutoff,mutCutoff):
	
	m = len(seq)
	
	if m < minLength:
		print('ERROR: len(seq) < minLength\n')
		sys.exit(-1)
	if m > maxLength:
		print('ERROR: len(seq) > maxLength\n')
		sys.exit(-1)
		
	urn = random.random()
	if (m == minLength) & (m < maxLength):		# no deletions
		urn = urn*mutCutoff + 0
	elif (m == maxLength) & (m > minLength):	# no insertions
		urn = urn*(1-insCutoff) + insCutoff
	elif (m == minLength) & (m == maxLength):	# no insertions or deletions
		urn = urn*(1-2*insCutoff) + insCutoff	
	
	loc = random.randrange(0, m)
	resArray = ['A','C','D','E','F','G','H','I','K','L','M','N','P','Q','R','S','T','V','W','Y']
	if urn < insCutoff:          	# insert, urn=[0,insCutoff)
		res = resArray[random.randrange(0,len(resArray))];
		seq = seq[:loc] + res + seq[loc:];
	elif urn < mutCutoff:      		# mutate, urn=[insCutoff,mutCutoff)
		resArray_restricted = [x for x in resArray if x not in seq[loc]]
		res = resArray_restricted[random.randrange(0,len(resArray_restricted))];
		seq = seq[:loc] + res + seq[loc+1:];
	else:                        	# delete, urn=[mutCutoff,1)
		seq = seq[:loc] + seq[loc+1:]
	
	return seq



## main

# reading args and error checking

if len(sys.argv) != 10:
	_usage()
	sys.exit(-1)

seq = str(sys.argv[1])
minLength = int(sys.argv[2])
maxLength = int(sys.argv[3])
svcPkl = str(sys.argv[4])
aaindex_path = str(sys.argv[5])
ZFile = str(sys.argv[6])
nTrials = int(sys.argv[7])
T = float(sys.argv[8])
seed = int(sys.argv[9])




# 0. PREAMBLE
random.seed(seed)

if minLength > maxLength:
	print('ERROR: minLength = %d > maxLength = %d\n' % (minLength, maxLength))
	sys.exit(-1)

if len(seq) > maxLength:
	print('ERROR: length of intitial sequence = %d > maxLength = %d\n' % (len(seq), maxLength)) 
	sys.exit(-1)

if len(seq) < minLength:
	print('ERROR: length of intitial sequence = %d < minLength = %d\n' % (len(seq), minLength)) 
	sys.exit(-1)


# defining mutation, insertion, and deletion rates for sequence perturbations 
#  s.t. P(mut) = mutToIndelRatio * (P(ins) + P(del))
#       P(ins) = P(del)
#       P(ins) = rng in range [0,insCutoff]
#       P(mut) = rng in range [insCutoff,mutCutoff]
#       P(del) = rng in range [mutCutoff,1]
mutToIndelRatio = 1;
insCutoff = float(1) / float(2*mutToIndelRatio+2);
mutCutoff = float(insCutoff) + float(mutToIndelRatio*2*insCutoff);






# 1. LOADING Z-SCORING DATA AND CLASSIFIER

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



# 2. PERFORMING MC SEARCH OF SEQUENCE SPACE WITH DISTANCE TO MARGIN AS EFFECTIVE (-E)
print('Performing MCMC sequence search where distFromMargin = (-E) and writing novel samples to %s...' % ('seqGen.txt'))
print('')

with open("seqGen.txt",'w') as fout:
	
	print('%9s %8s %12s %s' % ('trial', 'distToMargin', 'P(+1)', 'seq'))
	fout.write('%9s %8s %12s %s\n' % ('trial', 'distToMargin', 'P(+1)', 'seq'))
	
	descNames, descValues = descripGen_bespoke(seq)				# generating descriptors for seq
	if descNames != descriptors_select:							#  first time we generate descriptors we check names match ZFile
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
	print('%9d %12.2f %12.5e %s' % (0, distToMargin, classProb[0,1], seq))
	fout.write('%9d %12.2f %12.5e %s\n' % (0, distToMargin, classProb[0,1], seq))
	
	accCounter = 0
	
	for trial in range(1,nTrials):

		# - generating TRIAL sequence and measuring distance to margin
		seq_TRIAL = seqPerturb(seq,minLength,maxLength,insCutoff,mutCutoff)		# attempting mutation, insertion, or deletion
		descNames, descValues_TRIAL = descripGen_bespoke(seq_TRIAL)				# generating descriptors
		descValues_Z_TRIAL = np.divide((descValues_TRIAL - Z_means), Z_stds)	# Z-scoring descriptors
		distToMargin_TRIAL = svc.decision_function(descValues_Z_TRIAL)			# computing distance to margin

		# - accept/reject TRIAL sequence based on change in distance to margin
		# acc(seq->seq_TRIAL) / acc(seq_TRIAL->seq) = [ P(seq_TRIAL) * g(seq_TRIAL->seq) ] / [ P(seq) * g(seq->seq_TRIAL) ] = [ P(seq_TRIAL) / P(seq) ] * [ g(seq_TRIAL->seq) / g(seq->seq_TRIAL) ]
	
		dE = -(distToMargin_TRIAL - distToMargin)	# distToMargin = (-E) - go downhill in energy as we move further in positive direction away from margin
	
		log_P_ratio = -float(dE)/float(T)
		
		detailedBalanceFlag = 0
		if detailedBalanceFlag == 1:
			if len(seq) < len(seq_TRIAL):
				log_g_ratio = math.log(20)				# g(seq_TRIAL->seq) / g(seq->seq_TRIAL) = 1 / (1/20) = 20, since lengthening a sequence is (1/20) times less likely than shortening
			elif len(seq) > len(seq_TRIAL):
				log_g_ratio = -math.log(20)				# g(seq_TRIAL->seq) / g(seq->seq_TRIAL) = (1/20) / 1 = 1/20, since lengthening a sequence is (1/20) times less likely than shortening
			else:
				log_g_ratio = 0							# g(seq_TRIAL->seq) / g(seq->seq_TRIAL) = 1
		else:
			log_g_ratio = 0
			
		urn = random.random()
	
		#print -dE
		#print urn, math.exp(log_P_ratio + log_g_ratio), math.exp(log_P_ratio), math.exp(log_g_ratio)
		#print math.log(urn), log_P_ratio + log_g_ratio, log_P_ratio, log_g_ratio
	
		if math.log(urn) < min(float(0.0), log_P_ratio + log_g_ratio):
			seq = seq_TRIAL
			descValues_Z = descValues_Z_TRIAL
			distToMargin = distToMargin_TRIAL
			classProb = svc.predict_proba(descValues_Z)
			
			print('%9d %12.2f %12.5e %s' % (trial, distToMargin, classProb[0,1], seq))
			fout.write('%9d %12.2f %12.5e %s\n' % (trial, distToMargin, classProb[0,1], seq))
			
			accCounter += 1
		
		if (trial % math.pow(10,max(2,math.floor(math.log10(nTrials))-3))) == 0:
			print('  \-> Performed trial %d of %d, accRatio = %.2e' % (trial, nTrials, float(accCounter)/float(trial)))

print('DONE!')
print('')