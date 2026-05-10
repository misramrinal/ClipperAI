# FFmpeg Setup for Clipper

FFmpeg has been installed locally in the project for video processing capabilities.

## Quick Start

Every time you open a new terminal/PowerShell session to work on Clipper:

```powershell
# Activate FFmpeg for current session
. .\setup_ffmpeg.ps1
```

This will add FFmpeg to your PATH so the tests and application can use it.

## What Was Installed

- **Location**: `bin/ffmpeg-8.1.1-essentials_build/`
- **Version**: FFmpeg 8.1.1
- **Executables**: `ffmpeg.exe`, `ffprobe.exe`, `ffplay.exe`

## Verification

To verify FFmpeg is working:

```powershell
ffmpeg -version
```

You should see version information displayed.

## Running Tests

With FFmpeg activated, you can now run all Phase 5 tests:

```powershell
# Run all Phase 5 unit tests
pytest tests/unit/processors/test_video_processor.py tests/unit/processors/test_format_adapter.py tests/unit/processors/test_caption_generator.py -v

# Run Phase 5 integration tests
pytest tests/integration/test_phase5_video_processing.py -v
```

## Notes

- FFmpeg is NOT installed globally on your system - it's contained within this project
- The `setup_ffmpeg.ps1` script only affects your current terminal session
- Add `. .\setup_ffmpeg.ps1` to your workflow or terminal profile if you want it automatically available
- The `bin/` directory is ignored by git (except for the setup script)
