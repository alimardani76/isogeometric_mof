import os
import pandas as pd, numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
src = ROOT / "inputs"


def load(f):
    return pd.read_parquet(next(src.rglob(f + ".parquet")))


out = ROOT / "recomputed"
out.mkdir(exist_ok=True)


def save(df, name):
    df.to_csv(out / (name + ".csv"), index=False, float_format="%.12g")


cond = ["target", "T/K", "p/bar"]
log = "absolute_log_difference"
std = "standardized_absolute_difference"
metal = "metal_substitution"
link = "linker_family_change"
control = "same_chemistry_control"
fam = "dependence_family_id"
x = load("pairs")
x["pair_key"] = x.pair_lo + " || " + x.pair_hi
assert (
    len(x) == 235296
    and x.outcome_complete.sum() == 235288
    and not x.duplicated(["pair_key"] + cond).any()
)
p = x.drop_duplicates("pair_key")
assert p.groupby("intervention")[fam].nunique().to_dict() == {
    link: 3494,
    metal: 453,
    "functional_motif_change": 6,
}
assert p.groupby("intervention").transition.nunique().to_dict() == {
    link: 8540,
    metal: 35,
    "functional_motif_change": 6,
}
x = x[x.outcome_complete].copy()


def ci(values, seed):
    v = np.array(values)
    r = np.random.default_rng(seed)
    return np.quantile(
        np.median(v[r.integers(0, len(v), (10000, len(v)))], axis=1), [0.025, 0.975]
    )


def tier_mask(d, t):
    return (d[geom].values <= np.array(t) + 1e-12).all(axis=1)


geom = [
    i + "_diff" for i in ["Di", "Df", "Dif", "Density", "UC_volume", "AVAf", "POAVAf"]
]
tiers = {
    "primary": [0.03] * 3 + [0.05] * 2 + [0.03] * 2,
    "tight": [0.02] * 3 + [0.03] * 2 + [0.02] * 2,
    "very_tight": [0.01] * 3 + [0.02] * 2 + [0.01] * 2,
}
des = load("design")
assert des.pair_key.is_unique
chem = x[["pair_key", "intervention", fam] + cond + geom + [log, std]].merge(
    des[["pair_key", "intervention", "support_cell"]],
    on=["pair_key", "intervention"],
    validate="m:1",
)
ctrl = pd.read_parquet(src / "controls.parquet")
ctrl = ctrl.loc[ctrl.treatment == 0].copy()
assert (
    ctrl.pair_key.nunique() == 4585 and not ctrl.duplicated(["pair_key"] + cond).any()
)
assert set(ctrl.pair_key) == set(des[des.intervention == control].pair_key)
ctrl[geom] = ctrl[["g_" + c[:-5] for c in geom]].values * tiers["primary"]
ctrl[fam] = ctrl.pair_key
ctrl["intervention"] = control
z = pd.concat([chem, ctrl[chem.columns]], ignore_index=True)
assert not z[["support_cell", fam, log, std] + geom].isna().any().any()
base = pd.read_csv(next(src.glob("symmetric_controls.csv")))
support = pd.read_csv(next(src.glob("caliper_sensitivity_support.csv")))
result = []
for ti, (tier, t) in enumerate(tiers.items()):
    observed = p[tier_mask(p, t)].groupby("intervention").size()
    assert (
        observed.to_dict()
        == support[support.tier == tier].set_index("intervention").raw_pairs.to_dict()
    )
    d = z[tier_mask(z, t)]
    for si, (k, g) in enumerate(d.groupby(cond)):
        for ai, arm in enumerate(["functional_motif_change", link, metal]):
            if arm not in (link, metal):
                continue
            a = g[g.intervention == arm]
            b = g[g.intervention == control]
            common = sorted(set(a.support_cell) & set(b.support_cell))
            a = a[a.support_cell.isin(common)]
            b = b[b.support_cell.isin(common)]
            for mi, measure in enumerate([log, std], 1):
                diff = (
                    a.groupby("support_cell")[measure].median()
                    - b.groupby("support_cell")[measure].median()
                )
                assert len(diff) > 0 and diff.notna().all()
                seed = 1701 + ai * 54 + si * 3 + mi + ti * 1000
                low, high = ci(diff, seed)
                result.append(
                    [
                        tier,
                        arm,
                        *k,
                        measure,
                        observed[arm],
                        len(a),
                        a[fam].nunique(),
                        len(b),
                        len(common),
                        diff.median(),
                        low,
                        high,
                        seed,
                    ]
                )
