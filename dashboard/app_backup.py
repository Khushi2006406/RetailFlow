
import streamlit as st
import pandas as pd
import psycopg2
from io import StringIO

st.set_page_config(
    page_title="RetailFlow Analytics",
    page_icon="📊",
    layout="wide"
)

DB_CONFIG = {
    "host": "127.0.0.1",
    "database": "retaildb",
    "user": "retailuser",
    "password": "retailpass123",
    "port": 5433
}

REQUIRED_COLUMNS = [
    "order_id", "order_date", "product", "region",
    "quantity", "unit_price", "customer_id"
]

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

@st.cache_data(ttl=60)
def load_data():
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM analytics.fct_sales_summary", conn
    )
    conn.close()
    return df

st.title("📊 RetailFlow – Retail Analytics")
st.caption("Automated Retail Data Pipeline")

# CSV UPLOAD
st.header("📁 Upload Your Retail Dataset")

uploaded_file = st.file_uploader(
    "Upload a CSV file",
    type=["csv"]
)

if uploaded_file is not None:
    try:
        upload_df = pd.read_csv(uploaded_file)

        missing = set(REQUIRED_COLUMNS) - set(upload_df.columns)

        if missing:
            st.error(f"Missing columns: {', '.join(sorted(missing))}")
        else:
            upload_df = upload_df[REQUIRED_COLUMNS].copy()

            for col in ["order_id", "quantity"]:
                upload_df[col] = pd.to_numeric(
                    upload_df[col], errors="raise"
                ).astype(int)

            upload_df["unit_price"] = pd.to_numeric(
                upload_df["unit_price"], errors="raise"
            )

            upload_df["order_date"] = pd.to_datetime(
                upload_df["order_date"], errors="raise"
            ).dt.date

            if upload_df.isnull().any().any():
                st.error("CSV contains empty values. Please correct them.")
            elif upload_df["order_id"].duplicated().any():
                st.error("Duplicate order_id values found.")
            else:
                st.success(
                    f"Valid dataset: {len(upload_df)} records"
                )
                st.dataframe(upload_df.head(10), use_container_width=True)

                if st.button("Load Dataset into PostgreSQL"):
                    conn = get_connection()
                    cur = conn.cursor()

                    try:
                        cur.execute("""
                            CREATE TABLE IF NOT EXISTS public.retail_sales (
                                order_id INTEGER PRIMARY KEY,
                                order_date DATE,
                                product VARCHAR(100),
                                region VARCHAR(50),
                                quantity INTEGER,
                                unit_price NUMERIC(10,2),
                                customer_id VARCHAR(50)
                            )
                        """)

                        cur.execute("DELETE FROM public.retail_sales")

                        rows = [
                            tuple(row)
                            for row in upload_df.itertuples(
                                index=False, name=None
                            )
                        ]

                        from psycopg2.extras import execute_values

                        execute_values(
                            cur,
                            """
                            INSERT INTO public.retail_sales
                            (order_id, order_date, product, region,
                             quantity, unit_price, customer_id)
                            VALUES %s
                            """,
                            rows
                        )

                        conn.commit()
                        st.success(
                            f"{len(rows)} records loaded into source PostgreSQL!"
                        )
                        st.info(
                            "Next: Run the Airbyte sync, then the Airflow pipeline."
                        )
                    except Exception as e:
                        conn.rollback()
                        st.error(f"Database loading failed: {e}")
                    finally:
                        cur.close()
                        conn.close()

    except Exception as e:
        st.error(f"Invalid CSV file: {e}")

st.divider()

# ANALYTICS DASHBOARD
st.header("📈 Sales Analytics")

