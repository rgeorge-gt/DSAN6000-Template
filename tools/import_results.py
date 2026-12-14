#!/usr/bin/env python3
"""Import existing small aggregate CSVs; no raw battle data or cloud run required."""
from pathlib import Path
import argparse, hashlib, subprocess, shutil, tempfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
MODES={'area':'Splat Zones','yagura':'Tower Control','hoko':'Rainmaker','asari':'Clam Blitz'}
COLORS=['#334e9d','#008b87','#d4772a','#8556a2']

def table(df):
    # No tabulate dependency; escape markdown delimiters.
    def fmt(x):
        if pd.isna(x): return '—'
        if isinstance(x,(float,np.floating)): return f'{x:.3f}'
        return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(map(str,df.columns))+' |','| '+' | '.join(['---']*len(df.columns))+' |']+['| '+' | '.join(fmt(x) for x in row)+' |' for row in df.itertuples(index=False,name=None)])+'\n'

def read(path,required):
    d=pd.read_csv(path, dtype={'balance_patch':str,'patch_version':str,'weapon_key':str})
    missing=set(required)-set(d.columns)
    if missing: raise ValueError(f'{path}: missing {sorted(missing)}')
    if d.empty: raise ValueError(f'{path}: empty')
    return d

def num(d,cols):
    for c in cols: d[c]=pd.to_numeric(d[c],errors='raise')

