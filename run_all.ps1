Set-Location $PSScriptRoot
$engine = if ($env:OSENGINE) { $env:OSENGINE } else { "C:\dev\omniscript\omniscript\bin\Release-windows-x86_64\Osengine.exe" }
if (-not (Test-Path $engine)) { Write-Host "Engine not found: $engine"; exit 1 }
$failed = @()
$total = [Diagnostics.Stopwatch]::StartNew()
foreach ($t in "instr_test","blink_test","timer_test","periph_test","parts_test","spice_test","netlist_test","pins_test","rig_test","oled_test","bench") {
    $newest = (Get-ChildItem src\avr\*.oms, src\parts.oms, src\spice.oms, src\model.oms, src\netlist.oms, src\rig.oms, src\session.oms, src\oled.oms, "src\tests\avr_instr\$t.oms" | Sort-Object LastWriteTime | Select-Object -Last 1).LastWriteTime
    $sw = [Diagnostics.Stopwatch]::StartNew()
    if ((Test-Path "$t.exe") -and (Get-Item "$t.exe").LastWriteTime -gt $newest) {
        Write-Host "===== $t : unchanged, not recompiling ====="
    } else {
        Write-Host "===== $t : compiling ====="
        if (Test-Path "$t.exe") { Remove-Item "$t.exe" }
        & $engine --make -o "$t.exe" "src\tests\avr_instr\$t.oms"
        Write-Host ("compile: {0:N2} s" -f $sw.Elapsed.TotalSeconds)
        if (-not (Test-Path "$t.exe")) { $failed += $t; continue }
    }
    $sw.Restart()
    & ".\$t.exe"
    if ($LASTEXITCODE -ne 0) { $failed += $t }
    Write-Host ("run: {0:N2} s" -f $sw.Elapsed.TotalSeconds)
}
Write-Host ("TOTAL: {0:N2} s" -f $total.Elapsed.TotalSeconds)
if ($failed) { Write-Host "FAILED: $failed" } else { Write-Host "ALL TESTS PASSED" }
Write-Host "===== S2 window (close the window to finish) ====="
if (Test-Path s2.exe) { Remove-Item s2.exe }
& $engine --make -o s2.exe src\s2.oms
if (Test-Path s2.exe) { .\s2.exe }
Write-Host "===== S3 RC window ====="
if (Test-Path rc.exe) { Remove-Item rc.exe }
& $engine --make -o rc.exe src\rc.oms
if (Test-Path rc.exe) { .\rc.exe }
Write-Host "===== OLED window ====="
if (Test-Path oledwin.exe) { Remove-Item oledwin.exe }
& $engine --make -o oledwin.exe src\oledwin.oms
if (Test-Path oledwin.exe) { .\oledwin.exe }
