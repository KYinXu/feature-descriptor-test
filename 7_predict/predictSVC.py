'''
Predicting classification of new data based on previously trained svc classifier

IN:
<descFile>         = csv format: headerline; col 1 = index, col 2+ = descriptors
<ZFile>            = names, means, and stds of descriptors used by svc
<svcPkl>           = pickled previously trained svc classifier

OUT:



'''

## imports
import os, re, sys, time
import random, math

import numpy as np
import numpy.matlib

import scipy.optimize
import scipy.stats

import pickle as pkl

import matplotlib.pyplot as plt
from matplotlib.colors import Normalize

from sklearn import svm
from sklearn import datasets
# Python 3 port, scikit-learn >= 0.18 API:
#   sklearn.externals.joblib -> joblib (standalone package)
#   sklearn.cross_validation / sklearn.grid_search -> sklearn.model_selection
import joblib
from sklearn import model_selection
from sklearn import metrics


def load_svc(path):
	"""joblib.load() for classifiers pickled by the original py2 pipeline.

	svc.pkl was written by scikit-learn 0.19 through sklearn.externals.joblib.
	Modern scikit-learn moved sklearn.svm.classes -> sklearn.svm._classes and
	dropped the bundled joblib, so the pickle references modules that no longer
	exist. Aliasing the old names lets the published classifier load unchanged;
	the reconstructed SVC has been checked to reproduce the distances-from-margin
	in the committed 7_predict/AMPs/descriptors_PREDICTIONS.csv exactly.

	A classifier trained by the ported 6a_linearSVC/linearSVC.py needs no
	aliases, and loads through the same call.
	"""
	import types
	import joblib.numpy_pickle
	import sklearn.svm._classes

	if 'sklearn.externals' not in sys.modules:
		externals = types.ModuleType('sklearn.externals')
		externals.joblib = joblib
		sys.modules['sklearn.externals'] = externals
	sys.modules.setdefault('sklearn.externals.joblib', joblib)
	sys.modules.setdefault('sklearn.externals.joblib.numpy_pickle', joblib.numpy_pickle)
	sys.modules.setdefault('sklearn.svm.classes', sklearn.svm._classes)

	svc = joblib.load(path)

	# scikit-learn renamed several fitted attributes after 0.19; map the ones the
	# prediction path needs onto their current private names, and supply the
	# attributes added since (with their documented defaults).
	renames = {'n_support_': '_n_support', 'probA_': '_probA', 'probB_': '_probB'}
	for oldName, newName in renames.items():
		if oldName in svc.__dict__ and newName not in svc.__dict__:
			setattr(svc, newName, svc.__dict__[oldName])
	defaults = {'break_ties': False, 'decision_function_shape': 'ovr'}
	for name, value in defaults.items():
		if not hasattr(svc, name):
			setattr(svc, name, value)
	if not hasattr(svc, 'n_features_in_') and hasattr(svc, 'shape_fit_'):
		svc.n_features_in_ = svc.shape_fit_[1]

	return svc


## python 3 port: py2 file semantics for the trailing-comma idiom
class _ByteTextFile(object):
	"""Minimal file wrapper giving Python 2's `open_w(path, 'w')` behaviour.

	These scripts write CSV rows as "field," repeatedly and then drop the final
	comma with

	    fout.seek(-1, os.SEEK_END)
	    fout.truncate()

	which Python 3 refuses on a text file ("can't do nonzero end-relative
	seeks"). In Python 2 a 'w' file was a byte stream, where that seek is legal,
	so the file is opened in binary mode here and str writes are encoded.
	Everything else (seek, truncate, flush, close, tell) delegates to the
	underlying binary file, so the idiom behaves exactly as it did under py2.
	"""

	def __init__(self, path, mode='w'):
		self._f = open(path, mode.replace('t', '') + 'b')

	def write(self, s):
		self._f.write(s.encode('utf-8') if isinstance(s, str) else s)

	def writelines(self, lines):
		for line in lines:
			self.write(line)

	def __getattr__(self, name):
		return getattr(self._f, name)

	def __enter__(self):
		return self

	def __exit__(self, *exc):
		self._f.close()
		return False


def open_w(path, mode='w'):
	"""open() for writing, with Python 2 byte-stream seek/truncate semantics."""
	return _ByteTextFile(path, mode)


## methods

# usage
def _usage():
	print('USAGE: %s <descFile> <ZFile> <svcPkl>' % sys.argv[0])
	print('       <descFile>         = csv format: headerline; col 1 = index, col 2+ = descriptors')
	print('       <ZFile>            = names, means, and stds of descriptors used by svc')
	print('       <svcPkl>           = pickled previously trained svc classifier')

