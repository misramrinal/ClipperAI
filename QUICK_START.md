# Clipper Quick Start Guide

**Get up and running with Clipper in 5 minutes**

---

## Prerequisites

Before you start, make sure you have:
- ✅ Python 3.10 or higher
- ✅ FFmpeg installed on your system
- ✅ Google Gemini API key ([Get one free](https://makersuite.google.com/app/apikey))
- ✅ 8GB RAM minimum (16GB recommended)

---

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/clipper.git
cd clipper
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Set Up API Key

```bash
# Set environment variable (temporary)
export GEMINI_API_KEY="your-gemini-api-key-here"

# Or add to .env file (permanent)
echo "GEMINI_API_KEY=your-gemini-api-key-here" > .env
```

### Step 5: Verify Installation

```bash
# Check version
python -m clipper.cli.commands version

# Output:
# Clipper v1.0.0
# AI-Powered Video Clip Generator
```

---

## Basic Usage

### Generate Your First Clips

```bash
# Basic usage (generates 5 Instagram clips)
python -m clipper.cli.commands generate path/to/your/video.mp4
```

That's it! Clipper will:
1. ✅ Extract and transcribe the audio
2. ✅ Analyze content with AI agents
3. ✅ Generate optimized clip proposals
4. ✅ Cut, format, and add captions
5. ✅ Save clips to `./output/`

### Common Options

```bash
# Generate for TikTok
python -m clipper.cli.commands generate video.mp4 --platform tiktok

# Generate 10 clips
python -m clipper.cli.commands generate video.mp4 --count 10

# Custom duration range (20-45 seconds)
python -m clipper.cli.commands generate video.mp4 \
  --min-duration 20 \
  --max-duration 45

# High quality threshold
python -m clipper.cli.commands generate video.mp4 --quality-threshold 80

# With word-level captions
python -m clipper.cli.commands generate video.mp4 --word-level

# Verbose output
python -m clipper.cli.commands generate video.mp4 --verbose
```

---

## Example Output

```
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║   🎬 CLIPPER - AI-Powered Video Clip Generator 🎬       ║
║                                                           ║
║   Transform long-form videos into viral short clips      ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝

📋 Loading configuration...

┌─────────────────── Job Configuration ───────────────────┐
│ 📁 Input Video        podcast.mp4                       │
│ 🎯 Platform          INSTAGRAM                          │
│ 📊 Clips Target      5                                  │
│ ⏱️  Duration Range    15-60s                             │
│ 📝 Captions          ✓ Enabled                          │
│ 💾 Output            C:\output                          │
└──────────────────────────────────────────────────────────┘

🚀 Starting clip generation pipeline...

⠋ Extracting audio from video... ━━━━━━━━━━━━━━━━━━ 100% 0:00:03
✓ Audio extracted: 1245.5s duration

⠋ Transcribing video... ━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:02:15
✓ Transcription: 12,458 words, 342 segments

⠋ Analyzing content... ━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:45
✓ Generated 5 clip proposals

⠋ Validating quality... ━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:00:18
✓ 5/5 clips passed quality validation

⠋ Processing 5 clips... ━━━━━━━━━━━━━━━━━━━━━━━━ 100% 0:01:32

======================================================================

✅ Clip generation complete!

              Generated Clips
┏━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━┓
┃ #  ┃ Filename                  ┃ Duration ┃ Score ┃
┡━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━┩
│ 1  │ clip_001_instagram_final… │    32.1s │  87.5 │
│ 2  │ clip_002_instagram_final… │    28.3s │  85.2 │
│ 3  │ clip_003_instagram_final… │    41.5s │  82.1 │
│ 4  │ clip_004_instagram_final… │    25.8s │  79.8 │
│ 5  │ clip_005_instagram_final… │    38.2s │  77.3 │
└────┴───────────────────────────┴──────────┴───────┘

📁 All clips saved to: C:\output

┌────────────────────── 💡 Tips ──────────────────────────┐
│ Next steps:                                             │
│                                                         │
│ • Review the clips and select your favorites            │
│ • Upload to your target platform                        │
│ • Adjust quality threshold if needed                    │
│ • Try different platforms with --platform               │
└─────────────────────────────────────────────────────────┘
```

---

## Next Steps

### 1. Review Your Clips

```bash
# Clips are saved in ./output/
ls output/
```

### 2. Try Different Platforms

```bash
# Instagram (9:16, 15-90s)
python -m clipper.cli.commands generate video.mp4 --platform instagram

# TikTok (9:16, 15-180s)
python -m clipper.cli.commands generate video.mp4 --platform tiktok

# YouTube Shorts (9:16, 30-60s)
python -m clipper.cli.commands generate video.mp4 --platform youtube
```

### 3. Adjust Quality Settings

```bash
# Generate more clips (lower threshold)
python -m clipper.cli.commands generate video.mp4 --quality-threshold 50

# Generate fewer, higher-quality clips
python -m clipper.cli.commands generate video.mp4 --quality-threshold 85
```

### 4. Customize Captions

```bash
# Word-level dynamic captions (TikTok style)
python -m clipper.cli.commands generate video.mp4 --word-level

# Disable captions
python -m clipper.cli.commands generate video.mp4 --no-captions
```

---

## Troubleshooting

### FFmpeg Not Found

```bash
# Install FFmpeg
# Ubuntu/Debian:
sudo apt install ffmpeg

# macOS:
brew install ffmpeg

# Windows:
# Download from https://ffmpeg.org/download.html
```

### Gemini API Key Issues

```bash
# Check if key is set
echo $GEMINI_API_KEY

# Set it manually
export GEMINI_API_KEY="your-key-here"

# Or use .env file
echo "GEMINI_API_KEY=your-key-here" > .env
```

### Out of Memory

```bash
# Use smaller Whisper model
# Edit config or use environment variable
export WHISPER_MODEL=tiny

# Generate clips
python -m clipper.cli.commands generate video.mp4
```

### No Clips Generated

```bash
# Lower quality threshold
python -m clipper.cli.commands generate video.mp4 --quality-threshold 40

# Increase clip count
python -m clipper.cli.commands generate video.mp4 --count 10
```

---

## Command Reference

### Main Commands

```bash
# Generate clips
python -m clipper.cli.commands generate VIDEO_FILE [OPTIONS]

# Show version
python -m clipper.cli.commands version

# Show config
python -m clipper.cli.commands config --show

# Initialize config
python -m clipper.cli.commands config --init
```

### Common Options

```bash
--platform, -p     Target platform (instagram, tiktok, youtube)
--count, -n        Number of clips (default: 5)
--min-duration     Minimum clip duration in seconds
--max-duration     Maximum clip duration in seconds
--output-dir, -o   Output directory
--quality-threshold Quality threshold 0-100 (default: 70)
--captions         Enable captions (default: on)
--no-captions      Disable captions
--word-level       Use word-level captions
--verbose, -v      Verbose output
--help             Show help message
```

---

## Performance Tips

### Speed Up Processing

1. **Use GPU** (if available):
   - Install CUDA toolkit
   - Transcription will be 5-10x faster

2. **Use Smaller Whisper Model**:
   - `tiny`: Fastest, good for quick tests
   - `base`: Good balance (default)
   - `small`: Better quality
   - `medium`: High quality, slower

3. **Enable Caching**:
   - Transcription is cached automatically
   - Re-running on same video is much faster

### Reduce Memory Usage

1. Use smaller Whisper model (`tiny` or `base`)
2. Process shorter videos
3. Close other applications
4. Use lower quality settings

---

## What's Next?

### Learn More
- 📖 Read the [full documentation](SPECIFICATION.md)
- 🔧 Understand the [architecture](IMPLEMENTATION_PLAN.md)
- 📊 See [performance benchmarks](PHASE6_COMPLETE.md)

### Advanced Usage
- 🎨 Customize platform settings
- 🔄 Batch process multiple videos
- 📈 Analyze clip performance
- 🚀 Deploy to production

### Get Help
- 💬 [GitHub Discussions](https://github.com/yourusername/clipper/discussions)
- 🐛 [Report Issues](https://github.com/yourusername/clipper/issues)
- 📧 Contact support

---

## Quick Reference Card

```
┌────────────────────────────────────────────────────────┐
│                   CLIPPER CHEAT SHEET                  │
├────────────────────────────────────────────────────────┤
│                                                        │
│  Basic Usage:                                          │
│  $ python -m clipper.cli.commands generate video.mp4  │
│                                                        │
│  Platforms:                                            │
│  --platform instagram | tiktok | youtube              │
│                                                        │
│  Clip Count:                                           │
│  --count 5         (generate 5 clips)                  │
│                                                        │
│  Duration:                                             │
│  --min-duration 20 --max-duration 45                   │
│                                                        │
│  Quality:                                              │
│  --quality-threshold 70  (0-100)                       │
│                                                        │
│  Captions:                                             │
│  --word-level      (dynamic captions)                  │
│  --no-captions     (disable)                           │
│                                                        │
│  Output:                                               │
│  --output-dir ./clips                                  │
│                                                        │
│  Debug:                                                │
│  --verbose         (detailed output)                   │
│                                                        │
└────────────────────────────────────────────────────────┘
```

---

**You're all set! Start generating viral clips now! 🎬✨**

For more information, see the [README.md](README.md) and [SPECIFICATION.md](SPECIFICATION.md).
