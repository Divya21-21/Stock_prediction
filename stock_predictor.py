import numpy as np
import pandas as pd
from datetime import datetime, timedelta

SUPPORTED_SYMBOLS = ('AAPL', 'GOOGL', 'GOOG', 'MSFT', 'TSLA', 'AMZN', 'NVDA', 'META', 'NFLX')
DEFAULT_WINDOW = 60
HORIZON = 15


def generate_synthetic_data(symbol='AAPL', days=730):
    seed = 42 + sum(ord(ch) for ch in symbol.upper())
    rng = np.random.default_rng(seed)
    start = datetime.today() - timedelta(days=days)
    price = 150.0
    rows = []
    for i in range(days):
        date = start + timedelta(days=i)
        price *= 1 + (rng.random() - 0.5) * 0.02
        open_p = price * (1 + (rng.random() - 0.5) * 0.01)
        close_p = price
        high_p = max(open_p, close_p) * (1 + rng.random() * 0.01)
        low_p = min(open_p, close_p) * (1 - rng.random() * 0.01)
        volume = int(rng.integers(1_000_000, 5_000_000))
        rows.append([
            date.strftime('%Y-%m-%d'),
            round(open_p, 2),
            round(high_p, 2),
            round(low_p, 2),
            round(close_p, 2),
            volume,
        ])
    return pd.DataFrame(rows, columns=['Date', 'Open', 'High', 'Low', 'Close', 'Volume'])


