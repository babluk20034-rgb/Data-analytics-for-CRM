#shaws PZN Week 1

tvc_table_name = 'gcp-abs-udco-bsvw-prod-prj-01.aamp_ds_datascience.NLP_Shaws_SW_PRESPLIT_0623_CRM_HOLDOUT'
test_values = ['A+B']
control_value = 'C'

min_observation_date = '2025-07-22'
max_observation_date = '2025-07-28'

#engagement details

engagement_dictionary = {
    'email': {
        'enabled': True,
        'metric': 'click',
        'campaign_dates': ['2025-07-22','2025-07-22'],
        'delivery_labels': ['slot10_ecom-brand-pzn_bau_20250722',
                            'slot10_ecom-brand-pzn_bau_20250722']
    },
    'push': {
        'enabled': True,
        'metric': 'open',
        'campaign_dates': ['2025-07-23', '2025-07-28'],
        'delivery_labels': ['ecom-brand-pzn_crm-lower-prices-shaws-1a-bau-pzn-pn_wk30_2025_wed',
                            'ecom-brand-pzn_crm-lower-prices-shaws-2b-bau-pzn-pn_wk31_2025_mon']
    },
    'sms': {
        'enabled': True,
        'metric': 'click',
        'campaign_dates': ['2025-07-24'],
        'delivery_labels': ['txt_shw_alld_loyl_ahoc_07222025_ecom-brand-pzn_bau_lower_price',
                            'txt_sta_alld_loyl_ahoc_07222025_ecom-brand-pzn_bau_lower_price']
    }
}


tvc_table_filter = True
tvc_table_filter_condition="division_id = '33'"

### BTD ADHOC

tvc_table_name = 'gcp-abs-udco-bsvw-prod-prj-01.udco_ds_bizops.AUGUST_BTD_2025_CATCHALL'
test_values = ['A']
control_value = 'C'

min_observation_date = '2025-08-04'
max_observation_date = '2025-08-28'

#engagement details

engagement_dictionary = {
    'email': {
        'enabled': True,
        'metric': 'click',
        'campaign_dates': ['2025-08-07'],
        'delivery_labels': ['imc-snl_AugStockUp_BAU4X_NoSheerID',
                            'imc-snl_AugStockUp_BAU4X_Student',
                            'imc-snl_AugStockUp_BAU4X_StudentTeacher'],
        'test_delivery_labels': ["xx"]
    },
    'push': {
        'enabled': True,
        'metric': 'open',
        'campaign_dates': ['2025-08-04', '2025-08-11', '2025-08-19', '2025-08-25'],
        'delivery_labels': [
            'rmn-snl_august-national-sales-event-1-pn_wk32_2025_Mon',
'rmn-snl_august-national-sales-event-bau-clipped-2-pn_wk33_2025_Mon',
'rmn-snl_august-national-sales-event-bau-not-clipped-2-pn_wk33_2025_Mon',
'rmn-snl_august-national-sales-event-bau-clipped-3-pn_wk34_2025_Tue',
'rmn-snl_august-national-sales-event-bau-not-clipped-3-pn_wk34_2025_Tue',
'rmn-snl_august-national-sales-event-bau-4-pn_wk35_2025_Mon',
        ],
        'test_delivery_labels': []
    },
    'sms': {
        'enabled': False,
        'metric': 'click',
        'campaign_dates': ['2025-07-24'],
        'delivery_labels': ['txt_shw_alld_loyl_ahoc_07222025_ecom-brand-pzn_bau_lower_price',
                            'txt_sta_alld_loyl_ahoc_07222025_ecom-brand-pzn_bau_lower_price'],
        'test_delivery_labels': []
    }
}

tvc_table_filter = False
tvc_table_filter_condition="division_id = '33'"

only_print = True  # Set to True to only print the SQL queries without executing them

##BTD WSE

