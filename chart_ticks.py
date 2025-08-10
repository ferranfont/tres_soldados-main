import os
import webbrowser
import pandas as pd
import plotly.graph_objs as go
from plotly.subplots import make_subplots
from typing import Optional

# FILE: chart_ticks.py
# VERSIÓN CORREGIDA: Fuerza el rango del eje X para solucionar el problema de "1970".

import os
import webbrowser
import pandas as pd
import plotly.graph_objs as go
from plotly.subplots import make_subplots
from typing import Optional

def plot_chart_atr_regression(
    df: pd.DataFrame,
    symbol: str = "ES",
    timeframe: str = "near_tick",
    html_path: Optional[str] = None,
    price_col: str = 'close',
    volume_col: str = 'volume',
    atr_fast_col: Optional[str] = None,
    atr_slow_col: Optional[str] = None,
    reg_col: Optional[str] = None,
    reg_up_col: Optional[str] = None,
    reg_down_col: Optional[str] = None,
    reg_down_factor: float = 10.0,
    trades_df: Optional[pd.DataFrame] = None,
    line_color: str = "royalblue",
    reg_color: str = "red",
    reg_up_color: str = "purple",
    reg_down_color: str = "purple",
    vline_hour: Optional[str] = None,
) -> None:
    """
    Dibuja un gráfico completo de análisis técnico y de trades.
    """
    print("🎨 Generando el gráfico de análisis completo...")

    # --- 1. Preparación de Datos ---
    data = df.copy()
    if not isinstance(data.index, pd.DatetimeIndex):
        if "date" in data.columns:
            data["date"] = pd.to_datetime(data["date"], errors="coerce")
            data = data.set_index("date").sort_index()
        else:
            raise ValueError("El DataFrame debe tener un DatetimeIndex o una columna 'date'.")
    
    if data.index.tz is not None:
        data.index = data.index.tz_localize(None)

    for col in [price_col, volume_col, atr_fast_col, atr_slow_col, reg_col, reg_up_col, reg_down_col]:
        if col and col in data.columns:
            data[col] = pd.to_numeric(data[col], errors='coerce')
    data = data.dropna(subset=[price_col]).sort_index()

    td = None
    if trades_df is not None and not trades_df.empty:
        td = trades_df.copy()
        for c in ["entry_time", "exit_time"]:
            if c in td.columns:
                td[c] = pd.to_datetime(td[c], errors="coerce").dt.tz_localize(None)
        for c in ["entry_price", "exit_price", "pnl"]:
            if c in td.columns:
                td[c] = pd.to_numeric(td[c], errors="coerce")
        td = td.dropna(subset=["side", "entry_time", "entry_price", "exit_time", "exit_price"])
        if not td.empty:
            td = td.sort_values("entry_time")

    if (reg_down_col and reg_down_col not in data.columns and reg_col and atr_slow_col and reg_col in data.columns and atr_slow_col in data.columns):
        data[reg_down_col] = data[reg_col] - data[atr_slow_col] * reg_down_factor

    # --- 2. Creación de la Figura y Trazos ---
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, specs=[[{"secondary_y": True}], [{}]], row_heights=[0.75, 0.25])
    
    '''
    print("data.index tz:", getattr(df.index, "tz", None), "dtype:", getattr(df.index, "dtype", None))
    if isinstance(trades_df, pd.DataFrame) and not trades_df.empty:
        print("entry_time head:", trades_df["entry_time"].head())
        print("exit_time  head:", trades_df["exit_time"].head())
        print("entry_time raw dtype:", trades_df["entry_time"].dtype)
        print("exit_time  raw dtype:", trades_df["exit_time"].dtype)
    '''
    

    # ... (Todo el código de `fig.add_trace` para el precio, ATRs, regresión, trades y volumen es correcto y no necesita cambios) ...
    fig.add_trace(go.Scatter(x=data.index, y=data[price_col], mode="lines", name="Precio (Close)", line=dict(width=2, color=line_color)), row=1, col=1, secondary_y=False)
    if atr_fast_col and atr_fast_col in data.columns: fig.add_trace(go.Scatter(x=data.index, y=data[atr_fast_col], mode="lines", name="ATR Rápida", line=dict(width=1.5, color="green")), row=1, col=1, secondary_y=True)
    if atr_slow_col and atr_slow_col in data.columns: fig.add_trace(go.Scatter(x=data.index, y=data[atr_slow_col], mode="lines", name="ATR Lenta", line=dict(width=1.5, color="red")), row=1, col=1, secondary_y=True)
    if reg_col and reg_col in data.columns and data[reg_col].notna().any(): fig.add_trace(go.Scatter(x=data.dropna(subset=[reg_col]).index, y=data.dropna(subset=[reg_col])[reg_col], mode="lines", name="Regresión", line=dict(color=reg_color, width=2, dash='solid')), row=1, col=1, secondary_y=False)
    if reg_up_col and reg_up_col in data.columns and data[reg_up_col].notna().any(): fig.add_trace(go.Scatter(x=data.dropna(subset=[reg_up_col]).index, y=data.dropna(subset=[reg_up_col])[reg_up_col], mode="lines", name="Regresión Superior", line=dict(color=reg_up_color, width=1, dash='solid')), row=1, col=1, secondary_y=False)
    if reg_down_col and reg_down_col in data.columns and data[reg_down_col].notna().any(): fig.add_trace(go.Scatter(x=data.dropna(subset=[reg_down_col]).index, y=data.dropna(subset=[reg_down_col])[reg_down_col], mode="lines", name="Regresión Inferior", line=dict(color=reg_down_color, width=1, dash='solid')), row=1, col=1, secondary_y=False)
    if td is not None and not td.empty:
        longs, shorts = td[td["side"] == "LONG"], td[td["side"] == "SHORT"]
        if not longs.empty: fig.add_trace(go.Scatter(x=longs["entry_time"], y=longs["entry_price"], mode="markers", name="Long Entry", marker=dict(symbol="triangle-up", size=12, color="green", line=dict(width=1, color="black"))), row=1, col=1, secondary_y=False)
        if not shorts.empty: fig.add_trace(go.Scatter(x=shorts["entry_time"], y=shorts["entry_price"], mode="markers", name="Short Entry", marker=dict(symbol="triangle-down", size=12, color="red", line=dict(width=1, color="black"))), row=1, col=1, secondary_y=False)
        winners, losers = td[td["pnl"] > 0], td[td["pnl"] <= 0]
        if not winners.empty: fig.add_trace(go.Scatter(x=winners["exit_time"], y=winners["exit_price"], mode="markers", name="Exit (Profit)", marker=dict(symbol="square", size=10, color="green", line=dict(width=1, color="black"))), row=1, col=1, secondary_y=False)
        if not losers.empty: fig.add_trace(go.Scatter(x=losers["exit_time"], y=losers["exit_price"], mode="markers", name="Exit (Loss)", marker=dict(symbol="square", size=10, color="red", line=dict(width=1, color="black"))), row=1, col=1, secondary_y=False)
        for _, tr in td.iterrows(): fig.add_trace(go.Scatter(x=[tr["entry_time"], tr["exit_time"]], y=[tr["entry_price"], tr["exit_price"]], mode="lines", line=dict(color="rgba(128,128,128,0.6)", width=1), showlegend=False), row=1, col=1, secondary_y=False)
    if volume_col in data.columns: fig.add_trace(go.Bar(x=data.index, y=data[volume_col], name="Volumen", marker=dict(color="#1E3DFF")), row=2, col=1)

    # =====================================================================
    # === LA CORRECCIÓN ESTÁ AQUÍ: Forzar el rango del eje X            ===
    # =====================================================================
    fig.update_layout(
        title=f"Análisis de {symbol} ({timeframe})",
        width=1800, height=900, template="plotly_white",
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
        xaxis_rangeslider_visible=False,
        # --- AÑADE ESTA LÍNEA ---
        xaxis_range=[data.index.min(), data.index.max()],
        yaxis=dict(title_text="Precio"),
        yaxis2=dict(title_text="ATR", overlaying='y', side='right'),
        yaxis3=dict(title_text="Volumen")
    )
    
    # --- 4. Guardado y Apertura ---
    if html_path is None:
        html_path = f"charts/full_analysis_{symbol}_{timeframe}.html"
    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    fig.write_html(html_path, config={"scrollZoom": True})
    print(f"✅ Gráfico guardado en: '{html_path}'")
    webbrowser.open("file://" + os.path.realpath(html_path))










