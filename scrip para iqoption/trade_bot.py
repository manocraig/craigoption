#!/usr/bin/env python3
import argparse
import numpy as np
import pandas as pd


def generate_synthetic(n=1000, seed=42):
    np.random.seed(seed)
    t = np.arange(n)
    price = 100 + np.cumsum(np.random.normal(0, 1, n)) + 5 * np.sin(0.02 * t)
    return pd.DataFrame({'Close': price})


def sma(series, window):
    return series.rolling(window).mean()


def rsi(series, window=14):
    delta = series.diff()
    up = delta.clip(lower=0)
    down = -delta.clip(upper=0)
    ma_up = up.rolling(window).mean()
    ma_down = down.rolling(window).mean()
    rs = ma_up / ma_down.replace(0, np.nan)
    rsi = 100 - 100 / (1 + rs)
    return rsi.fillna(50)


def generate_signals(df, fast=5, slow=20):
    df = df.copy()
    df['sma_fast'] = sma(df['Close'], fast)
    df['sma_slow'] = sma(df['Close'], slow)
    df['rsi'] = rsi(df['Close'])
    df['signal'] = 0
    df.loc[(df['sma_fast'] > df['sma_slow']) & (df['rsi'] < 70), 'signal'] = 1
    df.loc[(df['sma_fast'] < df['sma_slow']) & (df['rsi'] > 30), 'signal'] = -1
    df['signal'] = df['signal'].shift(1).fillna(0)
    return df


def backtest(df):
    df = df.copy()
    df['return'] = df['Close'].pct_change().fillna(0)
    df['strategy_return'] = df['signal'] * df['return']
    df['cum'] = (1 + df['strategy_return']).cumprod()
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--file', help='CSV file with a Close column')
    parser.add_argument('--demo', action='store_true', help='Use synthetic demo data')
    args = parser.parse_args()

    if args.file:
        df = pd.read_csv(args.file)
        if 'Close' not in df.columns:
            raise SystemExit('CSV must contain a Close column')
    else:
        df = generate_synthetic(1000)

    df = generate_signals(df)
    res = backtest(df)

    last = df.iloc[-1]
    sig = int(last['signal'])
    if sig == 1:
        print('SINAL: SUBIR (compra) — apenas uma indicação, sem garantia')
    elif sig == -1:
        print('SINAL: DESCER (venda) — apenas uma indicação, sem garantia')
    else:
        print('SINAL: NEUTRO')

    print('Retorno acumulado estratégia:', res['cum'].iloc[-1])
    res.to_csv('results.csv', index=False)
    print('Resultados salvos em results.csv')


if __name__ == '__main__':
    main()
