"""Shared helpers for the institution-mapping scripts (one copy instead of one per script).
Every function here reproduces the behaviour the scripts had before; where copies used to differ,
the variant is chosen by an explicit argument and the difference is noted."""
import html, re, unicodedata
import pandas as pd

# ---------------- personal data (rulebook step 0) ----------------

def personal_data(s, pd_settings):
    """Kind of personal data the WHOLE answer is ('email', 'number', 'document'), or '' (rulebook step 0).
    pd_settings = settings.json['personal_data']. An e-mail address anywhere in the answer counts."""
    s = "" if s is None else str(s).strip()
    if re.search(pd_settings["email_anywhere"], s):
        return "email"
    if re.fullmatch(pd_settings["number_whole"], s) and len(re.sub(r"\D", "", s)) >= pd_settings["number_min_digits"]:
        return "number"
    if re.fullmatch(pd_settings["document_whole"], s):
        return "document"
    return ""


ROR_ID_RE = re.compile(r"0[a-z0-9]{6}[0-9]{2}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2}(:\d{2})?)?")


def personal_data_in_table(df, pd_settings, where=""):
    """Rulebook step 8.8: every text cell of an output table is checked with the step 0 patterns. ROR IDs, LOCAL
    IDs, dates and number columns are not text and are skipped. Returns a list of 'where:row:column' hits."""
    hits = []
    for col in df.columns:
        for i, v in df[col].items():
            if not isinstance(v, str) or v == "":
                continue
            for part in [v] + v.split(" | "):
                part = part.strip()
                if ROR_ID_RE.fullmatch(part) or DATE_RE.fullmatch(part) or part.startswith("LOCAL-"):
                    continue
                if personal_data(part, pd_settings):
                    hits.append(f"{where}:{i}:{col}")
                    break
    return hits


# ---------------- text normalisation ----------------

def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def clean(s):
    """Step 1 cleaning (rulebook step 1): HTML decoded, & -> and, spaces collapsed, trailing dots/commas dropped,
    lower case, accents removed. Punctuation inside the text is kept."""
    if s is None or (isinstance(s, float) and s != s):
        return ""
    s = html.unescape(str(s)).replace("&", " and ")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"[.,\s]+$", "", s).lower()
    return strip_accents(s)


PIPELINE_PUNCT = re.compile(r"""[.,;:'"!?()\[\]{}/\\\-_@#$%^&*+=<>|~`]""")


def pipeline_key(s):
    """The pipeline's lookup key (notes_to_institution_mapping.md, 23 Oct 2026; rulebook 3.6): lower case, accents
    removed, the listed punctuation removed (not replaced by a space), spaces trimmed and runs of spaces cut to one.
    "St. Xavier's College" -> "st xaviers college". Kept exactly as the pipeline writes it, so that the mapping groups
    answers the way the pipeline looks them up."""
    if s is None or (isinstance(s, float) and s != s):
        return ""
    s = strip_accents(str(s).lower())
    return re.sub(r"\s+", " ", PIPELINE_PUNCT.sub("", s)).strip()


