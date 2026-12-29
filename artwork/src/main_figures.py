from __future__ import annotations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from .style import (
    apply_style, clean_axis, panel_label, title_left, save_figure,
    COLORS, INTERVENTION_COLOR, INTERVENTION_LABEL, INTERVENTION_MARKER, PROCESS_LABEL,
    TARGET_LABEL, TARGET_ORDER, ROLE_LABEL, legend_handles_interventions,
)
from .utils import (
    DATA_MAIN, DATA_RASPA, OUT_MAIN, read_main, read_raspa,
    ordered_conditions, write_panel_source, write_manifest, symmetric_limits,
)


def _errorbar_rows(ax, df, x, lo, hi, y, color, marker="o", label=None,
                   offset=0.0, ms=5.0, open_marker=False, zorder=3):
    yy = np.asarray(df[y] if isinstance(y, str) else y, dtype=float) + offset
    face = "white" if open_marker else color
    xv = df[x].to_numpy(dtype=float)
    lov = df[lo].to_numpy(dtype=float)
    hiv = df[hi].to_numpy(dtype=float)
    ax.errorbar(
        xv, yy, xerr=[xv - lov, hiv - xv], fmt=marker,
        color=color, ecolor=color, elinewidth=1.15, capsize=2.3,
        ms=ms, markerfacecolor=face, markeredgewidth=1.0,
        label=label, zorder=zorder,
    )


def _condition_table(df):
    d = ordered_conditions(df)
    return d.drop_duplicates(["target", "T/K", "p/bar"])[
        ["target", "T/K", "p/bar", "condition_label"]
    ].reset_index(drop=True)


def _comparison_label(comp: str) -> str:
    return {
        "landfill_CO2_vs_CH4": r"Landfill $\mathrm{CO_2-CH_4}$",
        "methane_purification_CO2_vs_CH4": r"Purification $\mathrm{CO_2-CH_4}$",
        "post_combustion_CO2_vs_N2": r"Post-comb. $\mathrm{CO_2-N_2}$",
        "pre_combustion_CO2_vs_H2": r"Pre-comb. $\mathrm{CO_2-H_2}$",
    }.get(comp, comp)