engagement_dictionary = {
    'email': {
        'enabled': True,
        'metric': 'click',
        'campaign_dates': ['2025-07-30','2025-08-06',
                           '2025-08-13','2025-08-20'],
        'delivery_labels': [#test
'Slot20_Loy_lty_WSE_BTD_20250730',
'Slot20_Loy_lty_WSE_BTD_VC_20250730',
'Slot20_Loy_lty_WSE_BTD_SOW_20250730',
'Slot21_Loy_Lty_WSE_BTD_20250801',
'Slot21_Loy_Lty_WSE_BTD_Shaws_20250801',
'Slot20_Loy_Lty_WSE_BTD_20250806',
'Slot20_Loy_Lty_WSE_BTD_SOW_20250806',
'Slot21_Loy_Lty_WSE_BTD_20250808',
'Slot21_Loy_Lty_WSE_BTD_SHAWS_20250808',
'Slot20_Loy_Lty_WSE_BTD_20250813',
'Slot21_Loy_Lty_WSE_BTD_20250815',
'Slot20_Loy_Lty_WSE_BTD_20250820',
'Slot20_Loy_Lty_WSE_BTD_SOW_20250820',
'Slot21_Loy_Lty_WSE_BTD_20250822',
'Slot21_Loy_Lty_WSE_BTD_SHAWS_NLP_20250822',
'Slot20_Loy_Lty_WSE_SEAAK_20250820',
#control
'Slot20_Loy_lty_WSE_20250730',
'Slot20_Loy_lty_WSE_SOW_20250730',
'Slot20_Loy_lty_WSE_Haggen_20250730',
'Slot21_Loy_lty_WSE_20250801',
'Slot21_Loy_lty_WSE_B_20250801',
'Slot21_Loy_lty_WSE_K_20250801',
'Slot21_Loy_lty_WSE_Shaws_20250801',

'Slot20_Loy_Lty_WSE_20250806',
'Slot20_Loy_Lty_WSE_SOW_20250806',
'Slot20_Loy_Lty_WSE_Haggen_20250806',
'Slot21_Loy_Lty_WSE_20250808',
'Slot21_Loy_Lty_WSE_SHAWS_20250808',
'Slot21_Loy_lty_WSE_B_20250808',
'Slot21_Loy_lty_WSE_k_20250808',

'Slot20_Loy_Lty_WSE_20250813',
'Slot20_Loy_Lty_WSE_SOW_NLP_20250813',
'Slot20_Loy_Lty_WSE_Haggen_20250813',
'Slot21_Loy_Lty_WSE_20250815',
'Slot21_Loy_lty_WSE_B_20250815',
'Slot21_Loy_Lty_WSE_SHAWS_NLP_20250815',
'Slot21_Loy_lty_WSE_K_20250815',

'Slot20_Loy_Lty_WSE_20250820',
'Slot20_Loy_Lty_WSE_SOW_20250820',
'Slot20_Loy_Lty_WSE_SEAAK_20250820',
'Slot21_Loy_Lty_WSE_20250822',
'Slot21_Loy_Lty_WSE_SHAWS_NLP_20250822',
'Slot21_Loy_lty_WSE_B_20250822',
'Slot21_Loy_lty_WSE_K_20250822',
],
        'test_delivery_labels': ['Slot20_Loy_lty_WSE_BTD_20250730',
'Slot20_Loy_lty_WSE_BTD_VC_20250730',
'Slot20_Loy_lty_WSE_BTD_SOW_20250730',
'Slot21_Loy_Lty_WSE_BTD_20250801',
'Slot21_Loy_Lty_WSE_BTD_Shaws_20250801',
'Slot20_Loy_Lty_WSE_BTD_20250806',
'Slot20_Loy_Lty_WSE_BTD_SOW_20250806',
'Slot21_Loy_Lty_WSE_BTD_20250808',
'Slot21_Loy_Lty_WSE_BTD_SHAWS_20250808',
'Slot20_Loy_Lty_WSE_BTD_20250813',
'Slot21_Loy_Lty_WSE_BTD_20250815',
'Slot20_Loy_Lty_WSE_BTD_20250820',
'Slot20_Loy_Lty_WSE_BTD_SOW_20250820',
'Slot21_Loy_Lty_WSE_BTD_20250822',
'Slot21_Loy_Lty_WSE_BTD_SHAWS_NLP_20250822',
'Slot20_Loy_Lty_WSE_SEAAK_20250820']
    },
    'push': {
        'enabled': False,
        'metric': 'open',
        'campaign_dates': ['2025-08-04', '2025-08-11', '2025-08-19', '2025-08-25'],
        'delivery_labels': [
            'rmn-snl_august-national-sales-event-1-pn_wk32_2025_Mon',
'rmn-snl_august-national-sales-event-bau-clipped-2-pn_wk33_2025_Mon',
'rmn-snl_august-national-sales-event-bau-not-clipped-2-pn_wk33_2025_Mon',
'rmn-snl_august-national-sales-event-bau-clipped-3-pn_wk34_2025_Tue',
'rmn-snl_august-national-sales-event-bau-not-clipped-3-pn_wk34_2025_Tue',
'rmn-snl_august-national-sales-event-bau-4-pn_wk35_2025_Mon',
        ],
        'test_delivery_labels': []
    },
    'sms': {
        'enabled': False,
        'metric': 'click',
        'campaign_dates': ['2025-07-24'],
        'delivery_labels': ['txt_shw_alld_loyl_ahoc_07222025_ecom-brand-pzn_bau_lower_price',
                            'txt_sta_alld_loyl_ahoc_07222025_ecom-brand-pzn_bau_lower_price'],
        'test_delivery_labels': []
    }
}

