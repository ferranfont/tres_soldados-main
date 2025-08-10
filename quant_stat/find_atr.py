import pandas as pd
import ta  # pip install ta

def add_atr_fast_slow(df: pd.DataFrame, fast_period: int = 5, slow_period: int = 14) -> pd.DataFrame:
    """
    Añade columnas 'atr_fast' y 'atr_slow' al DataFrame usando la librería ta.
    Requiere columnas: 'high', 'low', 'close'.
    """
    data = df.copy()
    
    # ATR rápido
    data['atr_fast'] = ta.volatility.AverageTrueRange(
        high=data['high'],
        low=data['low'],
        close=data['close'],
        window=fast_period,
        fillna=False
    ).average_true_range()
    
    # ATR lento
    data['atr_slow'] = ta.volatility.AverageTrueRange(
        high=data['high'],
        low=data['low'],
        close=data['close'],
        window=slow_period,
        fillna=False
    ).average_true_range()
    
    return data
