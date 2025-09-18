
# CSV Data Visualizer — Matplotlib + Streamlit

An easy Streamlit app to upload a CSV and create interactive (pan/zoom, select) charts rendered with **matplotlib**.

## Features
- Upload any `.csv` (choose delimiter)
- Automatic date parsing (toggleable)
- Preview top rows
- Build charts:
  - Line (multi‑Y)
  - Scatter
  - Bar (with aggregation or datetime resampling)
  - Histogram (bins control)
  - Box (optional grouping)
- Basic categorical filters

## How to run

1. **Create/activate a virtual environment** (recommended).  
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the app:
   ```bash
   streamlit run app.py
   ```

Then open the local URL shown in your terminal.

## Requirements
See `requirements.txt`.
