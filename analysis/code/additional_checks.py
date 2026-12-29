"""Reproduce the supplemental chemistry, normalization, support and tight-window directional checks."""

import os, itertools, collections, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
src = ROOT / "inputs"
out = ROOT / "recomputed"
out.mkdir(exist_ok=True)
x = pd.read_parquet(next(src.rglob("pairs.parquet")))
assert len(x) == 235296 and x.outcome_complete.sum() == 235288
x = x[x.outcome_complete].copy()
x["pair_key"] = x.pair_lo + " || " + x.pair_hi
link = "linker_family_change"
mt = "metal_substitution"
mot = "functional_motif_change"
fam = "dependence_family_id"
cond = ["target", "T/K", "p/bar"]
geom = [
    c + "_diff" for c in ["Di", "Df", "Dif", "Density", "UC_volume", "AVAf", "POAVAf"]
]
tiers = {
    "primary": [0.03] * 3 + [0.05] * 2 + [0.03] * 2,
    "tight": [0.02] * 3 + [0.03] * 2 + [0.02] * 2,
    "very_tight": [0.01] * 3 + [0.02] * 2 + [0.01] * 2,
}
ranks = pd.read_csv(out / "figure5_position.csv")


def save(d, f):
    d.to_csv(out / f, index=False, float_format="%.12g")


p = x.drop_duplicates("pair_key")
freq = (
    p.groupby(["intervention", "transition"])
    .agg(pairs=("pair_key", "size"), families=(fam, "nunique"))
    .reset_index()
)
save(freq, "transition_frequency.csv")
selected = ranks.merge(freq, on=["intervention", "transition"], validate="m:1")
save(selected, "figure5_transition_frequency.csv")
# Actual source estimates for the three illustrative linker changes, even for
# repeated clusters. This counts encoded transitions, not specific motifs.
c = x[
    (x.target == "methane_purification_CO2")
    & x.pair_key.isin(
        ranks.apply(lambda r: " || ".join(sorted([r.id_i, r.id_ii])), axis=1)
    )
]
c = c.merge(
    ranks[["panel", "id_i", "id_ii"]],
    left_on=["id_a", "id_b"],
    right_on=["id_i", "id_ii"],
    validate="m:1",
)
c["ratio_i_ii"] = c.uptake_a / c.uptake_b
save(
    c[
        ["panel", "id_i", "id_ii"]
        + cond
        + ["uptake_a", "uptake_b", "stdev_a", "stdev_b", "ratio_i_ii"]
    ],
    "selected_CO2_examples.csv",
)
# Six separately encoded motif changes. All individual cases, no averaging
# over different chemical interventions. a/b orientation is the data order.
m = x[(x.intervention == mot) & (x.target == "methane_purification_CO2")].copy()
m["ratio_a_b"] = m.uptake_a / m.uptake_b
save(
    m[["id_a", "id_b", "transition"] + cond + ["uptake_a", "uptake_b", "ratio_a_b"]],
    "six_motif_CO2_pairs.csv",
)
w = m.pivot(index=["id_a", "id_b"], columns="p/bar", values="ratio_a_b")
print("Motif reversals:", int(((w[0.1] - 1) * (w[1.0] - 1) < 0).sum()), "of", len(w))
# Signed Zn/Cu direction within each narrower window; no new pair selection.
m = x[(x.transition == "Cu <-> Zn") & (x.target == "methane_purification_CO2")].copy()
m["lr"] = m.oriented_log * np.where(m.metals_a == "Zn", 1, -1)
m["rho_log_abs"] = 2 * np.arctanh(m.Density_diff / 2)
results = []
for t, lim in tiers.items():
    d = m[(m[geom].to_numpy() <= np.array(lim) + 1e-12).all(axis=1)]
    for loc, g in [
        ("all", d),
        ("nbo", d[d.topology == "nbo"]),
        ("other", d[d.topology != "nbo"]),
    ]:
        for pressure, h in g.groupby("p/bar"):
            u = h.groupby(fam).lr.median()
            rng = np.random.default_rng(60000 + len(results))
            v = u.to_numpy()
            low, high = np.exp(
                np.quantile(
                    np.median(v[rng.integers(0, len(v), (10000, len(v)))], axis=1),
                    [0.025, 0.975],
                )
            )
            results.append(
                [
                    t,
                    loc,
                    pressure,
                    len(h),
                    len(u),
                    np.exp(u.median()),
                    low,
                    high,
                    (u > 0).sum(),
                    (h.lr > h.rho_log_abs + 1e-12).sum(),
                ]
            )
