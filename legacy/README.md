# legacy/

The parts of the original pipeline that are **not ported** and that
`tools/run.py` does not touch. Nothing here was modified by the restructure; it
moved as-is, and the paths inside these scripts still point at the old
pre-migration layout (`../2_descriptors/aaindex`, `../6a_linearSVC/...`).

| directory | what it does | state |
|---|---|---|
| `101_exhaustive/` | every n-point mutation of known AMPs within a length range | Python 2 |
| `102_MC/` | Monte Carlo search of sequence space, biased on distance from margin | Python 2 |
| `1001_pareto/` | AMP homology + fractional helicity, Pareto frontier of candidates | MATLAB + PSIPRED/proteus |
| `10001_dtm_Phit_homol_fracHel/` | the same three quantities for a handful of sequences | bash driver |
| `troubleshoot.sh` | drove stages 4-6a under the Python 2 `AMPenv` | superseded |

These are the **downstream** half of the paper: take a trained classifier and go
looking for new peptides with it. The feature-selection work in this repository
is the upstream half, which is why they are parked rather than ported.

To run one you would need to: port it to Python 3 (or keep a Python 2
environment), fix its relative paths for the current layout, extract
`pipeline/propy-1.0.tar.gz` and apply the two CTD patches from
`docs/ORIGINAL_WORKFLOW.md`, and copy `pipeline/aaindex/` into the run
directory the way the old READMEs did.

The large generated outputs (sequence libraries, homology tables, PSIPRED
output, Pareto dumps — ~818 MB) are not tracked; the MATLAB sources, `.sge` job
scripts and small result files are.
