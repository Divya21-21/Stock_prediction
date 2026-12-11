import re

from flask import Flask, jsonify, render_template, request

from stock_predictor import SUPPORTED_SYMBOLS, build_forecast

app = Flask(__name__)

TICKER_PATTERN = re.compile(r'^[A-Z]{1,5}$')


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/predict')
def predict():
    raw_symbol = request.args.get('symbol', '')
    symbol = raw_symbol.strip().upper() or 'AAPL'

    if not TICKER_PATTERN.fullmatch(symbol):
        return jsonify({'error': 'Enter a valid ticker symbol (letters only, 1-5 characters).'}), 400

    if symbol not in SUPPORTED_SYMBOLS:
        supported = ', '.join(SUPPORTED_SYMBOLS)
        return jsonify({'error': f"Unknown ticker '{symbol}'. Supported tickers: {supported}."}), 400

    try:
        return jsonify(build_forecast(symbol))
    except Exception:
        app.logger.exception('Forecast failed for %s', symbol)
        return jsonify({'error': 'Could not generate a forecast for this ticker. Please try again.'}), 500


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
