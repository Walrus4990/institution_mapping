"""token_set_ratio (same definition as rapidfuzz/fuzzywuzzy) built on the standard library"""
import re
from difflib import SequenceMatcher

def toks(s):
    return set(re.sub(r"[^0-9a-z]+", " ", s.lower()).split())

def _r(a, b):
    if not a and not b:
        return 100.0
    return 200.0 * SequenceMatcher(None, a, b).ratio() / 2 * 1.0

def token_set_ratio(a, b):
    ta, tb = toks(a), toks(b)
    if not ta or not tb:
        return 0.0
    inter = " ".join(sorted(ta & tb))
    da = " ".join(sorted(ta - tb))
    db = " ".join(sorted(tb - ta))
    s1 = inter
    s2 = (inter + " " + da).strip()
    s3 = (inter + " " + db).strip()
    return max(_r(s1, s2) if s1 else 0, _r(s1, s3) if s1 else 0, _r(s2, s3))

def token_sort_ratio(a, b):
    return _r(" ".join(sorted(toks(a))), " ".join(sorted(toks(b))))

def score(a, b):
    """average of token-set and token-sort: rewards same words, penalises a short generic name inside a long one"""
    return (token_set_ratio(a, b) + token_sort_ratio(a, b)) / 2
