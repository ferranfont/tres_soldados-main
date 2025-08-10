# FILE: main_ticks.py
import pandas as pd
import numpy as np
import os

#from quant_stat.find_whipsaw import detect_trend_end_whipsaw
from chart_ticks import plot_chart_atr_regression
from quant_stat.find_atr import add_atr_fast_slow
from find_reg_line import compute_regression_at_time
from strat_OM.strat_channel_break import run_backtest_reg_bands



# ==============================================================
# ==== 1) Cargar CSV ====
# ==============================================================
directorio = '../DATA'
nombre_fichero = 'ES_near_tick_data_27_jul_2025.csv'
ruta_completa = os.path.join(directorio, nombre_fichero)

df_raw = pd.read_csv(ruta_completa, sep=';')

# helper: coma->punto y a float
def _to_float(s):
    return (s.astype(str).str.replace(',', '.', regex=False)
            .str.replace(' ', '', regex=False)
            .replace({'': np.nan}).astype(float))

def preparar_df_simple(df_crudo: pd.DataFrame) -> pd.DataFrame:
    """
    Normaliza columnas y convierte a formato numérico.
    Devuelve DataFrame con índice datetime ordenado.
    """
    df = df_crudo.iloc[:, :6].copy()
    df.columns = ['date', 'open', 'high', 'low', 'close', 'volume']
    df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')
    for c in ['open','high','low','close','volume']:
        df[c] = _to_float(df[c])
    return df.dropna(subset=['date','open','high','low','close']).set_index('date').sort_index()


df = preparar_df_simple(df_raw)   # índice = date
# ==============================================================
# ===== 🔁 Resample por número de ticks (N filas por vela) =====
# ==============================================================
N = 5 # <- ajusta a tu gusto

dfr = df.reset_index().copy()      # ahora 'date' es columna
dfr['block'] = np.floor(np.arange(len(dfr)) / N)

df_resampled = (dfr.groupby('block', as_index=False)
                  .agg({
                      'date':   'first',
                      'open':   'first',
                      'high':   'max',
                      'low':    'min',
                      'close':  'last',
                      'volume': 'sum'
                  }))

df_resampled = df_resampled.drop(columns='block').set_index('date').sort_index()

# Reemplaza df por el agrupado para lo que sigue
df = df_resampled
# ==============================================================
# ==============================================================
# ===== 🔁 Quant - quantitative cálculos =====
# ==============================================================
df = add_atr_fast_slow(df, fast_period=40, slow_period=300)

# df debe tener índice datetime y columna 'close'
df_with_fit, segments = compute_regression_at_time(
    df,
    time_str="03:00",   # <-- no 'hour', es 'time_str'
    r=2000,
    price_col="close",
    out_col="reg03_fit"
)

# grados "visuales" normalizados (cambio relativo precio vs nº barras)
pendiente = round(segments['slope_per_bar'].iloc[-1], 4)
pendiente_grados = round(np.degrees(np.arctan(pendiente)), 4)
seg = df_with_fit.loc[segments['start'].iloc[-1]:segments['end'].iloc[-1]]
pendiente_norm = (seg["close"].iloc[-1] - seg["close"].iloc[0]) / len(seg)
pendiente_grados_norm = round(np.degrees(np.arctan(pendiente_norm)), 4)

print(f"\nLa pendiente de la Curva de Regresión es: {pendiente} ({pendiente_grados}°)")
print(f"Grados normalizados (escala visual): {pendiente_grados_norm}°\n")


# append regression into the df and save
# Append the regression values into your main df
df["reg03_fit"] = df_with_fit["reg03_fit"]

# Optional: print only the rows that have regression values
#print(df[df["reg03_fit"].notna()][["close", "reg03_fit"]])

# Or save just those rows to CSV for inspection
df[df["reg03_fit"].notna()][["close", "reg03_fit"]].to_csv("outputs/regression_segments.csv")

df["reg03_fit_up"] = df["reg03_fit"] + df["atr_slow"]*10
df["reg03_fit_down"] = df["reg03_fit"] - df["atr_slow"]*10

print(segments.tail())


print(df.tail())

# ==============================================================
# ==== 4) Guardar resultados completos ====
# ==============================================================
# ==== 4) Guardar resultados completos ====
out_csv = "outputs/es_formated_with_regressión_curves.csv"

# ✅ Escribe 'date' como columna explícita
df_to_save = df.reset_index()            # 'date' pasa a ser columna
df_to_save.to_csv(out_csv, index=False)  # ahora sí, sin perder 'date'

print(f"\n💾 Guardado: {out_csv}")



# ==============================================================
# ==== 5) strategy entrie====
# ==============================================================
tracking_record, summary_df = run_backtest_reg_bands()
print("\n",tracking_record,"\n")

# ==============================================================
# ==== 6) Gráficos ====
# ==============================================================

plot_chart_atr_regression(
    df=df,                                # tu df de precio con columnas ya calculadas
    symbol="ES",
    timeframe="near_tick_resampled",
    price_col="close",
    volume_col="volume",
    atr_fast_col="atr_fast",
    atr_slow_col="atr_slow",
    reg_col="reg03_fit",
    reg_up_col="reg03_fit_up",
    reg_down_col="reg03_fit_down",        # si no existe, se deriva con reg_down_factor
    reg_down_factor=10.0,
    vline_hour="03:00",
    trades_df=tracking_record,            # <- OJO: pasa el primer elemento si guardaste la tupla
)
