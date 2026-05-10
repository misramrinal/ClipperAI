# Clipper Setup Guide
## Open Source Stack with Google Gemini

Complete setup guide for running Clipper locally on your machine.

---

## Prerequisites

### 1. Python 3.10+

Check your Python version:
```bash
python --version
# Should show 3.10 or higher
```

If you need to install Python:
- **Windows**: Download from [python.org](https://www.python.org/downloads/)
- **macOS**: `brew install python@3.10`
- **Linux**: `sudo apt install python3.10 python3.10-venv`

### 2. FFmpeg

FFmpeg is required for video processing.

#### Windows
```powershell
# Using Chocolatey
choco install ffmpeg

# Or download from https://ffmpeg.org/download.html
# Add to PATH after installation
```

#### macOS
```bash
brew install ffmpeg
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install ffmpeg
```

Verify installation:
```bash
ffmpeg -version
```

### 3. Google Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Click "Get API Key"
3. Create a new API key (it's free!)
4. Copy the API key

---

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/clipper.git
cd clipper
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

#### Basic Installation (CPU-only)
```bash
pip install -r requirements.txt
```

#### With GPU Support (NVIDIA GPUs only)
If you have an NVIDIA GPU and want 4-5x faster transcription:

1. Install [CUDA Toolkit 11.8+](https://developer.nvidia.com/cuda-downloads)
2. Install PyTorch with CUDA:
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
```

### Step 4: Configure API Key

#### Option A: Environment Variable (Recommended)
```bash
# Windows (PowerShell)
$env:GEMINI_API_KEY="your-api-key-here"

# Windows (Command Prompt)
set GEMINI_API_KEY=your-api-key-here

# macOS/Linux
export GEMINI_API_KEY="your-api-key-here"

# Make it permanent by adding to ~/.bashrc or ~/.zshrc
echo 'export GEMINI_API_KEY="your-api-key-here"' >> ~/.bashrc
```

#### Option B: Configuration File
```bash
# Create config file
mkdir -p ~/.clipper
cat > ~/.clipper/config.yaml << EOF
api:
  gemini_api_key: your-api-key-here
  whisper_model: base
  gemini_model: gemini-1.5-pro
EOF
```

#### Option C: Interactive Setup
```bash
clipper configure --set-api-key your-api-key-here
```

### Step 5: Download Whisper Model

The first time you run Clipper, it will automatically download the Whisper model. You can pre-download it:

```python
from faster_whisper import WhisperModel

# Download base model (recommended)
model = WhisperModel("base", device="cpu", compute_type="int8")
print("Model downloaded successfully!")
```

---

## Configuration

### Whisper Model Selection

Choose based on your needs:

| Model | Speed | Quality | RAM | Use Case |
|-------|-------|---------|-----|----------|
| tiny | Fastest | Good | 1GB | Quick tests, low-end systems |
| **base** | **Fast** | **Better** | **1GB** | **Recommended for most users** |
| small | Medium | Great | 2GB | Best balance quality/speed |
| medium | Slow | Excellent | 5GB | High quality needs |
| large-v3 | Slowest | Best | 10GB | Maximum quality |

Set in config:
```yaml
api:
  whisper_model: base  # Change to tiny, small, medium, or large-v3
```

### Gemini Model Selection

| Model | Speed | Cost/1M tokens | Quality |
|-------|-------|----------------|---------|
| gemini-1.5-flash | Very Fast | $0.075 | Excellent |
| gemini-1.5-pro | Fast | $1.25 | Best |

**Recommendation**: Start with `gemini-1.5-flash` for 94% cost savings with minimal quality difference.

```yaml
api:
  gemini_model: gemini-1.5-flash  # or gemini-1.5-pro
```

### GPU Configuration

If you have an NVIDIA GPU:

```yaml
api:
  whisper_device: cuda  # Change from 'cpu' to 'cuda'
  whisper_compute_type: float16  # Use float16 for GPU
```

---

## Verify Installation

Run the test command:

```bash
clipper --version
```

Process a test video:

```bash
# Create a test config to verify everything works
clipper configure --show

# Process a sample video (replace with your video)
clipper generate sample.mp4 --count 3
```

---

## Troubleshooting

### Issue: FFmpeg not found

**Error**: `FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'`

**Solution**:
1. Verify FFmpeg is installed: `ffmpeg -version`
2. Make sure FFmpeg is in your system PATH
3. Restart your terminal after installation

### Issue: Gemini API key invalid

**Error**: `google.api_core.exceptions.Unauthenticated: 401`

**Solution**:
1. Verify your API key is correct
2. Check the key is set: `echo $GEMINI_API_KEY`
3. Get a new key at [Google AI Studio](https://makersuite.google.com/app/apikey)

### Issue: Out of memory during transcription

**Error**: `RuntimeError: [Errno 12] Cannot allocate memory`

**Solution**:
1. Use a smaller Whisper model:
```bash
clipper generate video.mp4 --whisper-model tiny
```

2. Or configure globally:
```yaml
api:
  whisper_model: tiny  # Smallest model, uses <1GB RAM
```

### Issue: Slow transcription

**Symptom**: Transcription takes longer than expected

**Solutions**:
1. **Use a smaller model**: `tiny` or `base` instead of `small/medium`
2. **Enable GPU**: If you have NVIDIA GPU, set `whisper_device: cuda`
3. **Use faster Gemini model**: Switch to `gemini-1.5-flash`

### Issue: CUDA not detected (GPU not being used)

**Error**: GPU available but Whisper still using CPU

**Solution**:
1. Install CUDA Toolkit: [Download](https://developer.nvidia.com/cuda-downloads)
2. Install PyTorch with CUDA:
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu118
```
3. Verify CUDA is available:
```python
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"CUDA version: {torch.version.cuda}")
```

### Issue: Import errors

**Error**: `ModuleNotFoundError: No module named 'faster_whisper'`

**Solution**:
1. Ensure virtual environment is activated
2. Reinstall requirements:
```bash
pip install --upgrade -r requirements.txt
```

---

## Performance Tuning

### For Fastest Processing (Low Quality OK)
```yaml
api:
  whisper_model: tiny
  gemini_model: gemini-1.5-flash
  whisper_device: cpu
```

### For Best Quality (Slower)
```yaml
api:
  whisper_model: small  # or medium for even better
  gemini_model: gemini-1.5-pro
```

### For Best Quality with GPU
```yaml
api:
  whisper_model: medium  # or large-v3
  whisper_device: cuda
  whisper_compute_type: float16
  gemini_model: gemini-1.5-pro
```

### For Balanced (Recommended)
```yaml
api:
  whisper_model: base
  gemini_model: gemini-1.5-flash
  whisper_device: cpu  # or cuda if available
```

---

## System Requirements

### Minimum (Works but slow)
- CPU: Any modern processor
- RAM: 8GB
- Storage: 5GB free
- Model: Whisper-tiny

### Recommended (Good performance)
- CPU: 4+ cores
- RAM: 16GB
- Storage: 10GB free
- Model: Whisper-base or small

### Optimal (Best performance)
- CPU: 8+ cores
- RAM: 32GB
- GPU: NVIDIA with 8GB+ VRAM
- Storage: 20GB free
- Model: Whisper-medium or large-v3

---

## First Run Example

```bash
# Activate virtual environment
source venv/bin/activate  # macOS/Linux
# or
.\venv\Scripts\activate  # Windows

# Set API key
export GEMINI_API_KEY="your-key"

# Generate clips from a video
clipper generate podcast.mp4 --platform instagram --count 5

# Check output
ls output/
```

Expected output structure:
```
output/
└── podcast_20260507_143022/
    ├── clips/
    │   ├── clip_001_instagram.mp4
    │   ├── clip_002_instagram.mp4
    │   └── ...
    ├── captions/
    ├── metadata.json
    ├── transcript.json
    └── analysis.json
```

---

## Next Steps

1. **Read the docs**: Check [README.md](README.md) for usage examples
2. **Explore configuration**: See [SPECIFICATION.md](SPECIFICATION.md) for advanced config
3. **Process your videos**: Start with a short test video (5-10 minutes)
4. **Optimize**: Adjust Whisper model and Gemini settings based on your needs

---

## Getting Help

- **Issues**: [GitHub Issues](https://github.com/yourusername/clipper/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/clipper/discussions)
- **Documentation**: [SPECIFICATION.md](SPECIFICATION.md)

---

## Cost Estimates

With this open-source stack:

| Video Length | Gemini Flash | Gemini Pro | Notes |
|--------------|--------------|------------|-------|
| 10 minutes | $0.01 | $0.02 | Free tier sufficient |
| 1 hour | $0.05 | $0.15 | Very affordable |
| 10 hours | $0.50 | $1.50 | Batch processing |

**Transcription is always FREE** (runs locally)!

Compare to cloud solutions:
- OpenAI Whisper API + GPT-4: **$0.71 per hour** (5-14x more expensive)
- Other SaaS solutions: **$5-50 per hour**

---

**You're all set! 🎉**

Run `clipper generate --help` to see all options.