def same_answer_groups(m):
    """Rulebook 3.6: rows that are the same answer, as a group number per row. Two rows of the same learner country are
    the same answer IF their cleaned text (step 1) is the same OR their pipeline key is the same; groups are closed
    under both (a chain of such pairs is one group)."""
    parent = list(range(len(m)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for keyf in (clean, pipeline_key):
        first = {}
        for i, (raw, cc) in enumerate(zip(m.raw_institution, m.country)):
            k = (keyf(raw), cc)
            if k in first:
                a, b = find(first[k]), find(i)
                if a != b:
                    parent[b] = a
            else:
                first[k] = i
    return pd.Series([find(i) for i in range(len(m))], index=m.index)


def words(s, scripts=""):
    """Punctuation-insensitive word string of an already cleaned text. `scripts` adds character ranges that
    count as letters (step 4 keeps Arabic and Cyrillic)."""
    return re.sub(r"\s+", " ", re.sub(rf"[^0-9a-z{scripts}]+", " ", s)).strip()


ARABIC_CYRILLIC = "؀-ۿЀ-ӿ"


def key(s):
    """Matching key of steps 7, 8 and the deep dive: lower case, punctuation-insensitive, leading 'the' dropped."""
    k = words(str(s).lower())
    return k[4:] if k.startswith("the ") else k


def fold(s, drop=r"['’`.]"):
    """Raw text -> lower case, HTML decoded, & -> and, accents removed, the characters in `drop` deleted
    (not replaced by a space), then punctuation-insensitive. Steps 14, 16, 17, 22 delete apostrophes and dots;
    step 11 deletes apostrophes only (drop=r"['’`]"), so 'U.K.' is 'u k' there and 'uk' elsewhere."""
    s = strip_accents(html.unescape(str(s)).replace("&", " and ").lower())
    s = re.sub(drop, "", s)
    return re.sub(r"[^0-9a-z]+", " ", s).strip()


# ---------------- ROR ----------------

class Ror:
    """ror_orgs.csv / ror_names.csv with the lookups every step needs."""

    def __init__(self, ror_dir):
        self.orgs = pd.read_csv(f"{ror_dir}/ror_orgs.csv", dtype=str, keep_default_na=False).set_index("ror_id")
        self._names = None
        self.ror_dir = ror_dir
        self.active = set(self.orgs.index[self.orgs.status == "active"])

    @property
    def names(self):
        if self._names is None:
            self._names = pd.read_csv(f"{self.ror_dir}/ror_names.csv", dtype=str, keep_default_na=False)
        return self._names

    def resolve(self, rid):
        """Rulebook step 2: an active record is itself; an inactive one with exactly one ACTIVE successor -> that successor."""
        if rid in self.active:
            return rid
        if rid not in self.orgs.index:
            return None
        succ = [s for s in self.orgs.at[rid, "successor_ids"].split(";") if s in self.active]
        return succ[0] if len(succ) == 1 else None

    def types(self, rid):
        return [t for t in self.orgs.at[rid, "types"].split(";") if t]

    def name(self, rid):
        return self.orgs.at[rid, "display_name"]

    def cc(self, rid):
        return self.orgs.at[rid, "country_code"]


# ROR record type -> org_type. The scripts use the FIRST type listed on the record that maps (rulebook 3.3 point 2,
# reworded to match on 19 Oct 2026, see logs/wrong_mappings_log.csv).
ROR_TYPE = {"education": "EDUCATION", "healthcare": "HOSPITAL", "government": "GOVERNMENT",
            "facility": "RESEARCH", "nonprofit": "COMPANY_OR_NGO", "company": "COMPANY_OR_NGO"}


def org_type_from_ror(types, default=""):
    return next((ROR_TYPE[t] for t in types if t in ROR_TYPE), default)


def shortest(names):
    """The shortest of a set of names; ties broken alphabetically (was: random set order)."""
    return sorted(set(names), key=lambda x: (len(x), x))[0]


# ---------------- LOCAL ID register ----------------

class Register:
    """The permanent LOCAL ID register (local_ids.csv; rulebook 7.5).
    Columns: local_id, name, name_key, other_names (former names, " | "), country, status (active|retired), replaced_by,
    reason, source.
    One lookup key for every step (common.key of the name). IDs are never renumbered or reused: a new ID is the
    highest number ever issued + 1. Retired IDs keep their name, so a re-run that meets the same name again finds
    the same (retired) ID and moves its rows exactly as before; an active ID with the same name is preferred."""
    COLS = ["local_id", "name", "name_key", "other_names", "country", "status", "replaced_by", "reason", "source"]

    def __init__(self, path):
        self.path = path
        self.df = pd.read_csv(path, keep_default_na=False, dtype=str)[self.COLS]
        self.new = []                      # IDs issued during this step

    def find(self, name, cc="", any_country=False):
        """ID for this name. any_country=False: same country only (rulebook 7.2); True: any country, used by the
        steps that applied rule 7.3 (one LOCAL ID for a network active in several countries). An empty cc means the
        organisation's country is not known: the name is then matched in any country."""
        k = key(name)
        alias = self.df.other_names.map(lambda o: k in {key(x) for x in o.split(" | ") if x})
        d = self.df[(self.df.name_key == k) | alias]                     # current or former name
        if not any_country and cc:      # an unknown country (empty) cannot be compared: match the name in any country
            d = d[d.country == cc]
        if d.empty:
            return None
        act = d[d.status == "active"]
        return (act if len(act) else d).local_id.iloc[0]

    def issue(self, name, cc, source="", any_country=False):
        lid = self.find(name, cc, any_country)
        if lid:
            return lid
        lid = f"LOCAL-{max(int(x[6:]) for x in self.df.local_id) + 1:04d}"
        self.df.loc[len(self.df)] = [lid, name, key(name), "", cc, "active", "", "", source]
        self.new.append(dict(local_id=lid, name=name, country=cc, source=source))
        return lid

    def retire(self, lid, replaced_by, reason):
        i = self.df.index[self.df.local_id == lid]
        assert len(i) == 1, lid
        self.df.loc[i, ["status", "replaced_by", "reason"]] = ["retired", replaced_by, reason]

    def rename(self, lid, name):
        i = self.df.index[self.df.local_id == lid]
        old = self.df.at[i[0], "name"]
        if key(old) != key(name):   # the former name stays findable
            others = [x for x in self.df.at[i[0], "other_names"].split(" | ") if x and key(x) != key(name)]
            self.df.loc[i, "other_names"] = " | ".join(sorted(set(others) | {old}, key=key))
        self.df.loc[i, ["name", "name_key"]] = [name, key(name)]

    def save(self, new_ids_csv=None):
        self.df.sort_values("local_id").to_csv(self.path, index=False)
        if new_ids_csv:   # IDs issued by this step (always with a header, also when empty)
            pd.DataFrame(self.new, columns=["local_id", "name", "country", "source"]).to_csv(new_ids_csv, index=False)


# ---------------- decisions ledger ----------------

import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__))
_LEDGER = {}


