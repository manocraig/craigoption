# start_autoclick.ps1
# Script para executar o auto clicker do IQ Option em modo demo.

Set-Location -Path "C:\scrip para iqoption"
Write-Host "Diretório atual: $(Get-Location)"

$install = Read-Host "Instalar dependências necessárias? (y/n)"
if ($install -eq 'y') {
    python -m pip install -r requirements.txt
}

$calibrate = Read-Host "Deseja calibrar os botões antes de iniciar? (y/n)"
if ($calibrate -eq 'y') {
    python .\auto_clicker.py --calibrate-buttons
}

Write-Host "Iniciando auto clicker em modo demo."
Write-Host "Se quiser realmente clicar, use --enable-clicks e --load-calibration."
python .\auto_clicker.py --load-calibration --interval 5 --click-delay 30

Write-Host "Execução finalizada."