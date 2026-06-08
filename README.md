# Customer Segmentation & Cohort Retention Analytics

This repository contains an end-to-end Data Analytics project designed to help businesses optimize customer retention and marketing spend. The project utilizes **Python (Pandas, Plotly, Streamlit)** and **SQL** to perform **RFM (Recency, Frequency, Monetary) Segmentation** and **Cohort Retention Analysis** on two years of transaction records.

## Project Structure
```
customer_segmentation_project/
├── data/
│   └── transactions.csv      # Generated transactions dataset (10,000+ orders)
├── data_generator.py          # Python script to generate realistic customer data
├── analysis.py                # SQL and Python calculations engine (CTEs, Window Functions)
├── app.py                     # Premium Streamlit interactive dashboard
├── requirements.txt           # Python dependency packages
└── README.md                  # Project documentation (recruiter-ready)
```

---

## 🎯 Business Methodology

### 1. RFM Segmentation
RFM analysis is a marketing technique used to analyze customer behavior and group customers based on:
- **Recency (R)**: How recently did the customer purchase? (Lower is better)
- **Frequency (F)**: How often do they purchase? (Higher is better)
- **Monetary (M)**: How much do they spend? (Higher is better)

Using SQL window functions, customers are ranked into quantiles (1 to 5) for each metric. These scores are combined to classify customers into 6 major strategic segments:
* **Champions**: Best customers, buy recently, buy often, and spend the most.
* **Loyal Customers**: Buy regularly, highly responsive to promotions.
* **Recent Customers**: Bought recently but have low purchase frequency.
* **Need Attention**: Average frequency and monetary values, but have not ordered in a while.
* **About to Sleep**: Below average recency and frequency; at risk of churn.
* **Hibernating / Lost**: Last purchase was long ago, low frequency, and low spend.

### 2. Cohort Retention Analysis
Cohort analysis tracks how customer cohorts (defined by their first purchase month) return over subsequent periods (Months since sign-up). This allows product and marketing teams to evaluate month-over-month customer loyalty and lifetime value.

---

## 💻 SQL Implementation Showcase

Recruiters and hiring managers can review the exact SQL scripts used for calculations below. The query is executed inside an in-memory SQLite database via Python:

### RFM Quantiles Score Query (SQL)
```sql
WITH customer_rfm_raw AS (
    SELECT 
        customer_id,
        region,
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
        NTILE(5) OVER (ORDER BY recency DESC) AS r_score,     -- Lower days = higher score
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,     -- Higher frequency = higher score
        NTILE(5) OVER (ORDER BY monetary ASC) AS m_score       -- Higher spend = higher score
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
    (r_score + f_score + m_score) / 3.0 AS rfm_score
FROM rfm_scores;
```

### Cohort Retention Query (SQL)
```sql
WITH cohort_lookup AS (
    SELECT 
        customer_id,
        STRFTIME('%Y-%m', MIN(order_date)) AS cohort_month
    FROM transactions
    GROUP BY customer_id
),
order_periods AS (
    SELECT 
        t.customer_id,
        c.cohort_month,
        STRFTIME('%Y-%m', t.order_date) AS order_month
    FROM transactions t
    JOIN cohort_lookup c ON t.customer_id = c.customer_id
),
cohort_diff AS (
    SELECT 
        customer_id,
        cohort_month,
        (CAST(SUBSTR(order_month, 1, 4) AS INT) - CAST(SUBSTR(cohort_month, 1, 4) AS INT)) * 12 +
        (CAST(SUBSTR(order_month, 6, 2) AS INT) - CAST(SUBSTR(cohort_month, 6, 2) AS INT)) AS period
    FROM order_periods
),
cohort_counts AS (
    SELECT 
        cohort_month,
        period,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM cohort_diff
    GROUP BY cohort_month, period
),
cohort_sizes AS (
    SELECT 
        cohort_month,
        active_customers AS cohort_size
    FROM cohort_counts
    WHERE period = 0
)
SELECT 
    cc.cohort_month,
    cs.cohort_size,
    cc.period,
    cc.active_customers,
    ROUND(CAST(cc.active_customers AS REAL) / cs.cohort_size * 100, 2) AS retention_rate
FROM cohort_counts cc
JOIN cohort_sizes cs ON cc.cohort_month = cs.cohort_month
ORDER BY cc.cohort_month, cc.period;
```

---

## 🚀 How to Run the Project

### Prerequisite
Make sure you have Python 3.8+ installed.

### 1. Clone this repository and navigate to the directory:
```bash
git clone https://github.com/BabayevHemid1/customer_segmentation_project.git
cd customer_segmentation_project
```

### 2. Install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Generate the dataset:
```bash
python data_generator.py
```

### 4. Run the Streamlit Dashboard:
```bash
streamlit run app.py
```
This will launch an interactive browser window at `http://localhost:8501`.

---

## 📈 Key Insights Example
* **High-Value Segments**: Champions and Loyal Customers contribute to over 50% of the total revenue despite representing roughly 30% of the total customer base.
* **Retention Dropoff**: Visualized cohort heatmaps demonstrate a steep drop in customer retention from Month 0 to Month 1 (average 85-90% dropoff), indicating the need for immediate onboarding engagement campaigns.
* **Geographical Demand**: Baku accounts for the highest transaction volumes, while Lannkaran represents the lowest, pointing to expansion potential in smaller regions.

## ✍️ Author
**Hamid Babayev**
- LinkedIn: [linkedin.com/in/hbabayev28/](https://linkedin.com/in/hbabayev28/)
- GitHub: [github.com/BabayevHemid1](https://github.com/BabayevHemid1)
