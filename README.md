# Beijing Air & Weather

An interactive Exploratory Data Analysis dashboard of hourly air pollution and weather observations in Beijing, China. It examines how particulate pollution varies over time, across monitoring stations, by season, and with meteorological conditions. The app is descriptive rather than a forecast or causal model.

**Course:** Exploratory Data Analysis  
**Student:** Iftikhar Ahmed | SAP ID: 70178028

## 1. Run on Windows

1. Extract the ZIP into a folder.
2. Open the extracted `dashboard_project` folder in VS Code or File Explorer, and open a terminal there.
3. Install the dependencies and run:

   ```powershell
   py -m pip install -r requirements.txt
   py -m streamlit run app.py
   ```

   If your system uses `python` instead of `py`, replace `py` with `python`. The browser normally opens at **http://localhost:8501**. Keep the terminal open while demonstrating; press Ctrl+C to stop.

To open the notebook: `py -m jupyter notebook notebooks/analysis.ipynb`.
The original data is included; no account, API key, or network access is required after installing dependencies.

## 2. Data source and permission

- **Dataset:** Beijing Multi-Site Air Quality, UCI Machine Learning Repository.
- **Citation:** Chen, S. (2017). Beijing Multi-Site Air Quality [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5RK5G
- **Dataset page:** https://archive.ics.uci.edu/dataset/501/beijingmultisiteairqualitydata
- **Download:** https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/
- **Scope:** 12 monitoring stations, hourly measurements, 1 March 2013 to 28 February 2017; 420,768 rows and 18 original columns. The original CSV filenames and contents are preserved in `data/`.
- **Attribution:** Air quality measurements from the Beijing Municipal Environmental Monitoring Center; matched meteorological measurements from the China Meteorological Administration, as documented by UCI. This dashboard combines and analyzes the files without changing the originals.

### Column guide

| Fields | Meaning |
|---|---|
| No, year, month, day, hour | Source record number and timestamp components |
| PM2.5, PM10, SO2, NO2, CO, O3 | Pollutant concentrations (µg/m³) |
| TEMP, DEWP | Temperature and dew point (°C) |
| PRES | Atmospheric pressure (hPa) |
| RAIN | Rainfall (mm) |
| WSPM | Wind speed (m/s) |
| wd, station | Wind direction and monitoring station (categories) |
| timestamp, season | New columns derived by the cleaning pipeline |

## 3. Cleaning and preprocessing

1. Read all 12 original CSVs with Pandas and concatenate them.
2. Standardize the column labels, numeric data types and whitespace in text fields.
3. Parse the four date components into one timestamp; identify invalid keys.
4. Check for duplicate station-hour keys and remove duplicates if present. The real source has none.
5. Check for physically invalid negative pollutant, rainfall and wind-speed readings.
6. Remove 8,739 rows missing PM2.5, the focal pollutant. Keep other missing readings as NaN and explicitly omit them only from analyses requiring those measurements. Label missing wind direction Unknown rather than inventing a value. This complete-case condition may introduce selection bias; it is not a claim that missing readings are random.
7. Create season from month; sort by time and station.

The audited result is **412,029 rows** (20 columns after the two derived fields). The app shows the actual cleaning report.

## 4. Dashboard

Top KPI cards show record count, mean, highest and lowest selected measurement. The six required controls are inclusive date range, station dropdown, measurement range slider, wind direction multi-select, literal text search (station, wind direction, season and extra text columns), and reset. Selecting a measure changes the slider and Y-variable; another numerical measure can be selected for the scatter X-axis.

| Chart | What it answers |
|---|---|
| Pie | What fraction of selected readings came from each station? |
| Histogram | How are values distributed? |
| Line | How did mean measurements change by month? |
| Bar | Which station has a higher average? |
| Scatter | How are two numerical variables related? |
| Box | How do spread, median and outliers vary by season? |
| Heatmap | Which numeric measurements are correlated? |
| Area | How does cumulative count of matching observations grow over time? |
| Count | How frequently was each wind direction recorded? |
| Violin | How does estimated density vary between stations? |

All cards and charts use the single filtered DataFrame. Scatter and violin plots use labeled, deterministic samples for readability/performance; other plots use all matching rows. The area chart measures cumulative observations, not cumulative pollution exposure.

## 5. Main findings (full cleaned dataset)

The default PM2.5 analysis finds:

- Dongsi has the highest mean PM2.5 (86.19 µg/m³) among the 12 stations, while Dingling has the lowest (65.99 µg/m³).
- Winter has the highest seasonal average PM2.5 (95.48 µg/m³). Summer has the lowest (64.67 µg/m³).
- PM2.5 and PM10 have a strong positive Pearson correlation (approximately 0.88).
- PM2.5 has a moderate negative Pearson correlation with wind speed (approximately -0.27). This is an observed association, not evidence of causation.

These values change when a filter is applied. The period is historical; findings are not a statement about current conditions or health risk.

## 6. Project folder

```text
dashboard_project/
├── data/                      Original 12 UCI CSV files
├── notebooks/analysis.ipynb   Executable exploratory notebook
├── app.py                     Streamlit interface and global filters
├── charts.py                  Ten Matplotlib / Seaborn plot functions
├── filters.py                 Pandas loading, cleaning and filter logic
├── requirements.txt           Python dependencies
├── .streamlit/config.toml      Consistent dashboard theme
├── README.md                  Installation, source and findings
├── VIVA_GUIDE.md               Demo outline and viva practice
└── test_dashboard.py           Local data, chart and UI checks
```

Extra columns in compatible station CSVs are retained; additional numerical columns are discovered automatically for chart controls and extra text columns are searched. The required base columns must remain available. This is not intended to accept arbitrary unrelated datasets without schema mapping.

Run verification: `py -m unittest test_dashboard.py -v`. For a smaller live demo, choose one station or a month. Change a filter, notice the record count update, scroll through all sections, then click Reset.