def render_figure_01():
    apply_style(10.0)
    counts = read_main("pair_counts.csv")
    cal = read_main("matching_windows.csv")
    primary = cal[cal["tier"].eq("primary")][["intervention", "related_groups", "exact_changes"]]
    counts = counts.merge(primary, on="intervention", how="left", validate="one_to_one")
    order = ["linker_family_change", "metal_substitution", "functional_motif_change"]
    counts["intervention"] = pd.Categorical(counts["intervention"], order, ordered=True)
    counts = counts.sort_values("intervention")
    cal["intervention"] = pd.Categorical(cal["intervention"], order, ordered=True)
    cal = cal.sort_values(["intervention", "tier_order"])

    fig, axs = plt.subplots(
        2, 2, figsize=(11.6, 7.5),
        gridspec_kw={"wspace": 0.38, "hspace": 0.35},
    )
    a, b, c, d = axs.ravel()

    # A — publication-style box/arrow workflow (no loose caveat text).
    a.set_axis_off()
    panel_label(a, "A", x=-0.10, y=1.08)
    title_left(a, "Matched-contrast design")
    steps = [
        ("MOF population", "linked structure + adsorption", COLORS["linker"], "#F3F7FC"),
        ("Exact context", "topology + dimensionality", COLORS["control"], "#F6F7F9"),
        ("Measured geometry", "seven fixed calipers", COLORS["control"], "#F6F7F9"),
        ("Chemistry change", "linker / metal / motif", COLORS["metal"], "#FFF6EF"),
        ("Evidence unit", "contrast → dependence family", COLORS["linker"], "#F3F7FC"),
    ]
    x0, w, h = 0.08, 0.83, 0.108
    ys = [0.815, 0.635, 0.455, 0.275, 0.095]
    for i, ((head, sub, edge, fill), y0) in enumerate(zip(steps, ys)):
        box = FancyBboxPatch(
            (x0, y0), w, h,
            boxstyle="round,pad=0.012,rounding_size=0.018",
            transform=a.transAxes, facecolor=fill, edgecolor=edge,
            linewidth=1.35, clip_on=False,
        )
        a.add_patch(box)
        # Thin semantic color strip gives hierarchy without a dashboard look.
        a.add_patch(FancyBboxPatch(
            (x0, y0), 0.018, h,
            boxstyle="round,pad=0.0,rounding_size=0.009",
            transform=a.transAxes, facecolor=edge, edgecolor=edge,
            linewidth=0, clip_on=False,
        ))
        a.text(x0 + 0.055, y0 + h * 0.74, head, transform=a.transAxes,
               ha="left", va="center", fontsize=10.8, fontweight="bold")
        a.text(x0 + 0.055, y0 + h * 0.25, sub, transform=a.transAxes,
               ha="left", va="center", fontsize=9.2, color=COLORS["muted"])
        if i < len(ys) - 1:
            xmid = x0 + w / 2
            y_top = y0 - 0.024
            y_bot = ys[i + 1] + h + 0.030
            a.plot([xmid, xmid], [y_top, y_bot], transform=a.transAxes,
                   color="#8B929C", lw=1.45, solid_capstyle="round", clip_on=False, zorder=3)
            a.scatter([xmid], [y_bot], transform=a.transAxes,
                      marker="v", s=42, color="#8B929C", clip_on=False, zorder=4)
    a.set_xlim(0, 1); a.set_ylim(0, 1)

    # B — thinner bars and cleaner count labels.
    title_left(b, "Primary chemistry-changing support"); panel_label(b, "B")
    y = np.arange(len(counts))[::-1]
    for yi, (_, r) in zip(y, counts.iterrows()):
        inter = str(r["intervention"])
        val = float(r["raw_pairs"])
        b.barh(yi, val, color=INTERVENTION_COLOR[inter], height=0.30, zorder=2)
        xpos = val * 1.07 if val > 10 else val + 0.55
        b.text(xpos, yi, f"{int(val):,}", va="center", fontsize=9.5, fontweight="bold")
    b.set_xscale("log")
    b.set_xlabel("Primary matched pairs (log scale)")
    b.set_yticks(y, [INTERVENTION_LABEL[str(i)] for i in counts["intervention"]])
    b.set_xlim(1, max(counts["raw_pairs"]) * 3.0)
    clean_axis(b, "x")

    # C — direct line labels remove the legend from the data region.
    title_left(c, "Pair counts rise as limits widen"); panel_label(c, "C")
    tier_tbl = cal[["tier_order", "tier"]].drop_duplicates().sort_values("tier_order")
    for inter in order:
        g = cal[cal["intervention"].astype(str).eq(inter)].sort_values("tier_order")
        c.plot(g["tier_order"], g["raw_pairs"], "-", marker=INTERVENTION_MARKER[inter], lw=1.8, ms=5.4,
               color=INTERVENTION_COLOR[inter])
        last = g.iloc[-1]
        c.annotate(
            INTERVENTION_LABEL[inter],
            (float(last["tier_order"]), float(last["raw_pairs"])),
            xytext=(8, 0), textcoords="offset points", ha="left", va="center",
            color=INTERVENTION_COLOR[inter], fontsize=9.2, fontweight="bold",
            clip_on=False,
        )
    c.set_yscale("log")
    c.set_ylabel("Accepted pairs")
    c.set_xticks(tier_tbl["tier_order"], [str(t).replace("_", " ").title() for t in tier_tbl["tier"]])
    c.tick_params(axis="x", rotation=12)
    c.set_xlim(float(tier_tbl.tier_order.min()) - 0.18, float(tier_tbl.tier_order.max()) + 0.95)
    clean_axis(c, "y")

    # D — keep the strong dumbbell design, only clean styling/legend.
    title_left(d, "Dependence families define the evidence units"); panel_label(d, "D")
    y = np.arange(len(counts))[::-1]
    for yi, (_, r) in zip(y, counts.iterrows()):
        inter = str(r["intervention"])
        x1, x2 = float(r["raw_pairs"]), float(r["related_groups"])
        d.plot([x2, x1], [yi, yi], color=COLORS["control_light"], lw=3.2, solid_capstyle="round")
        d.scatter([x1], [yi], s=48, marker=INTERVENTION_MARKER[inter], color=INTERVENTION_COLOR[inter], zorder=3)
        d.scatter([x2], [yi], s=48, marker=INTERVENTION_MARKER[inter], facecolor="white", edgecolor=INTERVENTION_COLOR[inter], linewidth=1.35, zorder=3)
    d.set_xscale("log")
    d.set_xlabel("Count (log scale)")
    d.set_yticks(y, [INTERVENTION_LABEL[str(i)] for i in counts["intervention"]])
    clean_axis(d, "x")
    d.legend(
        handles=[
            Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS["control"], markeredgecolor=COLORS["control"], markersize=7, label="Raw pairs"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=COLORS["control"], markersize=7, label="Dependence families"),
        ],
        frameon=False, loc="lower right", borderaxespad=0.2,
    )

    fig.subplots_adjust(left=0.11, right=0.95, top=0.94, bottom=0.09)
    fig_dir = OUT_MAIN / "Figure_01"; fig_dir.mkdir(parents=True, exist_ok=True)
    outputs = save_figure(fig, fig_dir / "Figure_01")
    plt.close(fig)
    pA = write_panel_source(counts, fig_dir, "A_support")
    pB = write_panel_source(counts, fig_dir, "B")
    pC = write_panel_source(cal, fig_dir, "C")
    pD = write_panel_source(counts[["intervention", "raw_pairs", "related_groups", "exact_changes"]], fig_dir, "D")
    inputs = [DATA_MAIN / "pair_counts.csv", DATA_MAIN / "matching_windows.csv"]
    write_manifest(fig_dir, "Figure_01", inputs, outputs, [pA, pB, pC, pD], {"science": "counts from the matched catalog"})
    return outputs


