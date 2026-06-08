import sqlite3
import pandas as pd
import numpy as np

def run_sql_analysis():
    print("Setting up SQL database and loading transactions...")
    # Load dataset
    df = pd.read_csv('data/transactions.csv')
    
    # Connect to in-memory SQLite database
    conn = sqlite3.connect(':memory:')
    df.to_sql('transactions', conn, index=False, if_exists='replace')
    
    # ----------------------------------------------------
    # 1. RFM Analysis using SQL
    # ----------------------------------------------------
    print("\n--- Running RFM Analysis in SQL ---")
    rfm_query = """
    WITH customer_rfm_raw AS (
        SELECT 
            customer_id,
            region,
            -- SQLite doesn't have DATEDIFF, so we use JulianDay difference
            -- We assume the 'current' date is one day after the max date in the database
            CAST(JulianDay((SELECT MAX(order_date) FROM transactions) || ' 23:59:59') - JulianDay(MAX(order_date)) AS INT) + 1 AS recency,
            COUNT(DISTINCT order_id) AS frequency,
            SUM(amount) AS monetary
        FROM transactions
        GROUP BY customer_id
    ),
    rfm_scores AS (
        SELECT 
            customer_id,
            region,
            recency,
            frequency,
            monetary,
            -- Recency: lower is better, so rank in reverse (descending order of days)
            NTILE(5) OVER (ORDER BY recency DESC) AS r_score,
            -- Frequency: higher is better
            NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
            -- Monetary: higher is better
            NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
        FROM customer_rfm_raw
    )
    SELECT 
        customer_id,
        region,
        recency,
        frequency,
        monetary,
        r_score,
        f_score,
        m_score,
        (r_score || f_score || m_score) AS rfm_cell,
        CAST((r_score + f_score + m_score) / 3.0 AS REAL) AS rfm_score
    FROM rfm_scores;
    """
    
    rfm_df = pd.read_sql_query(rfm_query, conn)
    print("Sample SQL RFM output:")
    print(rfm_df.head())
    
    # ----------------------------------------------------
    # 2. Cohort Analysis using SQL
    # ----------------------------------------------------
    print("\n--- Running Cohort Analysis in SQL ---")
    cohort_query = """
    WITH cohort_lookup AS (
        -- Step 1: Find the first purchase date for each customer (cohort month)
        SELECT 
            customer_id,
            STRFTIME('%Y-%m', MIN(order_date)) AS cohort_month
        FROM transactions
        GROUP BY customer_id
    ),
    order_periods AS (
        -- Step 2: Map each transaction to its order month and cohort month
        SELECT 
            t.customer_id,
            c.cohort_month,
            STRFTIME('%Y-%m', t.order_date) AS order_month
        FROM transactions t
        JOIN cohort_lookup c ON t.customer_id = c.customer_id
    ),
    cohort_diff AS (
        -- Step 3: Calculate the month difference (period) between order month and cohort month
        -- SQLite doesn't support easy interval math, so we parse year and month
        SELECT 
            customer_id,
            cohort_month,
            order_month,
            (CAST(SUBSTR(order_month, 1, 4) AS INT) - CAST(SUBSTR(cohort_month, 1, 4) AS INT)) * 12 +
            (CAST(SUBSTR(order_month, 6, 2) AS INT) - CAST(SUBSTR(cohort_month, 6, 2) AS INT)) AS period
        FROM order_periods
    ),
    cohort_counts AS (
        -- Step 4: Count unique customers in each cohort and period
        SELECT 
            cohort_month,
            period,
            COUNT(DISTINCT customer_id) AS active_customers
        FROM cohort_diff
        GROUP BY cohort_month, period
    ),
    cohort_sizes AS (
        -- Step 5: Get the size of each cohort (customers active in period 0)
        SELECT 
            cohort_month,
            active_customers AS cohort_size
        FROM cohort_counts
        WHERE period = 0
    )
    -- Step 6: Select data with retention rate
    SELECT 
        cc.cohort_month,
        cs.cohort_size,
        cc.period,
        cc.active_customers,
        ROUND(CAST(cc.active_customers AS REAL) / cs.cohort_size * 100, 2) AS retention_rate
    FROM cohort_counts cc
    JOIN cohort_sizes cs ON cc.cohort_month = cs.cohort_month
    ORDER BY cc.cohort_month, cc.period;
    """
    
    cohort_df = pd.read_sql_query(cohort_query, conn)
    print("Sample SQL Cohort output:")
    print(cohort_df.head(15))
    
    conn.close()
    return rfm_df, cohort_df

if __name__ == '__main__':
    run_sql_analysis()