tab = pd.DataFrame(
    result,
    columns=["tier", "intervention"]
    + cond
    + [
        "effect_measure",
        "full_catalog_pairs",
        "eligible_chemistry_pairs_in_shared_cells",
        "primary_families_in_shared_cells",
        "eligible_controls_in_shared_cells",
        "common_support_cells",
        "median_chemistry_minus_control",
        "bootstrap_95_low",
        "bootstrap_95_high",
        "seed",
    ],
)
test = tab[tab.tier == "primary"].merge(
    base, on=["intervention", "effect_measure"] + cond, validate="1:1"
)
assert len(test) == 72
for col in [
    "common_support_cells",
    "median_chemistry_minus_control",
    "bootstrap_95_low",
    "bootstrap_95_high",
]:
    print("baseline error", col, (test[col + "_x"] - test[col + "_y"]).abs().max())
    assert np.allclose(test[col + "_x"], test[col + "_y"], rtol=0, atol=1e-10)
save(tab, "matching_sensitivity")
print(
    tab[tab.effect_measure == log]
    .groupby(["tier", "intervention"])
    .agg(
        {
            "common_support_cells": "min",
            "median_chemistry_minus_control": [
                "min",
                "median",
                "max",
                lambda a: (a > 0).sum(),
            ],
            "bootstrap_95_low": lambda a: (a > 0).sum(),
            "eligible_chemistry_pairs_in_shared_cells": "max",
            "eligible_controls_in_shared_cells": "max",
        }
    )
    .to_string()
)
# Signed, paired comparisons, numerator is second metal in alphabetical ordering.
m = x[x.intervention == metal].copy()
assert m[["oriented_log", "signed_gap"]].notna().all().all()
m["sign"] = np.where(m.metals_a > m.metals_b, 1, -1)
m["log_ratio"] = m.sign * m.oriented_log
m["delta"] = m.sign * m.signed_gap
support_m = m.groupby("transition")[fam].nunique().sort_values(ascending=False)
save(support_m.rename("primary_families").reset_index(), "metal_coverage")
results = []
for i, ((trans, *k), g) in enumerate(m.groupby(["transition"] + cond)):
    if support_m[trans] < 5:
        continue
    den, num = trans.split(" <-> ")
    assert (set(g.metals_a) | set(g.metals_b)) == {den, num}
    unit = g.groupby(fam)[["log_ratio", "delta"]].median()
    lo, hi = ci(unit.log_ratio, 7300 + i)
    results.append(
        [
            trans,
            num,
            den,
            *k,
            len(g),
            len(unit),
            g.topology.nunique(),
            unit.delta.median(),
            *np.exp([unit.log_ratio.median(), lo, hi]),
            (unit.log_ratio > 0).mean(),
            7300 + i,
        ]
    )
signed = pd.DataFrame(
    results,
    columns=["transition", "numerator", "denominator"]
    + cond
    + [
        "pairs",
        "families",
        "topologies",
        "median_difference_mmol_g",
        "ratio",
        "low",
        "high",
        "family_fraction_above_one",
        "seed",
    ],
)
save(signed, "metal_direction")
print(
    signed[signed.target == "methane_purification_CO2"].round(4).to_string(index=False)
)
# Figure 5 identifiers and P1 unit cells
weights = dict(
    H=1.008, C=12.011, N=14.007, O=15.999, V=50.9415, Cu=63.546, Zn=65.38, I=126.90447
)