def render_figure_02():
    apply_style(9.75)
    primary = read_main("primary_controls.csv")
    symmetric = read_main("symmetric_controls.csv")
    hoa = read_main("heat_by_state.csv")
    adj = read_main("geometry_adjustment.csv")
    ints = ["linker_family_change", "metal_substitution"]

    p = primary[(primary.effect_measure == "absolute_log_difference") & primary.intervention.isin(ints)].copy()
    s = symmetric[(symmetric.effect_measure == "absolute_log_difference") & symmetric.intervention.isin(ints)].copy()
    h = hoa[(hoa.effect_measure == "absolute_log_difference") & hoa.intervention.isin(ints)].copy()
    j = adj[adj.effect_measure == "absolute_log_difference"].copy()
    cond = _condition_table(p)
    key = ["target", "T/K", "p/bar"]
    ymap = {tuple(r[k] for k in key): i for i, r in cond.iterrows()}
    for df in [p, s, h, j]:
        df["y"] = [ymap[tuple(r[k] for k in key)] for _, r in df.iterrows()]
    n = len(cond)

    fig, axs = plt.subplots(
        2, 2, figsize=(12.45, 9.6), sharey=False,
        gridspec_kw={"wspace": 0.25, "hspace": 0.31},
    )
    a, b, c, d = axs.ravel()
    for ax in axs.ravel():
        ax.axvline(0, color=COLORS["control"], lw=0.85, zorder=1)

    title_left(a, "Primary same-chemistry background"); panel_label(a, "A")
    for inter, off in zip(ints, [-0.16, 0.16]):
        g = p[p.intervention == inter].sort_values("y")
        _errorbar_rows(a, g, "median_chemistry_minus_control", "bootstrap_95_low", "bootstrap_95_high", "y",
                       INTERVENTION_COLOR[inter], marker=INTERVENTION_MARKER[inter], offset=off)
    a.set_xlabel(r"Chemistry minus control · $|\Delta\log q|$")
    a.set_yticks(range(n), cond["condition_label"]); a.invert_yaxis(); clean_axis(a, "x")

    title_left(b, "Symmetric nearest-pair comparison"); panel_label(b, "B")
    for inter, off in zip(ints, [-0.16, 0.16]):
        g = s[s.intervention == inter].sort_values("y")
        _errorbar_rows(b, g, "median_chemistry_minus_control", "bootstrap_95_low", "bootstrap_95_high", "y",
                       INTERVENTION_COLOR[inter], marker=INTERVENTION_MARKER[inter], offset=off)
    b.set_xlabel(r"Chemistry minus control · $|\Delta\log q|$")
    b.set_yticks(range(n), []); b.set_ylim(n - 0.5, -0.5); clean_axis(b, "x")

    title_left(c, "Energetic association"); panel_label(c, "C")
    for inter, off in zip(ints, [-0.16, 0.16]):
        g = h[h.intervention == inter].sort_values("y")
        _errorbar_rows(c, g, "spearman_rho_heat_vs_adsorption_separation", "bootstrap_95_low_rho", "bootstrap_95_high_rho", "y",
                       INTERVENTION_COLOR[inter], marker=INTERVENTION_MARKER[inter], offset=off)
    c.set_xlabel(r"Spearman $\rho$: $|\Delta HOA|$ vs $|\Delta\log q|$")
    c.set_yticks(range(n), cond["condition_label"]); c.set_ylim(n - 0.5, -0.5); clean_axis(c, "x")

    title_left(d, "Residual measured-geometry adjustment"); panel_label(d, "D")
    g = j.sort_values("y")
    for _, r in g.iterrows():
        yv = r["y"]
        d.plot([r["adjusted_linker_minus_control"], r["unadjusted_linker_minus_control"]], [yv, yv],
               color=COLORS["control_light"], lw=2.5, zorder=1)
    _errorbar_rows(d, g, "unadjusted_linker_minus_control", "unadjusted_bootstrap_95_low", "unadjusted_bootstrap_95_high", "y",
                   COLORS["control"], open_marker=True)
    _errorbar_rows(d, g, "adjusted_linker_minus_control", "adjusted_bootstrap_95_low", "adjusted_bootstrap_95_high", "y",
                   COLORS["linker"])
    d.set_xlabel(r"Linker minus control · $|\Delta\log q|$")
    d.set_yticks(range(n), []); d.set_ylim(n - 0.5, -0.5); clean_axis(d, "x")

    # One clean figure-level legend; no legends sitting on the data.
    handles = legend_handles_interventions(False, distinguish_by_shape=True) + [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=COLORS["control"], markersize=6.8, label="Unadjusted (panel D)"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS["linker"], markeredgecolor=COLORS["linker"], markersize=6.8, label="Adjusted (panel D)"),
    ]
    fig.legend(handles=handles, frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.58, 0.012), columnspacing=1.4, handletextpad=0.5)

    fig.subplots_adjust(left=0.235, right=0.985, top=0.955, bottom=0.100)
    fig_dir = OUT_MAIN / "Figure_02"; fig_dir.mkdir(parents=True, exist_ok=True)
    outputs = save_figure(fig, fig_dir / "Figure_02"); plt.close(fig)
    pA = write_panel_source(p, fig_dir, "A"); pB = write_panel_source(s, fig_dir, "B")
    pC = write_panel_source(h, fig_dir, "C"); pD = write_panel_source(j, fig_dir, "D")
    inputs = [DATA_MAIN / "primary_controls.csv", DATA_MAIN / "symmetric_controls.csv",
              DATA_MAIN / "heat_by_state.csv", DATA_MAIN / "geometry_adjustment.csv"]
    write_manifest(fig_dir, "Figure_02", inputs, outputs, [pA, pB, pC, pD], {"focus": "absolute-log main-text evidence; standardized detail moved to SI"})
    return outputs


