# ===== INDUSTRY LEVEL SALES DASHBOARD =====

import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import io
import tempfile

# PDF
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    Image
)

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet

# ================= PAGE CONFIG =================

st.set_page_config(
    page_title="Enterprise Sales Dashboard",
    page_icon="📊",
    layout="wide"
)

# ================= CUSTOM CSS =================

st.markdown("""
<style>

.main {
    background-color: #071028;
}

[data-testid="stSidebar"] {
    background-color: #0f172a;
}

h1,h2,h3,h4 {
    color: white;
}

.metric-box {
    background: linear-gradient(135deg,#111827,#1e293b);
    padding: 20px;
    border-radius: 18px;
    text-align: center;
    border: 1px solid rgba(255,255,255,0.08);
}

.metric-title {
    font-size: 18px;
    color: #94a3b8;
}

.metric-value {
    font-size: 35px;
    font-weight: bold;
    color: white;
}

</style>
""", unsafe_allow_html=True)

# ================= PDF FUNCTION =================

def create_pdf(dataframe, fig1=None, fig2=None):

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter
    )

    elements = []

    styles = getSampleStyleSheet()

    title = Paragraph(
        "<font color='blue'><b>Enterprise Sales Report</b></font>",
        styles['Title']
    )

    elements.append(title)

    elements.append(Spacer(1, 20))

    data = [dataframe.columns.tolist()] + dataframe.values.tolist()

    table = Table(
        data,
        repeatRows=1
    )

    table.setStyle(TableStyle([

        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2563eb")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),

        ('GRID', (0,0), (-1,-1), 1, colors.black),

        ('BACKGROUND', (0,1), (-1,-1), colors.lightgrey),

        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),

        ('FONTSIZE', (0,0), (-1,-1), 8),

    ]))

    elements.append(table)

    elements.append(Spacer(1,20))

    # BAR CHART
    if fig1:

        temp1 = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".png"
        )

        fig1.write_image(temp1.name)

        chart1 = Image(
            temp1.name,
            width=420,
            height=250
        )

        elements.append(chart1)

        elements.append(Spacer(1,20))

    # PIE CHART
    if fig2:

        temp2 = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".png"
        )

        fig2.write_image(temp2.name)

        chart2 = Image(
            temp2.name,
            width=420,
            height=250
        )

        elements.append(chart2)

    doc.build(elements)

    buffer.seek(0)

    return buffer

# ================= TITLE =================

st.title("📊 Enterprise Sales Analytics Dashboard")

st.markdown(
    "AI-Powered ETL Pipeline & Business Intelligence Platform"
)

# ================= LOGIN =================

st.sidebar.title("🔐 Account")

query_params = st.query_params

user = query_params.get("user", None)

if not user:

    if st.sidebar.button("Login with Google"):

        st.markdown(
            "[Click here to login](http://127.0.0.1:8000/login)"
        )

    st.warning("Please login first")

    st.stop()

st.sidebar.success(f"👤 {user}")

# LOGOUT
if st.sidebar.button("🚪 Logout"):

    st.query_params.clear()

    st.rerun()

# ================= FILE UPLOAD =================

st.sidebar.markdown("---")

st.sidebar.title("📂 Upload Data")

uploaded_file = st.sidebar.file_uploader(
    "Upload CSV / Excel / PDF",
    type=["csv", "xlsx", "pdf"]
)

load_saved = st.sidebar.button(
    "📂 Load Saved Database Data"
)

df = None

# ================= PROCESS FILE =================

if uploaded_file:

    with st.spinner("Processing ETL pipeline..."):

        response = requests.post(
            "http://127.0.0.1:8000/process-file/",
            files={
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue()
                )
            }
        )

        data = response.json()

        if isinstance(data, dict):

            if "error" in data:

                st.error(data["error"])

                st.stop()

        df = pd.DataFrame(data)

        st.success("✅ Data processed successfully")

# ================= LOAD DATABASE =================

elif load_saved:

    response = requests.get(
        "http://127.0.0.1:8000/get-data/"
    )

    data = response.json()

    if isinstance(data, dict):

        if "error" in data:

            st.error(data["error"])

            st.stop()

    df = pd.DataFrame(data)

    st.success("✅ Loaded data from PostgreSQL")

# ================= DASHBOARD =================