try:
    df = load_data()

    if df.empty:
        st.warning("No analytics data available.")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Sales", f"₹{df['total_sales'].sum():,.0f}")
    c2.metric("Total Orders", f"{df['total_orders'].sum():,}")
    c3.metric("Units Sold", f"{df['total_quantity'].sum():,}")
    c4.metric(
        "Customer Count*",
        f"{df['unique_customers'].sum():,}"
    )

    st.caption("*Customer count is summed across summary groups.")

    left, right = st.columns(2)

    with left:
        st.subheader("Sales by Region")
        st.bar_chart(df.groupby("region")["total_sales"].sum())

    with right:
        st.subheader("Sales by Product")
        st.bar_chart(
            df.groupby("product")["total_quantity"].sum()
            .sort_values(ascending=False)
        )

    st.subheader("Monthly Sales Trend")
    monthly = df.groupby("sales_month")["total_sales"].sum().sort_index()
    st.line_chart(monthly)

    # BUSINESS QUESTIONS
    st.divider()
    st.header("💬 Conversational Business Intelligence")

    questions = {
        "What are the total sales by region?": """
            SELECT region, SUM(total_sales) AS total_sales
            FROM analytics.fct_sales_summary
            GROUP BY region ORDER BY total_sales DESC
        """,

        "Which products are selling the most?": """
            SELECT product, SUM(total_quantity) AS units_sold
            FROM analytics.fct_sales_summary
            GROUP BY product ORDER BY units_sold DESC
        """,

        "What is the monthly sales trend?": """
            SELECT sales_month, SUM(total_sales) AS total_sales
            FROM analytics.fct_sales_summary
            GROUP BY sales_month ORDER BY sales_month
        """,

        "Which region has the highest sales?": """
            SELECT region, SUM(total_sales) AS total_sales
            FROM analytics.fct_sales_summary
            GROUP BY region ORDER BY total_sales DESC LIMIT 1
        """,

        "Which product generates the highest revenue?": """
            SELECT product, SUM(total_sales) AS revenue
            FROM analytics.fct_sales_summary
            GROUP BY product ORDER BY revenue DESC LIMIT 1
        """,

        "What is the average order value?": """
            SELECT ROUND(
                SUM(total_sales) / NULLIF(SUM(total_orders), 0), 2
            ) AS average_order_value
            FROM analytics.fct_sales_summary
        """,

        "Which month has the highest sales?": """
            SELECT sales_month, SUM(total_sales) AS total_sales
            FROM analytics.fct_sales_summary
            GROUP BY sales_month ORDER BY total_sales DESC LIMIT 1
        """,

        "Which region has the lowest sales?": """
            SELECT region, SUM(total_sales) AS total_sales
            FROM analytics.fct_sales_summary
            GROUP BY region ORDER BY total_sales ASC LIMIT 1
        """
    }

    selected_question = st.selectbox(
        "Select your business question:",
        list(questions.keys())
    )

    if st.button("Get Answer"):
        conn = get_connection()
        answer = pd.read_sql_query(
            questions[selected_question], conn
        )
        conn.close()

        st.success("Answer generated successfully!")
        st.dataframe(answer, use_container_width=True)

    st.divider()
    st.subheader("Processed Analytics Records")
    st.dataframe(df, use_container_width=True)

    if st.button("Refresh Dashboard"):
        st.cache_data.clear()
        st.rerun()

except Exception as e:
    st.error(f"Unable to load analytics: {e}")
    st.info("Check PostgreSQL and the analytics tables.")


# ---------------- ETL PIPELINE ----------------

st.divider()
st.header("🔄 RetailFlow - ETL Pipeline")
st.write("Monitor the data movement and processing stages.")

st.markdown("""
<style>
.pipeline-stage {
    border: 1px solid #d1d5db;
    border-radius: 10px;
    padding: 15px;
    text-align: center;
    min-height: 125px;
    background-color: rgba(128,128,128,0.06);
}
.pipeline-stage h4 { margin-bottom: 8px; }
.pipeline-arrow {
    text-align: center;
    font-size: 25px;
    padding-top: 35px;
}
</style>
""", unsafe_allow_html=True)

c1, c2, c3, c4, c5 = st.columns([1, 0.25, 1, 0.25, 1])

with c1:
    st.markdown("""
    <div class="pipeline-stage">
    <h4>📁 EXTRACT</h4>
    <p>Retail CSV Dataset</p>
    <small>Python / Pandas</small>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown('<div class="pipeline-arrow">→</div>', unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="pipeline-stage">
    <h4>📥 LOAD</h4>
    <p>PostgreSQL</p>
    <small>Airbyte Sync</small>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown('<div class="pipeline-arrow">→</div>', unsafe_allow_html=True)

with c5:
    st.markdown("""
    <div class="pipeline-stage">
    <h4>⚙️ TRANSFORM</h4>
    <p>dbt Models</p>
    <small>Analytics Tables</small>
    </div>
    """, unsafe_allow_html=True)

st.markdown("### Pipeline Components")

components = [
    ("Data Validation", "Python", "Implemented"),
    ("Data Synchronization", "Airbyte", "Manual Sync"),
    ("Data Transformation", "dbt", "5 Models Successful"),
    ("Workflow Orchestration", "Airflow", "3 Tasks Successful"),
    ("Business Analytics", "Streamlit", "Dashboard Active"),
]

for component, tool, status in components:
    col1, col2, col3 = st.columns([2, 1, 2])
    col1.write(component)
    col2.write(tool)
    col3.info(status)

st.markdown("### Pipeline Services")

col1, col2 = st.columns(2)

with col1:
    if st.button("Open Airbyte"):
        st.markdown("[Open Airbyte](http://localhost:8000)")

with col2:
    if st.button("Open Airflow"):
        st.markdown("[Open Airflow](http://localhost:8080)")

st.caption(
    "Note: Airbyte synchronization and dbt execution are currently "
    "performed separately. Airflow currently orchestrates the "
    "validation, SQL transformation and analytics validation tasks."
)
