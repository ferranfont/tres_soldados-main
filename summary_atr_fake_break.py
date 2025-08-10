# FILE: summary_ratios_reg_bands.py
import pandas as pd
import numpy as np
import empyrical as emp
import plotly.graph_objs as go
import os
import webbrowser

# ===== CONFIG =====
TRADES_CSV = "outputs/tracking_record_reg_bands_trades.csv"
INITIAL_CAPITAL = 1000# capital inicial en USD
RISK_FREE_RATE = 0.02    # 2% anual

# ===== LOAD =====
df = pd.read_csv(TRADES_CSV, parse_dates=["entry_time", "exit_time"])

if df.empty:
    raise ValueError("El CSV de trades está vacío.")

# Asegurar orden cronológico por fecha de salida
df = df.sort_values("exit_time").reset_index(drop=True)

# ===== EQUITY CURVE =====
df["equity_usd"] = INITIAL_CAPITAL + df["cum_usd_profit"]

# Convertir a series de retornos diarios (o por trade)
returns = df["profit_usd"] / (INITIAL_CAPITAL + df["cum_usd_profit"].shift(1).fillna(0))

# ===== METRICS =====
sharpe = emp.sharpe_ratio(returns, risk_free=RISK_FREE_RATE/252)  # diario
sortino = emp.sortino_ratio(returns, required_return=0)
max_dd = emp.max_drawdown(returns)
calmar = emp.calmar_ratio(returns)
annual_return = emp.annual_return(returns)
vol_annual = emp.annual_volatility(returns)
win_rate = (df["pnl"] > 0).mean()
avg_win = df.loc[df["pnl"] > 0, "pnl"].mean()
avg_loss = df.loc[df["pnl"] <= 0, "pnl"].mean()
profit_factor = df.loc[df["pnl"] > 0, "pnl"].sum() / abs(df.loc[df["pnl"] <= 0, "pnl"].sum())

# ===== SUMMARY TABLE =====
summary = pd.DataFrame({
    "Metric": [
        "Total Trades",
        "Win Rate (%)",
        "Annual Return",
        "Annual Volatility",
        "Sharpe Ratio",
        "Sortino Ratio",
        "Max Drawdown",
        "Calmar Ratio",
        "Profit Factor",
        "Avg Win (pts)",
        "Avg Loss (pts)"
    ],
    "Value": [
        len(df),
        round(win_rate * 100, 2),
        f"{annual_return:.2%}",
        f"{vol_annual:.2%}",
        round(sharpe, 2),
        round(sortino, 2),
        f"{max_dd:.2%}",
        round(calmar, 2),
        round(profit_factor, 2),
        round(avg_win, 2),
        round(avg_loss, 2)
    ]
})

print("\n📊 SUMMARY RATIOS DEL SISTEMA (sobre tabla: Tracking Record)")
print('============================================================ ')
print(summary.to_string(index=False),"\n")

# ===== PLOT EQUITY CURVE =====
fig = go.Figure()
fig.add_trace(go.Scatter(
    x=df["exit_time"],
    y=df["equity_usd"],
    mode="lines",
    name="Equity (USD)",
    fill='tozeroy',  # Rellena hasta el eje X
    fillcolor='rgba(0, 200, 0, 0.3)',  # Verde translúcido (0.3 = 30% opacidad)
    line=dict(color='green', width=2)
))

fig.update_layout(
    title="Crecimiento de la Equity",
    xaxis_title="Fecha",
    yaxis_title="Equity (USD)",
    template="plotly_white",
    width=1400,
    height=800,
    xaxis=dict(showgrid=False),  # ❌ Oculta grid vertical
    yaxis=dict(showgrid=True)    # ✅ Mantiene grid horizontal
)


# Guardar HTML y abrir en navegador
out_html = "charts/equity_curve_reg_bands.html"
os.makedirs(os.path.dirname(out_html), exist_ok=True)
fig.write_html(out_html, config={"scrollZoom": True})
webbrowser.open("file://" + os.path.realpath(out_html))
