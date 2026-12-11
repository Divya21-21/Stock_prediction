const form = document.getElementById('tickerForm');
const tickerInput = document.getElementById('tickerInput');
const predictBtn = document.getElementById('predictBtn');
const errorBar = document.getElementById('errorBar');
const quickLinks = Array.from(document.querySelectorAll('.quick-links a'));
const chartMeta = document.getElementById('chartMeta');
const forecastBody = document.getElementById('forecastBody');
const metricCurrent = document.getElementById('metricCurrent');
const metricPredicted = document.getElementById('metricPredicted');
const metricChange = document.getElementById('metricChange');
const metricFit = document.getElementById('metricFit');

const priceFormat = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
const pctFormat = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const longDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
const shortDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

const PALETTE = {
  text: '#0F172A',
  muted: '#64748B',
  border: '#E2E8F0',
  grid: '#EEF2F6',
  pos: '#15803D',
  neg: '#B91C1C',
};

let chart = null;
let loading = false;

if (window.Chart) {
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  Chart.defaults.color = PALETTE.muted;
}

function setLoading(state) {
  loading = state;
  predictBtn.disabled = state;
  predictBtn.textContent = state ? 'Loading...' : 'Predict';
  predictBtn.setAttribute('aria-busy', String(state));
}

function showError(message) {
  errorBar.textContent = message;
  errorBar.hidden = false;
}

function clearError() {
  errorBar.hidden = true;
  errorBar.textContent = '';
}

function setActiveTicker(symbol) {
  quickLinks.forEach((link) => {
    link.classList.toggle('active', link.dataset.symbol === symbol);
  });
}

function valueClass(value) {
  if (value > 0) return 'value-pos';
  if (value < 0) return 'value-neg';
  return '';
}

function formatChange(value) {
  const sign = value > 0 ? '+' : '';
  return `${sign}${pctFormat.format(value)}%`;
}

function renderSummary(data) {
  metricCurrent.textContent = priceFormat.format(data.current_price);
  metricPredicted.textContent = priceFormat.format(data.predicted_price);
  metricChange.textContent = formatChange(data.change_pct);
  metricChange.classList.toggle('value-pos', data.change_pct > 0);
  metricChange.classList.toggle('value-neg', data.change_pct < 0);

  const r2 = Number(data.model && data.model.r2);
  metricFit.textContent = Number.isFinite(r2) ? `${pctFormat.format(r2 * 100)}%` : '--';
}

function renderTable(rows) {
  forecastBody.innerHTML = '';

  if (!rows.length) {
    const tr = document.createElement('tr');
    tr.className = 'empty-row';
    const td = document.createElement('td');
    td.colSpan = 3;
    td.textContent = 'No forecast rows were returned.';
    tr.appendChild(td);
    forecastBody.appendChild(tr);
    return;
  }

  const fragment = document.createDocumentFragment();
  rows.forEach((row) => {
    const tr = document.createElement('tr');

    const dateCell = document.createElement('td');
    dateCell.textContent = longDate(row.date);

    const priceCell = document.createElement('td');
    priceCell.className = 'num';
    priceCell.textContent = priceFormat.format(row.price);

    const changeCell = document.createElement('td');
    changeCell.className = `num ${valueClass(row.change_pct)}`.trim();
    changeCell.textContent = formatChange(row.change_pct);

    tr.append(dateCell, priceCell, changeCell);
    fragment.appendChild(tr);
  });
  forecastBody.appendChild(fragment);
}

