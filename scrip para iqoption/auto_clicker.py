"""
Auto Clicker Demo

Este script decide automaticamente subir ou descer com base em análise de gráfico e, se habilitado,
clique nos botões do aplicativo IQ Option (ou página web) usando PyAutoGUI.

Use apenas em conta DEMO/PRÁTICA. Por padrão, apenas simula a decisão.
"""

import argparse
import json
import os
import time
from datetime import datetime

import numpy as np
import pandas as pd

try:
    import pyautogui
except ImportError:
    pyautogui = None
    print('Aviso: pyautogui não encontrado. Instale com: python -m pip install pyautogui pillow')
    print('Sem pyautogui, o modo --enable-clicks e --calibrate-buttons não funcionarão.')

from trade_bot import generate_synthetic, generate_signals

CONFIG_FILE = 'auto_clicker_config.json'


def load_calibration():
    if not os.path.exists(CONFIG_FILE):
        return {}
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_calibration(settings):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2)


def calibrate_buttons():
    if pyautogui is None:
        print('Erro: pyautogui não está instalado. Instale com python -m pip install pyautogui pillow')
        return {}
    print('Calibração de botões iniciada.')
    print('Opções de calibração: pressione Enter para captura por Enter (padrão), ou pressione qualquer tecla para captura rápida.')
    try:
        import msvcrt
        print('Pressione Enter para usar Enter, ou qualquer outra tecla para captura por tecla...')
        ch = msvcrt.getwch()
        use_key = ch != '\r' and ch != '\n'
    except Exception:
        use_key = False

    if use_key:
        input('Coloque o cursor sobre o botão SUBIR e, quando pronto, pressione qualquer tecla...')
        up = pyautogui.position()
        print(f'Posição SUBIR: {up.x}, {up.y}')
        input('Coloque o cursor sobre o botão DESCER e, quando pronto, pressione qualquer tecla...')
        down = pyautogui.position()
        print(f'Posição DESCER: {down.x}, {down.y}')
    else:
        input('Coloque o cursor sobre o botão SUBIR e pressione Enter...')
        up = pyautogui.position()
        print(f'Posição SUBIR: {up.x}, {up.y}')
        input('Coloque o cursor sobre o botão DESCER e pressione Enter...')
        down = pyautogui.position()
        print(f'Posição DESCER: {down.x}, {down.y}')
    settings = {
        'click_up_x': up.x,
        'click_up_y': up.y,
        'click_down_x': down.x,
        'click_down_y': down.y,
        'up_color': None,
        'down_color': None,
    }
    # captura cor do pixel nos pontos calibrados
    try:
        img = pyautogui.screenshot()
        settings['up_color'] = img.getpixel((up.x, up.y))
        settings['down_color'] = img.getpixel((down.x, down.y))
        print(f'Cor SUBIR: {settings["up_color"]}, Cor DESCER: {settings["down_color"]}')
    except Exception:
        print('Não foi possível capturar cor dos pixels (talvez permissões).')
    save_calibration(settings)
    print(f'Configuração salva em {CONFIG_FILE}')
    return settings


def slope_signal(series, window=30):
    if len(series) < window:
        return 0.0
    y = series[-window:]
    x = np.arange(len(y))
    m = np.polyfit(x, y, 1)[0]
    return m


def decide(df):
    df = generate_signals(df)
    last = df.iloc[-1]
    sig = int(last['signal'])
    rsi_val = last.get('rsi', 50)
    closes = df['Close'].values
    m = slope_signal(closes, window=30)
    slope_sign = 1 if m > 0 else -1 if m < 0 else 0
    rsi_score = (50 - rsi_val) / 50
    score = 0.6 * sig + 0.3 * slope_sign + 0.1 * rsi_score
    if score >= 0.5:
        return 1, score
    if score <= -0.5:
        return -1, score
    return 0, score


def find_button(image_path, confidence=0.8):
    if pyautogui is None:
        print('Erro: pyautogui não está instalado. Instale com python -m pip install pyautogui pillow')
        return None
    try:
        location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
        return location
    except Exception as e:
        print('Erro ao localizar imagem:', e)
        return None


