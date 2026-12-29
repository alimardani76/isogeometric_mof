"""Check Table S21, Figure S4B and the two types of direction agreement.
Optionally pass all_topology_lists.csv to reconstruct the restricted population.
"""
from pathlib import Path
import hashlib
import argparse
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FAM = "dependence_family_id"
VAL = ["absolute_log_difference", "standardized_absolute_difference"]
KEY = ["intervention", "pair_lo", "pair_hi"]
FLAG = "both_endpoints_source_crystalnet_agree"
SHA = "45da21661379feb1845da2aef9590538e3f625138c2c75a0d1ea5dd88860dd68"


def load(name):
    return pd.read_csv(ROOT / "topology" / (name + ".csv"))


def membership(path, keys):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Topology input differs from original manifest")
    raw = pd.read_csv(path, usecols=["Name", "filename", "Crystalnet"], low_memory=False)
    raw.index = (raw.Name.astype("string").str.strip()
                 .str.replace(r"(?i)\.cif$", "", regex=True)
                 .str.replace("(?i)_repeat$", "", regex=True)
                 .str.replace("(?i)_sqe$", "", regex=True))
    assert raw.index.is_unique
    z = raw[["filename", "Crystalnet"]].apply(
        lambda s: s.astype("string").str.strip().str.lower())
    valid = (z.filename.eq(z.Crystalnet) & ~z.filename.isin(["", "nan"]) &
             z.filename.notna())
    cols = []
    for c in KEY[1:]:
        assert keys[c].isin(raw.index).all()
        cols.append(keys[c].map(z.filename.where(valid)))
    return keys.assign(**{FLAG: cols[0].eq(cols[1]).fillna(False)})


def verify_medians(x, sample, group, table):
    """Reaggregate from complete pair–states with original family IDs."""
    ids = [group, "target", "T/K"]
    if group == "transition":
        x = x[x.intervention == "metal_substitution"]
        assert x[FAM].nunique() == (453 if sample == "full" else 408)
        counts = load("metal_support_35").set_index(group)
        by = x.drop_duplicates(KEY).groupby(group)
        for key, series in [("families", by[FAM].nunique()), ("pairs", by.size())]:
            assert np.array_equal(series.reindex(counts.index, fill_value=0),
                                  counts[key+"_"+sample.replace("agreement", "restricted")])
    units = x.groupby(ids + ["p/bar", FAM])[VAL].median()
    g = units.groupby(level=[0, 1, 2, 3])
    med = g.median().assign(groups=g.size()).reset_index().sort_values(ids + ["p/bar"])
    targets = table.set_index(ids)
    assert targets.index.is_unique
    assert med.groupby(ids).size().eq(2).all()
    for pressure, fn in [("low", "first"), ("high", "last")]:
        seen = getattr(med.groupby(ids), fn)().loc[targets.index]
        for field in VAL+["groups","p/bar"]:
            column = "_".join([field, pressure, sample if field != "p/bar" else "full"])
            np.testing.assert_allclose(seen[field], targets[column], rtol=1e-10, atol=1e-12)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topology", nargs="?", type=Path)
    opt = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O")
    raw = pd.read_parquet(ROOT / "inputs/pairs.parquet")
    pairs = raw[KEY].drop_duplicates()
    assert len(pairs) == 13072
    x = raw[raw.outcome_complete]
    assert len(x) == 235288
    if opt.topology:
        keys = membership(opt.topology, pairs)
        restricted = x.merge(keys[keys[FLAG]][KEY], on=KEY, validate="m:1")
        assert sorted(restricted.drop_duplicates(KEY).groupby("intervention").size()) == [5,532,9696]
    support = load("metal_support_35")
    five = load("five_transitions")
    assert len(support) == support.transition.nunique() == 35
    for sample, total, eligible in [("full",674,9), ("restricted",532,5)]:
        assert support["pairs_"+sample].sum() == total
        test = support["families_"+sample] >= 5
        assert test.sum() == eligible and (support["eligible_"+sample] == test).all()
    pd.testing.assert_frame_equal(
        support[support.eligible_restricted].iloc[:,:5].reset_index(drop=True), five.iloc[:,:5])
    summary = load("summary")
    pd.testing.assert_frame_equal(summary, pd.read_csv(
        ROOT / "inputs/topology_summary.csv"))
    for j,(name,group,n) in enumerate([("metal_45","transition",45), ("class_27","intervention",27)]):
        t = load(name)
        assert len(t) == n and t.groupby(group).size().eq(9).all()
        verify_medians(x, "full", group, t)
        if opt.topology:
            verify_medians(restricted, "agreement", group, t)
        for sample in ["full","agreement"]:
            signs = []
            for v in VAL:
                delta = t[v+"_high_"+sample] - t[v+"_low_"+sample]
                np.testing.assert_allclose(delta,t["change_in_"+v+"_"+sample],atol=1e-12)
                signs.append(np.sign(delta))
            same = signs[0] == signs[1]
            assert (same == t["scales_same_direction_"+sample]).all()
            if j == 0:
                assert same.sum() == 24
        assert len(t) == summary.loc[j,"comparisons"]
        for v,label in zip(VAL,["log","standardized"]):
            s = "change_in_"+v+"_"
            same = np.sign(t[s+"full"]) == np.sign(t[s+"agreement"])
            k = "same_"+label+"_pressure_direction"
            assert (same == t[k]).all() and same.sum() == summary.loc[j,k]
            if j == 0:
                assert (five.series == 9).all()
                assert np.array_equal(same.groupby(t.transition).sum().loc[five.transition],
                                      five[label+"_agree"])
                unchanged = five[five.pairs_full == five.pairs_restricted].transition
                const = t[t.transition.isin(unchanged)]
                assert len(const) == 18 and np.allclose(const[s+"full"],const[s+"agreement"])
        print("PASS",name,"pressure signs, medians and denominators",
              "(both populations)" if opt.topology else "(full population, archived restricted results)")
    print("PASS 35 substitutions, 9 and 5 eligible, 45 comparisons, 24 cross-scale matches")


if __name__ == "__main__":
    main()
