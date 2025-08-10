import os
import numpy as np
import pandas as pd

def compute_regression_at_time(
    df: pd.DataFrame,
    time_str: str = "03:00",
    r: int = 500,
    price_col: str = "close",
    out_col: str = "reg03_fit",
    save_segments_csv: str = "outputs/regression_03_segments.csv",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    For each day, find the first bar at/after `time_str`, take at least `r` rows,
    fit a linear regression (price ~ a + b * bar_index), and store:
      - a column `out_col` with fitted values on the selected segment (NaN elsewhere)
      - a per-day summary table with slope/intercept/R²/times

    Requirements:
      - df index must be a DatetimeIndex (timezone-consistent)
      - df must have column `price_col`
    Returns:
      (df_with_fit, segments_df)
    """
    if not isinstance(df.index, pd.DatetimeIndex):
        # If 'date' is a column, promote it to index
        if "date" in df.columns:
            df = df.copy()
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df = df.set_index("date").sort_index()
        else:
            raise ValueError("DataFrame must have a DatetimeIndex or a 'date' column.")

    if price_col not in df.columns:
        raise ValueError(f"Missing price column '{price_col}' in df.")

    # Prepare output column with NaNs
    out = df.copy()
    out[out_col] = np.nan

    # Parse the target time (only HH:MM)
    try:
        target_h, target_m = map(int, time_str.split(":")[:2])
    except Exception:
        raise ValueError("time_str must be like '03:00' (HH:MM).")

    segments = []  # to collect per-day meta info

    # Group by calendar day (using the index date)
    for day, dday in out.groupby(out.index.date, sort=True):
        # subset for this day
        dday = dday.copy()
        # find first row at/after target time
        mask_after = (dday.index.hour > target_h) | (
            (dday.index.hour == target_h) & (dday.index.minute >= target_m)
        )
        dstart = dday[mask_after]
        if dstart.empty:
            # no data at/after time for this day
            continue

        # first index at/after 03:00
        start_idx = dstart.index[0]

        # slice from start forward
        tail = dday.loc[start_idx:]
        if len(tail) < r:
            # not enough rows for this day
            continue

        seg = tail.iloc[:r].copy()
        y = seg[price_col].to_numpy(dtype=float)
        x = np.arange(len(y), dtype=float)

        # regression y ~ a + b*x
        # slope b, intercept a
        b, a = np.polyfit(x, y, 1)  # returns [slope, intercept]
        y_hat = a + b * x

        # R²
        ss_res = np.sum((y - y_hat) ** 2)
        ss_tot = np.sum((y - y.mean()) ** 2)
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan

        # write fitted back to output df
        matches = np.where(out.index.values == seg.index[0])[0]
        if len(matches) == 0:
            # por si acaso (no debería pasar)
            continue
        start_pos = int(matches[0])
        end_pos = start_pos + len(seg)

        # Asigna por posición (contiguo): evita problemas con etiquetas duplicadas
        col_pos = out.columns.get_loc(out_col)
        out.iloc[start_pos:end_pos, col_pos] = y_hat

        # store metadata
        segments.append({
            "day": pd.Timestamp(day),
            "start": seg.index[0],
            "end": seg.index[-1],
            "n_rows": int(len(seg)),
            "price_col": price_col,
            "intercept": float(a),
            "slope_per_bar": float(b),
            "r2": float(r2),
            "start_price": float(y[0]),
            "end_price": float(y[-1]),
        })

    segments_df = pd.DataFrame(segments).sort_values(["day", "start"]) if segments else pd.DataFrame(
        columns=["day","start","end","n_rows","price_col","intercept","slope_per_bar","r2","start_price","end_price"]
    )

    # save segments table for later plotting
    if save_segments_csv:
        os.makedirs(os.path.dirname(save_segments_csv), exist_ok=True)
        segments_df.to_csv(save_segments_csv, index=False)

    if not segments_df.empty:
        print("\n=== Información de la curva de regresión (Transpuesta) ===")
        print(segments_df.T)
        

    

    return out, segments_df
