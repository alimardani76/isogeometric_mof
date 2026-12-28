"""Check and reproduce the matched comparisons from reduced inputs."""

import hashlib, sys, subprocess
from pathlib import Path
import pandas as pd, numpy as np

root = Path(__file__).resolve().parent
p = root / "inputs"
b = root / "results"
if not __debug__:
    raise RuntimeError("Please run without the -O flag")
if (root / "SHA256SUMS").exists():
    for line in (root / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
    print("File integrity verified")
local = (root / "local_cifs").exists()
if local:
    for row in pd.read_csv(p / "cif_sources.csv").itertuples():
        assert (
            hashlib.sha256(
                (root / "local_cifs" / row.original_filename).read_bytes()
            ).hexdigest()
            == row.sha256
        ), row.original_filename
for script in ["geometry.py", "matched_pairs.py", "additional_checks.py"]:
    subprocess.run([sys.executable, str(root / "code" / script)], check=True, cwd=root)
for f in sorted(b.glob("*.csv")):
    if not local and f.stem == "selected_nonmetal_connectivity":
        continue
    a = pd.read_csv(f)
    c = pd.read_csv(root / "recomputed" / f.name)
    pd.testing.assert_frame_equal(a, c, check_exact=False, rtol=1e-10, atol=1e-12)
    print(f"PASS {f.name} ({len(a)} records)")
q = pd.read_csv(p / "all_run_results.csv")
t = pd.read_csv(p / "final_pair_statistics_publication.csv")
assert (
    q.status.eq("PASS").all() and q.job_id.nunique() == len(q) == 192 and len(t) == 32
)
audit = pd.read_csv(p / "RASPA_CLOSURE_RUN_AUDIT.csv").set_index("job_id", verify_integrity=True)
runs = q.set_index("job_id", verify_integrity=True)
shared = ["pair_id", "endpoint", "mof_id", "mode", "seed", "status", "value", "output_sha256"]
pd.testing.assert_frame_equal(audit[shared].sort_index(), runs[shared].sort_index(), check_exact=True)
assert audit.output_sha256.eq(audit.archived_output_sha256).all()
assert audit.framework_cif_sha256.nunique() == audit.mof_id.nunique() == 16
assert audit.groupby("mof_id").framework_cif_sha256.nunique().eq(1).all()
for item in pd.read_csv(p / "cif_sources.csv").itertuples():
    assert set(audit.loc[audit.mof_id == item.framework_id, "framework_cif_sha256"]) == {item.sha256}
print("PASS 192 job records, archived output hashes and 12 displayed framework hashes")
ids = pd.read_csv(b / "figure5_position.csv").set_index("panel")
for case, panel in zip(["A1", "A3", "A4", "A2", "C1", "C2"], "ABCDEF"):
    z = t[t.pair_id == case]
    assert (
        z.publication_A_mof.eq(ids.at[panel, "id_i"]).all()
        and z.publication_B_mof.eq(ids.at[panel, "id_ii"]).all()
    )
for row in t.itertuples():
    d = q[(q.pair_id == row.pair_id) & (q["mode"] == row.mode)]
    assert len(d) == 6
    means = []
    for letter in "AB":
        data = d[d.mof_id == getattr(row, "publication_" + letter + "_mof")]
        assert len(data) == data.seed.nunique() == 3
        means.append(data.value.mean())
        np.testing.assert_allclose(
            [means[-1], data.value.std()],
            [getattr(row, letter + "_mean"), getattr(row, letter + "_between_seed_sd")],
            atol=1e-13,
            rtol=1e-8,
        )
    ratio = means[0] / means[1]
    np.testing.assert_allclose(
        [ratio, np.log2(ratio), max(ratio, 1 / ratio)],
        [row.A_over_B, row.signed_log2_A_over_B, row.absolute_fold_difference],
        rtol=1e-8,
        atol=1e-10,
    )
for mode, source in zip(
    ["gcmc_0p1bar", "gcmc_1bar"], pd.read_csv(b / "A4_comparison.csv").itertuples()
):
    assert (
        round(t[(t.pair_id == "A4") & (t["mode"] == mode)].A_over_B.item(), 3)
        == source.RASPA_ratio_S13
    )
print(
    "PASS all 192 run summaries, 32 oriented ratios, panel assignments and A4 common-model entries"
)
d = pd.read_csv(p / "primary_controls.csv")
for k, n, m, z in [
    ("linker_family_change", 18, 17, 0.01874),
    ("metal_substitution", 17, 8, 0.02325),
]:
    v = d[(d.intervention == k) & (d.effect_measure == "absolute_log_difference")]
    assert (
        (v.median_chemistry_minus_control > 0).sum() == n
        and (v.bootstrap_95_low > 0).sum() == m
        and round(v.median_chemistry_minus_control.median(), 5) == z
    )
print("PASS primary counts and state medians")
subprocess.run([sys.executable, str(root / "code/check_topology.py")], check=True, cwd=root)