def cell(name):
    if not (ROOT / "local_cifs").exists():
        row = pd.read_csv(src / "cells.csv").set_index("identifier").loc[name]
        return row.mass, row.volume, row.mass / (0.602214076 * row.volume)
    lines = (ROOT / "local_cifs" / (name + ".cif")).read_text().splitlines()
    assert any(
        "_symmetry_space_group_name_H-M" in l and l.split()[-1] == "P1" for l in lines
    )
    vol = float(next(l.split()[-1] for l in lines if l.startswith("_cell_volume")))
    atoms = [
        l.split()
        for l in lines[
            lines.index(
                next(l for l in lines if l.strip() == "_atom_type_partial_charge")
            )
            + 1 :
        ]
        if l.strip()
    ]
    assert all(len(a) == 6 for a in atoms)
    mass = sum(weights[a[0]] for a in atoms)
    return mass, vol, mass / (0.602214076 * vol)


cases = pd.read_csv(src / "cases.csv")
cs = pd.read_parquet(src / "selected.parquet")
sep = x.groupby(["intervention", "pair_key"])[log].median()
audit = pd.read_csv(src / "audit.csv").set_index("pair_key")
assert len(audit) == 6 and audit.index.is_unique
res = []
pos = []
panels = dict(
    strong_linker_process_aligned="A",
    strong_metal_process_aligned="B",
    cu_zn_pressure_exception="C",
    near_null_comparison="D",
    process_discordant_comparison="E",
    functional_motif_example="F",
)
for r in cases.itertuples():
    panel = panels[r.selection_category]
    g = x[x.pair_key == r.pair_key].sort_values(cond)
    assert len(g) == 18 and (g.id_a == r.id_a).all() and (g.id_b == r.id_b).all()
    np.testing.assert_allclose(
        g[["uptake_a", "uptake_b"]],
        cs[cs.pair_key == r.pair_key].sort_values(cond)[["uptake_a", "uptake_b"]],
    )
    val = g[log].median()
    assert abs(val - r.median_absolute_log_difference) < 1e-10
    pop = sep.loc[r.intervention]
    pos.append(
        [
            panel,
            r.id_a,
            r.id_b,
            r.intervention,
            r.transition,
            val,
            len(pop),
            (pop < val).sum(),
            (pop == val).sum(),
            100 * ((pop < val).sum() + 0.5 * (pop == val).sum()) / len(pop),
        ]
    )
    ma, va, ra = cell(r.id_a)
    mb, vb, rb = cell(r.id_b)
    ref = audit.loc[r.pair_key]
    assert ref.id_a == r.id_a and ref.id_b == r.id_b
    np.testing.assert_allclose(
        [ra, rb, va, vb],
        [ref.Density_a, ref.Density_b, ref.UC_volume_a, ref.UC_volume_b],
        rtol=1e-4,
    )
    ra, rb = ref.Density_a, ref.Density_b
    print(
        panel,
        "density diff",
        2 * abs(ra - rb) / (ra + rb),
        g.Density_diff.iloc[0],
        "volume diff",
        2 * abs(va - vb) / (va + vb),
        g.UC_volume_diff.iloc[0],
    )
    for target, temp, pressure, qa, qb in g[cond + ["uptake_a", "uptake_b"]].values:
        res.append(
            [
                panel,
                r.id_a,
                r.id_b,
                target,
                temp,
                pressure,
                ma,
                mb,
                va,
                vb,
                ra,
                rb,
                qa,
                qb,
                qa * ra,
                qb * rb,
                qa * ma / 1000,
                qb * mb / 1000,
                qa / qb,
                qa * ra / (qb * rb),
                qa * ma / (qb * mb),
                mb / ma,
            ]
        )
