"""Verify the revised files and check numerical statements against archived data."""
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

import csv

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "analysis"
RESULTS = DATA / "results"
GAS = "methane_purification_CO2"


def check_files():
    for folder in (ROOT,):
        for record in (folder / "SHA256SUMS").read_text().splitlines():
            expected, path = record.split("  ", 1)
            assert sha256((folder / path).read_bytes()).hexdigest() == expected, path
    assert len(list((ROOT / "figures").glob("*.pdf"))) == 14
    for name in ("matching_sensitivity.csv", "final_pair_statistics_publication.csv"):
        source = RESULTS if name.startswith("matching") else DATA / "inputs"
        assert (source / name).read_bytes() == (ROOT / "artwork/data" / name).read_bytes()
    ids = pd.read_csv(DATA / "inputs/cif_sources.csv")
    lookup = dict(zip(ids.panel + "_" + ids.endpoint, ids.framework_id))
    views = set()
    with (ROOT / "artwork/structures/image_map.csv").open(encoding="utf-8") as file:
        images = list(csv.DictReader(file))
    assert len(images) == 24
    for row in images:
        image = ROOT / "artwork/structures" / row["image"]
        assert sha256(image.read_bytes()).hexdigest() == row["sha256"]
        assert lookup[row["position"]] == row["ARC_MOF"]
        views.add((row["position"], row["view"]))
    assert views == {(p, v) for p in lookup for v in ("whole", "inset")}
    print("PASS manifests, 14 graphics, linked data and 24 original views")


def check_pressure():
    pressure = pd.read_csv(RESULTS / "metal_pressure.csv")
    direction = pd.read_csv(RESULTS / "metal_direction.csv")
    assert len(direction) == 162 and len(pressure) == 99
    p = pressure[(pressure.target == GAS) & (pressure.topology_set == "all")]
    p = p.set_index("transition")
    d = direction[direction.target == GAS]
    assert len(p) == 9 and len(d) == 18
    table = {}
    for key, row in p[p.families >= 50].iterrows():
        endpoints = d[d.transition == key].sort_values("p/bar")
        np.testing.assert_allclose(endpoints["p/bar"], [0.1, 1])
        np.testing.assert_allclose(endpoints.ratio, [row.ratio_low_p, row.ratio_high_p])
        assert all(endpoints.families == row.families) and all(endpoints.pairs == row.pairs)
        name = endpoints.numerator.iloc[0] + "/" + endpoints.denominator.iloc[0]
        table[name] = np.round([row.paired_ratio_of_ratios, row.low, row.high], 3).tolist()
    assert table == {"Zn/Cu": [1.091, 1.048, 1.135], "Zn/Fe": [0.948, 0.912, 0.995],
                     "Cu/Co": [0.985, 0.953, 1.008], "Fe/Co": [1.032, 0.982, 1.057],
                     "Fe/Cu": [1.011, 0.959, 1.067]}
    tiers = pd.read_csv(RESULTS / "Zn_Cu_tier_direction.csv")
    full = tiers[(tiers.tier == "primary") & (tiers.topology_set == "all")].sort_values("p/bar")
    assert full.families_favor_Zn.tolist() == [111, 118]
    assert full.pairs_guaranteed_favor_Zn_volumetric.tolist() == [119, 128]
    assert not len(tiers[(tiers.tier == "very_tight") & (tiers.topology_set == "nbo")])
    print("PASS Table 2 paired pressure factors, family counts and Zn/Cu support")


def check_bases():
    bases = pd.read_csv(RESULTS / "figure5_bases.csv")
    changed = bases[(bases.grav_ratio - 1) * (bases.vol_ratio - 1) < 0]
    assert len(bases) == 108 and len(changed) == 4 and set(changed.panel) == {"C"}
    bounds = pd.read_csv(RESULTS / "normalization_bounds.csv").groupby("intervention").sum(numeric_only=True)
    pct = (100 * bounds.volume_order_guaranteed / bounds.complete).round(1)
    assert pct["linker_family_change"] == 81.3 and pct["metal_substitution"] == 71.0
    a4 = pd.read_csv(RESULTS / "A4_comparison.csv").sort_values("p/bar")
    np.testing.assert_allclose(a4.Zn_over_Cu.round(3), [0.890, 1.581])
    np.testing.assert_allclose(a4.RASPA_ratio_S13.round(3), [1.558, 1.525])
    print("PASS uptake normalization, bounds and A4 ratios")


def check_intervals():
    x = pd.read_csv(DATA / "inputs/final_pair_statistics_publication.csv")
    assert len(x) == 32
    a, b = [(x[m + "_between_seed_sd"] / x[m + "_mean"]) ** 2 / (3 * np.log(2) ** 2)
            for m in "AB"]
    df = 2 * (a + b) ** 2 / (a * a + b * b)
    half = np.sqrt(a + b) * t.ppf(.975, df)
    center = np.log2(x.A_mean / x.B_mean)
    np.testing.assert_allclose(df, x.welch_df_logratio, atol=1e-12, rtol=1e-10)
    for sign, side in [(-1, "low"), (1, "high")]:
        np.testing.assert_allclose(center + sign * half, x["approx_95ci_log2_" + side],
                                   atol=1e-12, rtol=1e-10)
    print("PASS Table S13 degrees of freedom and 32 signed intervals")


def check_context():
    context = DATA / 'context'
    states = ['target', 'T/K', 'p/bar', 'effect_measure']
    fits = pd.read_csv(context / 'geometry_models.csv')
    original = pd.read_csv(context / 'Table_S05_Residual_Adjustment.csv')
    for model, col in [('linear', 'adjusted_linker_minus_control'),
                       ('unadjusted', 'unadjusted_linker_minus_control')]:
        q = original.merge(fits[fits.model == model], on=states, validate='1:1')
        assert len(q) == 36
        np.testing.assert_allclose(q[col], q.coefficient, atol=1e-10)
    rates = pd.read_csv(context / 'process_reversals.csv')
    rates = rates[rates.status == 'OK'].copy()
    assert (rates.eligible_pairs == rates.concordant_pairs + rates.reversed_pairs
            + rates.process_metric_ties).all()
    rates['metric'] = 'uptake_' + rates.metric + '_concordant'
    reference = pd.read_csv(ROOT / 'artwork/data/main/process_metrics.csv')
    printed = pd.read_csv(context / 'Table_S08_Process_Translation.csv')
    subset = reference[reference.intervention != 'functional_motif_change']
    pd.testing.assert_frame_equal(printed.reset_index(drop=True), subset.reset_index(drop=True),
                                  check_dtype=False, atol=1e-10, rtol=1e-8)
    q = rates.merge(reference, on=['intervention', 'process', 'metric'], validate='1:1')
    assert len(q) == 27
    np.testing.assert_allclose(q.estimate * 100, q.equal_family_concordance_pct, atol=1e-8)
    settings = pd.read_csv(context / 'simulation_settings.csv')
    sims = pd.read_csv(DATA / 'inputs/final_pair_statistics_publication.csv')
    for r in settings.itertuples():
        cases = sims[sims.pair_id == r.case]
        assert len(cases) == 4
        assert (cases['publication_' + r.endpoint + '_mof'] == r.framework_id).all()
    assert len(settings) == 16
    print('PASS geometry baselines, 27 process comparisons and 16 simulation endpoints')


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    check_files()
    check_pressure()
    check_bases()
    check_intervals()
    check_context()
