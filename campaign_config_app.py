import streamlit as st
import yaml
from datetime import date
import os
import sys
import pandas as pd
import plotly.express as px


from run_post_campaign import run_post_campaign

sys.path.append('python/')
from data_utils.txn_summary_field_mapping import txn_mapping
st.title("Post Campaign Analysis")



if st.session_state.get('button_pressed_ever') is None:
    st.session_state.output_dict = None
    st.session_state.yaml_file_path = None

def handle_button_click():
    st.session_state.button_pressed_ever = True

st_progress = st.progress(0)
#@st.cache_data(show_spinner=False)
def post_campaign_runner(yaml_file_path, _st_progress=st_progress):
    output_dict = run_post_campaign(yaml_file_path=yaml_file_path, 
                                    st_progress=_st_progress)
    _st_progress.empty()
    return output_dict

# --- SIDEBAR ---
with st.sidebar:
    upload_type = st.radio("Select Config Type", ["Upload", "Define Parameters"])
    if upload_type == "Upload":
        st.subheader("Upload Existing YAML Config")
        uploaded_yaml = st.file_uploader("Upload YAML Config", type=["yaml", "yml"])
        uploaded_yaml_content = None
        if uploaded_yaml is not None:
            uploaded_yaml_content = uploaded_yaml.read().decode("utf-8")
            uploaded_yaml_path = os.path.join("python/config/uploaded/", uploaded_yaml.name)
            with open(uploaded_yaml_path, "w") as f:
                f.write(uploaded_yaml_content)
            st.success("YAML file uploaded!")
    else:
        st.header("OR ADD Campaign Parameters")
        audience_type = st.radio("Select Audience Type", ["PZN", "Catchall"])
        st.subheader("SQL File Paths")
        if audience_type == "PZN":
            sql_file_path_tvc = 'SQL/post_campaign_tvc_pzn.sql'
        elif audience_type == "Catchall":
            sql_file_path_tvc = 'SQL/post_campaign_tvc_catchall.sql'
        sql_file_path_funnel = "SQL/post_campaign_tvc_funnel_w_dimensions.sql"
        sql_file_path_engagement = "SQL/post_campaign_engagement.sql"
        sql_file_path_txn_summary = "SQL/post_campaign_txn_summary.sql"
        sql_file_path_engagement_summary = "SQL/post_campaign_engagement_summary.sql"
        sql_file_path_ops_efficiency = "SQL/post_campaign_ops_efficiency.sql"
        tvc_table_name = st.text_input("TVC Table Name")
        test_values = st.text_input("Test Values (comma separated)", "A,B,C")
        combine_variants = st.checkbox("Combine Variants", value=False)
        control_value = st.text_input("Control Value", "D")
        min_observation_date = st.date_input("Min Observation Date", date(2025,8,27))
        max_observation_date = st.date_input("Max Observation Date", date(2025,9,1))
        upc_level = st.checkbox("UPC Level", value=False)
        if upc_level:
            upc_table_query = st.text_area("UPC Table Query", "select upc_id from ...")
        else:
            upc_table_query = ""
        tvc_table_filter = st.checkbox("TVC Table Filter", value=False)
        if tvc_table_filter:
            tvc_table_filter_condition = st.text_input("TVC Table Filter Condition", "division_id = '33'")
        else:
            tvc_table_filter_condition = ""
        only_print = st.checkbox("Only Print SQL", value=False)
        st.subheader("Engagement Dictionary")
        channels = ["email", "push", "sms"]
        engagement_dictionary = {}
        for channel in channels:
            with st.expander(f"{channel.title()} Channel"):
                enabled = st.checkbox(f"Enable {channel.title()}", value=False, key=f"enabled_{channel}")
                metric = st.text_input(f"{channel.title()} Metric", "click" if channel!="push" else "open", key=f"metric_{channel}")
                campaign_dates = st.text_input(f"{channel.title()} Campaign Dates (comma separated)", key=f"dates_{channel}")
                delivery_labels = st.text_area(f"{channel.title()} Delivery Labels (one per line)", key=f"labels_{channel}")
                test_delivery_labels = ''
                engagement_dictionary[channel] = {
                    "enabled": enabled,
                    "metric": metric,
                    "campaign_dates": [d.strip() for d in campaign_dates.split(",") if d.strip()],
                    "delivery_labels": [l.strip() for l in delivery_labels.split("\n") if l.strip()],
                    "test_delivery_labels": [l.strip() for l in test_delivery_labels.split("\n") if l.strip()]
                }
    
    run_analysis = st.button("Run Analysis", on_click=handle_button_click)
    #print(run_analysis)


