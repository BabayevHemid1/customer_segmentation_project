# Customer Segmentation & Cohort Retention Analytics

SQL and Python project that segments retail customers with RFM scoring and tracks cohort retention.

## Business question
Which customers should marketing retain, reactivate, or stop overspending on?

## Dataset
- Synthetic retail transactions for portfolio use
- 5,299 orders
- 1,500 customers
- Period: 2024-01-01 to 2025-12-31
- Regions: Baku, Ganja, Sumqayit, Lankaran

This is demonstration data, not a real company extract.

## What I did
1. Generated a reproducible transaction dataset
2. Loaded the data into SQLite
3. Calculated RFM metrics with SQL CTEs and `NTILE(5)`
4. Built cohort retention tables by first purchase month
5. Published the results in a Streamlit dashboard with region and channel filters

## Key insights from the sample data
- Baku produces the largest share of revenue: about 850K of 1.39M total.
- Champions and Loyal customers are about 35% of the customer base and about 77% of revenue.
- Average month-1 retention is about 12.9%, so most customers do not return in the next month.
- Lankaran has the lowest revenue, which makes it a weaker expansion priority than Baku, Ganja, or Sumqayit.

## Stack
- SQL (SQLite, CTEs, window functions)
- Python, Pandas
- Streamlit, Plotly

## Project structure
```text
customer_segmentation_project/
├── data/transactions.csv
├── data_generator.py
├── analysis.py
├── app.py
├── requirements.txt
└── README.md
```

## How to run
```bash
git clone https://github.com/BabayevHemid1/customer_segmentation_project.git
cd customer_segmentation_project
pip install -r requirements.txt
python data_generator.py
streamlit run app.py
```

The CSV is already included. Run `data_generator.py` only if you want to recreate the sample.

## SQL example
```sql
WITH customer_rfm_raw AS (
    SELECT
        customer_id,
        CAST(JulianDay((SELECT MAX(order_date) FROM transactions) || ' 23:59:59') - JulianDay(MAX(order_date)) AS INT) + 1 AS recency,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(amount) AS monetary
    FROM transactions
    GROUP BY customer_id
)
SELECT
    customer_id,
    recency,
    frequency,
    monetary,
    NTILE(5) OVER (ORDER BY recency DESC) AS r_score,
    NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
    NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
FROM customer_rfm_raw;
```

## Author
Hamid Babayev  
Full Stack Developer & Data Analyst  
LinkedIn: [linkedin.com/in/hbabayev28](https://linkedin.com/in/hbabayev28/)  
GitHub: [github.com/BabayevHemid1](https://github.com/BabayevHemid1)
