import pandas as pd
import numpy as np
import statsmodels.api as sm
from linearmodels.panel import PanelOLS

# --- Generate Dummy Data ---
np.random.seed(42)

# Create divisions and time periods
# divisions = ['DivA', 'DivB', 'DivC']
# time_periods = list(range(1, 25))  # 24 time periods

# # Generate data
# data = []
# for div in divisions:
#     for period in time_periods:
#         pd_markdown_pct = np.random.uniform(0.1, 0.5)
#         total_pd_spend = np.random.uniform(1000, 5000)
#         upgrade_pct = 0.05 + 0.3 * pd_markdown_pct + 0.00001 * total_pd_spend + np.random.normal(0, 0.01)
#         downgrade_pct = 0.03 - 0.2 * pd_markdown_pct + 0.000005 * total_pd_spend + np.random.normal(0, 0.01)
        
#         data.append({
#             'Division': div,
#             'Period': period,
#             'PD_Markdown_Pct': pd_markdown_pct,
#             'Total_PD_Spend': total_pd_spend,
#             'Upgrade_Pct': upgrade_pct,
#             'Downgrade_Pct': downgrade_pct
#         })

# df = pd.DataFrame(data)

# # --- Prepare Panel Data ---
# df = df.set_index(['Division', 'Period'])

df_raw = pd.read_csv('C:/Users/System276/Desktop/Work/ALBERTSONS/data/upgrades_downgrades.csv',
thousands=',')
df_mkdn = pd.read_csv('C:/Users/System276/Desktop/Work/ALBERTSONS/data/mkdwn_by_div_fiscal.csv',
                      thousands=',', 
                      converters={'PD Mkdn': lambda x: pd.to_numeric(x.replace('$', '').replace(',', ''), errors='coerce') if isinstance(x, str) else float(x),
                                  'SC Mkdn': lambda x: pd.to_numeric(x.replace('$', '').replace(',', ''), errors='coerce') if isinstance(x, str) else float(x),
                                  'TPR Mkdn': lambda x: pd.to_numeric(x.replace('$', '').replace(',', ''), errors='coerce') if isinstance(x, str) else float(x)},
                      )
df_mkdn = df_mkdn.rename(columns={'fiscal_period_id':'loyalty_engaged',
                        'loyalty_engaged':'fiscal_period_id',
                        'Division':'division_id'})
df_mkdn = df_mkdn[['division_id','fiscal_period_id','loyalty_engaged','PD Mkdn','SC Mkdn','TPR Mkdn']]
df_mkdn = df_mkdn[df_mkdn.loyalty_engaged==1]
df_mkdn['Total_MKDN_Spend'] = df_mkdn['PD Mkdn'] + df_mkdn['SC Mkdn'] + df_mkdn['TPR Mkdn']
df_mkdn['Total_MKDN_Spend_log'] = np.log1p(df_mkdn['Total_MKDN_Spend'])
df_mkdn['PD_Markdown_Pct'] = df_mkdn['PD Mkdn'] / df_mkdn['Total_MKDN_Spend']

#for col in ['upgrade','downgrade','flat','lost']:
#    df[col] = df[col].astype('float')

segment_dict = {
                'elite':[['1.Elite'],'flat'],
                'best':[['2.Best'],'upgrade+flat'],
                'good':[['3.Good'],'upgrade'],
                'occassional':[['4.Occasional'],'upgrade'],
                'elite+best':[['1.Elite','2.Best'],'upgrade+flat'],
               }

output_dict = {}
exclude_divisions = True

for key in segment_dict.keys():
    segments = segment_dict[key][0]
    upgrade = segment_dict[key][1]
    print(f"--- Analyzing Segment: {key} with upgrade type: {upgrade} ---")
    df = df_raw[df_raw.loyalty_engaged==1].copy()
    #df = df[df.facts_segment_start.isin(['1.Elite','2.Best','3.Good'])]
    #df = df[df.division_id != 99]
    df = df[df.facts_segment_start.isin(segments)]


    df_hh_count = df.groupby(['division_id', 'fiscal_period_id','facts_segment_start'])['total HHs Start Seg'].first().reset_index()

    df_g = df.groupby(['division_id', 'fiscal_period_id','facts_segment_start'])[['upgrade','downgrade','flat','lost']].sum().reset_index()
    df_g = df_g.merge(df_hh_count, on=['division_id', 'fiscal_period_id','facts_segment_start'], how='left')

    df_g = df_g.groupby(['division_id', 'fiscal_period_id'])[['upgrade','downgrade','flat','lost','total HHs Start Seg']].sum().reset_index()

    # Calculate percentages
    if upgrade=='upgrade':
        df_g['Upgrade_Pct'] = (df_g['upgrade'])/ df_g['total HHs Start Seg']
    elif upgrade=='upgrade+flat':
        df_g['Upgrade_Pct'] = (df_g['upgrade'] + df_g['flat'])/ df_g['total HHs Start Seg']
    elif upgrade=='flat':
        df_g['Upgrade_Pct'] = (df_g['flat'])/ df_g['total HHs Start Seg']
    else:
        raise ValueError("Invalid upgrade parameter. Choose from 'upgrade', 'upgrade+flat', or 'flat'.")

    df_g = df_g.merge(df_mkdn, 
                    left_on=['division_id', 'fiscal_period_id'], 
                    right_on=['division_id', 'fiscal_period_id'], 
                    how='left')

    #compute correlation for each division between % upgrade and PD_Markdown_Pct
    df_corr = df_g.groupby('division_id').apply(
        lambda x: x[['Upgrade_Pct', 'PD_Markdown_Pct']].corr().iloc[0, 1]
    ).reset_index().rename(columns={0: 'Corr_Upgrade_PD_Mkdn'})

    
    df_model = df_g[df_g.division_id != 99]
    if exclude_divisions:
        df_model = df_model[~df_model.division_id.isin([20,24,30,34])]
    
    # Add constant term
    df_model['const'] = 1
    df_model = df_model.set_index(['division_id', 'fiscal_period_id'])
    # --- Regression: % Upgrade ~ PD_Markdown_Pct + Total_PD_Spend ---
    model_upgrade = PanelOLS(
        df_model['Upgrade_Pct'],
        df_model[['const','PD_Markdown_Pct', 'Total_MKDN_Spend_log']],
        entity_effects=True,
        time_effects=True
    )
    results_upgrade = model_upgrade.fit()
    #model_params = results_upgrade.params
    #model_pvalues = results_upgrade.pvalues

    model_df = pd.concat([results_upgrade.params, results_upgrade.pvalues], axis=1)
    model_df['segments'] = key
    model_df['exclude_divisions'] = exclude_divisions
    
    df_g['segments'] = key
    df_corr['segments'] = key
    output_dict[key] = [df_g, df_corr, model_df]

# concat all dataframes in output_dict into a single dataframe for each type
final_dict = {}
final_dict['data'] = {'a': pd.concat([output_dict[key][0] for key in output_dict.keys()], axis=0)}
final_dict['correlation'] = {'b': pd.concat([output_dict[key][1] for key in output_dict.keys()], axis=0)}
final_dict['model_params'] = {'c': pd.concat([output_dict[key][2] for key in output_dict.keys()], axis=0)}

# write final_dict to excel
# each key in final_dict should be a separate sheet

from data_utils.excel_writer import write_to_excel_dict_of_dict
write_to_excel_dict_of_dict(
    dict=final_dict,
    path='upgrade_analysis_incl_tpr_exclude_divisions.xlsx'
)



