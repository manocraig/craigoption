"""
Template seguro para transformar sinais em ordens de PAPER TRADING (conta DEMO).

Configurações de segurança:
- `ENABLE_TRADING` (False por padrão) impede execuções acidentais.
- Use apenas em contas PRACTICE/DEMO.

Funcionalidades:
- Conecta à API comunitária `iqoptionapi` e força saldo PRACTICE.
- Busca candles, gera sinais via `trade_bot.generate_signals`.
- Ao detectar sinal novo, registra e (opcionalmente) envia ordem demo.
- Salva logs em `trades_log.csv`.

AVISO: Este é um template educacional. Verifique os termos de serviço e teste exaustivamente.
"""

import time
import csv
import os
from datetime import datetime

try:
    from iqoptionapi.stable_api import IQ_Option
except Exception:
    print('Biblioteca iqoptionapi não encontrada. Instale com: pip install iqoptionapi')
    raise

import pandas as pd
from trade_bot import generate_signals

# Segurança: evite execução real sem revisão
ENABLE_TRADING = False

# Parâmetros de trading
ASSET = 'EURUSD'
TIMEFRAME = 60  # segundos
AMOUNT = 1.0
COOLDOWN = 30  # segundos entre trades

LOG_FILE = 'trades_log.csv'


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


def fetch_candles(iq, pair=ASSET, timeframe=TIMEFRAME, count=200):
    now = time.time()
    candles = iq.get_candles(pair, int(timeframe/60) if timeframe>=60 else 1, count, now)
    df = pd.DataFrame(candles)
    if 'close' in df.columns:
        df = df.rename(columns={'close': 'Close'})
    return df[['Close']].copy()


def last_logged_signal():
    if not os.path.exists(LOG_FILE):
        return 0
    try:
        df = pd.read_csv(LOG_FILE)
        if df.empty:
            return 0
        return int(df.iloc[-1]['signal'])
    except Exception:
        return 0


def log_trade(timestamp, signal, action, amount, order_id=None):
    header = ['timestamp', 'signal', 'action', 'amount', 'order_id']
    exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(header)
        writer.writerow([timestamp, signal, action, amount, order_id or ''])


def execute_trade(iq, signal):
    direction = 'call' if signal == 1 else 'put'
    if not ENABLE_TRADING:
        print(f'[DRY-RUN] Ordem simulada: {direction} {AMOUNT} em {ASSET}')
        log_trade(datetime.utcnow().isoformat(), signal, direction, AMOUNT, order_id='DRY')
        return None

    # Exemplo de compra; ajuste expiry conforme API e instrumento
    try:
        print('Enviando ordem demo...')
        ok, order_id = iq.buy(AMOUNT, ASSET, direction, 1)
        if ok:
            print('Ordem enviada, id:', order_id)
            log_trade(datetime.utcnow().isoformat(), signal, direction, AMOUNT, order_id)
            return order_id
        else:
            print('Falha ao enviar ordem:', order_id)
            log_trade(datetime.utcnow().isoformat(), signal, 'failed', AMOUNT, order_id)
            return None
    except Exception as e:
        print('Erro ao enviar ordem:', e)
        log_trade(datetime.utcnow().isoformat(), signal, 'error', AMOUNT, None)
        return None


def main():
    # Substitua pelas credenciais da conta demo localmente
    EMAIL = 'seu_email@example.com'
    PASSWORD = 'sua_senha'

    print('Conectando (DEMO)...')
    iq = connect_demo(EMAIL, PASSWORD)
    print('Conectado. Iniciando monitoramento...')

    last_signal = last_logged_signal()
    while True:
        try:
            df = fetch_candles(iq, pair=ASSET, timeframe=TIMEFRAME, count=300)
            df = generate_signals(df)
            sig = int(df.iloc[-1]['signal'])
            now = datetime.utcnow().isoformat()

            if sig != 0 and sig != last_signal:
                print(f'Novo sinal: {sig} — processando')
                execute_trade(iq, sig)
                last_signal = sig
                time.sleep(COOLDOWN)
            else:
                print(f'Nenhuma mudança de sinal ({sig}). Aguardando...')
            time.sleep(5)
        except KeyboardInterrupt:
            print('Encerrado pelo usuário')
            break
        except Exception as e:
            print('Erro no loop principal:', e)
            time.sleep(5)


if __name__ == '__main__':
    main()
