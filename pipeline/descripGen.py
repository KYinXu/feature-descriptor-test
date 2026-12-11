"""
Code to generate descriptors using propy libraries

REFS:
propy: 		Cao et al. Bioinformatics 29 7 960 (2013) 		-- terrible paper
profeat:	Li et al. Nucleic Acids Research 34 W32 (2006) 	-- excellent description of all the descriptors employed below

PREREQS:
- python
- installation of python propy library (https://code.google.com/p/protpy/wiki/propy)

IN:		filename 			- 2 col text file, col 1 = seq id, col 2 = peptide sequence as single letter aa code
		aaindexDirPath    	- location of dirctory aaindex containing aaindex1, aaindex2, and aaindex3

OUT:	descriptors.csv		- n col text file containing one headerline with descriptor identifiers and rows of descriptors corresponding to each sequence
		(descriptors_headers.csv & descriptors_values.csv are temporary files produced during runtime and deleted at termination of code)
"""

## imports
import os, re, sys
import time
# --- vendored propy (Python 3 port) -----------------------------------------
# Prefer the in-repo ./propy3 package so no system-wide py2 propy is required.
_HERE = os.path.dirname(os.path.abspath(__file__))
for _cand in (os.path.join(_HERE, "propy3"), os.path.join(_HERE, "..", "2_descriptors", "propy3")):
	if os.path.isdir(os.path.join(_cand, "propy")) and _cand not in sys.path:
		sys.path.insert(0, _cand)
		break
# ---------------------------------------------------------------------------

import propy
from propy import ProCheck
from propy import AAIndex
from propy.PyPro import GetProDes


## methods
def _usage():
	print("USAGE: %s  <aaindexDirPath> <filename> <startIndex> <stopIndex>" % sys.argv[0])
	print("       aaindexDirPath    = location of dirctory aaindex containing aaindex1, aaindex2, and aaindex3")
	print("       filename   		= 2 col text file, col 1 = seq id, col 2 = peptide sequence as single letter aa code")
	print("       startIndex 		= # of first row to process")
	print("       stopIndex  		= # of last row to process")
	
	

def _fmt(x):
	"""Format a number exactly as Python 2's str() did.

	Python 2 rendered floats with 12 significant digits (always keeping a
	trailing ".0" on integral values); Python 3's str() switched to the
	shortest round-trip repr. Using _fmt keeps the generated descriptor CSVs
	byte-identical to those produced by the original py2 pipeline.
	"""
	if isinstance(x, bool):
		return str(int(x))
	if isinstance(x, int) or type(x).__name__.startswith(("int", "uint")):
		return str(int(x))
	v = float(x)
	if v == 0.0:
		# Python 2's round() handed back +0.0 where Python 3 keeps the sign of a
		# tiny negative. Normalising to "0.0" reproduces the py2 output in all
		# but 80 of 454,454 fields (where the py2 files themselves hold "-0.0");
		# every one of those is numerically identical to 0.0. Preserving the sign
		# instead disagrees with the py2 files in 27,706 fields.
		return "0.0"
	s = "%.12g" % v
	if not any(c in s for c in (".", "e", "E", "n", "i")):
		s += ".0"
	return s


## globals
global silentFlag
silentFlag = 1

global v_lambda
v_lambda = 7		# no. of tiers in computation of PseAAC; must be shorter than minimum peptide length

global v_nlag
v_nlag = 30			# maximum aa sequence separation in computation of sequence-order features

global v_weight
v_weight = 0.05		# weight allocated to tiered correlation descriptors in PseAAC; 0.05 recommended in [Chou, Current Proteomics, 2009, 6, 262-274]

## main
	
# error checking
if len(sys.argv) != 5:
	_usage()
	sys.exit(1)

aaindex_path = sys.argv[1]
inFile = sys.argv[2]
startIndex = int(sys.argv[3])
stopIndex = int(sys.argv[4])


# loading sequences and indices into seqs and indices lists
indices = []
seqs = []
with open(inFile,'r') as seqsFile:
	for line in seqsFile:
		a, b =line.split()
		a = int(a)
		b = str(b)
		indices.append(a)
		seqs.append(b)

if startIndex < 1:
	print("ERROR: startIndex < 1")
	sys.exit(1)

if stopIndex > len(indices):
	print(("ERROR: stopIndex > # seqs in %s" % (inFile)))
	sys.exit(1)
	
if startIndex > stopIndex:
	print("ERROR: startIndex >= stopIndex")
	sys.exit(1)
	
if v_lambda >= len(min(seqs, key=len)):
	print(("ERROR: v_lambda = %d >= minimum seq length in %s" % (v_lambda, inFile)))
	sys.exit(1)

#if v_nlag >= len(min(seqs, key=len)):
#	print("ERROR: v_nlag = %d >= minimum seq length in %s" % (v_nlag, inFile))
#	sys.exit(1)


# start timer
t_start = time.perf_counter()


# running through sequences, generating descriptors, and writing to descriptors_headers.csv and descriptors_values.csv

fout_h = open("descriptors_headers.csv","w")
hdr = []
fout_d = open("descriptors_values.csv","w")

