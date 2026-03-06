import pandas as pd
import sys
import yaml
import numpy as np

import os
os.chdir(r'C:\Users\System162L\Documents\ab\ab-mktg-scripts')

import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)

sys.path.append('python/')
from data_utils.dbConnector_w_session import dbConnector_w_session as dbConnector
from stat_utils.get_stats import get_stats
from data_utils.excel_writer import write_to_excel


from data_utils.pc_sql_funnel_w_dimension import run_tvc_funnel_w_dimension
from data_utils.pc_sql_txn_summary import run_tvc_sql_txn_summary
from data_utils.pc_sql_tvc import run_pc_tvc
from data_utils.pc_sql_engagement import run_pc_engagement
from data_utils.df_utils import get_value, update_value
from stat_utils.compute_simple_stats import compute_lift, compute_incrementality
from stat_utils.run_t_test import compute_significance
from data_utils.txn_summary_field_mapping import txn_mapping

try:
    from IPython.core.getipython import get_ipython
    from IPython.core.interactiveshell import InteractiveShell

    ipython: InteractiveShell|None  = get_ipython()
    if ipython is not None:
        ipython.run_line_magic("load_ext", "autoreload")
        ipython.run_line_magic("autoreload", "2")
except ImportError:
    pass

seed = 420
pd.set_option('future.no_silent_downcasting', True)
pd.set_option('display.max_columns', 100)

project_id='gcp-abs-udco-mkbz-prod-prj-01'
yaml_file_path = \
     'python/config/diwali_campaign_config_catchall.yaml'
      #'config/202508_labour_day_catchall_adhoc_all_upc_all_timeperiod_all.yaml'

only_print = False

#define txn KPIs and calculations
dimension_variables = {
    1:'all',
    'division_id_tvc':'Division',
    'facts_seg_tvc': 'Facts Segment',
    'channel_tvc': 'Channel',
    'ecom_ind_tvc': 'Ecom Flag',
    'persona_tvc': 'Persona',
    'myneeds_tvc': 'MyNeeds Segment'
}

kpi_dictionary = {
    'gross_sales_per_hh': {'incrementality': True, 'lift': True, 'significance': False, 'main_report': True},
    'net_sales_per_hh': {'incrementality': True, 'lift': True, 'significance': True, 'main_report': True},
    'spend_per_visit': {'incrementality': True, 'lift': True, 'significance': True, 'main_report': False},
    'visit_per_hh': {'incrementality': True, 'lift': True, 'significance': True, 'main_report': False},
    'spend_per_unit': {'incrementality': True, 'lift': True, 'significance': True, 'main_report': False},
    'units_per_visit': {'incrementality': True, 'lift': True, 'significance': True, 'main_report': False},
    'units_per_hh': {'incrementality': True, 'lift': True, 'significance': True, 'main_report': True},
    'ecom_net_sales_per_hh': {'incrementality': True, 'lift': True, 'significance': False, 'main_report': True},
    'non_ecom_net_sales_per_hh': {'incrementality': True, 'lift': True, 'significance': False, 'main_report': True},
    'ecom_gross_sales_per_hh': {'incrementality': True, 'lift': True, 'significance': False, 'main_report': True},
    'non_ecom_gross_sales_per_hh': {'incrementality': True, 'lift': True, 'significance': False, 'main_report': True},
}

def update_st_progress(st_progress, step, total_steps, message=""):
    if st_progress is not None:
        progress = (step / total_steps) * 100
        st_progress.progress(int(progress), text=message)

def update_parameter(config, key, **kwargs):
    if key not in kwargs.keys():
        return config[key]
    else:
        return kwargs[key]