if run_analysis and upload_type == "Define Parameters":
    print('here')
    config = {
                "sql_file_path_tvc": sql_file_path_tvc,
                "sql_file_path_funnel": sql_file_path_funnel,
                "sql_file_path_engagement": sql_file_path_engagement,
                "sql_file_path_txn_summary": sql_file_path_txn_summary,
                "sql_file_path_engagement_summary": sql_file_path_engagement_summary,
                "sql_file_path_ops_efficiency": sql_file_path_ops_efficiency,
                "tvc_table_name": tvc_table_name,
                "test_values": [v.strip() for v in test_values.split(",") if v.strip()],
                "combine_variants": combine_variants,
                "control_value": control_value,
                "min_observation_date": str(min_observation_date),
                "max_observation_date": str(max_observation_date),
                "upc_level": upc_level,
                "upc_table_query": upc_table_query,
                "engagement_dictionary": engagement_dictionary,
                "tvc_table_filter": tvc_table_filter,
                "tvc_table_filter_condition": tvc_table_filter_condition,
                "only_print": only_print,
                "audience_type": audience_type
            }
    yaml_str = yaml.dump(config, sort_keys=False, allow_unicode=True)
    yaml_file_path = os.path.join("python/config", f"campaign_config_{audience_type.lower()}_{date.today().isoformat()}.yaml")
    with open(yaml_file_path, "w") as f:
        f.write(yaml_str)
        f.close()
elif run_analysis and upload_type == "Upload":
    yaml_file_path = uploaded_yaml_path


# --- MAIN PAGE ---
tab_ops_efficiency, tab_engagmenet, tab_txn_summary, tab_config_file = st.tabs(["Ops Efficiency", "Engagement", "Transaction Summary",
                                                            "Config"])

def display_dataframe_selector(df_dict):
    """
    Generates a Streamlit dropdown and displays the selected DataFrame.

    Args:
        df_dict (dict): A dictionary where keys are strings (dropdown labels)
                        and values are pandas DataFrames.

    Returns:
        pandas.DataFrame: The DataFrame selected by the user.
    """
    # Create a dropdown menu using the dictionary keys
    selected_key = st.selectbox('Select a DataFrame:', list(df_dict.keys()))
    
    # Get the selected dataframe from the dictionary
    selected_df = df_dict[selected_key]
    
    # Display the selected dataframe
    st.write(f"Displaying **{selected_key}**:")
    st.dataframe(selected_df)
    
    return selected_df

def plot_stacked_bar(long_df, x, y, color):
    fig = px.bar(long_df, x=x, y=y, color=color)
    return fig

def plot_line_chart(df, x, y, color=None):
    fig = px.line(df, x=x, y=y, color=color)
    return fig

if run_analysis:
        print(yaml_file_path)
        st.session_state.yaml_file_path = yaml_file_path
        output_dict = post_campaign_runner(yaml_file_path=st.session_state.yaml_file_path)
        st.session_state.output_dict = output_dict
        