def plot_high_low_with_whipsaw(
    df: pd.DataFrame,
    symbol="ES",
    timeframe="15min",
    html_path=None,
    fill_between=True,
    high_color="rgba(0, 0, 255, 1.0)",        # Azul fuerte para la línea de máximos
    low_color="rgba(70, 130, 180, 1.0)",      # Azul acero para la línea de mínimos
    band_color="rgba(0, 0, 255, 0.15)",       # Azul transparente para la banda
    show_only_horizontal_grid=True
):

    """Pinta High/Low y marca whipsaws (si no existen columnas, las calcula)."""
    data = df.copy()
    if 'date' not in data.columns:
        data = data.reset_index().rename(columns={'index': 'date'})
    for c in ['high', 'low', 'close']:
        data[c] = pd.to_numeric(data[c], errors='coerce')
    data['date'] = pd.to_datetime(data['date'])
    data = data.sort_values('date')

    need_detect = not {'whip_after_up', 'whip_after_down', 'atr', 'slope'}.issubset(data.columns)
    if need_detect:
        data = detect_trend_end_whipsaw(data)

    if html_path is None:
        html_path = f"charts/high_low_whipsaw_{symbol}_{timeframe}.html"
    os.makedirs(os.path.dirname(html_path), exist_ok=True)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data['date'], y=data['low'],
        mode='lines', name='Low',
        line=dict(width=2, color=low_color), fill=None
    ))
    fig.add_trace(go.Scatter(
        x=data['date'], y=data['high'],
        mode='lines', name='High',
        line=dict(width=2, color=high_color),
        fill='tonexty' if fill_between else None,
        fillcolor=band_color if fill_between else None
    ))

    wu = data.loc[data['whip_after_up']]
    wd = data.loc[data['whip_after_down']]
    if not wu.empty:
        fig.add_trace(go.Scatter(
            x=wu['date'], y=wu['high'],
            mode='markers', name='Whipsaw after Up',
            marker=dict(symbol='triangle-down', size=14, line=dict(width=1)),
            customdata=wu[['atr','slope']].to_numpy(),
            hovertemplate=("Whipsaw after Up<br>"
                           "Date: %{x}<br>High: %{y:.2f}<br>"
                           "ATR: %{customdata[0]:.2f}<br>"
                           "Slope: %{customdata[1]:.4f}<extra></extra>")
        ))
    if not wd.empty:
        fig.add_trace(go.Scatter(
            x=wd['date'], y=wd['low'],
            mode='markers', name='Whipsaw after Down',
            marker=dict(symbol='triangle-up', size=14, line=dict(width=1)),
            customdata=wd[['atr','slope']].to_numpy(),
            hovertemplate=("Whipsaw after Down<br>"
                           "Date: %{x}<br>Low: %{y:.2f}<br>"
                           "ATR: %{customdata[0]:.2f}<br>"
                           "Slope: %{customdata[1]:.4f}<extra></extra>")
        ))

    fig.update_layout(
        title=f"{symbol} - {timeframe} (High & Low + Whipsaw)",
        width=1800, height=800,
        margin=dict(l=20, r=20, t=40, b=20),
        template="plotly_white",
        showlegend=True,
        xaxis_rangeslider_visible=False
    )
    if show_only_horizontal_grid:
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=True)

    fig.write_html(html_path, config={"scrollZoom": True})
    print(f"✅ Gráfico guardado en: '{html_path}'")
    try:
        webbrowser.open("file://" + os.path.realpath(html_path))
    except Exception:
        pass



