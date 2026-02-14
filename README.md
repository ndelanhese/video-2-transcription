# Video 2 Transcription (v2t) 📹➡️📝

A CLI tool to convert MP4 videos to text transcriptions using OpenAI Whisper, with native support for Brazilian Portuguese (pt-BR).

## 🚀 Quick Start (3 Steps)

1. **Run the installer:**
```bash
./install.sh
```

2. **Transcribe your first video:**
```bash
python3 v2t.py your_video.mp4
```

3. **Check your transcription:**
```bash
cat your_video.txt
```

That's it! Your video is now transcribed to text.

## ✨ Features

- 🎥 **Extract audio** from MP4, AVI, MOV, MKV, WebM videos
- 🗣️ **AI-powered transcription** using OpenAI Whisper
- 🇧🇷 **Brazilian Portuguese support** (pt-BR)
- ⚡ **Multiple model sizes** for speed vs accuracy trade-off
- 🖥️ **Simple CLI interface** - works like `v2t video.mp4 --lang=pt-br --output-file=video.txt`
- 🐧 **Fedora Linux optimized** installation
- 🎯 **GPU acceleration** support (optional)

## 📋 Requirements

### System Requirements
- **OS:** Fedora Linux 35+
- **Python:** 3.8+
- **RAM:** 2GB minimum (4GB+ recommended)
- **Storage:** ~1GB for models + space for videos

### Dependencies (Auto-installed)
- FFmpeg (for audio extraction)
- OpenAI Whisper (AI transcription model)
- PyTorch (machine learning framework)
- CUDA (optional, for GPU acceleration)

## 🛠️ Installation

### Method 1: Automated Installation (Recommended)

```bash
# Download/clone the repository
cd /home/delanhese/Documents/projects/video-2-transcription

# Run the installer (installs everything automatically)
./install.sh
```

### Method 2: Manual Installation

```bash
# 1. Install system dependencies
sudo dnf install ffmpeg ffmpeg-devel python3 python3-pip python3-devel

# 2. Install Python dependencies
pip3 install -r requirements.txt

# 3. Make executable
chmod +x v2t.py
```

## 🎯 Usage

### Your First Transcription

```bash
# Basic usage (Portuguese transcription)
python3 v2t.py my_video.mp4

# The transcription will be saved as "my_video.txt"
```

### Advanced Usage Examples

```bash
# Brazilian Portuguese with custom output
python3 v2t.py aula.mp4 --lang=pt-br --output-file=aula_transcrita.txt

# High accuracy transcription (slower)
python3 v2t.py importante.mp4 --model=medium --lang=pt-br

# English transcription
python3 v2t.py english_video.mp4 --lang=en

# Fast transcription (lower accuracy)
python3 v2t.py quick.mp4 --model=tiny --lang=pt
```

### Command Line Reference

```
Usage: python3 v2t.py [OPTIONS] VIDEO_FILE

Arguments:
  VIDEO_FILE  Path to the video file (MP4, AVI, MOV, MKV, WebM)

Options:
  --lang, -l TEXT     Language code (default: pt)
                      pt/pt-br: Brazilian Portuguese
                      en: English
                      es: Spanish
                      fr: French
                      etc.
  --output-file, -o TEXT  Output file path (default: VIDEO_FILE.txt)
  --model, -m TEXT    Whisper model size (default: base)
                      tiny: Fastest (~39MB)
                      base: Balanced (default, ~74MB)
                      small: Better accuracy (~244MB)
                      medium: High accuracy (~769MB)
                      large: Best accuracy (~1550MB)
  --help              Show this help message
```

### Global Installation (Optional)

Create a symlink for system-wide access:

```bash
sudo ln -s $(pwd)/v2t.py /usr/local/bin/v2t
```

Then use it anywhere:
```bash
v2t video.mp4 --lang=pt-br --output-file=video.txt
```

## 🧪 Testing the Installation

Test that everything works with a simple command:

```bash
# Check if the script runs (should show help)
python3 v2t.py --help

# Test with a sample video (replace with your video file)
python3 v2t.py sample.mp4 --model=tiny --lang=pt
```

## 🌍 Supported Languages

Whisper supports 50+ languages. Common ones:

| Language | Code | Example |
|----------|------|---------|
| Brazilian Portuguese | `pt` or `pt-br` | `--lang=pt-br` |
| English | `en` | `--lang=en` |
| Spanish | `es` | `--lang=es` |
| French | `fr` | `--lang=fr` |
| German | `de` | `--lang=de` |
| Italian | `it` | `--lang=it` |
| Japanese | `ja` | `--lang=ja` |
| Chinese | `zh` | `--lang=zh` |

For the complete list, see [Whisper's supported languages](https://github.com/openai/whisper#available-models-and-languages).

## Model Performance

| Model | Size | Speed | Accuracy | Recommended Use |
|-------|------|-------|----------|----------------|
| tiny | ~39 MB | Very Fast | Low | Quick tests |
| base | ~74 MB | Fast | Medium | General use (default) |
| small | ~244 MB | Medium | High | Better accuracy |
| medium | ~769 MB | Slow | Very High | Important transcriptions |
| large | ~1550 MB | Very Slow | Highest | Critical accuracy |

## Troubleshooting

### Common Issues

1. **"ffmpeg not found"**
   ```bash
   sudo dnf install ffmpeg
   ```

2. **"No module named 'whisper'"**
   ```bash
   pip3 install -r requirements.txt
   ```

3. **CUDA/GPU issues**
   - Make sure CUDA is properly installed
   - Check GPU compatibility
   - Fall back to CPU if needed: the tool will automatically use CPU

4. **Memory issues with large models**
   - Use smaller models (base, small) for large videos
   - Split long videos into smaller segments

5. **Poor transcription quality**
   - Use a larger model (--model=medium or large)
   - Ensure clear audio in the video
   - Check that the correct language is specified

### Performance Tips

- **For speed**: Use `tiny` or `base` models
- **For accuracy**: Use `small` or `medium` models
- **GPU acceleration**: Install CUDA for 2-10x faster processing
- **Long videos**: Consider splitting into shorter segments

## Requirements

- Python 3.8+
- FFmpeg
- ~2GB RAM minimum (more for larger models)
- NVIDIA GPU with CUDA (optional, for acceleration)

## License

This project uses OpenAI Whisper, which is licensed under MIT.

## Contributing

Feel free to submit issues and enhancement requests!