def ledger(batch, path=None, required=True):
    """Rows of one batch of ledger.csv (every recorded decision: web searches, reviewer, client and human-review
    decisions), in ledger order. Each row carries its rationale (rationale_type, rationale)."""
    path = path or _os.path.join(HERE, "ledger.csv")
    if path not in _LEDGER:
        _LEDGER[path] = pd.read_csv(path, keep_default_na=False, dtype=str)
    d = _LEDGER[path]
    out = d[d.batch == batch].reset_index(drop=True)
    assert len(out) or not required, f"no ledger rows for batch {batch}"
    return out


def overrides(include_withdrawn=True):
    """Reviewer decisions the rules do not reproduce, as the old settings dict {'clean|country': ror_id or ''}."""
    d = ledger("overrides_14oct")
    if not include_withdrawn:
        d = d[d.extra == ""]
    return {f"{r.clean}|{r.country}": ("" if r.target == "UNC" else r.target) for r in d.itertuples(index=False)}


def present(d, m, where=""):
    """Ledger rows whose answer (user-entered name + country) is in this input. A decision recorded for an answer that
    is no longer in the input is not needed: it is skipped and counted, instead of stopping the run (v24; before, the
    run stopped when one earlier answer was missing from a new export)."""
    keys = set(zip(m.raw_institution, m.country))
    ok = [(a, b) in keys for a, b in zip(d.raw_institution, d.country)]
    if len(d) - sum(ok):
        print(f"{where}: {len(d) - sum(ok)} recorded decision(s) skipped: answer not in this input")
    return d[ok].reset_index(drop=True)


def row_of(m, raw, cc):
    """Index of the mapping row for (user-entered name, country) - the key of every ledger decision (was: row number)."""
    idx = m.index[(m.raw_institution == raw) & (m.country == cc)]
    assert len(idx) == 1, (raw, cc, len(idx))
    return idx[0]


# ---------------- lookups on the mapping ----------------

