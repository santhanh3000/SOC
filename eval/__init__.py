"""OwlSOC quality evaluation: a labelled dataset, an eval harness, and the resulting report.

The unit test suite proves the MECHANICS (RLS isolates, gate gates, etc.). This package proves
JUDGEMENT — does OwlSOC correctly catch true positives, leave the obviously-benign alone, and
honestly express uncertainty on the ambiguous middle? Every claim here is backed by labelled
ground truth.
"""
