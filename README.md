# Clipper

**AI-Powered Video Clip Generation System**

Transform long-form videos into engaging short-form clips optimized for Instagram Reels, YouTube Shorts, and TikTok using intelligent AI agents.

---

## Overview

Clipper is a Python CLI tool that automatically identifies the most engaging moments in your videos and generates platform-optimized short-form clips. It uses open-source Whisper (faster-whisper) for local transcription and Google Gemini for intelligent content analysis through a multi-agent architecture. Everything runs locally on your machine.

### Key Features

- **Intelligent Content Analysis**: LLM-powered agents analyze your video for emotional peaks, key insights, and engagement hooks
- **Context-Aware Clip Selection**: Ensures clips are self-contained and contextually complete
- **Multi-Metric Scoring**: Evaluates clips on virality, engagement, completeness, and content density
- **Platform Optimization**: Auto-formats for Instagram Reels (9:16, captions, etc.)
- **Automated Captions**: Generates and burns captions into videos
- **Batch Processing**: Process multiple videos efficiently

### What Makes Clipper Different?

Unlike traditional video editors or simple clip extractors, Clipper:
- Understands the semantic meaning of your content (not just audio peaks)
- Identifies moments that will resonate with social media audiences
- Ensures every clip tells a complete story
- Optimizes for each platform's unique requirements

---

## Quick Start

### Prerequisites

- Python 3.10 or higher
- FFmpeg installed on your system
- Google Gemini API key (free tier available)
- 8GB RAM minimum (16GB recommended for local Whisper models)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/clipper.git
cd clipper

# Install dependencies
pip install -r requirements.txt

# Set up your Google Gemini API key
export GEMINI_API_KEY=your-api-key

# Or configure it interactively
clipper configure --set-api-key your-api-key
```

### Basic Usage

Generate 5 clips from a video for Instagram Reels:

```bash
clipper generate podcast.mp4
```

Generate 10 clips for TikTok:

```bash
clipper generate podcast.mp4 --platform tiktok --count 10
```

Custom duration range (20-45 seconds):

```bash
clipper generate interview.mp4 --min-duration 20 --max-duration 45
```

### Example Output

```
🎬 Clipper - AI-Powered Video Clip Generator

📁 Input: podcast.mp4 (1:24:35)
🎯 Platform: Instagram Reels
📊 Target: 5 clips (15-60s each)

⚙️  Processing Pipeline:
  [1/6] Extracting audio... ✓ (3.2s)
  [2/6] Transcribing (Local Whisper)... ✓ (85.3s)
  [3/6] Analyzing content (4 agents)... ✓ (18.3s)
  [4/6] Generating clip proposals... ✓ (12.1s)
  [5/6] Cutting and formatting... ✓ (25.4s)
  [6/6] Generating captions... ✓ (8.7s)

✨ Generated 5 clips:

  📹 clip_001.mp4 (32s) - Score: 89/100
     "The Surprising Truth About Productivity"

  📹 clip_002.mp4 (28s) - Score: 85/100
     "Why Most People Get This Wrong"

  ... (3 more clips)

📂 Output: ./output/podcast_20240507_143022/

⏱️  Total time: 2m 25s
💰 API cost: ~$0.15 (Gemini only)
```

---

## How It Works

### 1. Transcription
Uses open-source Whisper (via faster-whisper) running locally to generate word-level timestamped transcripts. No API calls, complete privacy.

### 2. AI Analysis
Multiple specialized LLM agents powered by Google Gemini analyze your video:
- **Content Analysis Agent**: Identifies key insights and important moments
- **Emotion Detection Agent**: Finds emotional peaks and engaging moments
- **Topic Segmentation Agent**: Detects topic boundaries and coherent segments
- **Engagement Hook Agent**: Finds questions, cliffhangers, and viral moments

### 3. Intelligent Selection
- **Orchestrator Agent** synthesizes insights from all agents
- **Clip Proposal Agent** generates specific clip candidates with reasoning
- **Quality Assurance Agent** validates clips against quality criteria

### 4. Post-Processing
- Cuts clips at precise timestamps
- Converts to 9:16 portrait format (smart cropping)
- Burns captions with platform-appropriate styling
- Exports as platform-ready MP4 files

### Architecture

```
┌─────────────────┐
│   Long Video    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Transcription  │◄── Faster-Whisper (Local)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  AI Analysis    │
│  (4 Agents)     │◄── Google Gemini
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Clip Selection  │
│ & Validation    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Video Processing│◄── FFmpeg (Open Source)
│ & Formatting    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Short Clips    │
│  + Metadata     │
└─────────────────┘
```

---

## CLI Commands

### Generate Clips

```bash
clipper generate <video_file> [OPTIONS]
```

**Options**:
- `--platform, -p` - Target platform: `instagram`, `youtube`, or `tiktok` (default: `instagram`)
- `--count, -n` - Number of clips to generate (default: `5`)
- `--min-duration` - Minimum clip duration in seconds (default: `15`)
- `--max-duration` - Maximum clip duration in seconds (default: `60`)
- `--output-dir, -o` - Output directory (default: `./output`)
- `--quality-threshold` - Minimum quality score 0-100 (default: `70`)
- `--config, -c` - Path to custom config file
- `--no-captions` - Disable auto-generated captions
- `--verbose, -v` - Verbose output

### Batch Processing

```bash
clipper batch <input_directory> [OPTIONS]
```

Process multiple videos in a directory:

```bash
clipper batch ./videos/ --platform tiktok --count 5
```

### Configuration

```bash
# Set up your API key
clipper configure --set-api-key sk-...

