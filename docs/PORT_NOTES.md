# Python 3 port notes

How the original Python 2 pipeline was moved to Python 3, and the evidence that
it still gives the published answer. Paths here are the CURRENT ones:
`pipeline/` for code, `reference/published/` for the committed Python 2
artefacts the port is checked against.

Validate with:

    tools/validate_port.py       # stage 2, the descriptor generators (seconds)
    tools/validate_pipeline.py   # stages 3-6a (minutes)

Stages 2 through 7 are ported to Python 3; no Python 2 and no system-wide propy
install is needed. The sequence generators in 101_exhaustive and 102_MC, and the
MATLAB in 1001_pareto, are not yet ported.

  conda env create -f environment.yml
  conda activate amps-py3

  cd 2_descriptors && python validate_port.py --n 20   # descriptors (seconds)
  cd .. && python validate_pipeline.py                 # stages 3-6a (minutes)

Both scripts regenerate output with the current code and compare it against the
artefacts committed from the original Python 2 run. All checks pass.

# -- Stage 2 (descriptor generation)

What the port consists of:

- 2_descriptors/propy3/  -- propy-1.0 vendored and ported to Python 3 (2to3 plus
  manual replacement of py2 `string` module calls). The two CTD group errors
  described under "PRE-REQ: propy" below are ALREADY APPLIED here, so the manual
  patching step is only needed if you install propy yourself for the py2 stages.
  Import works straight from the repo; `pip install -e 2_descriptors/propy3` is
  optional.

- propy3/propy/_py2compat.py -- Python 2 rounding semantics. propy rounds every
  descriptor, and py2 broke ties away from zero where py3 breaks them to even
  (round(15.625, 2) is 15.63 in py2, 15.62 in py3). Composition descriptors are
  ratios of small integers x 100, so exact midpoints are common: without this
  shim ~0.09% of descriptor values shift by one unit in the last decimal.

- descripGen{,_12,_14,_15}.py -- ported in place (the py2 originals are in git
  history). time.clock -> time.perf_counter; the text-mode seek/truncate
  trailing-comma trick replaced with buffered rows (py3 forbids nonzero
  end-relative seeks on text files); os.system("mv"/"cat"/"rm") replaced with
  pure python; and a `_fmt()` helper reproduces py2's 12-significant-digit
  str(float) so the generated CSVs stay comparable with the committed ones.

- descripGen_14.py additionally had a pre-existing py2 syntax error (`else` with
  no colon, line 137) and had therefore never run. Fixed.

Verification (validate_port.py):

  descripGen.py     286 AMPs  + 286 decoys x 1588 descriptors = 908,908 fields
                    -> 0 numeric differences vs descriptors_AMP/decoy.csv
  descripGen_12.py  286 AMPs x 12 descriptors
                    -> byte-for-byte identical to 7_predict/AMPs/descriptors.csv

One behavioural difference: the COLUMN ORDER of the 1588-descriptor table is not
the same as in the committed CSVs, because py3 dicts preserve insertion order
where py2 used hash order. The descriptor NAMES and VALUES are unchanged, and
applyFilter.py / predictSVC.py both look descriptors up by name, so this is
immaterial -- but if you regenerate one of descriptors_AMP.csv /
descriptors_decoy.csv you must regenerate the other too, since subsetSplit.py
requires its two inputs to have identical headers.

Argument signatures differ between the variants (unchanged by the port):

  python descripGen.py    <aaindexDir> <seqFile> <start> <stop>
  python descripGen_15.py <aaindexDir> <seqFile> <start> <stop>
  python descripGen_12.py <aaindexDir> <seqFile> <outputFolder> <start> <stop>
  python descripGen_14.py <aaindexDir> <seqFile> <outputFolder> <start> <stop>

Note that the 7_predict, 101_exhaustive and 102_MC sections below call
descripGen_12.py with the 4-argument form, which it does not accept.

The 12 descriptors of the published model, as emitted by descripGen_12.py:

  netCharge, FC, LW, DP, NK, AE, pcMK, _SolventAccessibilityD1025,
  tau2_GRAR740104, tau4_GRAR740104, QSO50_GRAR740104, QSO29_GRAR740104

# -- Stages 3-7