def predict_next_days(df, window=DEFAULT_WINDOW, horizon=HORIZON):
    recent = df.tail(window)
    y = recent['Close'].to_numpy(dtype=float)
    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)
    future_x = np.arange(len(y), len(y) + horizon)
    preds = slope * future_x + intercept

    fitted = slope * x + intercept
    ss_res = float(np.sum((y - fitted) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot else 0.0

    last_date = pd.to_datetime(df['Date'].iloc[-1])
    future_dates = [last_date + pd.Timedelta(days=i) for i in range(1, horizon + 1)]
    pred_df = pd.DataFrame({'Date': future_dates, 'Predicted_Close': preds})
    stats = {'slope_per_day': float(slope), 'intercept': float(intercept), 'r2': float(r2)}
    return pred_df, stats


def build_forecast(symbol='AAPL', window=DEFAULT_WINDOW, horizon=HORIZON):
    symbol = symbol.strip().upper()
    if symbol not in SUPPORTED_SYMBOLS:
        raise ValueError(f"Unsupported ticker: {symbol}")

    df = generate_synthetic_data(symbol)
    pred_df, stats = predict_next_days(df, window=window, horizon=horizon)
    history = df.tail(window)
    current_price = float(history['Close'].iloc[-1])

    forecast_rows = []
    previous = current_price
    for date, price in zip(pred_df['Date'], pred_df['Predicted_Close']):
        price = round(float(price), 2)
        change = round((price - previous) / previous * 100.0, 2) if previous else 0.0
        forecast_rows.append({
            'date': date.strftime('%Y-%m-%d'),
            'price': price,
            'change_pct': change,
        })
        previous = price

    predicted_price = forecast_rows[-1]['price']
    change_pct = round((predicted_price - current_price) / current_price * 100.0, 2)

    return {
        'symbol': symbol,
        'window': window,
        'horizon': horizon,
        'current_price': round(current_price, 2),
        'predicted_price': predicted_price,
        'change_pct': change_pct,
        'model': {
            'slope_per_day': round(stats['slope_per_day'], 4),
            'r2': round(stats['r2'], 4),
        },
        'history': [
            {'date': str(d), 'price': round(float(p), 2)}
            for d, p in zip(history['Date'], history['Close'])
        ],
        'forecast': forecast_rows,
    }


def launch_desktop_app():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    import os
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.colors import ListedColormap, BoundaryNorm

    def plot_colored_line_with_dots(pred_df):
        x = np.arange(len(pred_df))
        y = pred_df['Predicted_Close'].to_numpy(dtype=float)
        points = np.array([x, y]).T.reshape(-1, 1, 2)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)

        cmap = ListedColormap(['blue', 'green', 'orange', 'red'])
        norm = BoundaryNorm([0, 4, 8, 12, 15], cmap.N)

        fig, ax = plt.subplots(figsize=(9, 4))
        lc = LineCollection(segments, cmap=cmap, norm=norm)
        lc.set_array(x)
        lc.set_linewidth(2)
        ax.add_collection(lc)
        ax.scatter(x, y, c=x, cmap=cmap, norm=norm, edgecolor='black')

        ax.set_xticks(x)
        ax.set_xticklabels([d.strftime('%Y-%m-%d') for d in pred_df['Date']], rotation=45, ha='right')
        ax.set_ylabel('Predicted Close Price ($)')
        ax.set_title('15-Day Stock Closing Price Prediction')
        ax.grid(True)
        plt.tight_layout()
        plt.show()

    class StockPredictorApp:
        def __init__(self, master):
            self.master = master
            master.title('Stock Price Prediction')
            self.df = None
            self.pred_df = None

            menubar = tk.Menu(master)
            file_menu = tk.Menu(menubar, tearoff=0)
            file_menu.add_command(label='Load CSV', command=self.load_csv)
            file_menu.add_command(label='Use Synthetic Data', command=self.load_synthetic)
            file_menu.add_separator()
            file_menu.add_command(label='Save Figure', command=self.save_figure)
            file_menu.add_command(label='Clear Data', command=self.clear_data)
            file_menu.add_separator()
            file_menu.add_command(label='Quit', command=master.quit)
            menubar.add_cascade(label='File', menu=file_menu)
            master.config(menu=menubar)

            self.predict_btn = tk.Button(master, text='Predict & Show Graph',
                                         command=self.predict, state=tk.DISABLED)
            self.predict_btn.pack(pady=15)

        def load_csv(self):
            path = filedialog.askopenfilename(
                filetypes=[('CSV Files', '*.csv'), ('All Files', '*.*')]
            )
            if not path:
                return
            try:
                df = pd.read_csv(path)
                if not {'Date', 'Close'}.issubset(df.columns):
                    raise ValueError("CSV must have at least 'Date' and 'Close' columns.")
                df['Close'] = pd.to_numeric(df['Close'], errors='coerce')
                df = df.dropna(subset=['Date', 'Close'])
                if len(df) < 5:
                    raise ValueError('CSV needs at least 5 valid rows.')
                self.df = df.reset_index(drop=True)
                self.predict_btn.config(state=tk.NORMAL)
                messagebox.showinfo('Data Loaded', f'Loaded {os.path.basename(path)}')
            except Exception as exc:
                messagebox.showerror('Error', f'Could not load CSV: {exc}')

        def load_synthetic(self):
            self.df = generate_synthetic_data('AAPL')
            self.predict_btn.config(state=tk.NORMAL)
            messagebox.showinfo('Synthetic Data', 'Generated 2 years of synthetic data.')

        def predict(self):
            if self.df is None:
                messagebox.showwarning('No Data', 'Load or generate data first.')
                return
            try:
                self.pred_df, _ = predict_next_days(self.df)
                plot_colored_line_with_dots(self.pred_df)
            except Exception as exc:
                messagebox.showerror('Prediction failed', str(exc))

        def save_figure(self):
            if self.pred_df is None:
                messagebox.showinfo('No Figure', 'Run prediction first.')
                return
            fpath = filedialog.asksaveasfilename(
                defaultextension='.png', filetypes=[('PNG Image', '*.png')]
            )
            if not fpath:
                return
            x = np.arange(len(self.pred_df))
            y = self.pred_df['Predicted_Close'].to_numpy(dtype=float)
            fig, ax = plt.subplots(figsize=(9, 4))
            ax.plot(x, y, '-o', color='blue')
            ax.set_xticks(x)
            ax.set_xticklabels([d.strftime('%Y-%m-%d') for d in self.pred_df['Date']], rotation=45, ha='right')
            ax.set_title('15-Day Stock Closing Price Prediction')
            ax.set_ylabel('Price ($)')
            ax.grid(True)
            fig.tight_layout()
            try:
                fig.savefig(fpath)
                messagebox.showinfo('Saved', f'Figure saved to {fpath}')
            except Exception as exc:
                messagebox.showerror('Save failed', str(exc))
            finally:
                plt.close(fig)

        def clear_data(self):
            self.df = None
            self.pred_df = None
            self.predict_btn.config(state=tk.DISABLED)
            messagebox.showinfo('Cleared', 'Data cleared.')

    root = tk.Tk()
    StockPredictorApp(root)
    root.mainloop()


if __name__ == '__main__':
    launch_desktop_app()
