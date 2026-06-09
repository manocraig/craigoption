"""
Auto Trader Demo

Analisa candles, calcula indicadores simples (SMA crossover, RSI, slope)
e decide automaticamente enviar ordens DEMO (ou dry-run). Use com conta PRACTICE.

Exemplo:
python auto_trader_demo.py --email seu_email --password sua_senha --asset EURUSD --interval 30 --enable-trading

Segurança: por padrão é dry-run. Habilite ordens reais apenas em conta DEMO e com --enable-trading.
"""

import time
import argparse
from datetime import datetime

import numpy as np
import pandas as pd

import paper_trader_with_result as pt
from trade_bot import generate_signals


def slope_signal(series, window=30):
    if len(series) < window:
        return 0.0
    y = series[-window:]
    x = np.arange(len(y))
    m = np.polyfit(x, y, 1)[0]
    return m


def decide(df):
    # usa sinais gerados por generate_signals
    df = generate_signals(df)
    last = df.iloc[-1]
    sig = int(last['signal'])
    rsi_val = last.get('rsi', 50)
    closes = df['Close'].values
    m = slope_signal(closes, window=30)

    # normaliza e combina
    slope_sign = 1 if m > 0 else -1 if m < 0 else 0
    rsi_score = (50 - rsi_val) / 50  # positivo se oversold (compra), negativo se overbought

    score = 0.6 * sig + 0.3 * slope_sign + 0.1 * rsi_score

    if score >= 0.5:
        return 1, score
    if score <= -0.5:
        return -1, score
    return 0, score


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--email')
    parser.add_argument('--password')
    parser.add_argument('--asset', default='EURUSD')
    parser.add_argument('--interval', type=int, default=30, help='Tempo entre checagens (s)')
    parser.add_argument('--amount', type=float, default=1.0)
    parser.add_argument('--enable-trading', action='store_true')
    args = parser.parse_args()

    # Ajusta parametros do módulo paper_trader
    pt.ASSET = args.asset
    pt.AMOUNT = args.amount
    pt.ENABLE_TRADING = args.enable_trading

    EMAIL = args.email
    PASSWORD = args.password

    iq = None
    if EMAIL and PASSWORD and hasattr(pt, 'connect_demo'):
        try:
            iq = pt.connect_demo(EMAIL, PASSWORD)
        except Exception as e:
            print('Falha ao conectar (continuando em simulação):', e)
            iq = None

    last_action_time = 0
    print('Auto trader iniciado. Dry-run' if not pt.ENABLE_TRADING else 'Auto trader iniciado. ORDENS ATIVAS (DEMO)')

    try:
        while True:
            try:
                # busca candles (se conectado) ou usa dados sintéticos
                if iq:
                    df = pt.fetch_candles(iq, pair=pt.ASSET, timeframe=pt.TIMEFRAME, count=200)
                else:
                    df = pd.DataFrame({'Close': np.linspace(100, 100, 200)})

                decision, score = decide(df)
                now = time.time()
                print(f'[{datetime.utcnow().isoformat()}] score={score:.3f} decision={decision}')

                if decision != 0 and now - last_action_time >= args.interval:
                    print('Enviando ordem (ou simulando)...')
                    pt.execute_trade_and_record(iq, decision)
                    last_action_time = now

                time.sleep(args.interval)
            except KeyboardInterrupt:
                print('Encerrado pelo usuário')
                break
            except Exception as e:
                print('Erro no loop principal:', e)
                time.sleep(5)
    finally:
        print('Auto trader finalizado')


if __name__ == '__main__':
    main()
