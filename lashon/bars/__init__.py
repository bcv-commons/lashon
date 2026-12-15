"""The bar library: each recurring bar of a plan as one tested function.

A plan names its bars from here, with their settings, before anything is counted. The functions judge recorded numbers;
they read no text, no reference and no key.
"""
from lashon.bars.bars import (ALPHA, FLOOR, a2_component, above_null, above_zero, adoption_a1, benjamini_hochberg,  # noqa: F401
                              binomial_tail, enough, holm, non_inferior, paired_bootstrap, reach_floor, share_above, stable, two_way,
                              wilson)