def do_click(action, args):
    if pyautogui is None:
        print('Erro: pyautogui não está instalado. Instale com python -m pip install pyautogui pillow')
        return False

    if args.up_button_image and args.down_button_image:
        if action == 1:
            point = find_button(args.up_button_image, args.confidence)
        else:
            point = find_button(args.down_button_image, args.confidence)
        if point:
            pyautogui.click(point.x, point.y)
            return True
        return False

    x = args.click_up_x if action == 1 else args.click_down_x
    y = args.click_up_y if action == 1 else args.click_down_y
    if x is not None and y is not None:
        # se houver calibração com cores, verifique semelhança antes de clicar
        try:
            cfg = load_calibration()
            tol = getattr(args, 'color_tolerance', 40)
            key_color = cfg.get('up_color') if action == 1 else cfg.get('down_color')
            if key_color:
                img = pyautogui.screenshot()
                cur_color = img.getpixel((x, y))
                # distância euclidiana RGB
                dist = sum((cur_color[i] - key_color[i]) ** 2 for i in range(3)) ** 0.5
                if dist > tol:
                    print(f'Cor atual {cur_color} difere da calibrada {key_color} (dist={dist:.1f}) — pulando clique')
                    return False
        except Exception:
            pass
        pyautogui.click(x, y)
        return True
    print('Nenhuma coordenada de clique definida para a ação', action)
    return False


def fetch_demo_data(args):
    if args.live and args.asset:
        print('Live data não disponível neste template. Use um feed ou conecte com API.')
    return generate_synthetic(200)


def main():
    parser = argparse.ArgumentParser(description='Auto clicker do IQ Option (demo).')
    parser.add_argument('--asset', default='EURUSD')
    parser.add_argument('--interval', type=int, default=5, help='Tempo entre análises quando neutro (segundos)')
    parser.add_argument('--click-delay', type=int, default=30, help='Tempo de espera após análise antes de clicar (segundos)')
    parser.add_argument('--enable-clicks', action='store_true')
    parser.add_argument('--up-button-image', help='Imagem do botão Subir para localizar no ecrã')
    parser.add_argument('--down-button-image', help='Imagem do botão Descer para localizar no ecrã')
    parser.add_argument('--click-up-x', type=int)
    parser.add_argument('--click-up-y', type=int)
    parser.add_argument('--click-down-x', type=int)
    parser.add_argument('--click-down-y', type=int)
    parser.add_argument('--confidence', type=float, default=0.8)
    parser.add_argument('--color-tolerance', type=float, default=40.0, help='Tolerância de cor RGB para validação antes de clicar (0-441)')
    parser.add_argument('--live', action='store_true', help='usado para dados reais se for implementado')
    parser.add_argument('--show-locations', action='store_true', help='mostra as posições dos botões na tela')
    parser.add_argument('--calibrate-buttons', action='store_true', help='calibra automaticamente os botões subir/descêr')
    parser.add_argument('--load-calibration', action='store_true', help='carrega as coordenadas salvas de auto_clicker_config.json')
    args = parser.parse_args()

    if args.calibrate_buttons:
        calibrate_buttons()
        return

    calibration = load_calibration() if args.load_calibration else {}
    if args.load_calibration:
        args.click_up_x = calibration.get('click_up_x', args.click_up_x)
        args.click_up_y = calibration.get('click_up_y', args.click_up_y)
        args.click_down_x = calibration.get('click_down_x', args.click_down_x)
        args.click_down_y = calibration.get('click_down_y', args.click_down_y)

    print('Auto clicker iniciado. Cliques habilitados:' if args.enable_clicks else 'Auto clicker iniciado em modo simulado.')

    if args.show_locations and args.up_button_image and args.down_button_image:
        print('Localizando botão SUBIR...')
        print(find_button(args.up_button_image, confidence=args.confidence))
        print('Localizando botão DESCER...')
        print(find_button(args.down_button_image, confidence=args.confidence))
        return

    while True:
        try:
            df = fetch_demo_data(args)
            action, score = decide(df)
            now = datetime.utcnow().isoformat()
            print(f'[{now}] score={score:.3f} ação={action}')

            if action == 1:
                print('Decisão: SUBIR')
            elif action == -1:
                print('Decisão: DESCER')
            else:
                print('Decisão: NEUTRO')

            if args.enable_clicks and action != 0:
                print(f'Analisado. Aguardando {args.click_delay} segundos antes de clicar...')
                time.sleep(args.click_delay)
                clicked = do_click(action, args)
                print('Clique enviado.' if clicked else 'Clique não enviado.')
            else:
                print('Modo simulado - nenhum clique será efetuado.')

            if not (args.enable_clicks and action != 0):
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print('Encerrando auto clicker...')
            break
        except Exception as e:
            print('Erro no loop:', e)
            time.sleep(5)


if __name__ == '__main__':
    main()