def plot_save(fig,path):
    fig.tight_layout();fig.savefig(path,dpi=170,bbox_inches='tight');plt.close(fig)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--analysis-repo',required=True,type=Path);a=ap.parse_args(); repo=a.analysis_repo.expanduser().resolve()
    src=repo/'reports'/'analysis'
    paths={x:src/(x+'.csv') for x in ['patch_weapon_metrics','meta_dominance','patch_impact_analysis']}
    for path in paths.values():
        if not path.is_file(): raise FileNotFoundError(f'Missing {path}; use the analysis clone, not the template clone.')
    m=read(paths['patch_weapon_metrics'],['balance_patch','patch_release_date','mode','weapon_key','picks','mode_total_picks','pick_rate_pct','wins','win_rate_pct'])
    d=read(paths['meta_dominance'],['mode','weapon_key','dominant_patches','total_patches_evaluated','longest_consecutive_dominant','weighted_pick_rate_pct','weighted_win_rate_pct','total_picks'])
    i=read(paths['patch_impact_analysis'],['patch_version','mode','weapon_key','change_labels','sample_status','pre_picks','post_picks','pre_days_observed','post_days_observed','pick_rate_delta_pp','win_rate_delta_pp'])
    num(m,['picks','mode_total_picks','pick_rate_pct','wins','win_rate_pct']); num(d,['dominant_patches','total_patches_evaluated','longest_consecutive_dominant','weighted_pick_rate_pct','weighted_win_rate_pct','total_picks']);num(i,['pre_picks','post_picks','pre_days_observed','post_days_observed','pick_rate_delta_pp','win_rate_delta_pp'])
    for frame, keys in [(m,['balance_patch','mode','weapon_key']),(d,['mode','weapon_key']),(i,['patch_version','mode','weapon_key'])]:
        if frame.duplicated(keys).any(): raise ValueError(f'Duplicate keys: {keys}')
    if (m.picks<0).any() or (m.wins<0).any() or (m.wins>m.picks).any(): raise ValueError('Invalid counts in metrics')
    if (m.mode_total_picks<=0).any(): raise ValueError('Invalid denominators')
    m=m[m['mode'].isin(MODES)&(m.picks>0)].copy(); d=d[d['mode'].isin(MODES)].copy(); i=i[i['mode'].isin(MODES)].copy()
    if m.empty or d.empty or i.empty: raise ValueError('No ranked mode rows')
    cat=repo/'config'/'statink_weapon_catalog.csv'; names={}
    if cat.is_file():
        c=read(cat,['weapon_key','weapon_name']);names=dict(zip(c.weapon_key,c.weapon_name))
    def name(s): return s.map(names).fillna(s)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.grid':True,'grid.alpha':.18})
    try: rev=subprocess.check_output(['git','-C',str(repo),'rev-parse','--short','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError): rev='not available'
    with tempfile.TemporaryDirectory() as t:
        t=Path(t); figs=t/'figs';data=t/'data';inc=t/'inc'
        for x in [figs,data,inc]:x.mkdir()
        # Overall picks and wins by kit and mode: weighted, not mean of era percentages.
        a=m.groupby(['mode','weapon_key'],as_index=False).agg(picks=('picks','sum'),wins=('wins','sum'))
        a['share']=100*a.picks/a.groupby('mode').picks.transform('sum');a['win']=100*a.wins/a.picks;a['Weapon']=name(a.weapon_key);a['Mode']=a['mode'].map(MODES)
        tops=a.sort_values(['mode','picks'],ascending=[True,False]).groupby('mode').head(5)
        out=tops[['Mode','Weapon','picks','share','win']].rename(columns={'picks':'Picks','share':'Pick share (%)','win':'Win rate (%)'})
        out.to_csv(data/'full_mode_top_weapons.csv',index=False)
        mode_summary=m.groupby('mode').agg(picks=('picks','sum'),wins=('wins','sum'),eras=('balance_patch','nunique'),kits=('weapon_key','nunique')).reset_index();mode_summary['win_rate_pct']=100*mode_summary.wins/mode_summary.picks;mode_summary['mode']=mode_summary['mode'].map(MODES)
        (inc/'eda-full.qmd').write_text(f'Imported **{len(m):,}** positive-pick ranked metric rows from the local repository (HEAD `{rev}`; files may contain local changes). The table aggregates actual picks and wins, not simple means of percentages.\n\n'+table(mode_summary.rename(columns={'mode':'Mode','picks':'Picks','wins':'Wins','eras':'Eras','kits':'Kits','win_rate_pct':'Observed win rate (%)'}))+'\n#### Five highest-usage kits per mode\n\n'+table(out)+'\n[Download table](assets/data/full_mode_top_weapons.csv)\n',encoding='utf-8')
        # HHI only where each group is internally complete according to recorded denominators.
        g=m.groupby(['balance_patch','mode'],as_index=False).agg(picks=('picks','sum'),den=('mode_total_picks','first'),den_unique=('mode_total_picks','nunique'),share_sum=('pick_rate_pct','sum'),date=('patch_release_date','first'))
        valid=g[(g.den_unique==1)&(g.picks==g.den)&np.isclose(g.share_sum,100,atol=.1)].copy()
        if valid.empty: raise ValueError('No complete mode-era distributions; cannot compute HHI')
        x=m.merge(valid[['balance_patch','mode']],on=['balance_patch','mode'],how='inner'); x['sq']=(x.pick_rate_pct/100)**2
        h=x.groupby(['balance_patch','mode']).sq.sum().rename('hhi').reset_index();top=x.sort_values('pick_rate_pct',ascending=False).groupby(['balance_patch','mode']).head(10).groupby(['balance_patch','mode']).pick_rate_pct.sum().rename('top10_pct').reset_index()
        h=h.merge(top).merge(valid[['balance_patch','mode','date','picks']]);h['date']=pd.to_datetime(h.date,errors='raise');h.to_csv(data/'full_concentration.csv',index=False)
        fig,ax=plt.subplots(figsize=(9,4.5))
        for (mode,q),color in zip(h.groupby('mode'),COLORS):
            q=q.sort_values('date');ax.plot(q.date,q.top10_pct,marker='o',ms=3,label=MODES[mode],color=color)
        ax.set_ylabel('Top-ten pick share (%)');ax.legend(frameon=False,ncol=2);plot_save(fig,figs/'full_concentration.png')
        d['Mode']=d['mode'].map(MODES);d['Weapon']=name(d.weapon_key);d['Dominance (%)']=100*d.dominant_patches/d.total_patches_evaluated.replace(0,np.nan)
        dt=d.sort_values(['mode','dominant_patches','longest_consecutive_dominant'],ascending=[True,False,False]).groupby('mode').head(5)[['Mode','Weapon','dominant_patches','total_patches_evaluated','longest_consecutive_dominant','Dominance (%)']].rename(columns={'dominant_patches':'Dominant eras','total_patches_evaluated':'Evaluated eras','longest_consecutive_dominant':'Longest streak'})
        dt.to_csv(data/'full_dominance_top.csv',index=False)
        (inc/'meta-full.qmd').write_text(f'#### Full distribution concentration\n\nHHI and top-ten share are calculated for **{len(h)}** mode-era groups whose pick sums reconcile with their recorded denominator and whose shares sum to approximately 100%. {len(g)-len(h)} groups were omitted for failing these checks. No minimum era sample was imposed for this descriptive chart.\n\n![Top-ten cumulative pick share across complete mode-era distributions.](assets/figures/full_concentration.png)\n\n'+table(h.groupby('mode').agg(groups=('hhi','size'),median_HHI=('hhi','median'),median_top10_pct=('top10_pct','median')).reset_index().assign(mode=lambda x:x['mode'].map(MODES)))+'\n[Download concentration metrics](assets/data/full_concentration.csv)\n\n#### Full dominance table: five highest counts per mode\n\n'+table(dt)+'\n[Download table](assets/data/full_dominance_top.csv)\n',encoding='utf-8')
        # Conservative filter: source sufficient-sample label, 14 observed days on each side, finite deltas.
        keep=i.sample_status.eq('sufficient_observed_picks') & i.pre_days_observed.ge(14)&i.post_days_observed.ge(14)&np.isfinite(i.pick_rate_delta_pp)&np.isfinite(i.win_rate_delta_pp)
        q=i[keep].copy(); q['Direction']=q.change_labels.fillna('').str.strip().str.lower().where(q.change_labels.fillna('').str.strip().str.lower().isin(['buff','nerf']),'Mixed / uncertain')
        if q.empty: raise ValueError('No impact rows meet the sufficient-sample and observed-day filter')
        groups=q.groupby('Direction').agg(Comparisons=('weapon_key','size'),Median_pick_delta_pp=('pick_rate_delta_pp','median'),Median_win_delta_pp=('win_rate_delta_pp','median'),Positive_pick_pct=('pick_rate_delta_pp',lambda s:100*(s>0).mean()),Positive_win_pct=('win_rate_delta_pp',lambda s:100*(s>0).mean())).reset_index();groups.to_csv(data/'full_patch_direction_summary.csv',index=False)
        fig,axes=plt.subplots(1,2,figsize=(10,4.3)); labs=list(groups.Direction)
        for ax,col,label in zip(axes,['pick_rate_delta_pp','win_rate_delta_pp'],['Pick-share change (pp)','Win-rate change (pp)']):
            ax.boxplot([q.loc[q.Direction.eq(k),col] for k in labs],labels=labs,showfliers=False);ax.axhline(0,color='#334155',lw=1);ax.set_ylabel(label);ax.tick_params(axis='x',rotation=20)
        plot_save(fig,figs/'full_patch_directions.png')
        q.to_csv(data/'full_patch_filtered.csv',index=False)
        (inc/'patch-full.qmd').write_text(f'#### Full-table descriptive comparison\n\nThe imported ranked impact table has **{len(i):,}** rows. **{len(q):,}** meet the source sufficient-sample flag, at least 14 observed days on each side, and finite deltas. **{len(i)-len(q):,}** rows fail at least one condition. The observed-day filter excludes the incomplete 12.0.0 post window in the verified archive. Exact `buff` and `nerf` strings are treated as single-direction hints; every other label is grouped as mixed or uncertain.\n\n'+table(groups)+'\n![Distribution of filtered percentage-point changes by direction hint. Outlier markers are suppressed in the plot only, not excluded from the table.](assets/figures/full_patch_directions.png)\n\nPositive percentages count strictly positive changes, not agreement with an expected direction. These unweighted summaries treat each comparison row equally for description; rows may share weapons, modes, patches and battle uploads. No significance tests or causal interpretation are justified by this comparison.\n\n[Download summary](assets/data/full_patch_direction_summary.csv) · [Download filtered rows](assets/data/full_patch_filtered.csv)\n',encoding='utf-8')
        manifest='Analysis repository HEAD: '+rev+'\nFiles may include uncommitted changes; SHA-256 hashes describe exact inputs.\n'+'\n'.join(f'{k}: {hashlib.sha256(v.read_bytes()).hexdigest()}' for k,v in paths.items())+'\n'
        (data/'full_import_manifest.txt').write_text(manifest,encoding='utf-8')
        for folder,dest in [(figs,ROOT/'assets/figures'),(data,ROOT/'assets/data'),(inc,ROOT/'_includes')]:
            for file in folder.iterdir():shutil.copy2(file,dest/file.name)
    print(f'Imported {len(m):,} metric rows, {len(d):,} dominance rows, {len(i):,} ranked impact rows. Render with quarto render.')

if __name__=='__main__': main()