# View current configuration
clipper configure --show

# Edit configuration file
clipper configure --edit
```

### Video Info

```bash
clipper info <video_file_or_job_id>
```

View information about a processed video.

---

## Configuration

Clipper can be configured via a YAML file located at `~/.clipper/config.yaml` or `./clipper.yaml`.

### Example Configuration

```yaml
# API Configuration
api:
  gemini_api_key: ${GEMINI_API_KEY}
  whisper_model: base  # Options: tiny, base, small, medium, large-v2, large-v3
  gemini_model: gemini-1.5-pro  # or gemini-1.5-flash for faster processing

# Default Settings
defaults:
  platform: instagram
  clip_count: 5
  min_duration: 15
  max_duration: 60
  quality_threshold: 70
  output_dir: ./output

# Platform-specific metric weights
platforms:
  instagram:
    metric_weights:
      virality: 0.25
      completeness: 0.15
      engagement: 0.25
      content_density: 0.15
      trend_alignment: 0.15
      audio_quality: 0.05

  tiktok:
    metric_weights:
      virality: 0.30
      completeness: 0.10
      engagement: 0.25
      content_density: 0.10
      trend_alignment: 0.20
      audio_quality: 0.05
```

---

## Clip Selection Metrics

Every clip is scored on 6 dimensions (0-100 scale):

1. **Virality Score**: Emotional impact, surprise factor, controversy
2. **Completeness Score**: Semantic coherence, clean boundaries, context independence
3. **Engagement Score**: Hook presence, pacing, questions, emotional variance
4. **Content Density Score**: Insights per minute, facts, actionable takeaways
5. **Trend Alignment Score**: Keyword match, platform fit, audience relevance
6. **Audio Quality Score**: Speech clarity, noise level, volume consistency

The **composite score** is a weighted average based on your target platform.

---

## Platform Support

### Instagram Reels
- **Aspect Ratio**: 9:16 (1080x1920)
- **Duration**: 15-90 seconds
- **Focus**: High-energy, emotional content
- **Captions**: Required, bold styling

### YouTube Shorts
- **Aspect Ratio**: 9:16 (1080x1920)
- **Duration**: Up to 60 seconds
- **Focus**: Educational, in-depth content
- **Captions**: Optional

### TikTok
- **Aspect Ratio**: 9:16 (1080x1920)
- **Duration**: 15-60 seconds
- **Focus**: Trending, viral content
- **Captions**: Highly recommended

---

## Output Structure

```
output/
└── video_20240507_143022/
    ├── clips/
    │   ├── clip_001_instagram.mp4
    │   ├── clip_002_instagram.mp4
    │   └── ...
    ├── captions/
    │   ├── clip_001.srt
    │   ├── clip_002.srt
    │   └── ...
    ├── metadata.json         # Detailed clip information
    ├── transcript.json       # Full transcript with timestamps
    └── analysis.json         # AI analysis results
