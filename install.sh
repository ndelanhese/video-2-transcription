#!/bin/bash

echo "🚀 Installing Video 2 Transcription (v2t) for Fedora"

# Check if running on Fedora
if ! grep -q "Fedora" /etc/os-release; then
    echo "❌ This script is designed for Fedora Linux"
    exit 1
fi

echo "📦 Installing system dependencies..."
sudo dnf install -y ffmpeg-free python3 python3-pip python3-devel

echo "🐍 Installing Python dependencies..."
pip3 install -r requirements.txt

echo "🔧 Making script executable..."
chmod +x v2t.py

echo "✅ Installation complete!"
echo ""
echo "Usage examples:"
echo "  python3 v2t.py video.mp4"
echo "  python3 v2t.py video.mp4 --lang=pt-br --output-file=transcricao.txt"
echo ""
echo "To create a global symlink (optional):"
echo "  sudo ln -s $(pwd)/v2t.py /usr/local/bin/v2t"
echo "Then you can use: v2t video.mp4 --lang=pt-br --output-file=video.txt"