function renderChart(data) {
  const history = data.history || [];
  const forecast = data.forecast || [];
  const labels = history.map((point) => point.date).concat(forecast.map((point) => point.date));

  const historySeries = history.map((point) => point.price).concat(new Array(forecast.length).fill(null));

  const forecastSeries = new Array(Math.max(history.length - 1, 0)).fill(null);
  if (history.length) forecastSeries.push(history[history.length - 1].price);
  forecast.forEach((point) => forecastSeries.push(point.price));

  const forecastColor = data.change_pct >= 0 ? PALETTE.pos : PALETTE.neg;
  const canvas = document.getElementById('stockChart');

  if (chart) chart.destroy();

  chart = new Chart(canvas, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'Close',
          data: historySeries,
          borderColor: PALETTE.text,
          backgroundColor: PALETTE.text,
          borderWidth: 1.5,
          pointRadius: 0,
          pointHoverRadius: 3,
          pointHitRadius: 12,
          tension: 0,
          spanGaps: false,
          fill: false,
        },
        {
          label: 'Forecast',
          data: forecastSeries,
          borderColor: forecastColor,
          backgroundColor: forecastColor,
          borderWidth: 1.5,
          borderDash: [5, 4],
          pointRadius: 0,
          pointHoverRadius: 3,
          pointHitRadius: 12,
          tension: 0,
          spanGaps: false,
          fill: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 180 },
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          position: 'top',
          align: 'end',
          labels: {
            color: PALETTE.muted,
            usePointStyle: true,
            pointStyle: 'line',
            boxWidth: 18,
            boxHeight: 2,
            padding: 16,
            font: { size: 11 },
          },
        },
        tooltip: {
          backgroundColor: '#FFFFFF',
          borderColor: PALETTE.border,
          borderWidth: 1,
          titleColor: PALETTE.text,
          bodyColor: '#334155',
          titleFont: { size: 12, weight: '600' },
          bodyFont: { size: 12 },
          padding: 10,
          boxWidth: 8,
          boxHeight: 8,
          usePointStyle: true,
          displayColors: true,
          callbacks: {
            title: (items) => longDate(labels[items[0].dataIndex]),
            label: (item) => `${item.dataset.label}: ${priceFormat.format(item.parsed.y)}`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          border: { color: PALETTE.border },
          ticks: {
            color: PALETTE.muted,
            maxRotation: 0,
            autoSkip: true,
            maxTicksLimit: 8,
            font: { size: 11 },
            callback: (value) => shortDate(labels[Number(value)]),
          },
        },
        y: {
          beginAtZero: false,
          grid: { color: PALETTE.grid },
          border: { display: false },
          ticks: {
            color: PALETTE.muted,
            padding: 8,
            font: { size: 11 },
            callback: (value) => `$${Number(value).toFixed(0)}`,
          },
        },
      },
    },
  });
}

function renderForecast(data) {
  renderSummary(data);
  renderChart(data);
  renderTable(data.forecast || []);
  chartMeta.textContent = `${data.symbol} · ${data.window}-day history · ${data.horizon}-day forecast`;
  setActiveTicker(data.symbol);
}

async function runForecast(rawSymbol) {
  if (loading) return;

  const symbol = rawSymbol.trim().toUpperCase();
  if (!symbol) {
    showError('Enter a ticker symbol to run a forecast.');
    tickerInput.focus();
    return;
  }

  clearError();
  setLoading(true);

  try {
    const response = await fetch(`/predict?symbol=${encodeURIComponent(symbol)}`, {
      headers: { Accept: 'application/json' },
    });
    const payload = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(payload && payload.error ? payload.error : `Request failed with status ${response.status}.`);
    }
    if (!payload) {
      throw new Error('The server returned an invalid response.');
    }

    renderForecast(payload);
    tickerInput.value = payload.symbol;
  } catch (error) {
    const message =
      error instanceof TypeError
        ? 'Could not reach the server. Check that the Flask app is running.'
        : error.message;
    showError(message);
  } finally {
    setLoading(false);
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  runForecast(tickerInput.value);
});

quickLinks.forEach((link) => {
  link.addEventListener('click', (event) => {
    event.preventDefault();
    tickerInput.value = link.dataset.symbol;
    runForecast(link.dataset.symbol);
  });
});

runForecast('AAPL');