if df is not None and not df.empty:

    # ================= FILTERS =================

    st.sidebar.markdown("---")

    st.sidebar.title("🎯 Filters")

    # REGION FILTER
    if "region" in df.columns:

        selected_regions = st.sidebar.multiselect(
            "Select Region",
            options=df["region"].unique(),
            default=df["region"].unique()
        )

        df = df[
            df["region"].isin(selected_regions)
        ]

    # PRODUCT FILTER
    if "product" in df.columns:

        selected_products = st.sidebar.multiselect(
            "Select Product",
            options=df["product"].unique(),
            default=df["product"].unique()
        )

        df = df[
            df["product"].isin(selected_products)
        ]

    # DATE FILTER
    if "date" in df.columns:

        try:

            df["date"] = pd.to_datetime(df["date"])

            start_date = st.sidebar.date_input(
                "Start Date",
                df["date"].min()
            )

            end_date = st.sidebar.date_input(
                "End Date",
                df["date"].max()
            )

            df = df[
                (df["date"] >= pd.to_datetime(start_date)) &
                (df["date"] <= pd.to_datetime(end_date))
            ]

        except:
            pass

    # ================= KPI =================

    total_sales = (
        int(df["sales"].sum())
        if "sales" in df.columns
        else 0
    )

    total_orders = len(df)

    avg_price = (
        int(df["price"].mean())
        if "price" in df.columns
        else 0
    )

    total_products = (
        len(df["product"].unique())
        if "product" in df.columns
        else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-title">💰 Total Sales</div>
            <div class="metric-value">{total_sales}</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-title">📦 Orders</div>
            <div class="metric-value">{total_orders}</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-title">📊 Avg Price</div>
            <div class="metric-value">{avg_price}</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown(f"""
        <div class="metric-box">
            <div class="metric-title">🛍 Products</div>
            <div class="metric-value">{total_products}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ================= CHARTS =================

    left, right = st.columns(2)

    fig1 = None
    fig2 = None

    # BAR CHART
    if "region" in df.columns and "sales" in df.columns:

        region_data = (
            df.groupby("region")["sales"]
            .sum()
            .reset_index()
        )

        fig1 = px.bar(
            region_data,
            x="region",
            y="sales",
            color="region",
            title="Regional Sales Performance",
            color_discrete_sequence=[
                "#3b82f6",
                "#06b6d4",
                "#8b5cf6",
                "#ec4899"
            ]
        )

        fig1.update_layout(
            paper_bgcolor="#111827",
            plot_bgcolor="#111827",
            font_color="white",
            height=450
        )

        left.plotly_chart(
            fig1,
            use_container_width=True
        )

    # PIE CHART
    if "product" in df.columns and "sales" in df.columns:

        product_data = (
            df.groupby("product")["sales"]
            .sum()
            .reset_index()
        )

        fig2 = px.pie(
            product_data,
            names="product",
            values="sales",
            title="Product Revenue Share",
            hole=0.45,
            color_discrete_sequence=px.colors.qualitative.Bold
        )

        fig2.update_layout(
            paper_bgcolor="#111827",
            font_color="white",
            height=450
        )

        right.plotly_chart(
            fig2,
            use_container_width=True
        )

    # LINE CHART
    if "date" in df.columns and "sales" in df.columns:

        try:

            trend = (
                df.groupby("date")["sales"]
                .sum()
                .reset_index()
            )

            fig3 = px.line(
                trend,
                x="date",
                y="sales",
                title="Sales Trend Analytics"
            )

            fig3.update_traces(
                line=dict(
                    color="#38bdf8",
                    width=4
                )
            )

            fig3.update_layout(
                paper_bgcolor="#111827",
                plot_bgcolor="#111827",
                font_color="white",
                height=500
            )

            st.plotly_chart(
                fig3,
                use_container_width=True
            )

        except:
            pass

    # ================= INSIGHTS =================

    st.markdown("## 🧠 Business Insights")

    if "region" in df.columns and "sales" in df.columns:

        top_region = (
            df.groupby("region")["sales"]
            .sum()
            .idxmax()
        )

        st.success(
            f"🏆 Top Performing Region: {top_region}"
        )

    if "product" in df.columns and "sales" in df.columns:

        top_product = (
            df.groupby("product")["sales"]
            .sum()
            .idxmax()
        )

        st.success(
            f"🔥 Best Selling Product: {top_product}"
        )

    # ================= DATA TABLE =================

    st.markdown("## 📄 Cleaned Dataset")

    st.dataframe(
        df,
        use_container_width=True,
        height=400
    )

    # ================= PDF DOWNLOAD =================

    st.markdown("## 📥 Export Report")

    if st.button("📄 Generate Executive PDF Report"):

        with st.spinner("Generating report..."):

            pdf_file = create_pdf(
                df,
                fig1,
                fig2
            )

            st.download_button(
                label="⬇ Download PDF",
                data=pdf_file,
                file_name="enterprise_sales_report.pdf",
                mime="application/pdf"
            )

else:

    st.info(
        "👈 Upload a dataset to begin analytics"
    )