a = pd.DataFrame(
    results,
    columns=[
        "tier",
        "topology_set",
        "p/bar",
        "pairs",
        "families",
        "Zn_over_Cu",
        "ci_low",
        "ci_high",
        "families_favor_Zn",
        "pairs_guaranteed_favor_Zn_volumetric",
    ],
)
save(a, "Zn_Cu_tier_direction.csv")
print(a.to_string(index=False))
# Family-equal within-stratum check, a supplementary point-estimate sensitivity.
# The primary manuscript's symmetric design uses raw pair medians within strata.
des = pd.read_parquet(next(src.rglob("design.parquet")))
log = "absolute_log_difference"
std = "standardized_absolute_difference"
chem = x[["pair_key", "intervention", fam] + cond + geom + [log, std]].merge(
    des[["pair_key", "intervention", "support_cell"]],
    on=["pair_key", "intervention"],
    validate="m:1",
)
ctrl = pd.read_parquet(src / "controls.parquet")
ctrl = ctrl.loc[ctrl.treatment == 0].copy()
ctrl[geom] = ctrl[["g_" + c[:-5] for c in geom]].values * tiers["primary"]
ctrl[fam] = ctrl.pair_key
ctrl["intervention"] = "same_chemistry_control"
z = pd.concat([chem, ctrl[chem.columns]], ignore_index=True)
rs = []
for tier, t in tiers.items():
    d = z[(z[geom].values <= np.array(t) + 1e-12).all(axis=1)]
    for k, g in d.groupby(cond):
        for arm in [link, mt]:
            a = g[g.intervention == arm]
            b = g[g.intervention == "same_chemistry_control"]
            u = (
                a.groupby(["support_cell", fam])[[log, std]]
                .median()
                .groupby("support_cell")
                .median()
            )
            v = b.groupby("support_cell")[[log, std]].median()
            df = (u - v).dropna()
            for measure in [log, std]:
                rs.append([tier, arm, *k, measure, len(df), df[measure].median()])
gg = pd.DataFrame(
    rs,
    columns=["tier", "intervention"]
    + cond
    + ["effect_measure", "mixed_strata", "median_family_equal_excess"],
)
save(gg, "matching_family_equal_point_estimates.csv")
print(
    gg.groupby(["tier", "intervention", "effect_measure"])
    .median_family_equal_excess.agg(["median", lambda a: (a > 0).sum()])
    .to_string()
)
# Independent connectivity check: remove metals and use periodic nearest image
# covalent-radius thresholds; descriptive adjacency only, no automatic bond order.
if not (ROOT / "local_cifs").exists():
    print(
        "Coordinate check skipped. Supply the twelve original CIF files to rederive connectivity and cell masses."
    )
    raise SystemExit(0)
rad = {"H": 0.31, "C": 0.76, "N": 0.71, "O": 0.66, "I": 1.39}
allrows = []
for r in ranks.itertuples():
    if r.panel not in "ADEF":
        continue
    for role, fid in [("i", r.id_i), ("ii", r.id_ii)]:
        f = ROOT / "local_cifs" / (fid + ".cif")
        lines = f.read_text().splitlines()
        a, b, c, A, B, G = [
            float(l.split()[-1])
            for l in lines
            if l.startswith("_cell_length") or l.startswith("_cell_angle")
        ]
        u, v, w = np.cos(np.deg2rad([A, B, G]))
        q = (u - v * w) / np.sqrt(1 - w * w)
        M = np.array(
            [
                [a, 0, 0],
                [b * w, b * np.sqrt(1 - w * w), 0],
                [c * v, c * q, c * np.sqrt(1 - v * v - q * q)],
            ]
        )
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
        atoms = [a for a in atoms if a[0] in rad]
        E = np.array([a[0] for a in atoms])
        F = np.array([a[2:5] for a in atoms], float) % 1
        X = F @ M
        R = np.array([rad[x] for x in E])
        D = np.minimum.reduce(
            [
                cdist(X, X + np.array(t) @ M)
                for t in itertools.product([-1, 0, 1], repeat=3)
            ]
        )
        snapshots = []
        for scale in [1.13, 1.18, 1.23]:
            adj = (D > 0.2) & (D < scale * (R[:, None] + R))
            n, labs = connected_components(adj, directed=False)
            comps = []
            for i in range(n):
                part = np.where(labs == i)[0]
                formula = "".join(
                    f"{el}{count}"
                    for el, count in sorted(collections.Counter(E[part]).items())
                )
                types = collections.Counter(
                    E[j] + "-" + "".join(sorted(E[adj[j]])) for j in part if E[j] != "H"
                )
                nitro = sum(
                    E[j] == "N"
                    and "".join(sorted(E[adj[j]])) == "COO"
                    and np.all(D[j, adj[j] & (E == "O")] < 1.4)
                    for j in part
                )
                ethyl = methyl = 0
                for j in part:
                    if E[j] == "C" and "".join(sorted(E[adj[j]])) == "CHHH":
                        k = np.flatnonzero(adj[j] & (E == "C"))[0]
                        env = "".join(sorted(E[adj[k]]))
                        ethyl += env == "CCHH"
                        methyl += env == "CCCH"
                comps.append(
                    (
                        formula,
                        " ".join(k + "*" + str(v) for k, v in sorted(types.items())),
                        nitro,
                        ethyl,
                        methyl,
                    )
                )
            snapshots.append(collections.Counter(comps))
        stable = snapshots[0] == snapshots[1] == snapshots[2]
        assert stable, (r.panel, role)
        for (formula, env, nitro, ethyl, methyl), count in sorted(snapshots[1].items()):
            allrows.append(
                [r.panel, role, fid, formula, count, env, nitro, ethyl, methyl, stable]
            )
forms = pd.DataFrame(
    allrows,
    columns=[
        "panel",
        "endpoint",
        "framework_id",
        "component_formula",
        "multiplicity",
        "adjacency_fingerprint",
        "nitro_like_N_per_component",
        "ethyl_like_end_per_component",
        "methyl_like_end_per_component",
        "stable_across_three_cutoffs",
    ],
)
save(forms, "selected_nonmetal_connectivity.csv")
print(
    forms[
        [
            "panel",
            "endpoint",
            "component_formula",
            "multiplicity",
            "nitro_like_N_per_component",
            "ethyl_like_end_per_component",
            "methyl_like_end_per_component",
        ]
    ].to_string(index=False)
)