Verification against the committed py2 artefacts (validate_pipeline.py):

  3_split        data_ALL.csv / data_TRAIN.csv / data_TEST.csv  byte-identical
  4_filter_L1SVC intersect_noflip               12 descriptors, same names/order
                 union_noflip_dummythresh       12 descriptors, same names/order
                 filterOnly                     1329 descriptors, same names/order
  5_filterApply  data_TEST_appliedFILTERandZ    max |delta| 5e-12
  6a_linearSVC   C_opt                          1.267285e-02 (py2: 1.2672853e-02)
                 training_weights.csv           agree to 12 significant digits
                 sorted_test_instances.csv      0/86 class disagreements,
                                                distToMargin max |delta| 1e-11
                 threshold_metrics.csv          accuracy 0.941860, MCC 0.885880
                 AUROC                          0.981
  7_predict      descriptors_PREDICTIONS.csv    0/286 class disagreements

Two outputs do not reproduce exactly, neither of them a port defect:

- P(-1) / P(+1) in sorted_test_instances.csv differ by up to 1e-2.
  SVC(probability=True) fits Platt scaling with libsvm's own internal 5-fold
  cross-validation, whose fold assignment is not reproducible across the libsvm
  revisions bundled with scikit-learn 0.19 and 1.x. The decision function is
  unaffected (1e-11), so every predicted class and every threshold metric
  matches.

- union_noflip selects 367 descriptors where the py2 run selected 372. That
  variant keeps anything selected in at least 1 of 15 CV folds, so it tracks the
  exact liblinear L1 solution at large C, which differs slightly between
  liblinear versions (visible in CValGridSearch.csv from C ~ 0.05 upwards:
  nnz_mean 91.0 vs 90.87). intersect_noflip -- the published model -- requires
  selection in ALL 15 folds and is stable: the same 12 descriptors.

Changes required beyond 2to3:

- subsetSplit.py: py2 random.shuffle() semantics (py2shuffle). Python 3's
  shuffle() draws indices with _randbelow() instead of int(random()*(i+1)),
  consuming the Mersenne Twister stream differently, so the same seed gave a
  DIFFERENT train/test partition. Restoring py2's index arithmetic reproduces
  the published split byte-for-byte. The generator itself is identical across
  py2/py3 for an integer seed.

- All stages: open_w() / _ByteTextFile. The scripts build CSV rows as "field,"
  and then drop the final comma with seek(-1, os.SEEK_END) + truncate(), which
  py3 forbids on text files. Opening in binary mode restores py2's byte-stream
  behaviour, so the ~40 call sites are untouched.

- scikit-learn >= 0.18 API: sklearn.externals.joblib -> joblib,
  sklearn.cross_validation / sklearn.grid_search -> sklearn.model_selection,
  clf.grid_scores_ -> clf.cv_results_, max_iter coerced to int.
  StratifiedShuffleSplit now takes n_splits and needs .split(X, y); the splits
  are materialised once into a list so the `for idx_train, idx_validate in
  crossVal` loops are unchanged. The folds are IDENTICAL to the old
  cross_validation implementation for the same random_state -- stage 4's CV
  accuracies match the py2 run to 15 significant digits.

- scipy: optimize.minimize passes x as a 1-element ndarray where it used to
  pass a float, so objFun() and C_opt coerce with float(np.ravel(x)[0]).

- numpy 2: np.trapz -> np.trapezoid (aliased); float() no longer accepts a
  size-1 1-D array (filter_L1SVC.py:745).

- linearSVC.py: nPoints/2 was py2 floor division and is used as a linspace
  sample count, so it becomes nPoints//2. This is the one place in stages 3-7
  where integer division mattered; every other division in these scripts
  already had an explicit float() around it.

- predictSVC.py: load_svc(). The committed svc.pkl was written by
  scikit-learn 0.19 via sklearn.externals.joblib and references modules that no
  longer exist (sklearn.svm.classes), with fitted attributes since renamed
  (n_support_ -> _n_support, probA_/probB_ -> _probA/_probB). load_svc()
  aliases the old module paths and maps the attributes, then validates: the
  reconstructed classifier reproduces the committed distances-from-margin to
  5e-12 and disagrees on none of the 286 predicted classes. A classifier
  trained by the ported linearSVC.py loads through the same call with no
  aliasing.

Note that numeric text output from stages 3-7 now carries full double precision
(Python 3's repr) rather than py2's 12 significant digits, so these files are
numerically equal to the committed ones but not byte-identical. The descriptor
generators in stage 2 deliberately keep the py2 formatting (see _fmt above).


