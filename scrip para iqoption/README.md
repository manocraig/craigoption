# Bot educacional de análise de gráfico (simulação)

Este repositório contém um esqueleto simples em Python para analisar preços, gerar sinais básicos (SMA crossover + RSI) e executar um backtest minimal.

Uso básico:

```bash
python trade_bot.py --demo
python trade_bot.py --file seu_arquivo.csv
```

Auto clicker (modo simulado):

```bash
python auto_clicker.py --asset EURUSD --interval 30
```

Auto clicker com cliques reais em conta demo usando coordenadas:

```bash
python auto_clicker.py --asset EURUSD --interval 5 --click-delay 30 --enable-clicks --click-up-x 100 --click-up-y 500 --click-down-x 200 --click-down-y 500
```

`--interval` controla o tempo entre análises quando a decisão for neutra, e `--click-delay 30` faz o script esperar 30 segundos após analisar o gráfico antes de clicar.

Calibrar posições dos botões no aplicativo:

```bash
python auto_clicker.py --calibrate-buttons
```

Após calibrar, use as coordenadas salvas com:

```bash
python auto_clicker.py --enable-clicks --load-calibration
```

Agora a calibração também salva a cor do pixel nos pontos capturados. Antes de clicar o script verifica se a cor atual no ponto é semelhante à cor calibrada, evitando cliques quando o botão não estiver visível. Use `--color-tolerance` para ajustar sensibilidade (padrão 40).

Se você tiver imagens dos botões do aplicativo, pode usar:

```bash
python auto_clicker.py --enable-clicks --up-button-image button_up.png --down-button-image button_down.png
```

Requisitos:

```bash
pip install -r requirements.txt
```

Observações importantes:
- Não há garantia de lucros. Este código serve apenas para fins educacionais e de simulação.
- Conectar a contas reais (IQ Option ou outras) pode violar termos de uso e envolve riscos financeiros. Não compartilhe credenciais aqui.

Próximos passos sugeridos:
- Rodar backtests mais completos e calibrar parâmetros.
- Adicionar gerenciamento de risco e limites de posição.
- Integrar apenas com contas demo via APIs oficiais, verificando ToS.
