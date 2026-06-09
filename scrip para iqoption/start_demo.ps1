# start_demo.ps1
# Script para entrar na pasta do projeto e executar o template em modo demo (dry-run por padrão).

Set-Location -Path "C:\scrip para iqoption"
Write-Host "Diretório atual: $(Get-Location)"

# Pergunta se deve instalar dependências
$install = Read-Host "Instalar dependências? (y/n)"
if ($install -eq 'y') {
    python -m pip install -r requirements.txt
    python -m pip install iqoptionapi
}

Write-Host "Executando paper_trader_with_result.py (modo dry-run por padrão)..."
python "C:\scrip para iqoption\paper_trader_with_result.py"

Write-Host "Script finalizado. Verifique trades_log_with_result.csv para resultados simulados." 
