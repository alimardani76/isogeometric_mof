"""Reconstruct the within-stratum coefficients for Tables S5 and S14."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'inputs'
G = ['Di','Df','Dif','Density','UC_volume','AVAf','POAVAf']
OUTCOMES = ['absolute_log_difference', 'standardized_absolute_difference']
KEY = ['target','T/K','p/bar']


def rows():
    cases = pd.read_parquet(INPUT/'pairs.parquet')
    cases = cases[(cases.intervention=='linker_family_change') & cases.outcome_complete].copy()
    cases['pair_key'] = cases.pair_lo + ' || ' + cases.pair_hi
    design = pd.read_parquet(INPUT/'design.parquet')
    cases = cases.merge(design, on=['pair_key','intervention'], validate='m:1')
    cases['treatment'] = 1
    cases['dependence_unit'] = cases.dependence_family_id
    for k,limit in zip(G,[.03,.03,.03,.05,.05,.03,.03]):
        cases['g_'+k] = cases[k+'_diff']/limit
    keys = KEY+['support_cell','treatment','dependence_unit']
    fields = ['g_'+k for k in G]+OUTCOMES
    agg = cases.groupby(keys,as_index=False)[fields].median()
    control = pd.read_parquet(INPUT/'controls.parquet')
    return pd.concat([agg,control[keys+fields]],ignore_index=True)


def coefficients():
    for state, group in rows().groupby(KEY):
        for y in OUTCOMES:
            cells = []
            for _,c in group.dropna(subset=[y]).groupby('support_cell'):
                if len(c)<10 or c.treatment.nunique()!=2:
                    continue
                cells.append((c[['g_'+k for k in G]].to_numpy(),c[['treatment']].to_numpy(),c[y].to_numpy()))
            for model in ['unadjusted','linear','quadratic','piecewise_linear_spline']:
                lhs, rhs = [], []
                for g,t,v in cells:
                    features = [t]
                    if model!='unadjusted':
                        features.append(g)
                    if model=='quadratic':
                        features.append(g*g)
                    if model=='piecewise_linear_spline':
                        features.extend([np.maximum(0,g-k/3) for k in (1,2)])
                    x = np.column_stack(features)
                    x -= x.mean(axis=0)
                    lhs.append(x.T@x /len(v))
                    rhs.append(x.T@(v-v.mean())/len(v))
                b = np.linalg.solve(np.sum(lhs,axis=0),np.sum(rhs,axis=0))
                yield (*state,y,model,len(cells),sum(len(v) for _,_,v in cells),b[0])


if __name__ == '__main__':
    fields = KEY+['effect_measure','model','mixed_support_cells','n_family_median_rows','coefficient']
    frame = pd.DataFrame(coefficients(),columns=fields)
    reference = pd.read_csv(ROOT/'context/geometry_models.csv')[fields]
    pd.testing.assert_frame_equal(frame,reference,check_dtype=False,atol=1e-10,rtol=1e-8)
    print('PASS 144 model coefficients across 18 states, two scales and four specifications')
