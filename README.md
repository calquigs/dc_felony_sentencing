# DC Sentencing Disparity Explorer

A [Streamlit](https://streamlit.io/) app to explore potential sentencing disparity in Washington, DC, using felony sentencing data from the District of Columbia Sentencing Commission (GRID / Open Data DC).

## Data source

- **Primary**: [Open Data DC — Felony Sentences](https://opendata.dc.gov/datasets/DCGIS::felony-sentences) (one row per felony count sentenced; demographics and sentence details).
- **Alternative**: [SCDC Sentencing Data](https://scdc.dc.gov/page/sentencing-data) (annual Excel files by offense category).
- **Data dictionary**: [SCDC Codebook](https://scdc.dc.gov/node/1207057) (PDF).

Data are cached locally in `data/felony_sentences.csv` after the first download. Use **Refresh data from Open Data DC** in the app sidebar to re-download the latest CSV.

## Setup and run

```bash
cd dc_sentencing_disparity
pip install -r requirements.txt
streamlit run app.py
```

Open the URL shown in the terminal (default: http://localhost:8501).

## Features

- **Table**: One row per sentencing event, with metadata columns (year, race, gender, age group, offense type/severity, sentence type and lengths, fines, etc.).
- **Filters**: Sentence year range, offense types, and a cap on sentence months for the chart.
- **Main chart**: Violin or jitter (strip) plot of sentence length (months) by offense type or offense severity group, broken down by **Race**, **Gender**, or **Age group**. Y-axis can be sentence imposed or sentence to serve.

## Disclaimer

The visualizations are exploratory and descriptive, not causal. See the [SCDC Data Dictionary](https://scdc.dc.gov/node/1207057) for field definitions and the [Data Sharing Policy](https://scdc.dc.gov/node/1109302) for use guidelines.

## License

Data are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project is for research and education.
