# FILE: backtest_reg_bands_fn.py
import os
import pandas as pd
import numpy as np

def run_backtest_reg_bands():
    """
    Backtest:
      - Long when close < reg03_fit_down
      - Short when close > reg03_fit_up
      - SL = 10 * atr_slow, TP = 20 * atr_slow
      - Execute at next bar's open for entries/exits
    """

    # -----------------------------
    # "Parameters" (internal)
    # -----------------------------
    CSV_PATH        = "outputs/es_formated_with_regressión_curves.csv"
    PRICE_COL       = "close"
    OPEN_COL        = "open"
    ATR_COL         = "atr_slow"
    REG_UP_COL      = "reg03_fit_up"
    REG_DN_COL      = "reg03_fit_down"

    SL_ATR          = 10.0
    TP_ATR          = 20.0

    ENABLE_LONG     = True
    ENABLE_SHORT    = True

    POINT_VALUE     = 50  # multiplier for pnl → USD

    TRADES_CSV_OUT  = "outputs/tracking_record_reg_bands_trades.csv"
    # -----------------------------
    # Load (robusto)
    # -----------------------------
    parse_ok = False
    if os.path.exists(CSV_PATH):
        df = pd.read_csv(CSV_PATH)

        # Caso 1: viene con columna 'date'
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df = df.set_index("date").sort_index()
            parse_ok = True

        # Caso 2: por si acaso se guardó con índice (index=True) y sin columna explícita
        if not parse_ok and df.columns[0].lower() in ("date",):
            df[df.columns[0]] = pd.to_datetime(df[df.columns[0]], errors="coerce")
            df = df.set_index(df.columns[0]).sort_index()
            parse_ok = True

        if not parse_ok:
            raise ValueError("El CSV no contiene columna/índice 'date'. Vuelve a guardarlo con reset_index().")
    else:
        raise FileNotFoundError(CSV_PATH)

    required = [PRICE_COL, OPEN_COL, ATR_COL, REG_UP_COL, REG_DN_COL]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in CSV: {missing}")

    for c in required:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=required).copy()

    # -----------------------------
    # Helpers
    # -----------------------------
    def side_to_int(side: str) -> int:
        return 1 if side == "LONG" else -1

    def price_move(entry, exit_, side):
        s = side_to_int(side)
        return (exit_ - entry) * s

    # -----------------------------
    # Backtest loop
    # -----------------------------
    position = None
    entry_price = np.nan
    entry_time  = None
    atr_entry   = np.nan
    tp_level = np.nan
    sl_level = np.nan

    trades = []
    times = df.index.to_list()

    for i in range(len(df) - 1):
        tn  = times[i + 1]
        row = df.iloc[i]
        nxt = df.iloc[i + 1]

        close  = row[PRICE_COL]
        atr    = row[ATR_COL]
        up     = row[REG_UP_COL]
        down   = row[REG_DN_COL]
        nopen  = nxt[OPEN_COL]

        if position is None:
            if ENABLE_LONG and pd.notna(down) and close < down:
                position   = "LONG"
                entry_time = tn
                entry_price= nopen
                atr_entry  = atr
                tp_level   = entry_price + TP_ATR * atr_entry
                sl_level   = entry_price - SL_ATR * atr_entry
                continue

            if ENABLE_SHORT and pd.notna(up) and close > up:
                position   = "SHORT"
                entry_time = tn
                entry_price= nopen
                atr_entry  = atr
                tp_level   = entry_price - TP_ATR * atr_entry
                sl_level   = entry_price + SL_ATR * atr_entry
                continue

        else:
            exit_reason = None
            if position == "LONG":
                if close >= tp_level:
                    exit_reason = "TP"
                    exit_price  = nopen
                elif close <= sl_level:
                    exit_reason = "SL"
                    exit_price  = nopen
            else:
                if close <= tp_level:
                    exit_reason = "TP"
                    exit_price  = nopen
                elif close >= sl_level:
                    exit_reason = "SL"
                    exit_price  = nopen

            if exit_reason:
                pnl = price_move(entry_price, exit_price, position)
  # ✅ Mapeo de índices a timestamps y fecha
                entry_dt = pd.Timestamp(entry_time)   # aquí entry_time ya es Timestamp del índice
                exit_dt  = pd.Timestamp(tn)

                trades.append({
                    "side": position,
                    "entry_time": entry_dt,            # ✅ timestamp
                    "entry_date": entry_dt.date(),     # ✅ solo fecha
                    "entry_price": float(entry_price),
                    "exit_time": exit_dt,              # ✅ timestamp
                    "exit_date": exit_dt.date(),       # ✅ solo fecha
                    "exit_price": float(exit_price),
                    "atr_at_entry": float(atr_entry),
                    "tp_level": float(tp_level),
                    "sl_level": float(sl_level),
                    "exit_reason": exit_reason,
                    "pnl": float(pnl),
                })

                position = None
                entry_price = np.nan
                atr_entry   = np.nan
                tp_level = sl_level = np.nan
                entry_time = None

    trades_df = pd.DataFrame(trades)
    if not trades_df.empty:
        trades_df["cum_pnl"] = trades_df["pnl"].cumsum()
        trades_df["profit_usd"] = trades_df["pnl"] * POINT_VALUE
        trades_df["cum_usd_profit"] = trades_df["cum_pnl"] * POINT_VALUE

        win_rate = (trades_df["pnl"] > 0).mean() * 100
        summary_df = pd.DataFrame({
            "Metric": [
                "Number of Trades",
                "Win Rate (%)",
                "Total PnL",
                "Total USD Profit",
                "Average PnL",
                "Final Cum PnL",
                "Final Cum USD Profit"
            ],
            "Value": [
                len(trades_df),
                round(win_rate, 2),
                round(trades_df["pnl"].sum(), 2),
                round(trades_df["profit_usd"].sum(), 2),
                round(trades_df["pnl"].mean(), 2),
                round(trades_df["cum_pnl"].iloc[-1], 2),
                round(trades_df["cum_usd_profit"].iloc[-1], 2)
            ]
        })
    else:
        summary_df = pd.DataFrame({
            "Metric": ["Number of Trades","Win Rate (%)","Total PnL","Total USD Profit","Average PnL","Final Cum PnL","Final Cum USD Profit"],
            "Value": [0,0,0,0,0,0,0]
        })

    os.makedirs(os.path.dirname(TRADES_CSV_OUT), exist_ok=True)
    trades_df.to_csv(TRADES_CSV_OUT, index=False)
    print(f"💾 Trades saved to: {TRADES_CSV_OUT}")
    print("\n📊 Summary Trading Table:")
    print("==========================================")
    print(summary_df.to_string(index=False))
    print("==========================================\n")
    return trades_df, summary_df