def render_figure_03():
    apply_style(9.95)
    hp = read_main("heat_by_pressure.csv")
    guest = read_main("guest_specificity.csv")
    link = hp[(hp.intervention == "linker_family_change") & (hp.effect_measure == "absolute_log_difference")].copy()
    rank = {t: i for i, t in enumerate(TARGET_ORDER)}
    link["rank"] = link.target.map(rank); link = link.sort_values("rank")
    y = np.arange(len(link))

    fig, axs = plt.subplots(2, 2, figsize=(11.9, 8.35), gridspec_kw={"wspace": 0.40, "hspace": 0.34})
    a, b, c, d = axs.ravel()

    title_left(a, "Pressure response of adsorption separation"); panel_label(a, "A")
    for yi, (_, r) in zip(y, link.iterrows()):
        a.plot([r.median_adsorption_low, r.median_adsorption_high], [yi, yi], color=COLORS["control_light"], lw=2.8, solid_capstyle="round")
        a.scatter(r.median_adsorption_low, yi, s=48, facecolor="white", edgecolor=COLORS["linker"], lw=1.35, zorder=3)
        a.scatter(r.median_adsorption_high, yi, s=48, color=COLORS["linker"], zorder=3)
    a.set_yticks(y, [TARGET_LABEL[t] for t in link.target]); a.invert_yaxis()
    a.set_xlabel(r"Median $|\Delta\log q|$"); clean_axis(a, "x")

    title_left(b, "Pressure response of energetic contrast"); panel_label(b, "B")
    for yi, (_, r) in zip(y, link.iterrows()):
        b.plot([r.median_heat_low, r.median_heat_high], [yi, yi], color=COLORS["control_light"], lw=2.8, solid_capstyle="round")
        b.scatter(r.median_heat_low, yi, s=48, facecolor="white", edgecolor=COLORS["co2"], lw=1.35, zorder=3)
        b.scatter(r.median_heat_high, yi, s=48, color=COLORS["co2"], zorder=3)
    b.set_yticks(y, []); b.set_ylim(len(y) - 0.5, -0.5)
    b.set_xlabel(r"Median $|\Delta HOA|$ (kcal/mol)"); clean_axis(b, "x")

    title_left(c, "Guest specificity within paired process regimes"); panel_label(c, "C")
    g = guest[(guest.quantity == "adsorption_separation") & (guest.measure == "absolute_log_difference")].copy()
    comp_order = ["landfill_CO2_vs_CH4", "methane_purification_CO2_vs_CH4", "post_combustion_CO2_vs_N2", "pre_combustion_CO2_vs_H2"]
    rows = [(comp, reg) for comp in comp_order for reg in ["low", "high"]]
    ymap = {(comp, reg): i for i, (comp, reg) in enumerate(rows)}
    g["y"] = [ymap[(r.comparison, r.regime)] for _, r in g.iterrows()]
    c.axvline(0, color=COLORS["control"], lw=0.85)
    for inter, off in [("linker_family_change", -0.15), ("metal_substitution", 0.15)]:
        gg = g[g.intervention == inter].sort_values("y")
        _errorbar_rows(c, gg, "median_paired_difference_CO2_minus_coguest", "median_bootstrap_95_low", "median_bootstrap_95_high", "y",
                       INTERVENTION_COLOR[inter], marker=INTERVENTION_MARKER[inter], offset=off)
    c.set_yticks(range(len(rows)), [f"{_comparison_label(co)} · {reg}" for co, reg in rows]); c.invert_yaxis()
    c.set_xlabel(r"Paired $\mathrm{CO_2}$ minus co-guest · $|\Delta\log q|$")
    clean_axis(c, "x")

    title_left(d, "High-pressure pre-combustion boundary"); panel_label(d, "D")
    bd = guest[(guest.comparison == "pre_combustion_CO2_vs_H2") & (guest.regime == "high") &
               (((guest.quantity == "adsorption_separation") & (guest.measure == "absolute_log_difference")) |
                ((guest.quantity == "heat_contrast") & (guest.measure == "absolute_hoa_difference")))].copy()
    bd["quantity_label"] = np.where(bd.quantity.eq("adsorption_separation"), "Log gap", "Heat gap")
    short_inter = {"linker_family_change": "Linker", "metal_substitution": "Metal"}
    bd["row_label"] = [f"{short_inter[i]} · {q}" for i, q in zip(bd.intervention, bd.quantity_label)]
    q_order = [("linker_family_change", "Log gap"), ("metal_substitution", "Log gap"),
               ("linker_family_change", "Heat gap"), ("metal_substitution", "Heat gap")]
    bd["_order"] = [q_order.index((i, q)) for i, q in zip(bd.intervention, bd.quantity_label)]
    bd = bd.sort_values("_order").reset_index(drop=True); bd["y"] = np.arange(len(bd))
    d.axvline(0, color=COLORS["control"], lw=0.85)
    for _, r in bd.iterrows():
        col = INTERVENTION_COLOR[r.intervention]
        _errorbar_rows(d, pd.DataFrame([r]), "median_paired_difference_CO2_minus_coguest", "median_bootstrap_95_low", "median_bootstrap_95_high", "y", col, marker=INTERVENTION_MARKER[r.intervention], ms=5.3)
    d.set_yticks(bd.y, bd.row_label); d.invert_yaxis()
    d.set_xlabel(r"$\mathrm{CO_2}$ minus $\mathrm{H_2}$  ·  heat gap in kcal/mol")
    clean_axis(d, "x")

    fig.legend(handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=COLORS["control"], markersize=7, label="Low pressure"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=COLORS["control"], markeredgecolor=COLORS["control"], markersize=7, label="High pressure"),
        *legend_handles_interventions(False, distinguish_by_shape=True),
    ], frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.59, 0.010), columnspacing=1.5)
    fig.subplots_adjust(left=0.205, right=0.985, top=0.94, bottom=0.115)
    fig_dir = OUT_MAIN / "Figure_03"; fig_dir.mkdir(parents=True, exist_ok=True)
    outputs = save_figure(fig, fig_dir / "Figure_03"); plt.close(fig)
    pA = write_panel_source(link[["target", "p/bar_low", "p/bar_high", "median_adsorption_low", "median_adsorption_high"]], fig_dir, "A")
    pB = write_panel_source(link[["target", "p/bar_low", "p/bar_high", "median_heat_low", "median_heat_high"]], fig_dir, "B")
    pC = write_panel_source(g, fig_dir, "C"); pD = write_panel_source(bd.drop(columns=["_order"]), fig_dir, "D")
    inputs = [DATA_MAIN / "heat_by_pressure.csv", DATA_MAIN / "guest_specificity.csv"]
    write_manifest(fig_dir, "Figure_03", inputs, outputs, [pA, pB, pC, pD], {"boundary": "plots chemistry-associated separation, not raw uptake"})
    return outputs


