from run_post_campaign import run_post_campaign
from data_utils.dbConnector_w_session import dbConnector_w_session
import yaml
import os

yaml_paths_dict = {
#'labour_day_acq': '202508_labour_day_pzn_adhoc_meatseafoodacq_upc_all_timeperiod_all.yaml',
#'labour_day_non_acq': '202508_labour_day_pzn_adhoc_notmeatseafoodacq_upc_all_timeperiod_all.yaml',
#'4oJ': '2025_40J_pzn_adhoc_all_upc_all_timeperiod_all.yaml',
#'Easter':'2025_easter_pzn_adhoc_all_upc_all_timeperiod_all.yaml',
#'JuneNSE': '2025_JuneNSE_pzn_adhoc_all_upc_all_timeperiod_all.yaml',
'MarchStockup': '2025_MarchStockup_pzn_adhoc_all_upc_all_timeperiod_all.yaml', #issue
#'MemorialDay': '2025_memorial_pzn_adhoc_upc_all_timeperiod_all.yaml',
#'NLP_shaws': '2025_NLP_pzn_adhoc_shaws_upc_all_timeperiod_all.yaml',
#'NLP_SW': '2025_NLP_pzn_adhoc_southwest_upc_all_timeperiod_all.yaml',
}

table_append_dict = {
 # create a dictionary of the form tmp table name: output_permanent_table_name   
 # all the contents of the tmp table will be written sequentially for
 # all yaml paths to respective permanent table names   
    'tvc_funnel_w_dimensions': 'gcp-abs-udco-mkbz-prod-prj-01.udco_ds_dem.2025_PZN_CRM_ANALYSIS_TXN',
    'email_engagement_64sqs': 'gcp-abs-udco-mkbz-prod-prj-01.udco_ds_dem.2025_PZN_CRM_ANALYSIS_EMAIL',
    'push_engagement_64sqs': 'gcp-abs-udco-mkbz-prod-prj-01.udco_ds_dem.2025_PZN_CRM_ANALYSIS_PUSH',
    'sms_engagement_64sqs': 'gcp-abs-udco-mkbz-prod-prj-01.udco_ds_dem.2025_PZN_CRM_ANALYSIS_SMS',
}

df_append_dict = {}

override_yaml_arguments_dict = {
    'sql_file_path_engagement_summary': 'SQL/post_campaign_engagement_cust_seg_summary.sql',
}

db_connector = dbConnector_w_session()

all_permanent_tables = [x for x in table_append_dict.values()] +\
[x for x in df_append_dict.values()]

all_permanent_table_dict = {x:True for x in all_permanent_tables}

for exp_name, yaml_file_path in yaml_paths_dict.items():
    print(exp_name)
    yaml_file_path = os.path.join('python/config', yaml_file_path)
    with open(yaml_file_path, 'r') as f:
        config = yaml.safe_load(f)
    final_output = run_post_campaign(yaml_file_path=yaml_file_path,
                               **override_yaml_arguments_dict)
    for tmp_table, permanent_table in table_append_dict.items():
        print(tmp_table)
        for x in ['email', 'push', 'sms']:
            if tmp_table.startswith(x):
                if config['engagement_dictionary'][f'{x}']['enabled']:
                    continue_loop=True
                else:
                    continue_loop=False
                    print(f'Skipping {x}')
            else:
                continue_loop=True
        if continue_loop:
            if all_permanent_table_dict[permanent_table]:
                print('creating')
                db_connector.run_query(f'''
                    create table {permanent_table} as
                    select '{exp_name}' as experiment_name, * from {tmp_table}''')
                all_permanent_table_dict[permanent_table] = False
            else:
                print('inserting')
                db_connector.run_query(f'''
                    insert into {permanent_table}
                    select '{exp_name}' as experiment_name, * from {tmp_table}
                    ''')
    break
    
    # for output_table_name, permanent_table in df_append_dict.items():
    #     output_table = final_output[output_table_name]    
    #     if all_permanent_table_dict[permanent_table]:
    #         db_connector.upload_to_bq(output_table,
    #                                   destination_table=permanent_table,
    #                                   if_exists='fail')
    #     else:
    #          db_connector.upload_to_bq(output_table,
    #                                   destination_table=permanent_table,
    #                                   if_exists='append')
    
    

    

    