with tab_engagmenet:
    if st.session_state.output_dict is not None:
        #st.write("Select Engagement Channel:")
        d_engagement = st.session_state.output_dict["Engagement"]
        
        selected_key = st.selectbox('Select Channel:', list(d_engagement.keys()),
                                    index=0, key='engagement_selectbox',
                                    width=100)
        df_engagement = d_engagement[selected_key]
        df_engagement = df_engagement.drop(columns=['check','check2'])
        send_dates = df_engagement['send_date'].unique()
        send_dates = [pd.to_datetime(x) for x in send_dates if x!= 'All Dates']

        if len(send_dates)>1:
            df_plot = df_engagement[df_engagement['send_date'] != 'All Dates']
            df_plot = df_plot[df_plot['target_group_tvc'] != 'Control']

            fig = plot_line_chart(df_plot, x='send_date', y='KPI', color='target_group_tvc')
            st.plotly_chart(fig)

        st.dataframe(df_engagement, hide_index=True)

with tab_ops_efficiency:
    if st.session_state.output_dict is not None:
        #st.write("Select Efficieny Granularity")
        d_engagement = st.session_state.output_dict["Ops Efficiency"]
        selected_key = st.selectbox('Select Granularity:', list(d_engagement.keys()),
                                    index=0, key='ops_efficiency_selectbox')
        df_engagement = d_engagement[selected_key]
        fig = plot_stacked_bar(df_engagement, x='target_group', y='percentage_within_group', 
                               color='channel_ops_3')
        st.plotly_chart(fig)
        st.dataframe(df_engagement, hide_index=True)

with tab_txn_summary:
    if st.session_state.output_dict is not None:
        #st.write("Select Dimension for Transaction Summary")
        d_txns = st.session_state.output_dict["txns"]
        selected_key = st.selectbox('Select Dimension', list(d_txns.keys()),
                                    index=0, key='txns_selectbox')
        
        df_txns = d_txns[selected_key].dropna(how='all')
        st.write(f'Incrementality Summary')
        txn_kpis_netsales = st.checkbox('Net Sales', value=True, key='txn_kpis_netsales')
        txn_kpis_units = st.checkbox('Units Sales', value=False, key='txn_kpis_units')
        txn_kpis_buyingHH = st.checkbox('Buying HH', value=False, key='buying_hh_units')
        
        kpi_cols = []
        base_cols = ['{}_incrementality', '{}_lift', '{}_p_value']
        if txn_kpis_netsales:
            for col in base_cols:
                kpi_cols.append(col.format('net_sales_per_hh'))
        
        if txn_kpis_units:
            for col in base_cols:
                kpi_cols.append(col.format('units_per_hh'))

        kpi_cols_new = [txn_mapping.get(key) for key in kpi_cols]
        
        kpi_cols_existing = [col for col in kpi_cols if col not in txn_mapping.keys()]
        
        kpi_cols_new = kpi_cols_new+kpi_cols_existing
        kpi_cols_new = [x for x in kpi_cols_new if x is not None]

        df_txns_summary = df_txns[[selected_key, 'target_group_tvc']+kpi_cols_new]
        df_txns_summary = df_txns_summary[df_txns_summary['target_group_tvc'] != 'Control']
        st.dataframe(df_txns_summary, hide_index=True)
        st.write(f'Detailed Metrics')
        st.dataframe(df_txns, hide_index=True)
        #st.dataframe(df_txns, hide_index=True)

# with tab_ops_efficiency:
#     st.dataframe(output_dict["ops_efficiency_df"] if output_dict is not None else pd.DataFrame())

# with tab_txn_summary:
#     st.dataframe(output_dict["txn_summary_df"] if output_dict is not None else pd.DataFrame())

with tab_config_file:
        if st.session_state.yaml_file_path is not None:
            with open(st.session_state.yaml_file_path, "r") as file:
                config_data = yaml.safe_load(file)
            yaml_dump = yaml.dump(config_data, default_flow_style=False, sort_keys=False, 
                                  allow_unicode=True)
            st.write("YAML Content (as text):")
            st.code(yaml_dump, language="yaml")
            yaml_bytes = yaml_dump.encode('utf-8')
            st.download_button(
                label="Download YAML Config",
                data=yaml_bytes,
                file_name=os.path.basename(st.session_state.yaml_file_path)),
        else:
            st.write("No YAML configuration file available.")
    
    




        
