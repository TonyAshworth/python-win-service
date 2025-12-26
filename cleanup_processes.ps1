# Cleanup script to kill all Python processes
# Use this if scripts don't stop properly

Write-Host "Python Process Cleanup Tool" -ForegroundColor Cyan
Write-Host "=" * 50

# Get all Python processes
$pythonProcesses = Get-Process -Name python, pythonw -ErrorAction SilentlyContinue

if ($pythonProcesses) {
    Write-Host "`nFound $($pythonProcesses.Count) Python process(es):" -ForegroundColor Yellow
    
    foreach ($proc in $pythonProcesses) {
        $startTime = if ($proc.StartTime) { $proc.StartTime.ToString("yyyy-MM-dd HH:mm:ss") } else { "Unknown" }
        Write-Host "  [PID: $($proc.Id)] Started: $startTime" -ForegroundColor Gray
        
        # Try to get command line
        try {
            $cmdLine = (Get-WmiObject Win32_Process -Filter "ProcessId = $($proc.Id)").CommandLine
            if ($cmdLine -and $cmdLine.Length -gt 100) {
                $cmdLine = $cmdLine.Substring(0, 100) + "..."
            }
            Write-Host "    Command: $cmdLine" -ForegroundColor DarkGray
        } catch {
            Write-Host "    Command: Unable to retrieve" -ForegroundColor DarkGray
        }
    }
    
    Write-Host ""
    $response = Read-Host "Do you want to kill ALL these Python processes? (y/N)"
    
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "`nKilling processes..." -ForegroundColor Red
        
        foreach ($proc in $pythonProcesses) {
            try {
                Stop-Process -Id $proc.Id -Force -ErrorAction Stop
                Write-Host "  ✓ Killed PID $($proc.Id)" -ForegroundColor Green
            } catch {
                Write-Host "  ✗ Failed to kill PID $($proc.Id): $_" -ForegroundColor Red
            }
        }
        
        Write-Host "`nCleanup complete!" -ForegroundColor Green
    } else {
        Write-Host "`nCleanup cancelled." -ForegroundColor Yellow
    }
} else {
    Write-Host "`nNo Python processes found!" -ForegroundColor Green
}

Write-Host ""