def _process_concordance_panel(ax, df, metric, title, letter):
    title_left(ax, title); panel_label(ax, letter)
    g = df[(df.metric == metric) & df.intervention.isin(["linker_family_change", "metal_substitution"])].copy()
    proc_order = ["landfill-gas-vpsa", "methane-storage-psa", "natural-gas-purification", "post-combustion-vsa", "pre-combustion-40-40"]
    if metric == "uptake_selectivity_concordant":
        proc_order = [p for p in proc_order if p != "methane-storage-psa"]
    ymap = {p: i for i, p in enumerate(proc_order)}
    g = g[g.process.isin(proc_order)]; g["y"] = g.process.map(ymap)
    for inter, off in [("linker_family_change", -0.14), ("metal_substitution", 0.14)]:
        gg = g[g.intervention == inter].sort_values("y")
        _errorbar_rows(ax, gg, "estimate", "bootstrap_95_low", "bootstrap_95_high", "y", INTERVENTION_COLOR[inter], marker=INTERVENTION_MARKER[inter], offset=off, ms=5.2)
    ax.set_yticks(range(len(proc_order)), [PROCESS_LABEL[p] for p in proc_order]); ax.invert_yaxis()
    ax.set_xlim(0.6, 1.0); ax.set_xlabel("Concordance fraction"); clean_axis(ax, "x")
    return g