def plot_chart_atr(
    df: pd.DataFrame,
    symbol: str = "ES",
    timeframe: str = "15min",
    html_path: str | None = None,
    line_color: str = "royalblue",
    line_width: float = 2,
    vol_color: str = "rgba(65, 105, 225, 0.6)",
    show_only_horizontal_grid: bool = True,
) -> None:
    """
    Precio (línea de close) + Volumen (barras). Sin otros indicadores.
    Requiere columnas: ['date','close','volume'] o índice datetime.
    """
    data = df.copy()
    if "date" not in data.columns:
        data = data.reset_index().rename(columns={"index": "date"})
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["close"] = pd.to_numeric(data["close"], errors="coerce")
    data["volume"] = pd.to_numeric(data["volume"], errors="coerce")
    data = data.dropna(subset=["date", "close", "volume"]).sort_values("date")

    if html_path is None:
        html_path = f"charts/price_volume_{symbol}_{timeframe}.html"
    os.makedirs(os.path.dirname(html_path), exist_ok=True)

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.75, 0.25],
        vertical_spacing=0.05,
    )

    fig.add_trace(
        go.Scatter(
            x=data["date"],
            y=data["close"],
            mode="lines",
            name="Close",
            line=dict(width=line_width, color=line_color),
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Bar(
            x=data["date"],
            y=data["volume"],
            name="Volume",
            marker_color=vol_color,
        ),
        row=2,
        col=1,
    )

    fig.update_layout(
        title=f"{symbol} - {timeframe} (Price & Volume)",
        width=1800,
        height=900,
        margin=dict(l=20, r=20, t=40, b=20),
        template="plotly_white",
        showlegend=True,
        xaxis_rangeslider_visible=False,
    )

    if show_only_horizontal_grid:
        fig.update_xaxes(showgrid=False, row=1, col=1)
        fig.update_xaxes(showgrid=False, row=2, col=1)
        fig.update_yaxes(showgrid=True)

    fig.write_html(html_path, config={"scrollZoom": True})
    print(f"✅ Gráfico guardado en: '{html_path}'")
    try:
        webbrowser.open("file://" + os.path.realpath(html_path))
    except Exception:
        pass