fig = pd.DataFrame(
    res,
    columns=["panel", "id_i", "id_ii"]
    + cond
    + [
        "M_i_g_mol_cell",
        "M_ii_g_mol_cell",
        "V_i_A3",
        "V_ii_A3",
        "rho_i_g_cm3",
        "rho_ii_g_cm3",
        "q_i_mmol_g",
        "q_ii_mmol_g",
        "q_i_mmol_cm3",
        "q_ii_mmol_cm3",
        "N_i_per_cell",
        "N_ii_per_cell",
        "grav_ratio",
        "vol_ratio",
        "count_ratio",
        "mass_only_ratio_at_equal_count",
    ],
)
save(fig, "figure5_bases")
ranks = pd.DataFrame(
    pos,
    columns=[
        "panel",
        "id_i",
        "id_ii",
        "intervention",
        "transition",
        "median_abs_log",
        "n_class",
        "n_lower",
        "n_equal",
        "midrank_pct",
    ],
)
save(ranks, "figure5_position")
print(ranks.to_string(index=False))
print(
    fig[fig.target == "methane_purification_CO2"]
    .drop(columns=["id_i", "id_ii"])
    .round(5)
    .to_string(index=False)
)
print(
    "flips", fig[(fig.grav_ratio - 1) * (fig.vol_ratio - 1) < 0].groupby("panel").size()
)
# Directional pressure change relative to unity, using identical pairs at both pressures
records = []
for trans in support_m[support_m >= 5].index:
    a = m[m.transition == trans]
    for t, temp in a[["target", "T/K"]].drop_duplicates().values:
        d = a[(a.target == t) & (a["T/K"] == temp)]
        for label, h in [
            ("all", d),
            ("nbo", d[d.topology == "nbo"]),
            ("other", d[d.topology != "nbo"]),
        ]:
            if trans != "Cu <-> Zn" and label != "all":
                continue
            w = h.pivot(
                index=["pair_key", fam], columns="p/bar", values="log_ratio"
            ).dropna()
            assert w.shape[1] == 2
            p0, p1 = w.columns
            w["diff"] = w[p1] - w[p0]
            u = w.groupby(level=fam).median()
            seed = 41200 + len(records)
            lo, hi = ci(u["diff"], seed)
            records.append(
                [
                    trans,
                    t,
                    temp,
                    label,
                    p0,
                    p1,
                    len(w),
                    len(u),
                    *np.exp(
                        [u[p0].median(), u[p1].median(), u["diff"].median(), lo, hi]
                    ),
                    seed,
                ]
            )
paired = pd.DataFrame(
    records,
    columns=[
        "transition",
        "target",
        "T/K",
        "topology_set",
        "p_low",
        "p_high",
        "pairs",
        "families",
        "ratio_low_p",
        "ratio_high_p",
        "paired_ratio_of_ratios",
        "low",
        "high",
        "seed",
    ],
)
save(paired, "metal_pressure")
print(
    paired[paired.target == "methane_purification_CO2"].round(5).to_string(index=False)
)
# Direction bounds for conversion from gravimetric to volumetric and per-cell uptake.
assert x.margin.notna().all()
margin = x.margin
density = 2 * np.arctanh(x.Density_diff / 2)
volume = 2 * np.arctanh(x.UC_volume_diff / 2)
bounds = x[["intervention"] + cond].copy()
bounds["complete"] = 1
bounds["volume_order_guaranteed"] = margin > density + 1e-12
bounds["count_order_guaranteed"] = margin > density + volume + 1e-12
bounds["tied"] = margin == 0
print(bounds.groupby("intervention").sum(numeric_only=True).to_string())
save(
    bounds.groupby(["intervention"] + cond).sum().reset_index(), "normalization_bounds"
)
a4 = x[
    (
        x.id_a
        == cases.loc[
            cases.selection_category == "cu_zn_pressure_exception", "id_a"
        ].iloc[0]
    )
    & (x.target == "methane_purification_CO2")
    & (
        x.id_b
        == cases.loc[
            cases.selection_category == "cu_zn_pressure_exception", "id_b"
        ].iloc[0]
    )
].sort_values("p/bar")
assert len(a4) == 2
a4 = a4[cond + ["id_a", "uptake_a", "stdev_a", "id_b", "uptake_b", "stdev_b"]].copy()
a4["Zn_over_Cu"] = a4.uptake_a / a4.uptake_b
common = pd.read_csv(src / "final_pair_statistics_publication.csv")
by_mode = common.loc[common.pair_id.eq("A4")].set_index("mode")
assert by_mode.publication_A_mof.eq(a4.id_a.iloc[0]).all()
assert by_mode.publication_B_mof.eq(a4.id_b.iloc[0]).all()
a4["RASPA_ratio_S13"] = (
    by_mode.loc[["gcmc_0p1bar", "gcmc_1bar"], "A_over_B"].round(3).to_numpy()
)
save(a4, "A4_comparison")
