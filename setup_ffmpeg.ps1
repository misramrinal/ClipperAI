# Setup FFmpeg for Clipper Project
# This script adds FFmpeg to PATH for the current session

$ffmpegPath = Join-Path $PSScriptRoot "bin\ffmpeg-8.1.1-essentials_build\bin"

# Add to PATH for current session
$env:PATH = "$ffmpegPath;$env:PATH"

Write-Host "✅ FFmpeg added to PATH for this session" -ForegroundColor Green
Write-Host "   FFmpeg location: $ffmpegPath" -ForegroundColor Cyan

# Verify FFmpeg is accessible
try {
    $version = & ffmpeg -version 2>&1 | Select-Object -First 1
    Write-Host "   $version" -ForegroundColor Green
} catch {
    Write-Host "❌ Error: FFmpeg not found" -ForegroundColor Red
}

Write-Host ""
Write-Host "You can now run your tests with FFmpeg available!" -ForegroundColor Yellow
Write-Host "To activate: . .\setup_ffmpeg.ps1" -ForegroundColor Yellow
