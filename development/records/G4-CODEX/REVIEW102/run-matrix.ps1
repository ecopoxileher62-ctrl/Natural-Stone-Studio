param(
    [Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Output,
    [string[]]$Styles = @('A', 'B', 'C', 'D', 'E'),
    [string[]]$Stocks = @('1500x1000', '1200x1200', '900x600')
)

$sourcePath = (Resolve-Path -LiteralPath $Source).Path
$env:NSS_BENCH_SEED = '43'
foreach ($style in $Styles) {
    $env:NSS_BENCH_STYLE = $style
    foreach ($stock in $Stocks) {
        $length, $width = $stock -split 'x'
        $case = Join-Path $Output "$style-$stock"
        if (Test-Path (Join-Path $case 'result.json')) {
            continue
        }
        New-Item -ItemType Directory -Force $Output | Out-Null
        python application/benchmark_perf01.py $case $sourcePath $length $width *>  "$case.log"
        $LASTEXITCODE | Set-Content  "$case.exit.txt"
    }
}