def _selected_case_dumbbell(ax, data, value_col, proc_order, title, letter, symlog=False):
    title_left(ax, title); panel_label(ax, letter); ax.axvline(0, color=COLORS["control"], lw=0.85)
    styles = {
        "strong_linker_process_aligned": (COLORS["linker"], "D", "Process-aligned linker case"),
        "process_discordant_comparison": (COLORS["control"], "s", "Process-discordant linker case"),
    }
    ymap = {p: i for i, p in enumerate(proc_order)}
    for p in proc_order:
        row = data[data.process == p]
        vals = {}
        for cat in styles:
            rr = row[row.selection_category == cat]
            if not rr.empty and np.isfinite(rr.iloc[0][value_col]):
                vals[cat] = float(rr.iloc[0][value_col])
        if len(vals) == 2:
            ax.plot(list(vals.values()), [ymap[p], ymap[p]], color=COLORS["control_light"], lw=2.4, zorder=1)
    for cat, (col, mark, lab) in styles.items():
        g = data[data.selection_category == cat].sort_values("y")
        ax.plot(g[value_col], g.y, linestyle="none", marker=mark, ms=6.3, color=col, label=lab, zorder=3, clip_on=True)
    ax.set_yticks(range(len(proc_order)), [PROCESS_LABEL[p] for p in proc_order]); ax.invert_yaxis()
    if symlog:
        ax.set_xscale("symlog", linthresh=1.0, linscale=1.0, base=10)
    clean_axis(ax, "x")
    ax.margins(x=0.10)


