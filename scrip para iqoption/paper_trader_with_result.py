"""
Template estendido para PAPER TRADING (DEMO) que verifica o resultado de cada operação
e registra `outcome` e `profit` no log.

Comportamento:
- Modo dry-run (padrão) simula resultado comparando próxima vela.
- Modo real tenta obter resultado via `iq.check_win` quando disponível.
- Logs em `trades_log_with_result.csv` com campos adicionais `outcome` e `profit`.

Use com conta PRACTICE/DEMO e revise `ENABLE_TRADING` antes de ativar.
"""

import time
import csv
import os
from datetime import datetime

try:
    from iqoptionapi.stable_api import IQ_Option
except Exception:
    print('Biblioteca iqoptionapi não encontrada. Para execução real, instale com: pip install iqoptionapi')

import pandas as pd
from trade_bot import generate_signals
import argparse

# Segurança: evita execuções reais acidentais
ENABLE_TRADING = False

# Parâmetros
ASSET = 'EURUSD'
TIMEFRAME = 60  # segundos
AMOUNT = 1.0
COOLDOWN = 30
LOG_FILE = 'trades_log_with_result.csv'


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


def fetch_candles(iq, pair=ASSET, timeframe=TIMEFRAME, count=3):
    now = time.time()
    # adapt timeframe to minutes for the library if needed
    period = int(timeframe/60) if timeframe >= 60 else 1
    candles = iq.get_candles(pair, period, count, now)
    df = pd.DataFrame(candles)
    if 'close' in df.columns:
        df = df.rename(columns={'close': 'Close'})
    return df[['Close']].copy()


def append_log(row):
    header = ['timestamp', 'signal', 'action', 'amount', 'order_id', 'outcome', 'profit']
    exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(header)
        writer.writerow(row)


def simulate_trade_outcome(iq):
    # busca duas últimas velas e usa direção da última para simular win/loss
    df = fetch_candles(iq, count=2)
    if len(df) < 2:
        return 'unknown', 0.0
    prev, last = df['Close'].iloc[-2], df['Close'].iloc[-1]
    direction_up = last > prev
    return direction_up, (last - prev) / prev


def execute_trade_and_record(iq, signal):
    direction = 'call' if signal == 1 else 'put'
    timestamp = datetime.utcnow().isoformat()

    if not ENABLE_TRADING:
        # dry-run: log order_id as DRY and simulate outcome
        print(f'[DRY-RUN] Simulando {direction} {AMOUNT} em {ASSET}')
        dir_up, ret = simulate_trade_outcome(iq)
        win = (dir_up and signal == 1) or (not dir_up and signal == -1)
        profit = AMOUNT * 0.8 if win else -AMOUNT
        outcome = 'win' if win else 'loss'
        append_log([timestamp, signal, direction, AMOUNT, 'DRY', outcome, profit])
        print(f'[DRY-RUN] Resultado simulado: {outcome}, profit={profit}')
        return None

    # execução real (somente se ENABLE_TRADING=True)
    try:
        ok, order_id = iq.buy(AMOUNT, ASSET, direction, 1)
    except Exception as e:
        print('Erro ao enviar ordem:', e)
        append_log([timestamp, signal, direction, AMOUNT, '', 'error', 0.0])
        return None

    if not ok:
        print('Ordem não aceita pela API:', order_id)
        append_log([timestamp, signal, direction, AMOUNT, order_id, 'rejected', 0.0])
        return None

    # tenta checar resultado via API se disponível
    time.sleep(1)
    profit = None
    outcome = 'unknown'
    try:
        if hasattr(iq, 'check_win'):
            # alguns forks retornam valor positivo/negativo
            result = iq.check_win(order_id)
            if isinstance(result, (int, float)):
                profit = float(result)
                outcome = 'win' if profit > 0 else 'loss' if profit < 0 else 'breakeven'
        elif hasattr(iq, 'get_position'):  # fallback
            info = iq.get_position(order_id)
            profit = info.get('profit') if info else None
            if profit is not None:
                outcome = 'win' if profit > 0 else 'loss' if profit < 0 else 'breakeven'
    except Exception as e:
        print('Não foi possível obter resultado via API:', e)

    # se API não retornou profit, tentamos simular pela vela seguinte
    if profit is None:
        dir_up, ret = simulate_trade_outcome(iq)
        win = (dir_up and signal == 1) or (not dir_up and signal == -1)
        profit = AMOUNT * 0.8 if win else -AMOUNT
        outcome = 'win' if win else 'loss'

    append_log([timestamp, signal, direction, AMOUNT, order_id, outcome, profit])
    print(f'Ordem {order_id} registrada: outcome={outcome}, profit={profit}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--email', help='Email da conta IQ Option (usa IQ_EMAIL se ausente)')
    parser.add_argument('--password', help='Senha da conta IQ Option (usa IQ_PASS se ausente)')
    parser.add_argument('--enable-trading', action='store_true', help='Ativa envio de ordens (só use em DEMO)')
    parser.add_argument('--test-connection', action='store_true', help='Testa apenas a conexão e sai')
    args = parser.parse_args()

    # Prioriza argumentos CLI, depois variáveis de ambiente
    EMAIL = args.email or os.environ.get('IQ_EMAIL') or 'seu_email@example.com'
    PASSWORD = args.password or os.environ.get('IQ_PASS') or 'sua_senha'

    # Atualiza flag global de trading conforme argumento ou variável de ambiente
    global ENABLE_TRADING
    env_enable = os.environ.get('IQ_ENABLE_TRADING')
    if args.enable_trading:
        ENABLE_TRADING = True
    elif env_enable is not None:
        ENABLE_TRADING = env_enable.lower() in ('1', 'true', 'yes')

    print('Conectando (DEMO)...')
    iq = None
    if 'IQ_Option' in globals():
        try:
            iq = connect_demo(EMAIL, PASSWORD)
        except Exception as e:
            print('Falha ao conectar:', e)
            iq = None

    if args.test_connection:
        print('Teste de conexão finalizado. Status:', 'OK' if iq else 'FAILED')
        return

    print('Conectado.' if iq else 'Executando sem conexão real (apenas simulação)')

    last_signal = None
    try:
        while True:
            try:
                if iq:
                    df = fetch_candles(iq, count=300)
                else:
                    df = generate_signals(pd.DataFrame({'Close': pd.Series([100.0])}))

                df = generate_signals(df)
                sig = int(df.iloc[-1]['signal'])
                if sig != 0 and sig != last_signal:
                    print('Novo sinal detectado:', sig)
                    execute_trade_and_record(iq, sig)
                    last_signal = sig
                else:
                    print('Sem mudança de sinal')
                time.sleep(5)
            except KeyboardInterrupt:
                break
            except Exception as e:
                print('Erro no loop:', e)
                time.sleep(5)
    finally:
        print('Encerrando')


if __name__ == '__main__':
    main()