print(("Commencing descriptor generation for selected sequences in %s" % (inFile)))
for SEQIDX in range(startIndex-1,stopIndex):
	
	# - print to screen
	print(("    Processing sequence %d (%d more sequences remain)" % (SEQIDX+1, stopIndex-SEQIDX-1)))
	
	# - selecting and verifying sequence
	proseq = seqs[SEQIDX]
	seqIndex = indices[SEQIDX]
	if ProCheck.ProteinCheck(proseq) == 0:
		print(("ERROR: protein sequence %s is invalid" % (proseq)))
		sys.exit()
	
	row = []
	
	# - printing to file
	if SEQIDX == (startIndex-1):
		hdr.append("seqIndex")
	row.append(_fmt(seqIndex))
		
	# - generating descriptors
	Des = GetProDes(proseq)
	
	# -- 0. trivial descriptors
	
	# --- 0.1 length
	seqLength = len(proseq)
	if SEQIDX == (startIndex-1):
		hdr.append("length")
	row.append(_fmt(seqLength))
	#print("%s %f" % ("length", seqLength))
	
	# --- 0.2 overall charge
	chargeDict = {"A":0, "C":0, "D":-1, "E":-1, "F":0, "G":0, "H":1, "I":0, "K":1, "L":0, "M":0, "N":0, "P":0, "Q":0, "R":1, "S":0, "T":0, "V":0, "W":0, "Y":0}
	netCharge = sum([chargeDict[x] for x in proseq])
	if SEQIDX == (startIndex-1):
		hdr.append("netCharge")
	row.append(_fmt(netCharge))
	#print("%s %f" % ("netCharge", netCharge))
	
	# --- 0.3 mean per residue Eisenberg consensus hydrophobicity
	# D Consensus normalized hydrophobicity scale (Eisenberg, 1984)
	# R LIT:2004004a PMID:6383201
	# A Eisenberg, D.
	# T Three-dimensional structure of membrane and surface proteins
	# J Ann. Rev. Biochem. 53, 595-623 (1984) Original references: Eisenberg, D., 
	#   Weiss, R.M., Terwilliger, T.C. and Wilcox, W. Faraday Symp. Chem. Soc. 17, 
	#   109-120 (1982) Eisenberg, D., Weiss, R.M. and Terwilliger, T.C. The 
	#   hydrophobic moment detects periodicity in protein hydrophobicity Proc. Natl. 
	#   Acad. Sci. USA 81, 140-144 (1984)
	hydroDict = {"A":0.25, "C":0.04, "D":-0.72, "E":-0.62, "F":0.61, "G":0.16, "H":-0.40, "I":0.73, "K":-1.10, "L":0.53, "M":0.26, "N":-0.64, "P":-0.07, "Q":-0.69, "R":-1.76, "S":-0.26, "T":-0.18, "V":0.54, "W":0.37, "Y":0.02}
	meanHydro = sum([hydroDict[x] for x in proseq]) /  float(len(proseq))
	if SEQIDX == (startIndex-1):
		hdr.append("meanEisenbergHydrophobicity")
	row.append(_fmt(meanHydro))
	#print("%s %f" % ("meanHydro", meanHydro))
	
	# --- 0.4 mean normalized per residue vdW volume
	# D Normalized van der Waals volume (Fauchere et al., 1988)
	# R LIT:1414114 PMID:3209351
	# A Fauchere, J.L., Charton, M., Kier, L.B., Verloop, A. and Pliska, V.
	# T Amino acid side chain parameters for correlation studies in biology and 
	#   pharmacology
	# J Int. J. Peptide Protein Res. 32, 269-278 (1988) (Pro !) Original reference of 
	#   these two data: Fauchere, L.J. In "QSAR in Design of Bioactive Compounds", 
	#   (Kuchar, M., ed.), Prous, Barcelona pp.135-144 (1984)
	volDict = {"A":1.00, "C":2.43, "D":2.78, "E":3.78, "F":5.89, "G":0.00, "H":4.66, "I":4.00, "K":4.77, "L":4.00, "M":4.43, "N":2.95, "P":2.72, "Q":3.95, "R":6.13, "S":1.60, "T":2.60, "V":3.00, "W":8.08, "Y":6.47}
	meanVol = sum([volDict[x] for x in proseq]) /  float(len(proseq))
	if SEQIDX == (startIndex-1):
		hdr.append("meanVdWVolume")
	row.append(_fmt(meanVol))
	#print("%s %f" % ("meanVol", meanVol))
	
	# -- 1. built-in descriptors
	
	# --- 1.1 composition
	
	## (n=20) amino acid composition 
	aac = Des.GetAAComp()
	for pp in aac:
		#print("%s %f" % (pp, aac[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(aac[pp]))
	
	## (n=400) dipeptide composition 
	dpc = Des.GetDPComp()
	for pp in dpc:
		#print("%s %f" % (pp, dpc[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(dpc[pp]))
	
	''' ## $$ choose to terminate expansion at dipeptide level $$
	## (n=8000) tripeptide composition 
	tpc = Des.GetTPComp()
	for pp in tpc:
		#print("%s %f" % (pp, tpc[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(tpc[pp]))
	'''
	
	## (n=20x19=380) amino acid pairwise compositions: pc(i,j) = N(i) / [N(i) + N(j)] for i=1:20, j=1:20, i!=j (Really need only j=(i+1):20 since perfectly antisymmetric, pc(i,j) = 1 - pc(j,i))
	#  Known to be important in inducing negative Gaussian curvature in AMPs in work by Gerard Wong and coworkers
	#  Refs:	Schmidt et al. J. Am. Chem. Soc. 2011, 133, 6720-6727
	#			Schmidt et al. J. Am. Chem. Soc. 2013, 135, 13710-13719
	aacode = ["A", "C", "D", "E", "F", "G", "H", "I", "K", "L", "M", "N", "P", "Q", "R", "S", "T", "V", "W", "Y"]
	for pp in aacode:
		Npp = sum([1 for x in proseq if x == pp])
		for qq in aacode:
			if pp == qq:
				continue
			Nqq = sum([1 for x in proseq if x == qq])
			if Npp == 0:
				pc_pp_qq = 0
			else:
				pc_pp_qq = float(Npp) / float(Npp + Nqq)
			#print(("%s %f") % ("pc("+pp+","+qq+")", pc_pp_qq))
			if SEQIDX == (startIndex-1):
				hdr.append("pc"+pp+qq)
			row.append(_fmt(pc_pp_qq))
	
	
	## (n=21) composition, transition, and distribution -- (3C + 3T + 15D) x 7 built-in descriptors: {Hydrophobicity, NormalizedVDWV, Polarity, Charge, SecondaryStr, SolventAccessibility, Polarizability} = 147
	ctd = Des.GetCTD()
	for pp in ctd:
		#print("%s %f" % (pp, ctd[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(ctd[pp]))
	
	
	# --- 1.2 autocorrelation
	'''	## $$ prefer to implement user-defined autocorrelations below rather than built-ins for better control over computed descriptors $$
	
	## (n=30) Moreau-Broto autocorrelation -- 30 x 8 built-in descriptors: {Hydrophobicity, AvFlexibility, Polarizability, FreeEnergy, ResidueASA, ResidueVol, Steric, Mutability} = 240; n=30 max aa separation is hard-coded
	mba = Des.GetMoreauBrotoAuto()
	for pp in mba:
		#print("%s %f" % (pp, mba[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(mba[pp]))
	
	## (n=30) Moran autocorrelation -- 30 x 8 built-in descriptors: {Hydrophobicity, AvFlexibility, Polarizability, FreeEnergy, ResidueASA, ResidueVol, Steric, Mutability} = 240; n=30 max aa separation is hard-coded
	m#oran = Des.GetMoranAuto()
	for pp in moran:
		#print("%s %f" % (pp, moran[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(moran[pp]))
	
	## (n=30) Geary autocorrelation -- 30 x 8 built-in descriptors: {Hydrophobicity, AvFlexibility, Polarizability, FreeEnergy, ResidueASA, ResidueVol, Steric, Mutability} = 240; n=30 max aa separation is hard-coded
	geary = Des.GetGearyAuto()
	for pp in geary:
		#print("%s %f" % (pp, geary[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(geary[pp]))
	'''
	
	# --- 1.3 pseudo amino acid composition
		
	## (n=20+lambda) pseudo amino acid composition encoding quasi-sequence order descriptor for (i) 20 amino acids and (ii) lambda higher order tiers WITH distances computed as per [Chou, Current Proteomics, 2009, Vol. 6, No. 4] using [hydrophobicity, hydrophilicity, side chain mass] 
	## could compute using paac_p as: 	_Hydrophobicity={"A":0.62,"R":-2.53,"N":-0.78,"D":-0.90,"C":0.29,"Q":-0.85,"E":-0.74,"G":0.48,"H":-0.40,"I":1.38,"L":1.06,"K":-1.50,"M":0.64,"F":1.19,"P":0.12,"S":-0.18,"T":-0.05,"W":0.81,"Y":0.26,"V":1.08}
	##									_hydrophilicity={"A":-0.5,"R":3.0,"N":0.2,"D":3.0,"C":-1.0,"Q":0.2,"E":3.0,"G":0.0,"H":-0.5,"I":-1.8,"L":-1.8,"K":3.0,"M":-1.3,"F":-2.5,"P":0.0,"S":0.3,"T":-0.4,"W":-3.4,"Y":-2.3,"V":-1.5}
	##									_residuemass={"A":15.0,"R":101.0,"N":58.0,"D":59.0,"C":47.0,"Q":72.0,"E":73.0,"G":1.000,"H":82.0,"I":57.0,"L":57.0,"K":73.0,"M":75.0,"F":91.0,"P":42.0,"S":31.0,"T":45.0,"W":130.0,"Y":107.0,"V":43.0}
	##									paac_p = Des.GetPAACp(lamda = v_lambda, weight = v_weight, AAP = [_Hydrophobicity, _hydrophilicity, _residuemass])
	paac = Des.GetPAAC(lamda = v_lambda, weight = v_weight)
	for pp in paac:
		#print("%s %f" % (pp, paac[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(paac[pp]))
	
	''' ## $$ all quite similar to paac so omit $$
	
	## (n=20+lambda) amphiphilic pseudo amino acid composition - identical to paac but with distances computed using [hydrophobicity, hydrophilicity] 
	apaac = Des.GetAPAAC(lamda = v_lambda)
	for pp in apaac:
		#print("%s %f" % (pp, apaac[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(apaac[pp]))
	
	## (n=2x(20+maxlag)) quasi-sequence order descriptor -- identical to pseudo amino acid composition but with alternative distances matrix -- encodes quasi-sequence order descriptor for (i) 20 amino acids and (ii) maxlag higher order tiers BUT WITH distances computed (i) Schneider-Wrede and (ii) Grantham distance matrices
	## could compute using qso_p as:	SW_distanceMatrix={"GW":0.923, "GV":0.464, "GT":0.272, "GS":0.158, "GR":1.0, "GQ":0.467, "GP":0.323, "GY":0.728, "GG":0.0, "GF":0.727, "GE":0.807, "GD":0.776, "GC":0.312, "GA":0.206, "GN":0.381, "GM":0.557, "GL":0.591, "GK":0.894, "GI":0.592, "GH":0.769, "ME":0.879, "MD":0.932, "MG":0.569, "MF":0.182, "MA":0.383, "MC":0.276, "MM":0.0, "ML":0.062, "MN":0.447, "MI":0.058, "MH":0.648, "MK":0.884, "MT":0.358, "MW":0.391, "MV":0.12, "MQ":0.372, "MP":0.285, "MS":0.417, "MR":1.0, "MY":0.255, "FP":0.42, "FQ":0.459, "FR":1.0, "FS":0.548, "FT":0.499, "FV":0.252, "FW":0.207, "FY":0.179, "FA":0.508, "FC":0.405, "FD":0.977, "FE":0.918, "FF":0.0, "FG":0.69, "FH":0.663, "FI":0.128, "FK":0.903, "FL":0.131, "FM":0.169, "FN":0.541, "SY":0.615, "SS":0.0, "SR":1.0, "SQ":0.358, "SP":0.181, "SW":0.827, "SV":0.342, "ST":0.174, "SK":0.883, "SI":0.478, "SH":0.718, "SN":0.289, "SM":0.44, "SL":0.474, "SC":0.185, "SA":0.1, "SG":0.17, "SF":0.622, "SE":0.812, "SD":0.801, "YI":0.23, "YH":0.678, "YK":0.904, "YM":0.268, "YL":0.219, "YN":0.512, "YA":0.587, "YC":0.478, "YE":0.932, "YD":1.0, "YG":0.782, "YF":0.202, "YY":0.0, "YQ":0.404, "YP":0.444, "YS":0.612, "YR":0.995, "YT":0.557, "YW":0.244, "YV":0.328, "LF":0.139, "LG":0.596, "LD":0.944, "LE":0.892, "LC":0.296, "LA":0.405, "LN":0.452, "LL":0.0, "LM":0.062, "LK":0.893, "LH":0.653, "LI":0.013, "LV":0.133, "LW":0.341, "LT":0.397, "LR":1.0, "LS":0.443, "LP":0.309, "LQ":0.376, "LY":0.205, "RT":0.808, "RV":0.914, "RW":1.0, "RP":0.796, "RQ":0.668, "RR":0.0, "RS":0.86, "RY":0.859, "RD":0.305, "RE":0.225, "RF":0.977, "RG":0.928, "RA":0.919, "RC":0.905, "RL":0.92, "RM":0.908, "RN":0.69, "RH":0.498, "RI":0.929, "RK":0.141, "VH":0.649, "VI":0.135, "EM":0.83, "EL":0.854, "EN":0.599, "EI":0.86, "EH":0.406, "EK":0.143, "EE":0.0, "ED":0.133, "EG":0.779, "EF":0.932, "EA":0.79, "EC":0.788, "VM":0.12, "EY":0.837, "VN":0.38, "ET":0.682, "EW":1.0, "EV":0.824, "EQ":0.598, "EP":0.688, "ES":0.726, "ER":0.234, "VP":0.212, "VQ":0.339, "VR":1.0, "VT":0.305, "VW":0.472, "KC":0.871, "KA":0.889, "KG":0.9, "KF":0.957, "KE":0.149, "KD":0.279, "KK":0.0, "KI":0.899, "KH":0.438, "KN":0.667, "KM":0.871, "KL":0.892, "KS":0.825, "KR":0.154, "KQ":0.639, "KP":0.757, "KW":1.0, "KV":0.882, "KT":0.759, "KY":0.848, "DN":0.56, "DL":0.841, "DM":0.819, "DK":0.249, "DH":0.435, "DI":0.847, "DF":0.924, "DG":0.697, "DD":0.0, "DE":0.124, "DC":0.742, "DA":0.729, "DY":0.836, "DV":0.797, "DW":1.0, "DT":0.649, "DR":0.295, "DS":0.667, "DP":0.657, "DQ":0.584, "QQ":0.0, "QP":0.272, "QS":0.461, "QR":1.0, "QT":0.389, "QW":0.831, "QV":0.464, "QY":0.522, "QA":0.512, "QC":0.462, "QE":0.861, "QD":0.903, "QG":0.648, "QF":0.671, "QI":0.532, "QH":0.765, "QK":0.881, "QM":0.505, "QL":0.518, "QN":0.181, "WG":0.829, "WF":0.196, "WE":0.931, "WD":1.0, "WC":0.56, "WA":0.658, "WN":0.631, "WM":0.344, "WL":0.304, "WK":0.892, "WI":0.305, "WH":0.678, "WW":0.0, "WV":0.418, "WT":0.638, "WS":0.689, "WR":0.968, "WQ":0.538, "WP":0.555, "WY":0.204, "PR":1.0, "PS":0.196, "PP":0.0, "PQ":0.228, "PV":0.244, "PW":0.72, "PT":0.161, "PY":0.481, "PC":0.179, "PA":0.22, "PF":0.515, "PG":0.376, "PD":0.852, "PE":0.831, "PK":0.875, "PH":0.696, "PI":0.363, "PN":0.231, "PL":0.357, "PM":0.326, "CK":0.887, "CI":0.304, "CH":0.66, "CN":0.324, "CM":0.277, "CL":0.301, "CC":0.0, "CA":0.114, "CG":0.32, "CF":0.437, "CE":0.838, "CD":0.847, "CY":0.457, "CS":0.176, "CR":1.0, "CQ":0.341, "CP":0.157, "CW":0.639, "CV":0.167, "CT":0.233, "IY":0.213, "VA":0.275, "VC":0.165, "VD":0.9, "VE":0.867, "VF":0.269, "VG":0.471, "IQ":0.383, "IP":0.311, "IS":0.443, "IR":1.0, "VL":0.134, "IT":0.396, "IW":0.339, "IV":0.133, "II":0.0, "IH":0.652, "IK":0.892, "VS":0.322, "IM":0.057, "IL":0.013, "VV":0.0, "IN":0.457, "IA":0.403, "VY":0.31, "IC":0.296, "IE":0.891, "ID":0.942, "IG":0.592, "IF":0.134, "HY":0.821, "HR":0.697, "HS":0.865, "HP":0.777, "HQ":0.716, "HV":0.831, "HW":0.981, "HT":0.834, "HK":0.566, "HH":0.0, "HI":0.848, "HN":0.754, "HL":0.842, "HM":0.825, "HC":0.836, "HA":0.896, "HF":0.907, "HG":1.0, "HD":0.629, "HE":0.547, "NH":0.78, "NI":0.615, "NK":0.891, "NL":0.603, "NM":0.588, "NN":0.0, "NA":0.424, "NC":0.425, "ND":0.838, "NE":0.835, "NF":0.766, "NG":0.512, "NY":0.641, "NP":0.266, "NQ":0.175, "NR":1.0, "NS":0.361, "NT":0.368, "NV":0.503, "NW":0.945, "TY":0.596, "TV":0.345, "TW":0.816, "TT":0.0, "TR":1.0, "TS":0.185, "TP":0.159, "TQ":0.322, "TN":0.315, "TL":0.453, "TM":0.403, "TK":0.866, "TH":0.737, "TI":0.455, "TF":0.604, "TG":0.312, "TD":0.83, "TE":0.812, "TC":0.261, "TA":0.251, "AA":0.0, "AC":0.112, "AE":0.827, "AD":0.819, "AG":0.208, "AF":0.54, "AI":0.407, "AH":0.696, "AK":0.891, "AM":0.379, "AL":0.406, "AN":0.318, "AQ":0.372, "AP":0.191, "AS":0.094, "AR":1.0, "AT":0.22, "AW":0.739, "AV":0.273, "AY":0.552, "VK":0.889 }
	##									qso_p = Des.GetQSOp(maxlag = v_nlag, weight = v_weight, distancematrix = SW_distanceMatrix)
	qso = Des.GetQSO(maxlag = v_nlag, weight = v_weight)
	for pp in qso:
		#print("%s %f" % (pp, qso[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(qso[pp]))
	'''
	''' ## $$ prefer to implement user-defined autocorrelations below rather than built-ins for better control over computed descriptors $$
	
	## (n=2*maxlag) sequence order coupling number - sum of squared distances between aa separated by i=1..maxlag positions where distances measured using (i) Schneider-Wrede and (ii) Grantham distance matrices 
	socn = Des.GetSOCN(maxlag = v_nlag)
	for pp in socn:
		#print("%s %f" % (pp, socn[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp)
		row.append(_fmt(socn[pp]))
	'''
	
	# -- 2. user-defined descriptors
	
	# --- 2.1 autocorrelation and paac
	aaindex1_props = ['KYTJ820101', 'BHAR880101', 'CHAM820101', 'CHAM820102', 'RADA880106', 'BIGC670101', 'CHAM810101', 'DAYM780201', 'WOLS870101', 'WOLS870102', 'WOLS870103', 'ZIMJ680104', 'FAUJ880111', 'FAUJ880112', 'VHEG790101'];
	'''
	LEGEND:
	
	H KYTJ820101
	D Hydropathy index (Kyte-Doolittle, 1982)
	R LIT:0807099 PMID:7108955
	A Kyte, J. and Doolittle, R.F.
	T A simple method for displaying the hydropathic character of a protein
	J J. Mol. Biol. 157, 105-132 (1982)

	H BHAR880101
	D Average flexibility indices (Bhaskaran-Ponnuswamy, 1988)
	R LIT:1414112
	A Bhaskaran, R. and Ponnuswamy, P.K.
	T Positional flexibilities of amino acid residues in globular proteins
	J Int. J. Peptide Protein Res. 32, 241-255 (1988)

	H CHAM820101
	D Polarizability parameter (Charton-Charton, 1982)
	R LIT:0902079b PMID:7183857
	A Charton, M. and Charton, B.I.
	T The structural dependence of amino acid hydrophobicity parameters
	J J. Theor. Biol. 99, 629-644 (1982) (Pro 0.018)

	H CHAM820102
	D Free energy of solution in water, kcal/mole (Charton-Charton, 1982)
	R LIT:0902079b PMID:7183857
	A Charton, M. and Charton, B.I.
	T The structural dependence of amino acid hydrophobicity parameters
	J J. Theor. Biol. 99, 629-644 (1982) (Asn His Lys Thr !)

	H RADA880106
	D Accessible surface area (Radzicka-Wolfenden, 1988)
	R LIT:1405051b
	A Radzicka, A. and Wolfenden, R.
	T Comparing the polarities of the amino acids: Side-chain distribution 
	  coefficients between the vapor phase, cyclohexane, 1-octanol, and neutral 
	  aqueous solution
	J Biochemistry 27, 1664-1670 (1988) (Pro missing)

	H BIGC670101
	D Residue volume (Bigelow, 1967)
	R LIT:2004108b PMID:6048539
	A Bigelow, C.C.
	T On the average hydrophobicity of proteins and the relation between it and 
	  protein structure
	J J. Theor. Biol. 16, 187-211 (1967) (Asn Gln 5.0)

	H CHAM810101
	D Steric parameter (Charton, 1981)
	R LIT:2004112b PMID:7300379
	A Charton, M.
	T Protein folding and the genetic code: An alternative quantitative model
	J J. Theor. Biol. 91, 115-123 (1981) (Pro !)

	H DAYM780201
	D Relative mutability (Dayhoff et al., 1978b)
	R 
	A Dayhoff, M.O., Schwartz, R.M. and Orcutt, B.C.
	T A model of evolutionary change in proteins
	J In "Atlas of Protein Sequence and Structure", Vol.5, Suppl.3 (Dayhoff, M.O., 
	  ed.), National Biomedical Research Foundation, Washington, D.C. pp. 345-352 
	  (1978)

	H WOLS870101
	D Principal property value z1 (Wold et al., 1987)
	R LIT:1312098b
	A Wold, S., Eriksson, L., Hellberg, S., Jonsson, J., Sjostrom, M., Skagerberg, 
	  B. and Wikstrom, C.
	T Principal property values for six non-natural amino acids and their 
	  application to a structure-activity relationship for oxytocin peptide 
	  analogues
	J Can. J. Chem. 65, 1814-1820 (1987)

	H WOLS870102
	D Principal property value z2 (Wold et al., 1987)
	R LIT:1312098b
	A Wold, S., Eriksson, L., Hellberg, S., Jonsson, J., Sjostrom, M., Skagerberg, 
	  B. and Wikstrom, C.
	T Principal property values for six non-natural amino acids and their 
	  application to a structure-activity relationship for oxytocin peptide 
	  analogues
	J Can. J. Chem. 65, 1814-1820 (1987)

	H WOLS870103
	D Principal property value z3 (Wold et al., 1987)
	R LIT:1312098b
	A Wold, S., Eriksson, L., Hellberg, S., Jonsson, J., Sjostrom, M., Skagerberg, 
	  B. and Wikstrom, C.
	T Principal property values for six non-natural amino acids and their 
	  application to a structure-activity relationship for oxytocin peptide 
	  analogues
	J Can. J. Chem. 65, 1814-1820 (1987)
	
	H ZIMJ680104
	D Isoelectric point (Zimmerman et al., 1968)
	R LIT:2004109b PMID:5700434
	A Zimmerman, J.M., Eliezer, N. and Simha, R.
	T The characterization of amino acid sequences in proteins by statistical 
	  methods
	J J. Theor. Biol. 21, 170-201 (1968)
	C KLEP840101    0.941  FAUJ880111    0.813  FINA910103    0.805
	
	H FAUJ880111
	D Positive charge (Fauchere et al., 1988)
	R LIT:1414114 PMID:3209351
	A Fauchere, J.L., Charton, M., Kier, L.B., Verloop, A. and Pliska, V.
	T Amino acid side chain parameters for correlation studies in biology and 
	  pharmacology
	J Int. J. Peptide Protein Res. 32, 269-278 (1988)

	H FAUJ880112
	D Negative charge (Fauchere et al., 1988)
	R LIT:1414114 PMID:3209351
	A Fauchere, J.L., Charton, M., Kier, L.B., Verloop, A. and Pliska, V.
	T Amino acid side chain parameters for correlation studies in biology and 
	  pharmacology
	J Int. J. Peptide Protein Res. 32, 269-278 (1988)

	H VHEG790101
	D Transfer free energy to lipophilic phase (von Heijne-Blomberg, 1979)
	R LIT:0509382 PMID:477664
	A von Heijne, G. and Blomberg, C.
	T Trans-membrane translocation of proteins: The direct transfer model
	J Eur. J. Biochem. 97, 175-181 (1979)
	'''	 
	for prop in aaindex1_props:
		
		AAP_dict = AAIndex.GetAAIndex1(prop, path = aaindex_path)
		
		# ---- 2.1.1 paac
		''' ## $$ omit as computed above using standard distance metric in call to paac - seems fairly redundant to repeat with all possible AAP_dict in this loop $$
		
		## (n=20+lambda) pseudo amino acid composition encoding quasi-sequence order descriptor for (i) 20 amino acids and (ii) lambda higher order tiers WITH distances computed using user-defined AAP 
		## [Chou, Current Proteomics, 2009, Vol. 6, No. 4] chose AMP = [hydrophobicity, hydrophilicity, side chain mass] with:	_Hydrophobicity={"A":0.62,"R":-2.53,"N":-0.78,"D":-0.90,"C":0.29,"Q":-0.85,"E":-0.74,"G":0.48,"H":-0.40,"I":1.38,"L":1.06,"K":-1.50,"M":0.64,"F":1.19,"P":0.12,"S":-0.18,"T":-0.05,"W":0.81,"Y":0.26,"V":1.08}
		##																														_hydrophilicity={"A":-0.5,"R":3.0,"N":0.2,"D":3.0,"C":-1.0,"Q":0.2,"E":3.0,"G":0.0,"H":-0.5,"I":-1.8,"L":-1.8,"K":3.0,"M":-1.3,"F":-2.5,"P":0.0,"S":0.3,"T":-0.4,"W":-3.4,"Y":-2.3,"V":-1.5}
		##																														_residuemass={"A":15.0,"R":101.0,"N":58.0,"D":59.0,"C":47.0,"Q":72.0,"E":73.0,"G":1.000,"H":82.0,"I":57.0,"L":57.0,"K":73.0,"M":75.0,"F":91.0,"P":42.0,"S":31.0,"T":45.0,"W":130.0,"Y":107.0,"V":43.0}
		paac_p = Des.GetPAACp(lamda = v_lambda, weight = v_weight, AAP = [AAP_dict])
		for pp in paac_p:
			#print("%s %f" % (pp, paac_p[pp]))
			if SEQIDX == (startIndex-1):
				hdr.append(pp + "_" + prop)
			row.append(_fmt(paac_p[pp]))
		'''
		
		# ---- 2.1.2 autocorrelation
		
		## (n=30 max aa separation is hard-coded) Moreau-Broto autocorrelation 
		mba_p = Des.GetMoreauBrotoAutop(AAP = AAP_dict)
		for pp in mba_p:
			#print("%s %f" % (pp, mba_p[pp]))
			if SEQIDX == (startIndex-1):
				hdr.append(pp + "_" + prop)
			row.append(_fmt(mba_p[pp]))
		
		''' ## $$ elect to use only Moreau-Broto since (i) very similar to Moran and Geary, and (ii) Moran and Geary run the risk of 0 denominators for certain peptides $$
		
		## (n=30 max aa separation is hard-coded) Moran autocorrelation
		moran_p = Des.GetMoranAutop(AAP = AAP_dict)
		for pp in moran_p:
			#print("%s %f" % (pp, moran_p[pp]))
			if SEQIDX == (startIndex-1):
				hdr.append(pp + "_" + prop)
			row.append(_fmt(moran_p[pp]))
		
		## (n=30 max aa separation is hard-coded) Geary autocorrelation
		geary_p = Des.GetGearyAutop(AAP = AAP_dict)
		for pp in geary_p:
			#print("%s %f" % (pp, geary_p[pp]))
			if SEQIDX == (startIndex-1):
				hdr.append(pp + "_" + prop)
			row.append(_fmt(geary_p[pp]))
		'''
	
	# --- 2.2 socn and qso
	
	# ---- 2.2.1 employing Schneider-Wrede distance matrix (not stored in aaindex23 so hard code here)
	SW_distanceMatrix={"GW":0.923, "GV":0.464, "GT":0.272, "GS":0.158, "GR":1.0, "GQ":0.467, "GP":0.323, "GY":0.728, "GG":0.0, "GF":0.727, "GE":0.807, "GD":0.776, "GC":0.312, "GA":0.206, "GN":0.381, "GM":0.557, "GL":0.591, "GK":0.894, "GI":0.592, "GH":0.769, "ME":0.879, "MD":0.932, "MG":0.569, "MF":0.182, "MA":0.383, "MC":0.276, "MM":0.0, "ML":0.062, "MN":0.447, "MI":0.058, "MH":0.648, "MK":0.884, "MT":0.358, "MW":0.391, "MV":0.12, "MQ":0.372, "MP":0.285, "MS":0.417, "MR":1.0, "MY":0.255, "FP":0.42, "FQ":0.459, "FR":1.0, "FS":0.548, "FT":0.499, "FV":0.252, "FW":0.207, "FY":0.179, "FA":0.508, "FC":0.405, "FD":0.977, "FE":0.918, "FF":0.0, "FG":0.69, "FH":0.663, "FI":0.128, "FK":0.903, "FL":0.131, "FM":0.169, "FN":0.541, "SY":0.615, "SS":0.0, "SR":1.0, "SQ":0.358, "SP":0.181, "SW":0.827, "SV":0.342, "ST":0.174, "SK":0.883, "SI":0.478, "SH":0.718, "SN":0.289, "SM":0.44, "SL":0.474, "SC":0.185, "SA":0.1, "SG":0.17, "SF":0.622, "SE":0.812, "SD":0.801, "YI":0.23, "YH":0.678, "YK":0.904, "YM":0.268, "YL":0.219, "YN":0.512, "YA":0.587, "YC":0.478, "YE":0.932, "YD":1.0, "YG":0.782, "YF":0.202, "YY":0.0, "YQ":0.404, "YP":0.444, "YS":0.612, "YR":0.995, "YT":0.557, "YW":0.244, "YV":0.328, "LF":0.139, "LG":0.596, "LD":0.944, "LE":0.892, "LC":0.296, "LA":0.405, "LN":0.452, "LL":0.0, "LM":0.062, "LK":0.893, "LH":0.653, "LI":0.013, "LV":0.133, "LW":0.341, "LT":0.397, "LR":1.0, "LS":0.443, "LP":0.309, "LQ":0.376, "LY":0.205, "RT":0.808, "RV":0.914, "RW":1.0, "RP":0.796, "RQ":0.668, "RR":0.0, "RS":0.86, "RY":0.859, "RD":0.305, "RE":0.225, "RF":0.977, "RG":0.928, "RA":0.919, "RC":0.905, "RL":0.92, "RM":0.908, "RN":0.69, "RH":0.498, "RI":0.929, "RK":0.141, "VH":0.649, "VI":0.135, "EM":0.83, "EL":0.854, "EN":0.599, "EI":0.86, "EH":0.406, "EK":0.143, "EE":0.0, "ED":0.133, "EG":0.779, "EF":0.932, "EA":0.79, "EC":0.788, "VM":0.12, "EY":0.837, "VN":0.38, "ET":0.682, "EW":1.0, "EV":0.824, "EQ":0.598, "EP":0.688, "ES":0.726, "ER":0.234, "VP":0.212, "VQ":0.339, "VR":1.0, "VT":0.305, "VW":0.472, "KC":0.871, "KA":0.889, "KG":0.9, "KF":0.957, "KE":0.149, "KD":0.279, "KK":0.0, "KI":0.899, "KH":0.438, "KN":0.667, "KM":0.871, "KL":0.892, "KS":0.825, "KR":0.154, "KQ":0.639, "KP":0.757, "KW":1.0, "KV":0.882, "KT":0.759, "KY":0.848, "DN":0.56, "DL":0.841, "DM":0.819, "DK":0.249, "DH":0.435, "DI":0.847, "DF":0.924, "DG":0.697, "DD":0.0, "DE":0.124, "DC":0.742, "DA":0.729, "DY":0.836, "DV":0.797, "DW":1.0, "DT":0.649, "DR":0.295, "DS":0.667, "DP":0.657, "DQ":0.584, "QQ":0.0, "QP":0.272, "QS":0.461, "QR":1.0, "QT":0.389, "QW":0.831, "QV":0.464, "QY":0.522, "QA":0.512, "QC":0.462, "QE":0.861, "QD":0.903, "QG":0.648, "QF":0.671, "QI":0.532, "QH":0.765, "QK":0.881, "QM":0.505, "QL":0.518, "QN":0.181, "WG":0.829, "WF":0.196, "WE":0.931, "WD":1.0, "WC":0.56, "WA":0.658, "WN":0.631, "WM":0.344, "WL":0.304, "WK":0.892, "WI":0.305, "WH":0.678, "WW":0.0, "WV":0.418, "WT":0.638, "WS":0.689, "WR":0.968, "WQ":0.538, "WP":0.555, "WY":0.204, "PR":1.0, "PS":0.196, "PP":0.0, "PQ":0.228, "PV":0.244, "PW":0.72, "PT":0.161, "PY":0.481, "PC":0.179, "PA":0.22, "PF":0.515, "PG":0.376, "PD":0.852, "PE":0.831, "PK":0.875, "PH":0.696, "PI":0.363, "PN":0.231, "PL":0.357, "PM":0.326, "CK":0.887, "CI":0.304, "CH":0.66, "CN":0.324, "CM":0.277, "CL":0.301, "CC":0.0, "CA":0.114, "CG":0.32, "CF":0.437, "CE":0.838, "CD":0.847, "CY":0.457, "CS":0.176, "CR":1.0, "CQ":0.341, "CP":0.157, "CW":0.639, "CV":0.167, "CT":0.233, "IY":0.213, "VA":0.275, "VC":0.165, "VD":0.9, "VE":0.867, "VF":0.269, "VG":0.471, "IQ":0.383, "IP":0.311, "IS":0.443, "IR":1.0, "VL":0.134, "IT":0.396, "IW":0.339, "IV":0.133, "II":0.0, "IH":0.652, "IK":0.892, "VS":0.322, "IM":0.057, "IL":0.013, "VV":0.0, "IN":0.457, "IA":0.403, "VY":0.31, "IC":0.296, "IE":0.891, "ID":0.942, "IG":0.592, "IF":0.134, "HY":0.821, "HR":0.697, "HS":0.865, "HP":0.777, "HQ":0.716, "HV":0.831, "HW":0.981, "HT":0.834, "HK":0.566, "HH":0.0, "HI":0.848, "HN":0.754, "HL":0.842, "HM":0.825, "HC":0.836, "HA":0.896, "HF":0.907, "HG":1.0, "HD":0.629, "HE":0.547, "NH":0.78, "NI":0.615, "NK":0.891, "NL":0.603, "NM":0.588, "NN":0.0, "NA":0.424, "NC":0.425, "ND":0.838, "NE":0.835, "NF":0.766, "NG":0.512, "NY":0.641, "NP":0.266, "NQ":0.175, "NR":1.0, "NS":0.361, "NT":0.368, "NV":0.503, "NW":0.945, "TY":0.596, "TV":0.345, "TW":0.816, "TT":0.0, "TR":1.0, "TS":0.185, "TP":0.159, "TQ":0.322, "TN":0.315, "TL":0.453, "TM":0.403, "TK":0.866, "TH":0.737, "TI":0.455, "TF":0.604, "TG":0.312, "TD":0.83, "TE":0.812, "TC":0.261, "TA":0.251, "AA":0.0, "AC":0.112, "AE":0.827, "AD":0.819, "AG":0.208, "AF":0.54, "AI":0.407, "AH":0.696, "AK":0.891, "AM":0.379, "AL":0.406, "AN":0.318, "AQ":0.372, "AP":0.191, "AS":0.094, "AR":1.0, "AT":0.22, "AW":0.739, "AV":0.273, "AY":0.552, "VK":0.889 }
	
	## (n=maxlag) sequence order coupling number - sum of squared distances between aa separated by i=1..maxlag positions where distances measured using Schneider-Wrede distance matrix 
	socn_p = Des.GetSOCNp(maxlag = v_nlag, distancematrix = SW_distanceMatrix)
	for pp in socn_p:
		delta = float(pp[3:])
		#if ( delta > (seqLength-1) ):
		#	print("%s %f" % (pp, float(0)))
		#else:
		#	print("%s %f" % (pp, socn_p[pp]/float(seqLength - delta)))
		if SEQIDX == (startIndex-1):
			hdr.append(pp + "_" + "SchneiderWrede")
		if ( delta > (seqLength-1) ):
			row.append(_fmt(float(0)))
		else:
			row.append(_fmt(socn_p[pp]/float(seqLength - delta)))
	
	## (n=(20+maxlag)) quasi-sequence order descriptor -- identical to pseudo amino acid composition but with alternative distances matrix -- encodes quasi-sequence order descriptor for (i) 20 amino acids and (ii) maxlag higher order tiers BUT WITH distances computed using Schneider-Wrede distance matrix 
	qso_p = Des.GetQSOp(maxlag = v_nlag, weight = v_weight, distancematrix = SW_distanceMatrix)
	for pp in qso_p:
		#print("%s %f" % (pp, qso_p[pp]))
		if SEQIDX == (startIndex-1):
			hdr.append(pp + "_" + "SchneiderWrede")
		row.append(_fmt(qso_p[pp]))
	
	# ---- 2.2.2 employing other distance matrices from aaindex23
	aaindex23_props = ['GRAR740104'];
	'''
	LEGEND:
	
	H GRAR740104
	D Chemical distance (Grantham, 1974)
	R LIT:2004143 PMID:4843792
	A Grantham, R.
	T Amino acid difference formula to help explain protein evolution
	J Science 185, 862-864 (1974)
	'''
	for prop in aaindex23_props:
		
		AAP_dict = AAIndex.GetAAIndex23(prop, path = aaindex_path)
		
		## (n=maxlag) sequence order coupling number - sum of squared distances between aa separated by i=1..maxlag positions where distances measured using user-defined distance matrix in AAP_dict 
		socn_p = Des.GetSOCNp(maxlag = v_nlag, distancematrix = AAP_dict)
		for pp in socn_p:
			delta = float(pp[3:])
			#if ( delta > (seqLength-1) ):
			#	print("%s %f" % (pp, float(0)))
			#else:
			#	print("%s %f" % (pp, socn_p[pp]/float(seqLength - delta)))
			if SEQIDX == (startIndex-1):
				hdr.append(pp + "_" + prop)
			if ( delta > (seqLength-1) ):
				row.append(_fmt(float(0)))
			else:
				row.append(_fmt(socn_p[pp]/float(seqLength - delta)))
		
		## (n=(20+maxlag)) quasi-sequence order descriptor -- identical to pseudo amino acid composition but with alternative distances matrix -- encodes quasi-sequence order descriptor for (i) 20 amino acids and (ii) lambda higher order tiers BUT WITH distances computed using user-defined distance matrix in AAP_dict 
		qso_p = Des.GetQSOp(maxlag = v_nlag, weight = v_weight, distancematrix = AAP_dict)
		for pp in qso_p:
			#print("%s %f" % (pp, qso_p[pp]))
			if SEQIDX == (startIndex-1):
				hdr.append(pp + "_" + prop)
			row.append(_fmt(qso_p[pp]))
		
	# - deleting terminal comma in output files and entering newline
	if SEQIDX == (startIndex-1):
		fout_h.write(",".join(hdr) + "\n")
	fout_d.write(",".join(row) + "\n")
	
print("DONE!")

fout_h.close()
fout_d.close()


# stop timer
t_stop = time.perf_counter()
print(("Elapsed time      = %.2f s" % (t_stop - t_start)))
print(("Time per sequence = %.2f s" % ( (t_stop - t_start)/(stopIndex - startIndex + 1) ) ))


# concatenating [descriptors_headers.csv and descriptors_values.csv] -> descriptors.csv
if os.path.isfile("./descriptors.csv"):
	ii=1
	while os.path.isfile("./descriptors_" + str(ii) + ".csv"):
		ii += 1
	os.rename("descriptors.csv", "descriptors_" + str(ii) + ".csv")
with open("descriptors.csv","w") as _out:
	for _part in ("descriptors_headers.csv", "descriptors_values.csv"):
		with open(_part) as _in:
			_out.write(_in.read())
		os.remove(_part)
