# -*- coding: utf-8 -*-
"""
propy, ported to Python 3.

Vendored from propy-1.0 (Cao et al., Bioinformatics 29:960, 2013), mechanically
ported with 2to3 plus manual replacement of py2 `string` module calls.

The two CTD group-definition errors documented at the top of the project
README are corrected in CTD.py (see the #ERROR# comment lines there):
  _NormalizedVDWV group 1 includes C   (typo in Li et al. PROFEAT Table 2)
  _Polarity groups 2 and 3             (mis-transcribed from _Polarizability)
"""
