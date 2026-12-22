# 🚚 E-commerce Sales & Delivery Analytics

> **Why are deliveries late, and what does it cost in customer reviews?**
> An end-to-end data pipeline and Power BI dashboard built on 99,441 orders from a Brazilian marketplace (2016–2018).

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-Warehouse-29B5E8?logo=snowflake&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-1.11-FF694B?logo=dbt&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi&logoColor=black)

---

## 📌 Key Findings

| Metric | Result |
|---|---|
| Late delivery rate | **6.77%** of orders |
| Avg review, on-time orders | **4.3 ★** |
| Avg review, late orders | **2.3 ★** |
| Worst state (late rate) | **AL**, about 21% |
| Worst sellers (50+ orders) | Up to **~30%** late |
| Repeat customer rate | **3.12%** |
| Total item sales | **R$ 13.59M** |

**Takeaway:** late delivery is strongly linked to lower reviews, and a small group of high-volume sellers drives most of the delay. Targeting those sellers and the worst-performing states would have the biggest effect.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A[CSV files<br/>Olist dataset] --> B[Python loader<br/>load_raw.py]
    B --> C[(PostgreSQL<br/>raw & shop schemas)]
    C --> D[(Snowflake<br/>OLIST.RAW)]
    D --> E[dbt<br/>staging → marts]
    E --> F[(Star schema<br/>facts & dimensions)]
    F --> G[Power BI<br/>4-page dashboard]
```

| Layer | Tool | Purpose |
|---|---|---|
| Ingestion | Python, psycopg2 | Loads 9 source tables; daily order batching simulates a live shop |
| Source database | PostgreSQL | Holds raw and simulated shop data |
| Warehouse | Snowflake | Central analytical store |
| Transformation | dbt | Cleans types, builds a star schema, runs data quality tests |
| Visualisation | Power BI | Four-page interactive dashboard |

---

## 🧱 Data Model

**Facts**
- `fct_orders`: one row per order, with delivery days, late flag and review score
- `fct_order_items`: one row per item in an order, with price and freight

**Dimensions**
- `dim_customers`, `dim_sellers`, `dim_products`, `dim_date`

**Seller model**
- `seller_performance`: one row per seller, with item sales, order count and late rate, used for the seller pages

---

## 📊 Dashboard

The dashboard has four pages. The full report is in [`dashboard/dashboard.pdf`](dashboard/dashboard.pdf).

| Page | Question it answers |
|---|---|
| **Overview** | How big is the business, and how is it growing? |
| **Delivery** | Where and when are orders late, and how do reviews respond? |
| **Sellers and Products** | Which sellers drive the most delays? |
| **Customers** | Where are customers, and how often do they return? |

### Overview
![Overview](dashboard/page1_overview.png)

### Delivery
![Delivery](dashboard/page2_delivery.png)

### Sellers and Products
![Sellers and Products](dashboard/page3_sellers.png)

### Customers
![Customers](dashboard/page4_customers.png)

---

## ✅ Data Quality

Tests run automatically with `dbt build`:

- **Uniqueness and not-null** checks on all primary keys
- **Accepted values** check on customer state codes, to catch bad data
- **Custom tests** confirm item and payment rows aren't duplicated

---

## 🧠 Design Decisions

- **Star schema** keeps dashboards fast and the logic easy to follow
- **`customer_unique_id`** is used for customers, because `customer_id` changes with every order
- **Summaries before joins** stop items, payments and reviews being multiplied into the wrong totals
- **50-order threshold** for seller rankings, so sellers with one or two orders don't distort the results

---

## ⚙️ Setup

**Requirements:** Python 3.12, PostgreSQL 16, a Snowflake account, Power BI Desktop

```bash
# 1. Clone and enter the project
git clone https://github.com/YOUR_USERNAME/olist-delivery-analytics.git
cd olist-delivery-analytics

# 2. Create an environment and install packages
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 3. Download the Olist CSVs from Kaggle into data/

# 4. Load data into PostgreSQL, then Snowflake
python ingestion/load_raw.py
python ingestion/load_daily.py 2016-09-01 2018-10-31
python ingestion/load_snowflake.py

# 5. Build and test the dbt models
cd dbt
dbt build
```

Credentials go in a `.env` file (never committed). Snowflake uses key-pair authentication.

---

## ⚠️ Limitations

- **Historical data:** the dataset is from 2016–2018, not live
- **Simulated orders:** orders are released day by day to mimic a live system, so the timing is synthetic
- **Batch only:** no scheduler yet. Airflow and Docker are planned next.
- **Partial months:** September and October 2018 contain very few orders, so charts use Jan 2017 to Aug 2018

---

## 👤 Author

**Fazal Ahammed S** · [LinkedIn](www.linkedin.com/in/fazal-ahammed-s) · [Email](fazalahammed.s18@gmail.com)

*Dataset: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle, CC BY-NC-SA 4.0).*