def unique(a):
	''' return the list with duplicate elements removed '''
	return list(set(a))

def intersect(a, b):
    ''' return the intersection of two lists '''
    return list(set(a) & set(b))

def union(a, b):
    ''' return the union of two lists '''
    return list(set(a) | set(b))



## main

# reading args and error checking
if len(sys.argv) != 4:
	_usage()
	sys.exit(-1)

descFile = str(sys.argv[1])
ZFile = str(sys.argv[2])
svcPkl = str(sys.argv[3])




# loading, selecting, and Z-scoring descriptors

# - loading descriptors pertaining to new sequences
print('')
print(('Loading data from %s...' % (descFile)))

data=[]
with open(descFile,'r') as fin:
	line = fin.readline()
	headers = line.strip().split(',')
	for line in fin:
		data.append(line.strip().split(','))

headers_index = headers[0]
data_index = [item[0] for item in data]

headers_desc = headers[1:]
data_desc = [item[1:] for item in data]
data_desc = [[float(y) for y in x] for x in data_desc]
data_desc = np.array(data_desc)

print('Loaded')
print('')


# - loading descriptor names, Z score means, and Z score stds
print(('Loading descriptor list, means, and stds from %s...' % (ZFile)))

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


# - extracting from descriptors only those in ZFile and alerting user to any not present
print('Selecting and Z-scoring descriptors...')

mask = []
for ii in range(0,len(descriptors_select)):
	try:
		idx = headers_desc.index(descriptors_select[ii])
	except ValueError:
		print(('ERROR: Descriptor %s specified in %s was not found among descriptors in %s; aborting.' % (descriptors_select[ii], ZFile, descFile)))
		sys.exit(-1)
	mask.append(idx)

headers_desc = [headers_desc[x] for x in mask]
data_desc = data_desc[:,mask]


# - applying Z-scoring imported from infileZ
Z_means = np.array(Z_means)
Z_stds = np.array(Z_stds)

data_desc = data_desc - np.matlib.repmat(Z_means, data_desc.shape[0], 1)
data_desc = np.divide(data_desc, np.matlib.repmat(Z_stds, data_desc.shape[0], 1))

print('Loaded')
print('')



# loading classifier
print(('Loading classifier from %s...' % (svcPkl)))

svc = load_svc(svcPkl)

print('Loaded')
print('')



# performing classification prediction
print(('Performing classification predictions and writing to %s...' % (descFile[0:-4] + '_PREDICTIONS.csv')))

distToMargin = svc.decision_function(data_desc)
classProb = svc.predict_proba(data_desc)

idx_sort = np.argsort(distToMargin)
idx_sort = idx_sort[::-1]

with open_w(descFile[0:-4] + '_PREDICTIONS.csv', 'w') as fout:

	fout.write(headers_index + ',')
	fout.write("prediction" + ",")
	fout.write('distToMargin' + ',')
	fout.write('P(-1)' + ',')
	fout.write('P(+1)' + ',')
	fout.seek(-1, os.SEEK_END)
	fout.truncate()
	fout.write('\n')

	for ii in idx_sort:
		fout.write(data_index[ii] + ',')
		if distToMargin[ii] >= 0:
			fout.write(str(1) + ",")
		else:
			fout.write(str(-1) + ",")
		fout.write(str(distToMargin[ii]) + ',')
		fout.write(str(classProb[ii,0]) + ',')
		fout.write(str(classProb[ii,1]) + ',')
		fout.seek(-1, os.SEEK_END)
		fout.truncate()
		fout.write('\n')

with open_w(descFile[0:-4] + '_PREDICTIONS_unsorted.csv', 'w') as fout:

	fout.write(headers_index + ',')
	fout.write("prediction" + ",")
	fout.write('distToMargin' + ',')
	fout.write('P(-1)' + ',')
	fout.write('P(+1)' + ',')
	fout.seek(-1, os.SEEK_END)
	fout.truncate()
	fout.write('\n')

	for ii in range(0,len(distToMargin)):
		fout.write(data_index[ii] + ',')
		if distToMargin[ii] >= 0:
			fout.write(str(1) + ",")
		else:
			fout.write(str(-1) + ",")
		fout.write(str(distToMargin[ii]) + ',')
		fout.write(str(classProb[ii,0]) + ',')
		fout.write(str(classProb[ii,1]) + ',')
		fout.seek(-1, os.SEEK_END)
		fout.truncate()
		fout.write('\n')

print('Predictions complete')
print('')




print('DONE!')
print('')