def coded_lookups(m):
    """For IDs already coded (status final): the shortest coded name and the most frequent org_type.
    (Was computed the same way in 7 scripts.)"""
    coded = m[(m.status == "final") & (m.institution_id != "")]
    canon = coded.groupby("institution_id").canonical_name.agg(lambda s: shortest(s)).to_dict()
    typ = coded.groupby("institution_id").org_type.agg(lambda s: s.value_counts().index[0]).to_dict()
    return canon, typ


def add_place_suffix(m, o):
    """Rulebook 8.1 as applied during the 16 Oct passes: a coded name shared by two or more IDs gets
    "(City, Country)" when all of them are in one country, else "(Country)"; names that already end in a
    bracket are left alone. (Was written out identically in steps 18 and 20.)"""
    ids = m[m.institution_id != ""].copy()
    ids["base"] = ids.canonical_name.str.replace(r" \([^()]*\)$", "", regex=True)
    for base, g in ids.groupby("base"):
        rids = [x for x in g.institution_id.unique() if x in o.index]
        if g.institution_id.nunique() < 2 or not rids:
            continue
        ccs = {o.at[x, "country_code"] for x in rids} | set(g[~g.institution_id.isin(rids)].country)
        for x in rids:
            sfx = f"{o.at[x, 'city']}, {o.at[x, 'country']}" if len(ccs) == 1 else o.at[x, "country"]
            rows = g[(g.institution_id == x) & (g.canonical_name == g.base)].index   # only names without a suffix yet
            m.loc[rows, "canonical_name"] = f"{base} ({sfx})"
    return m


# ---------------- org_type from a confirmed name (rulebook 3.3 step 3; was in step 28) ----------------

def type_from_name(name):
    """Type for an untyped entry confirmed by search, from its confirmed name."""
    n = name.lower()
    if re.search(r"\b(university|universit[eé]|universidad|college|polytechnic|institute of technology|school|academy|lyc[eé]e|liceo|pesantren)\b", n): return "EDUCATION"
    if re.search(r"\b(hospital|h[oô]pital|rumah sakit|clinic|medical cent(er|re)|eye cent(er|re)|treatment cent(er|re)|ear care|fistula)\b", n): return "HOSPITAL"
    if re.search(r"\b(ministry|minist[eè]re|department|government|commission|authority|agency|board|badan|direction|judicial|coordinating mechanism)\b", n): return "GOVERNMENT"
    if re.search(r"\b(research|recherche|investigaci[oó]n)\b", n): return "RESEARCH"
    return "COMPANY_OR_NGO"


# ---------------- specific names (rulebook 5.2; client 16 Oct 2026) ----------------
# A name is specific only if it has a proper-name word (a place, a person, a coined name). Lists from step 22.
SPECIFIC_GENERIC = set("""university universities college institute institution school academy faculty hospital clinic medical medicine
research center health clinical organization organisation national state international city observatory management
child children adolescent mental agriculture agricultural science sciences technology applied of and for in at de la
general community public private central federal regional district specialist teaching training studies development
government governmental graduate postgraduate degree""".split())
SPECIFIC_DESCRIPTIVE = set("""north south east west northern southern eastern western northeast northwest southeast southwest
central european europe africa african asian asia american america arab arabian international global world open modern
new royal metropolitan christian catholic islamic adventist methodist baptist evangelical evangel presbyterian lutheran
anglican technical polytechnic business management technology tourism economics law arts languages language normal
multimedia unity victoria women womens people peoples peace hope grace faith mercy liberal free united first""".split())
NGO_GENERIC = set("""association associations foundation society network initiative initiatives organization organisation group trust
consultants consulting consultancy services service company corporation centre center project programme program fund council
alliance partnership partners agency institute""".split())


def specific(k, ngo=False):
    """Step 22's test on a normalised text: True IF a word is not generic or descriptive. ngo=True also treats the
    generic words of NGO and company names as generic (v24, rule 5.2 for the NGO/company exception)."""
    words = [w for w in k.split() if w not in ("of", "and", "for", "in", "at", "the", "de", "la")]
    return bool(set(words) - SPECIFIC_GENERIC - SPECIFIC_DESCRIPTIVE - (NGO_GENERIC if ngo else set()))