```

### Metadata Example

Each clip includes detailed metadata:

```json
{
  "clip_id": "clip_001",
  "title": "The Surprising Truth About Productivity",
  "start_time": 245.5,
  "end_time": 277.8,
  "duration": 32.3,
  "scores": {
    "virality_score": 89,
    "engagement_score": 92,
    "composite_score": 86
  },
  "suggested_metadata": {
    "caption": "Most people get productivity completely wrong. Here's the truth... 👇",
    "hashtags": ["#productivity", "#lifehacks", "#motivation"]
  }
}
```

---

## Performance & Costs

### Processing Time
For a 1-hour video (on a typical laptop with 16GB RAM):
- **Transcription** (Local Whisper-base): 60-120 seconds (GPU: 15-30s)
- **AI Analysis** (Gemini): 15-25 seconds
- **Clip Generation**: 40-60 seconds
- **Total**: 2-4 minutes (faster with GPU)

### API Costs
For a 1-hour video:
- **Transcription**: FREE (runs locally)
- **Gemini Analysis**: ~$0.10-0.15 (Gemini-1.5-Flash is even cheaper)

**Total cost per video: ~$0.10-0.15** (90% cost reduction vs cloud services!)

### Hardware Requirements
- **CPU Only**: Works fine with base model (2-4 min/hour of video)
- **With GPU** (NVIDIA CUDA): 5-10x faster transcription
- **RAM**: 8GB minimum, 16GB recommended for larger Whisper models

---

## Requirements

### System Requirements
- Python 3.10+
- FFmpeg (must be installed separately)
- 8GB RAM minimum (16GB recommended)
- Internet connection (for Gemini API calls only)
- Optional: NVIDIA GPU with CUDA for faster transcription

### Python Dependencies
- `typer` - CLI framework
- `ffmpeg-python` - Video processing
- `faster-whisper` - Local speech-to-text (open source)
- `google-generativeai` - Gemini API client
- `pydantic` - Data validation
- `rich` - Terminal UI
- `torch` (optional) - For GPU acceleration

See `requirements.txt` for full list.

---

## Troubleshooting

### FFmpeg not found
```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

### Gemini API errors
```bash
# Verify your API key
echo $GEMINI_API_KEY

# Or set it directly
export GEMINI_API_KEY=your-api-key

# Get a free API key at: https://makersuite.google.com/app/apikey
```

### Out of memory
For large videos or low RAM systems, use a smaller Whisper model:
```bash
clipper generate large_video.mp4 --whisper-model tiny

# Or create a low memory config
clipper configure --set-whisper-model tiny
```

### No clips generated
Lower the quality threshold:
```bash
clipper generate video.mp4 --quality-threshold 50
```

---

## Advanced Usage

### Custom Metric Weights

Create a custom config file to prioritize different aspects:

```yaml
# viral_config.yaml - Optimize for viral potential
platforms:
  tiktok:
    metric_weights:
      virality: 0.40        # Higher emphasis on virality
      engagement: 0.30
      completeness: 0.10
      content_density: 0.10
      trend_alignment: 0.10
```

```bash
clipper generate video.mp4 --config viral_config.yaml
```

### Re-exporting for Different Platforms

Already processed a video? Export for a different platform:

```bash
clipper export job_abc123 --platform tiktok
```

### Batch Processing with Patterns

Process specific videos:

```bash
clipper batch ./videos/ --pattern "interview_*.mp4"
```

---

## Architecture Deep Dive

For a comprehensive understanding of the system architecture, including:
- Agent orchestration design
- LLM prompt templates
- Clip selection algorithms
- Quality assurance pipeline
- Performance optimizations

See the full [SPECIFICATION.md](SPECIFICATION.md) document.

---

## Roadmap

### Current (v1.0)
- ✅ Core clip generation pipeline
- ✅ Multi-agent AI analysis
- ✅ Platform-specific formatting
- ✅ Automated captions

### Planned
- 🔄 Multi-language support
- 🔄 Custom branding and overlays
- 🔄 Web dashboard
- 🔄 A/B testing for clip variations
- 🔄 Real-time processing for livestreams
- 🔄 API service layer

---

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

### Development Setup

```bash
# Clone and install in development mode
git clone https://github.com/yourusername/clipper.git
cd clipper
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black .
ruff check .
```

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

## Support

- **Documentation**: See [SPECIFICATION.md](SPECIFICATION.md)
- **Issues**: [GitHub Issues](https://github.com/yourusername/clipper/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/clipper/discussions)

---

## Acknowledgments

- **OpenAI** - Open-source Whisper model
- **Systran (faster-whisper)** - Fast Whisper implementation
- **Google** - Gemini API
- **FFmpeg** - Open-source video processing
- **The open-source community** - Various libraries and tools

---

## Examples

Check out the `examples/` directory for sample videos and generated clips.

---

**Made with ❤️ by the Clipper team**

Transform your long-form content into viral short-form clips with the power of AI.
