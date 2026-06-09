"""
Template de exemplo para conectar na conta DEMO do IQ Option.

ATENÇÃO:
- Use somente para contas demo/practice.
- Não compartilhe credenciais.
- Verifique os Termos de Uso do IQ Option antes de automatizar.

Este arquivo é um template educativo. Ajuste conforme a biblioteca que estiver disponível.
"""

import time
import pandas as pd

try:
    from iqoptionapi.stable_api import IQ_Option
except Exception:
    print('Biblioteca iqoptionapi não encontrada. Instale com: pip install iqoptionapi')
    raise

from trade_bot import generate_signals


def connect_demo(email: str, password: str):
    iq = IQ_Option(email, password)
    ok, reason = iq.connect()
    if not ok:
        raise SystemExit(f'Falha ao conectar: {reason}')
    try:
        iq.change_balance('PRACTICE')
    except Exception:
        pass
    return iq


def fetch_recent_candles(iq, pair='EURUSD', timeframe=60, count=200):
    # get_candles(timestamp em segundos)
    now = time.time()
    candles = iq.get_candles(pair, timeframe, count, now)
    df = pd.DataFrame(candles)
    # Ajusta coluna de fechamento se necessário
    if 'close' in df.columns:
        df = df.rename(columns={'close': 'Close'})
    df = df[['Close']].copy()
    return df


def main():
    # Substitua pelas suas credenciais da conta demo localmente
    EMAIL = 'seu_email@example.com'
    PASSWORD = 'sua_senha'

    print('Conectando (somente demo)...')
    iq = connect_demo(EMAIL, PASSWORD)
    print('Conectado. Buscando candles...')

    df = fetch_recent_candles(iq, pair='EURUSD', timeframe=60, count=300)
    df = generate_signals(df)
    last = df.iloc[-1]
    sig = int(last['signal'])
    if sig == 1:
        print('SINAL DEMO: SUBIR (call) — apenas indicação educacional')
    elif sig == -1:
        print('SINAL DEMO: DESCER (put) — apenas indicação educacional')
    else:
        print('SINAL DEMO: NEUTRO')

    # Exemplo comentado de execução (NÃO RECOMENDADO sem validação):
    # amount = 1  # valor por operação
    # direction = 'call' if sig == 1 else 'put'
    # if sig != 0:
    #     print('Abrindo operação de exemplo (comentado)')
    #     iq.buy(amount, 'EURUSD', direction, 1)


if __name__ == '__main__':
    main()
