
import io
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="CSV Data Visualizer (Matplotlib)", layout="wide")

st.title("📊 CSV Data Visualizer — Matplotlib Edition")

with st.sidebar:
    st.header("Upload & Options")
    uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])
    sep = st.selectbox("CSV separator", [",", ";", "|", "\\t"], index=0, help="Choose the delimiter used in your CSV")
    if sep == "\\t":
        sep = "\\t"
    parse_dates_opt = st.checkbox("Try to parse date columns automatically", value=True)
    st.caption("Tip: If a date column wasn't detected, you can still treat it as X later.")

if not uploaded_file:
    st.info("Upload a CSV from the sidebar to get started.")
    st.stop()

# Read CSV
try:
    df = pd.read_csv(uploaded_file, sep=sep, low_memory=False)
except Exception as e:
    st.error(f"Failed to read CSV: {e}")
    st.stop()

# Try to parse dates if enabled
if parse_dates_opt:
    for col in df.columns:
        if df[col].dtype == object:
            try:
                parsed = pd.to_datetime(df[col], errors="raise", infer_datetime_format=True)
                # Only keep as datetime if enough non-NaT
                if parsed.notna().mean() > 0.8:
                    df[col] = parsed
            except Exception:
                pass

st.subheader("Preview")
st.dataframe(df.head(50), use_container_width=True)
st.write(f"**Rows:** {len(df):,}  |  **Columns:** {df.shape[1]}")

# Column typing helpers
num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
cat_cols = [c for c in df.columns if (not pd.api.types.is_numeric_dtype(df[c])) and (df[c].dtype != "datetime64[ns]")]
date_cols = [c for c in df.columns if df[c].dtype == "datetime64[ns]"]

st.sidebar.header("Chart Builder")
chart_type = st.sidebar.selectbox(
    "Chart type",
    ["Line", "Scatter", "Bar (aggregate)", "Histogram", "Box"],
)

# Global figure DPI for clarity
plt.rcParams.update({"figure.dpi": 120})

def draw_line(df, x_col, y_cols):
    fig = plt.figure()
    ax = plt.gca()
    for y in y_cols:
        ax.plot(df[x_col], df[y], label=y)  # no explicit color set
    ax.set_xlabel(x_col)
    ax.set_ylabel(", ".join(y_cols))
    ax.set_title("Line Chart")
    ax.legend()
    st.pyplot(fig)

def draw_scatter(df, x_col, y_col):
    fig = plt.figure()
    ax = plt.gca()
    ax.scatter(df[x_col], df[y_col])  # no explicit color set
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_title("Scatter Plot")
    st.pyplot(fig)

def draw_bar(df, x_col, y_col, agg):
    # Group by and aggregate if x is categorical or datetime (binning optional)
    if pd.api.types.is_datetime64_any_dtype(df[x_col]):
        # Resample by chosen rule?
        rule = st.sidebar.selectbox("Resample rule (datetime X)", ["D (day)", "W (week)", "M (month)", "Q (quarter)", "Y (year)"], index=2)
        rule_map = {"D (day)": "D", "W (week)": "W", "M (month)": "M", "Q (quarter)": "Q", "Y (year)": "Y"}
        grouped = df.set_index(x_col)[y_col].resample(rule_map[rule]).agg(agg)
        x_vals = grouped.index.astype(str).tolist()
        y_vals = grouped.values.tolist()
    else:
        grouped = df.groupby(x_col, dropna=False)[y_col].agg(agg).reset_index()
        x_vals = grouped[x_col].astype(str).tolist()
        y_vals = grouped[y_col].tolist()

    fig = plt.figure()
    ax = plt.gca()
    ax.bar(x_vals, y_vals)  # no explicit color set
    ax.set_xlabel(x_col)
    ax.set_ylabel(f"{agg}({y_col})")
    ax.set_title("Bar Chart (Aggregated)")
    # Rotate x labels if too many
    if len(x_vals) > 6:
        plt.xticks(rotation=45, ha="right")
    st.pyplot(fig)

def draw_hist(df, col, bins):
    fig = plt.figure()
    ax = plt.gca()
    ax.hist(df[col].dropna(), bins=bins)  # no explicit color set
    ax.set_xlabel(col)
    ax.set_ylabel("Count")
    ax.set_title("Histogram")
    st.pyplot(fig)

def draw_box(df, num_col, by_col):
    fig = plt.figure()
    ax = plt.gca()
    if by_col:
        # Create grouped boxplot
        data = [group[1][num_col].dropna().values for group in df.groupby(by_col)]
        labels = [str(name) for name, _ in df.groupby(by_col)]
        ax.boxplot(data, labels=labels)
        if len(labels) > 6:
            plt.xticks(rotation=45, ha="right")
        ax.set_xlabel(by_col)
    else:
        ax.boxplot(df[num_col].dropna().values)
        ax.set_xlabel(num_col)
    ax.set_ylabel(num_col)
    ax.set_title("Box Plot")
    st.pyplot(fig)

# Optional basic filters (categorical columns)
if cat_cols:
    with st.expander("Filters (categorical)"):
        filtered_df = df.copy()
        for c in cat_cols[:10]:  # limit to first 10 categorical for sanity
            vals = filtered_df[c].dropna().astype(str).unique().tolist()
            if len(vals) > 1 and len(vals) <= 100:
                picked = st.multiselect(f"Filter values for '{c}'", vals, default=vals)
                filtered_df = filtered_df[filtered_df[c].astype(str).isin(picked)]
else:
    filtered_df = df

# Chart-specific UI
if chart_type == "Line":
    x_options = date_cols + num_cols + cat_cols
    x_col = st.sidebar.selectbox("X axis", x_options if x_options else df.columns.tolist())
    y_cols = st.sidebar.multiselect("Y columns (numeric)", num_cols, default=num_cols[:1])
    if x_col and y_cols:
        # Attempt to sort by x if datetime or numeric
        plot_df = filtered_df.dropna(subset=[x_col] + y_cols)
        if pd.api.types.is_datetime64_any_dtype(plot_df[x_col]) or pd.api.types.is_numeric_dtype(plot_df[x_col]):
            plot_df = plot_df.sort_values(x_col)
        draw_line(plot_df, x_col, y_cols)

elif chart_type == "Scatter":
    x_col = st.sidebar.selectbox("X axis (numeric or date)", date_cols + num_cols)
    y_col = st.sidebar.selectbox("Y axis (numeric)", num_cols)
    plot_df = filtered_df.dropna(subset=[x_col, y_col])
    draw_scatter(plot_df, x_col, y_col)

elif chart_type == "Bar (aggregate)":
    x_col = st.sidebar.selectbox("X (categorical or datetime)", date_cols + cat_cols + num_cols)
    y_col = st.sidebar.selectbox("Y (numeric)", num_cols)
    agg = st.sidebar.selectbox("Aggregation", ["sum", "mean", "median", "min", "max"], index=0)
    plot_df = filtered_df.dropna(subset=[x_col, y_col])
    draw_bar(plot_df, x_col, y_col, agg)

elif chart_type == "Histogram":
    col = st.sidebar.selectbox("Column (numeric)", num_cols)
    bins = st.sidebar.slider("Bins", min_value=5, max_value=100, value=30, step=1)
    draw_hist(filtered_df, col, bins)

elif chart_type == "Box":
    num_col = st.sidebar.selectbox("Numeric column", num_cols)
    by_col = st.sidebar.selectbox("Group by (optional)", ["(none)"] + cat_cols + date_cols)
    if by_col == "(none)":
        by_col = None
    draw_box(filtered_df, num_col, by_col)