def render_figure_04():
    apply_style(10.05)
    summary = read_main("process_metrics.csv")
    cases = read_main("selected_cases.csv")
    cand = read_main("case_processes.csv")
    fig, axs = plt.subplots(2, 2, figsize=(11.7, 8.2), gridspec_kw={"wspace": 0.38, "hspace": 0.34})
    a, b, c, d = axs.ravel()
    pA = _process_concordance_panel(a, summary, "uptake_working_capacity_concordant", "Uptake → working-capacity concordance", "A")
    pB = _process_concordance_panel(b, summary, "uptake_selectivity_concordant", "Uptake → selectivity concordance", "B")

    sel = cases[cases.selection_category.isin(["strong_linker_process_aligned", "process_discordant_comparison"])][["selection_category", "role_label", "pair_key"]]
    cc = cand.merge(sel, left_on="case_key", right_on="pair_key", how="inner")
    proc_order = ["landfill-gas-vpsa", "methane-storage-psa", "natural-gas-purification", "post-combustion-vsa", "pre-combustion-40-40"]
    ymap = {p: i for i, p in enumerate(proc_order)}; cc["y"] = cc.process.map(ymap)

    _selected_case_dumbbell(c, cc, "working_capacity_change_oriented_by_uptake", proc_order, "Selected cases and working capacity", "C", symlog=False)
    c.set_xlabel("Uptake-oriented working-capacity change (mmol/g)")

    cc_sel = cc[cc.selectivity_pair_complete.fillna(False)].copy()
    sep_order = [x for x in proc_order if x in set(cc_sel.process)]
    assert len(sep_order) == 4
    cc_sel["y"] = cc_sel.process.map({p:i for i,p in enumerate(sep_order)})
    _selected_case_dumbbell(d, cc_sel, "selectivity_change_oriented_by_uptake", sep_order, "Selected cases and selectivity", "D", symlog=True)
    d.set_xlabel("Uptake-oriented selectivity change (dimensionless)")

    case_handles = [
        Line2D([0], [0], marker="D", linestyle="none", color=COLORS["linker"], markersize=6.5, label="Aligned case (Figure 5A)"),
        Line2D([0], [0], marker="s", linestyle="none", color=COLORS["control"], markersize=7, label="Discordant case (Figure 5E)"),
    ]
    fig.legend(handles=legend_handles_interventions(False, distinguish_by_shape=True) + case_handles, frameon=False, ncol=4,
               loc="lower center", bbox_to_anchor=(0.59, 0.010), columnspacing=1.6, handletextpad=0.5)

    fig.subplots_adjust(left=0.205, right=0.985, top=0.95, bottom=0.125)
    fig_dir = OUT_MAIN / "Figure_04"; fig_dir.mkdir(parents=True, exist_ok=True)
    outputs = save_figure(fig, fig_dir / "Figure_04"); plt.close(fig)
    sA = write_panel_source(pA, fig_dir, "A"); sB = write_panel_source(pB, fig_dir, "B")
    sC = write_panel_source(cc[["selection_category", "role_label", "process", "working_capacity_change_oriented_by_uptake", "uptake_working_capacity_concordant"]], fig_dir, "C")
    sD = write_panel_source(cc_sel[["selection_category", "role_label", "process", "selectivity_change_oriented_by_uptake", "uptake_selectivity_concordant"]], fig_dir, "D")
    inputs = [DATA_MAIN / "process_metrics.csv", DATA_MAIN / "selected_cases.csv", DATA_MAIN / "case_processes.csv"]
    write_manifest(fig_dir, "Figure_04", inputs, outputs, [sA, sB, sC, sD], {"science": "process translation; old robustness dashboard moved to SI"})
    return outputs
