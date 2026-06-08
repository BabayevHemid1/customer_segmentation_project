import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Customer Segmentation & Cohort Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium card designs
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 8px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        text-align: center;
        margin-bottom: 20px;
    }
    .metric-value {
        font-size: 28px;
        font-weight: bold;
        color: #1a73e8;
    }
    .metric-label {
        font-size: 14px;
        color: #5f6368;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
</style>
""", unsafe_allow_html=True)

# Load data and cache it
@st.cache_data
def load_data():
    df = pd.read_csv('data/transactions.csv')
    df['order_date'] = pd.to_datetime(df['order_date'])
    return df

try:
    df = load_data()
except Exception as e:
    st.error("Error loading transactions.csv. Did you run data_generator.py first?")
    st.stop()

# Sidebar filters
st.sidebar.title("Dashboard Filters")
st.sidebar.write("Refine the data segments:")

# Date Range Filter
min_date = df['order_date'].min().to_pydatetime()
max_date = df['order_date'].max().to_pydatetime()
start_date, end_date = st.sidebar.slider(
    "Date Range",
    min_value=min_date,
    max_value=max_date,
    value=(min_date, max_date),
    format="YYYY-MM-DD"
)

# Region filter
regions = sorted(df['region'].unique())
selected_regions = st.sidebar.multiselect("Regions", regions, default=regions)

# Sales channel filter
channels = sorted(df['sales_channel'].unique())
selected_channels = st.sidebar.multiselect("Sales Channels", channels, default=channels)

# Apply filters
filtered_df = df[
    (df['order_date'] >= pd.to_datetime(start_date)) &
    (df['order_date'] <= pd.to_datetime(end_date)) &
    (df['region'].isin(selected_regions)) &
    (df['sales_channel'].isin(selected_channels))
]

# Title
st.title("📊 Customer Segmentation & Cohort Analytics Dashboard")
st.markdown("---")

if filtered_df.empty:
    st.warning("No data matches the selected filters. Please expand your filter selection.")
    st.stop()

# Helper function to calculate RFM
def calculate_rfm(data):
    # Base snapshot date (1 day after max date in dataset)
    snapshot_date = data['order_date'].max() + pd.Timedelta(days=1)
    
    rfm = data.groupby('customer_id').agg({
        'order_date': lambda x: (snapshot_date - x.max()).days,
        'order_id': 'count',
        'amount': 'sum'
    }).rename(columns={
        'order_date': 'Recency',
        'order_id': 'Frequency',
        'amount': 'Monetary'
    })
    
    # Assign scores from 1 to 5 using qcut (quantile cut)
    # Handle duplicates by adding tiny jitter or grouping
    for col in ['Recency', 'Frequency', 'Monetary']:
        if col == 'Recency':
            # Lower recency is better (1 is worse, 5 is best)
            rfm['R_Score'] = pd.qcut(rfm[col], 5, labels=[5, 4, 3, 2, 1], duplicates='drop')
        elif col == 'Frequency':
            # Higher frequency is better. Frequency might have few unique values, so we use rank-based qcut
            rfm['F_Score'] = pd.qcut(rfm[col].rank(method='first'), 5, labels=[1, 2, 3, 4, 5])
        else:
            # Higher monetary is better
            rfm['M_Score'] = pd.qcut(rfm[col], 5, labels=[1, 2, 3, 4, 5])
            
    # Convert scores to int
    rfm['R_Score'] = rfm['R_Score'].astype(int)
    rfm['F_Score'] = rfm['F_Score'].astype(int)
    rfm['M_Score'] = rfm['M_Score'].astype(int)
    
    # Define Segment logic
    def segment_customer(row):
        r = row['R_Score']
        f = row['F_Score']
        m = row['M_Score']
        
        if r >= 4 and f >= 4:
            return "Champions"
        elif r >= 3 and f >= 3:
            return "Loyal Customers"
        elif r >= 3 and f < 3:
            return "Recent Customers"
        elif r < 3 and r >= 2 and f >= 3:
            return "Need Attention"
        elif r < 3 and f < 3 and r >= 2:
            return "About to Sleep"
        else:
            return "Hibernating / Lost"

    rfm['Segment'] = rfm.apply(segment_customer, axis=1)
    return rfm

# Helper function to calculate Cohort Retention
def calculate_cohorts(data):
    # Make a copy and parse month
    c_df = data.copy()
    c_df['order_month'] = c_df['order_date'].dt.to_period('M')
    
    # Find cohort month (first purchase month per customer)
    c_df['cohort_month'] = c_df.groupby('customer_id')['order_date'].transform('min').dt.to_period('M')
    
    # Calculate group dimensions
    cohort_group = c_df.groupby(['cohort_month', 'order_month']).agg(
        total_customers=('customer_id', 'nunique')
    ).reset_index()
    
    # Period diff in months
    cohort_group['period'] = (cohort_group['order_month'] - cohort_group['cohort_month']).apply(lambda x: x.n)
    
    # Pivot cohort table
    cohort_pivot = cohort_group.pivot(index='cohort_month', columns='period', values='total_customers')
    
    # Cohort sizes (month 0 counts)
    cohort_sizes = cohort_pivot.iloc[:, 0]
    
    # Calculate retention percentage
    retention = cohort_pivot.divide(cohort_sizes, axis=0) * 100
    
    return cohort_pivot, retention, cohort_sizes

# Pre-calculate RFM and Cohorts on filtered data
rfm_df = calculate_rfm(filtered_df)
cohort_raw, cohort_retention, cohort_sizes = calculate_cohorts(filtered_df)

# Navigation tabs
tab_kpis, tab_rfm, tab_cohorts, tab_lookup = st.tabs([
    "📈 Overview & KPIs", 
    "🎯 RFM Customer Segmentation", 
    "🔄 Cohort Retention Analysis",
    "🔍 Customer Lookup"
])

# ----------------------------------------------------
# TAB 1: OVERVIEW & KPIS
# ----------------------------------------------------
with tab_kpis:
    st.subheader("Business Metrics Summary")
    
    # Metrics calculations
    total_sales = filtered_df['amount'].sum()
    unique_cust = filtered_df['customer_id'].nunique()
    total_orders = filtered_df['order_id'].nunique()
    avg_order_value = total_sales / total_orders if total_orders > 0 else 0
    repeat_rate = (rfm_df['Frequency'] > 1).sum() / unique_cust * 100 if unique_cust > 0 else 0
    
    # Metric cards display
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="metric-card"><p class="metric-label">Total Revenue</p><p class="metric-value">${total_sales:,.2f}</p></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><p class="metric-label">Unique Customers</p><p class="metric-value">{unique_cust:,}</p></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card"><p class="metric-label">Avg. Order Value</p><p class="metric-value">${avg_order_value:.2f}</p></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-card"><p class="metric-label">Repeat Purchase Rate</p><p class="metric-value">{repeat_rate:.1f}%</p></div>', unsafe_allow_html=True)

    st.markdown("### Sales Distributions")
    col_left, col_right = st.columns(2)
    
    with col_left:
        # Sales by Region
        region_sales = filtered_df.groupby('region')['amount'].sum().reset_index()
        fig_region = px.pie(
            region_sales, 
            values='amount', 
            names='region', 
            title="Revenue Contribution by Region",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_region.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_region, use_container_width=True)
        
    with col_right:
        # Sales by Product Category
        cat_sales = filtered_df.groupby('category')['amount'].sum().reset_index()
        fig_cat = px.bar(
            cat_sales.sort_values(by='amount', ascending=True), 
            x='amount', 
            y='category', 
            orientation='h',
            title="Revenue by Product Category",
            labels={'amount': 'Total Revenue ($)', 'category': 'Product Category'},
            color='category',
            color_discrete_sequence=px.colors.qualitative.Safe
        )
        st.plotly_chart(fig_cat, use_container_width=True)

# ----------------------------------------------------
# TAB 2: RFM CUSTOMER SEGMENTATION
# ----------------------------------------------------
with tab_rfm:
    st.subheader("RFM Customer Segments")
    st.markdown("""
        RFM analysis groups customers based on:
        - **Recency (R)**: Days since last purchase (lower is better)
        - **Frequency (F)**: Total number of orders (higher is better)
        - **Monetary (M)**: Total transaction value (higher is better)
    """)
    
    # Segment Counts
    segment_counts = rfm_df['Segment'].value_counts().reset_index()
    segment_counts.columns = ['Segment', 'Count']
    segment_counts['Percentage'] = (segment_counts['Count'] / segment_counts['Count'].sum() * 100).round(1)
    
    col_s1, col_s2 = st.columns([2, 1])
    
    with col_s1:
        # Treemap of Segments
        fig_tree = px.treemap(
            segment_counts, 
            path=['Segment'], 
            values='Count',
            title="Customer Segment Distribution",
            color='Segment',
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        st.plotly_chart(fig_tree, use_container_width=True)
        
    with col_s2:
        # Segment counts table
        st.write("### Segment Statistics Summary")
        st.dataframe(segment_counts, use_container_width=True, hide_index=True)

    st.markdown("### Behavioral Stats per Customer Segment")
    # Average R, F, M metrics for each segment
    segment_stats = rfm_df.groupby('Segment').agg({
        'Recency': 'mean',
        'Frequency': 'mean',
        'Monetary': 'mean'
    }).round(1).reset_index()
    
    st.dataframe(
        segment_stats.rename(columns={
            'Recency': 'Avg Recency (Days)',
            'Frequency': 'Avg Frequency (Orders)',
            'Monetary': 'Avg Spend ($)'
        }), 
        use_container_width=True,
        hide_index=True
    )
    
    # Scatter Plot
    st.markdown("### Multi-Dimensional Customer Spend Profile")
    fig_scatter = px.scatter(
        rfm_df.reset_index(),
        x='Recency',
        y='Monetary',
        size='Frequency',
        color='Segment',
        title="Customer Segmentation Plot (Recency vs. Spend)",
        labels={'Recency': 'Recency (Days since last order)', 'Monetary': 'Monetary (Total Spend $)'},
        hover_data=['customer_id'],
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

# ----------------------------------------------------
# TAB 3: COHORT RETENTION ANALYSIS
# ----------------------------------------------------
with tab_cohorts:
    st.subheader("Cohort Retention Analysis")
    st.markdown("""
        **Cohort Retention Heatmap** shows the percentage of customers who return to buy in subsequent months 
        following their first purchase month (Period 0).
    """)
    
    # Format Cohort indices for heatmap
    cohort_retention.index = cohort_retention.index.astype(str)
    
    # Build Heatmap using Plotly
    z_data = cohort_retention.values
    x_data = [f"M{col}" for col in cohort_retention.columns]
    y_data = cohort_retention.index.tolist()
    
    # Creating custom text for hover labels
    hover_text = []
    for i, row in enumerate(z_data):
        hover_row = []
        for j, val in enumerate(row):
            if not np.isnan(val):
                cohort_month = y_data[i]
                cohort_size = int(cohort_sizes.iloc[i])
                num_customers = int(cohort_raw.values[i, j])
                hover_row.append(
                    f"Cohort: {cohort_month}<br>"
                    f"Cohort Size: {cohort_size} customers<br>"
                    f"Period: Month {j}<br>"
                    f"Active Customers: {num_customers}<br>"
                    f"Retention Rate: {val:.2f}%"
                )
            else:
                hover_row.append("")
        hover_text.append(hover_row)

    fig_heat = go.Figure(data=go.Heatmap(
        z=z_data,
        x=x_data,
        y=y_data,
        colorscale='Viridis',
        zmin=0,
        zmax=100,
        hoverinfo='text',
        text=hover_text,
        colorbar=dict(title="Retention %")
    ))
    
    fig_heat.update_layout(
        title="Month-over-Month Cohort Retention (%)",
        xaxis=dict(title="Periods (Months since sign-up)", side="bottom"),
        yaxis=dict(title="Cohort Month (First Purchase Month)", autorange="reversed"),
        height=550
    )
    
    st.plotly_chart(fig_heat, use_container_width=True)

# ----------------------------------------------------
# TAB 4: CUSTOMER LOOKUP
# ----------------------------------------------------
with tab_lookup:
    st.subheader("Individual Customer Profile Search")
    
    # Input selection
    search_ids = sorted(rfm_df.index.unique())
    selected_customer = st.selectbox("Select Customer ID", search_ids)
    
    if selected_customer:
        # Customer RFM Stats
        cust_profile = rfm_df.loc[selected_customer]
        st.markdown(f"### Profile Summary for **{selected_customer}**")
        
        col_c1, col_c2, col_c3, col_c4 = st.columns(4)
        with col_c1:
            st.metric("Segment Label", cust_profile['Segment'])
        with col_c2:
            st.metric("Last Active (Days Ago)", int(cust_profile['Recency']))
        with col_c3:
            st.metric("Total Order Count", int(cust_profile['Frequency']))
        with col_c4:
            st.metric("Total Lifetime Spend", f"${cust_profile['Monetary']:,.2f}")
            
        # Purchase history
        st.markdown("### Order History Transactions")
        cust_tx = filtered_df[filtered_df['customer_id'] == selected_customer].sort_values(by='order_date', ascending=False)
        st.dataframe(
            cust_tx[['order_id', 'order_date', 'category', 'amount', 'sales_channel', 'region']], 
            use_container_width=True, 
            hide_index=True
        )