def run_post_campaign(yaml_file_path, st_progress=None, **kwargs):

    ## SET CAMPAIGN DETAILS ###
    # Load campaign config from YAML
    with open(yaml_file_path, 'r') as f:
        config = yaml.safe_load(f)
        
    # Assign config values
    sql_file_path_tvc = update_parameter(config, key='sql_file_path_tvc', **kwargs)
    sql_file_path_funnel = update_parameter(config, key='sql_file_path_funnel', **kwargs)
    sql_file_path_engagement = update_parameter(config, key='sql_file_path_engagement', **kwargs)
    sql_file_path_txn_summary = update_parameter(config, key='sql_file_path_txn_summary', **kwargs)
    sql_file_path_engagement_summary = update_parameter(config, key='sql_file_path_engagement_summary', **kwargs)
    sql_file_path_ops_efficiency = update_parameter(config, key='sql_file_path_ops_efficiency', **kwargs)
    tvc_table_name = update_parameter(config, key='tvc_table_name', **kwargs)
    test_values = update_parameter(config, key='test_values', **kwargs)
    combine_variants = update_parameter(config, key='combine_variants', **kwargs)
    control_value = update_parameter(config, key='control_value', **kwargs)
    min_observation_date = update_parameter(config, key='min_observation_date', **kwargs)
    max_observation_date = update_parameter(config, key='max_observation_date', **kwargs)
    upc_level = update_parameter(config, key='upc_level', **kwargs)
    upc_table_query = update_parameter(config, key='upc_table_query', **kwargs)
    engagement_dictionary = update_parameter(config, key='engagement_dictionary', **kwargs)
    tvc_table_filter = update_parameter(config, key='tvc_table_filter', **kwargs)
    tvc_table_filter_condition = update_parameter(config, key='tvc_table_filter_condition', **kwargs)
    days_diff = pd.to_datetime(max_observation_date) - pd.to_datetime(min_observation_date)
    days_diff = days_diff.days + 1

    print(combine_variants)

    if combine_variants:
        test_values = ['+'.join(test_values)]

    print(test_values)
    #print(sql_file_path_tvc)
    #return 1

    ###### run
    db_connector = dbConnector(project_id=project_id)
    db_connector.start_session()
    print(f"Using session_id: {db_connector.session_id}")

    ### Step 1: Run tvc file to create the TVC temp TABLE###
    tvc_df = db_connector.run_query(f'select * from {tvc_table_name} limit 10')

    check_cols = ['persona']
    for col in check_cols:
        if col not in tvc_df.columns:
            persona_flag = False
        else:
            persona_flag = True


    _, tvc_query = run_pc_tvc(SQL_PATH=sql_file_path_tvc,
                            only_print=only_print,
                            dbc=db_connector,
                            tvc_table=tvc_table_name,
                            tvc_table_filter=tvc_table_filter,
                            tvc_table_filter_condition=tvc_table_filter_condition,
                            email_enabled=engagement_dictionary['email']['enabled'],
                            push_enabled=engagement_dictionary['push']['enabled'],
                            sms_enabled=engagement_dictionary['sms']['enabled'],
                            combine_variants=combine_variants,
                            new_test_group=test_values[0], #used only when combine_variant is True
                            control_value=control_value,
                            persona_flag=persona_flag
                            )   
    update_st_progress(st_progress, 1, 5, "TVC Table Created")
    ## create tvc metrics table
    _, funnel_query = run_tvc_funnel_w_dimension(
                SQL_PATH=sql_file_path_funnel,
                dbc=db_connector,       
                min_obs_date=min_observation_date, 
                max_obs_date=max_observation_date,
                upc_level=upc_level,
                upc_table_query=upc_table_query,
                only_print=only_print)

    enagegement_dictionary_output = {}
    enagegement_dictionary_output_2 = {}

    update_st_progress(st_progress, 2, 5, "Transaction Metrics Created")
    ##create all engagement tables
    for campaign_type in engagement_dictionary.keys():
        print(campaign_type)
        if engagement_dictionary[campaign_type]['enabled']:
            _, engagement_dictionary[campaign_type]['engagement_query'] = \
                run_pc_engagement (SQL_PATH=sql_file_path_engagement,
                                only_print=only_print,
                                dbc=db_connector,
                campaign_type=campaign_type,
                min_observation_date=min_observation_date, 
                max_observation_date=max_observation_date, 
                campaign_dates=engagement_dictionary[campaign_type]['campaign_dates'],
                delivery_labels=engagement_dictionary[campaign_type]['delivery_labels'],
                test_delivery_labels = [],
                #test_delivery_labels=engagement_dictionary[campaign_type]['test_delivery_labels']
                )
    update_st_progress(st_progress, 3, 5, "Engagement Tables Created")

    ## get engagement summary tables
    for campaign_type in engagement_dictionary.keys():
        print(campaign_type)
        if engagement_dictionary[campaign_type]['enabled']:
            df_summary, engagement_dictionary[campaign_type]['engagement_query_summary'] = \
                run_pc_engagement (SQL_PATH=sql_file_path_engagement_summary,
                                    only_print=only_print,
                                    dbc=db_connector,
                    campaign_type=campaign_type,
                    min_observation_date=min_observation_date, 
                    max_observation_date=max_observation_date, 
                    campaign_dates=engagement_dictionary[campaign_type]['campaign_dates'],
                    delivery_labels=engagement_dictionary[campaign_type]['delivery_labels'],
                    metric=engagement_dictionary[campaign_type]['metric'],
                    test_delivery_labels = [],
                    #test_delivery_labels=engagement_dictionary[campaign_type]['test_delivery_labels']
                    )
            df_summary['target_group_tvc'] = df_summary['target_group_tvc'].replace({control_value:'Control'})
            enagegement_dictionary_output[campaign_type] = df_summary
    update_st_progress(st_progress, 4, 5, "Ops Efficiency Computed")

    #get ops efficiency table
    ops_efficiency_df, _ = run_pc_engagement (SQL_PATH=sql_file_path_ops_efficiency,
                                    only_print=only_print,
                                    dbc=db_connector,
                                    campaign_type=campaign_type,
                                    min_observation_date=min_observation_date, 
                                    max_observation_date=max_observation_date, 
                                    campaign_dates=engagement_dictionary[campaign_type]['campaign_dates'],
                                    delivery_labels=engagement_dictionary[campaign_type]['delivery_labels'],
                                    metric=engagement_dictionary[campaign_type]['metric'],
                                    email_enabled=engagement_dictionary['email']['enabled'],
                                    push_enabled=engagement_dictionary['push']['enabled'],
                                    sms_enabled=engagement_dictionary['sms']['enabled'],
                                    channel_level=False)
    ops_efficiency_df['target_group'] = ops_efficiency_df['target_group'].replace({control_value:'Control'})

    ops_efficiency_channel_df, _ = run_pc_engagement (SQL_PATH=sql_file_path_ops_efficiency,
                                    only_print=only_print,
                                    dbc=db_connector,
                                    campaign_type=campaign_type,
                                    min_observation_date=min_observation_date, 
                                    max_observation_date=max_observation_date, 
                                    campaign_dates=engagement_dictionary[campaign_type]['campaign_dates'],
                                    delivery_labels=engagement_dictionary[campaign_type]['delivery_labels'],
                                    metric=engagement_dictionary[campaign_type]['metric'],
                                    email_enabled=engagement_dictionary['email']['enabled'],
                                    push_enabled=engagement_dictionary['push']['enabled'],
                                    sms_enabled=engagement_dictionary['sms']['enabled'],
                                    channel_level=True)
    ops_efficiency_channel_df['target_group'] = ops_efficiency_channel_df['target_group'].\
        replace({control_value:'Control'})

    update_st_progress(st_progress, 4, 5, "Computing KPIs and P-values")

    ###get txn summary tables and compute stats
    txn_results_dict = {}
    for dimension_variable, dimension_variable_name in dimension_variables.items():
        print(f'Processing dimension: {dimension_variable}')
        df, _ = run_tvc_sql_txn_summary(SQL_PATH=sql_file_path_txn_summary, dbc=db_connector,
                                        dimension_variable=dimension_variable, 
                                        only_print=only_print)
        df['avg_net_sales_per_hh_weekly'] = (df['avg_net_sales_per_hh']/days_diff)*7
        if dimension_variable == 1:
            df.rename(columns={df.columns[0]:'all'}, inplace=True)
            dimension_variable = 'all'
        if df[dimension_variable].isnull().all():
            print(f'All nulls for {dimension_variable}. Skipping to next dimension.')
            continue
        df_output = pd.DataFrame()
        unique_vals = df[dimension_variable].unique().copy()
        for dimension_value in unique_vals:
            for var in kpi_dictionary.keys():
                calc_dict = kpi_dictionary[var]
                #print(dimension_value)
                control_value_mean = get_value(df, dimension_variable, dimension_value, 
                                            control_value, var, 'mean')
                control_value_count = get_value(df, dimension_variable, dimension_value, 
                                                control_value, var, 'count')
                if control_value_mean is np.nan or control_value_count is np.nan:
                    print(f'NaN encountered for {dimension_variable}={dimension_value}, {var}, control={control_value}. Skipping to next dimension value.')
                    continue
                for test_value in test_values:
                    test_value_mean = get_value(df, dimension_variable, dimension_value, 
                                                test_value, var, 'mean')
                    if test_value_mean is np.nan or control_value_mean is np.nan:
                        print(f'NaN encountered for {dimension_variable}={dimension_value}, {var}, test={test_value}. Skipping calculations.')
                        continue
                    test_value_count = get_value(df, dimension_variable, dimension_value, 
                                                test_value, var, 'count')

                    if calc_dict['incrementality']:
                        incrementality_value = compute_incrementality(test_value_mean, control_value_mean, 
                                                                    test_value_count)
                        df = update_value(df, dimension_variable, dimension_value, test_value, 
                                        var, 'incrementality', incrementality_value)
                    if calc_dict['lift']:
                        lift_value = compute_lift(test_value_mean, control_value_mean)
                        df = update_value(df, dimension_variable, dimension_value, test_value, 
                                            var, 'lift', lift_value)
                    
                    if calc_dict['significance']:
                        try:
                            control_value_std = get_value(df, dimension_variable, dimension_value, 
                                                        control_value, var, 'std')
                            test_value_std = get_value(df, dimension_variable, dimension_value, 
                                                    test_value, var, 'std')
                        except:
                            control_value_std = None
                            test_value_std = None
                        p_value = compute_significance(test_mean=test_value_mean, 
                                                test_std=test_value_std, 
                                            test_n=test_value_count, 
                                            control_mean=control_value_mean, 
                                            control_std=control_value_std, 
                                            control_n=control_value_count, 
                                            test_type='t-test')
                        df = update_value(df, dimension_variable, dimension_value, test_value,
                                        var, 'p_value', p_value)
            df_output = pd.concat([df_output, df[df[dimension_variable]==dimension_value]], axis=0)
            #df_output.loc[df_output.index.max() + 1] = np.nan
        df_output['target_group_tvc'] = df_output['target_group_tvc'].replace({control_value:'Control'})
        df_output = df_output.rename(columns=txn_mapping)
        df_output = df_output.rename(columns={dimension_variable:dimension_variable_name})
        txn_results_dict[f'{dimension_variable}'] = df_output.copy() 

        df = df.drop([f'{var}' for var in df.columns if var.startswith('std_')], axis=1)

    update_st_progress(st_progress, 5, 5, "Done")
    ops_efficiency_dict = {
    'overall': ops_efficiency_df,
    'channel_level': ops_efficiency_channel_df
    }

    final_dict = {}
    final_dict['Ops Efficiency'] = ops_efficiency_dict
    final_dict['Engagement'] = enagegement_dictionary_output
    final_dict['txns'] = txn_results_dict
    return final_dict
    


if __name__=='__main__':
    from data_utils.excel_writer import write_to_excel_dict_of_dict
    final_dict = run_post_campaign(yaml_file_path=yaml_file_path, 
                                   combine_variants=False)
    write_to_excel_dict_of_dict(
        dict=final_dict,
        path='diwali_catchall.xlsx'
    )