tvc_table_filter = False
tvc_table_filter_condition="division_id = '33'"



####LABOURDAY CATCHALL


## SET CAMPAIGN DETAILS ###
tvc_table_name = 'gcp-abs-udco-bsvw-prod-prj-01.udco_ds_bizops.Labor_Day_2025_CATCHALL'
test_values = ['A']
control_value = 'C'

min_observation_date = '2025-08-27'
max_observation_date = '2025-09-01'

upc_level = False

#engagement details



engagement_dictionary = {
    'email': {
        'enabled': True,
        'metric': 'click',
        'campaign_dates': ['2025-08-29'],
        'delivery_labels': [#test
'Slot45_ecom-snl-crm_LaborDay_BAU_20250828',
'Slot45_ecom-snl-crm_LaborDay_PZNCatchall_20250828',
'Slot45_ecom-snl-crm_LaborDay_PZNDealSeeker_20250828',
'Slot45_ecom-snl-crm_LaborDay_PZNNonDealSeeker_20250828',
],
        'test_delivery_labels': []
    },
    'push': {
        'enabled': True,
        'metric': 'open',
        'campaign_dates': ['2025-08-28'],
        'delivery_labels': [
            'loy-snl-pzn_labor-day-pzn-bau-v1-ecom-pn_wk35_2025_Thu',
'loy-snl-pzn_labor-day-pzn-bau-v2-non-ecom-pn_wk35_2025_Thu',
'loy-snl-pzn_labor-day-pzn-bau-v3-deal-seekers-ecom-pn_wk35_2025_Thu',
'loy-snl-pzn_labor-day-pzn-bau-v4-deal-seekers-non-ecom-pn_wk35_2025_Thu',
'loy-snl-pzn_labor-day-pzn-bau-v5-non-deal-seekers-ecom-pn_wk35_2025_Thu',
'loy-snl-pzn_labor-day-pzn-bau-v6-non-deal-seekers-non-ecom-pn_wk35_2025_Thu',
        ],
        'test_delivery_labels': []
    },
    'sms': {
        'enabled': True,
        'metric': 'click',
        'campaign_dates': ['2025-08-27'],
        'delivery_labels': ['alld_loyl_ahoc_08242025_loy-snl-pzn_bau_all',
'alld_loyl_ahoc_08242025_loy-snl-pzn_dealseeker_b4u',
'alld_loyl_ahoc_08242025_loy-snl-pzn_dealseeker_nonb4u',
'alld_loyl_ahoc_08242025_loy-snl-pzn_non_dealseeker'],
        'test_delivery_labels': []
    }
}

tvc_table_filter = False
tvc_table_filter_condition="division_id = '33'"

only_print = False  # Set to True to only print the SQL queries without executing them


##Labour Day PZN


