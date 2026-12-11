# Stock Prediction

A small Flask web app that forecasts the next 15 days of a stock's closing price from its last 60 days of history using linear regression. The interface is a clean, light financial dashboard with an interactive Chart.js chart.

Price data is simulated deterministically for demonstration purposes; the app does not fetch live market data.

## Features

- 60-day historical price trend for the selected ticker
- 15-day linear regression forecast
- Summary metrics: current price, predicted price, expected change, and R² model fit
- Interactive Chart.js visualization comparing historical and forecast prices
- Compact 15-day forecast table with daily change
- Ticker validation with clear JSON error responses instead of tracebacks
- Optional Tkinter desktop tool for CSV input and chart export

## Tech stack

- Python 3.10+
- Flask
- NumPy and Pandas
- Chart.js (CDN), HTML, CSS, JavaScript
- Matplotlib and Tkinter (desktop tool only)

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in a browser.

Supported tickers: `AAPL`, `GOOGL`, `GOOG`, `MSFT`, `TSLA`, `AMZN`, `NVDA`, `META`, `NFLX`. Use the search box or the quick-select links.

### API

```text
GET /predict?symbol=AAPL
```

Returns JSON containing the 60-day history, the 15-day forecast, and model metrics. Unknown or malformed tickers return HTTP 400 with an `error` message.

### Desktop tool

```bash
python stock_predictor.py
```

Requires Tkinter, which ships with most Python installers. On Debian/Ubuntu, install it with `sudo apt install python3-tk`.

## Notes

Forecasts come from a linear fit over simulated data and are for demonstration only. Not investment advice.
