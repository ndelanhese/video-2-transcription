#!/usr/bin/env python3
"""
Video to Transcription CLI Tool
Converts MP4 videos to text transcriptions using OpenAI Whisper.
"""

import os
import sys
import tempfile
import subprocess
import click
import whisper
from pathlib import Path
import ffmpeg
import torch


def extract_audio(video_path, audio_path):
    """
    Extract audio from video file using ffmpeg with fallback strategies.

    Args:
        video_path (str): Path to input video file
        audio_path (str): Path to output audio file

    Returns:
        bool: True if extraction successful, False otherwise
    """
    extraction_strategies = [
        {
            'name': 'Standard WAV (16kHz mono)',
            'params': {'acodec': 'pcm_s16le', 'ac': 1, 'ar': '16k'}
        },
        {
            'name': 'Alternative WAV (16kHz mono, different codec)',
            'params': {'acodec': 'pcm_f32le', 'ac': 1, 'ar': '16k'}
        },
        {
            'name': 'FLAC format (16kHz mono)',
            'params': {'acodec': 'flac', 'ac': 1, 'ar': '16k'}
        },
        {
            'name': 'MP3 format (16kHz mono)',
            'params': {'acodec': 'libmp3lame', 'ac': 1, 'ar': '16k', 'ab': '128k'}
        }
    ]

    last_error = None

    for strategy in extraction_strategies:
        try:
            click.echo(f"Trying audio extraction: {strategy['name']}")
            (
                ffmpeg
                .input(video_path)
                .output(audio_path, **strategy['params'])
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            click.echo(f"✓ Audio extraction successful: {strategy['name']}")
            return True

        except ffmpeg.Error as e:
            last_error = f"FFmpeg error: {e.stderr.decode() if e.stderr else str(e)}"
            click.echo(f"⚠️ Failed {strategy['name']}: {last_error[:100]}...", err=True)
            if os.path.exists(audio_path):
                os.unlink(audio_path)  # Clean up failed extraction
        except Exception as e:
            last_error = f"Unexpected error: {str(e)}"
            click.echo(f"⚠️ Unexpected error during {strategy['name']}: {last_error}", err=True)
            if os.path.exists(audio_path):
                os.unlink(audio_path)

    # All strategies failed
    click.echo(f"❌ All audio extraction methods failed.", err=True)
    click.echo(f"Last error: {last_error}", err=True)
    click.echo("Possible causes:", err=True)
    click.echo("  - Corrupted video file", err=True)
    click.echo("  - Unsupported video codec", err=True)
    click.echo("  - Missing audio track in video", err=True)
    click.echo("  - FFmpeg codec issues", err=True)
    return False


def validate_audio_file(audio_path):
    """
    Validate that the extracted audio file is valid and suitable for transcription.

    Args:
        audio_path (str): Path to audio file

    Returns:
        bool: True if valid, False otherwise
    """
    if not os.path.exists(audio_path):
        click.echo("Error: Audio file was not created", err=True)
        return False

    file_size = os.path.getsize(audio_path)
    if file_size == 0:
        click.echo("Error: Extracted audio file is empty", err=True)
        return False

    # Check if file size is reasonable (at least 44 bytes for WAV header)
    if file_size < 44:
        click.echo("Error: Audio file appears to be corrupted (too small)", err=True)
        return False

    click.echo(f"Audio file size: {file_size} bytes")

    # Additional audio validation using ffprobe
    try:
        import subprocess
        probe_result = subprocess.run([
            'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', '-show_streams', audio_path
        ], capture_output=True, text=True, timeout=10)

        if probe_result.returncode == 0:
            import json
            probe_data = json.loads(probe_result.stdout)

            # Check audio stream
            audio_streams = [s for s in probe_data.get('streams', []) if s.get('codec_type') == 'audio']
            if not audio_streams:
                click.echo("Warning: No audio streams detected in extracted file", err=True)
                return False

            audio_stream = audio_streams[0]

            # Check audio properties
            sample_rate = int(audio_stream.get('sample_rate', 0))
            channels = int(audio_stream.get('channels', 0))
            duration = float(probe_data.get('format', {}).get('duration', 0))

            click.echo(f"Audio info: {sample_rate}Hz, {channels}ch, {duration:.1f}s duration")

            # Validate audio properties
            if sample_rate != 16000:
                click.echo(f"Warning: Audio sample rate is {sample_rate}Hz (expected 16000Hz for Whisper)", err=True)

            if channels != 1:
                click.echo(f"Warning: Audio has {channels} channels (Whisper expects mono)", err=True)

            if duration < 0.1:
                click.echo("Warning: Audio duration is very short (< 0.1s) - may not contain speech", err=True)

            if duration > 3600:  # 1 hour
                click.echo(f"Warning: Audio duration is very long ({duration/3600:.1f} hours) - may cause memory issues", err=True)

            # Check for potential corruption
            if 'bit_rate' not in probe_data.get('format', {}):
                click.echo("Warning: Could not determine audio bit rate - file may be corrupted", err=True)

        else:
            click.echo("Warning: Could not probe audio file details - proceeding anyway", err=True)

    except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError) as probe_error:
        click.echo(f"Warning: Audio validation failed: {probe_error} - proceeding anyway", err=True)
    except ImportError:
        click.echo("Warning: ffprobe not available for detailed audio validation", err=True)

    return True


def normalize_language_code(lang_code):
    """
    Normalize language codes to Whisper-compatible format.

    Args:
        lang_code (str): Input language code

    Returns:
        str: Normalized language code
    """
    # Handle common language code variants
    lang_mapping = {
        'pt-br': 'pt',  # Brazilian Portuguese -> Portuguese
        'pt-pt': 'pt',  # European Portuguese -> Portuguese
        'en-us': 'en',  # US English -> English
        'en-gb': 'en',  # British English -> English
        'zh-cn': 'zh',  # Simplified Chinese -> Chinese
        'zh-tw': 'zh',  # Traditional Chinese -> Chinese
        'es-es': 'es',  # Spanish -> Spanish
        'es-mx': 'es',  # Mexican Spanish -> Spanish
    }

    normalized = lang_code.lower().strip()
    return lang_mapping.get(normalized, normalized)




@click.command()
@click.argument('video_file', type=click.Path(exists=True))
@click.option('--lang', '-l', default='pt', help='Language for transcription (e.g., pt, en, es, fr). Regional variants like pt-br are normalized to base language codes.')
@click.option('--output-file', '-o', help='Output file path (default: same name as video with .txt extension)')
@click.option('--model', '-m', default='base', help='Whisper model size (tiny, base, small, medium, large)')
@click.option('--cpu', '-c', is_flag=True, help='Force CPU processing instead of GPU (slower but more stable)')
def v2t(video_file, lang, output_file, model, cpu):
    """
    Convert video to transcription.

    VIDEO_FILE: Path to the MP4 video file to transcribe
    """
    video_path = Path(video_file)

    # Validate input file
    if not video_path.exists():
        click.echo(f"Error: Video file '{video_file}' does not exist.", err=True)
        sys.exit(1)

    if video_path.suffix.lower() not in ['.mp4', '.avi', '.mov', '.mkv', '.webm']:
        click.echo(f"Warning: File extension '{video_path.suffix}' may not be supported.", err=True)

    # Determine output file path
    if output_file:
        output_path = Path(output_file)
    else:
        output_path = video_path.with_suffix('.txt')

    click.echo(f"Processing video: {video_path}")
    click.echo(f"Language: {lang}")
    click.echo(f"Output file: {output_path}")
    click.echo(f"Model: {model}")

    # Create temporary audio file
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
        temp_audio_path = temp_audio.name

    try:
        # Step 1: Extract audio from video
        click.echo("Extracting audio from video...")
        if not extract_audio(str(video_path), temp_audio_path):
            click.echo("❌ Audio extraction failed for all methods.", err=True)
            sys.exit(1)

        # Step 2: Validate extracted audio
        if not validate_audio_file(temp_audio_path):
            sys.exit(1)

        # Step 3: Load Whisper model
        click.echo(f"Loading Whisper model ({model})...")

        # Determine device (GPU preferred unless CPU forced)
        if cpu:
            device = "cpu"
            click.echo("🔄 Using CPU processing (forced by --cpu flag)")
            click.echo("Note: CPU processing will be significantly slower than GPU.", err=True)
        elif not torch.cuda.is_available():
            click.echo("⚠️ Warning: CUDA is not available. Falling back to CPU processing.", err=True)
            click.echo("Note: CPU processing will be significantly slower.", err=True)
            device = "cpu"
        else:
            device = "cuda"
            click.echo(f"✓ CUDA available - using GPU for processing")

            # Check GPU memory before loading model
            try:
                gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3  # GB
                click.echo(f"GPU memory: {gpu_memory:.1f} GB")

                # Estimate memory requirements (rough estimates)
                model_memory_req = {
                    'tiny': 1.0,    # ~1GB
                    'base': 1.5,    # ~1.5GB
                    'small': 2.5,   # ~2.5GB
                    'medium': 5.0,  # ~5GB
                    'large': 10.0   # ~10GB
                }

                if model in model_memory_req:
                    req_memory = model_memory_req[model]
                    if gpu_memory < req_memory:
                        click.echo(f"⚠️ Warning: GPU has {gpu_memory:.1f}GB memory, model '{model}' requires ~{req_memory:.1f}GB", err=True)
                        click.echo("Consider using --cpu flag for CPU processing or a smaller model.", err=True)

                # Clear any existing GPU cache
                torch.cuda.empty_cache()

            except Exception as gpu_check_error:
                click.echo(f"Warning: Could not check GPU memory: {gpu_check_error}", err=True)

        try:
            # Load model on selected device
            whisper_model = whisper.load_model(model, device=device)
            click.echo(f"✓ Model loaded successfully on {device.upper()}")
        except RuntimeError as runtime_error:
            if "out of memory" in str(runtime_error).lower():
                click.echo("❌ Error: Insufficient GPU memory to load model.", err=True)
                click.echo("Try these solutions:", err=True)
                click.echo("  1. Use a smaller model: --model=tiny or --model=base", err=True)
                click.echo("  2. Close other GPU-intensive applications", err=True)
                click.echo("  3. Restart your system to clear GPU memory", err=True)
                if device == "cuda":
                    click.echo("  4. Force CPU usage by temporarily disabling CUDA", err=True)
            else:
                click.echo(f"❌ Error: Failed to load Whisper model: {runtime_error}", err=True)
            sys.exit(1)
        except Exception as model_error:
            click.echo(f"❌ Error: Failed to load Whisper model: {model_error}", err=True)
            click.echo("This may be due to corrupted model files or system issues.", err=True)
            click.echo("Try reinstalling with: pip install --upgrade --force-reinstall openai-whisper", err=True)
            sys.exit(1)

        # Step 4: Transcribe audio with comprehensive error handling
        click.echo("Transcribing audio...")
        normalized_lang = normalize_language_code(lang)

        # Clear GPU cache before transcription if using GPU
        if device == "cuda":
            torch.cuda.empty_cache()

        # Attempt transcription with multiple strategies
        transcription_success = False
        transcription_text = ""
        last_error = None
        current_model = whisper_model  # Track which model we're using

        def attempt_transcription(model_to_use, use_fp16, use_device, strategy_name=""):
            """Helper function to attempt transcription with specific settings."""
            try:
                if strategy_name:
                    click.echo(f"Attempting transcription{strategy_name}...")
                else:
                    click.echo("Attempting transcription...")
                
                # Clear GPU cache before each attempt
                if use_device == "cuda":
                    torch.cuda.empty_cache()
                
                result = model_to_use.transcribe(
                    temp_audio_path,
                    language=normalized_lang,
                    fp16=use_fp16,
                    verbose=False
                )

                # Check if transcription result is valid
                if result and "text" in result:
                    text = result["text"].strip()
                    if text:
                        return text, True
                    else:
                        click.echo("Warning: Transcription completed but no text was detected", err=True)
                        return text, True  # Empty text is still success
                else:
                    raise ValueError("Transcription failed - no valid result returned")
            except Exception as e:
                return None, str(e)

        # Strategy 1: Standard transcription
        transcription_text, result = attempt_transcription(
            current_model,
            use_fp16=(device == "cuda"),
            use_device=device
        )
        
        if isinstance(result, bool) and result:
            transcription_success = True
            click.echo(f"✓ Transcribed {len(transcription_text)} characters")
        else:
            last_error = result
            error_msg = str(last_error).lower()
            click.echo(f"Error during transcription: {last_error}", err=True)

            # Check for NaN/logits errors (can be ValueError or RuntimeError)
            if "nan" in error_msg or "logits" in error_msg or "constraint" in error_msg:
                click.echo("⚠️ Numerical instability detected (NaN values in model output)", err=True)
                click.echo("This can happen due to:", err=True)
                click.echo("  - Corrupted or problematic audio file", err=True)
                click.echo("  - Insufficient GPU memory during processing", err=True)
                click.echo("  - Model numerical precision issues", err=True)

                # Strategy 2: Try with FP32 precision on GPU (slower but more stable)
                if device == "cuda":
                    click.echo("Retrying with FP32 precision on GPU...")
                    transcription_text, result = attempt_transcription(
                        current_model,
                        use_fp16=False,
                        use_device="cuda",
                        strategy_name=" (FP32 on GPU)"
                    )
                    
                    if isinstance(result, bool) and result:
                        transcription_success = True
                        click.echo("✓ Transcription succeeded with FP32 precision")
                        click.echo(f"✓ Transcribed {len(transcription_text)} characters")
                    else:
                        last_error = result
                        click.echo(f"FP32 retry on GPU also failed: {result}", err=True)
                        
                        # Strategy 3: Fallback to CPU processing
                        click.echo("Retrying with CPU processing (more stable but slower)...")
                        try:
                            # Reload model on CPU
                            click.echo("Reloading model on CPU...")
                            whisper_model_cpu = whisper.load_model(model, device="cpu")
                            transcription_text, result = attempt_transcription(
                                whisper_model_cpu,
                                use_fp16=False,
                                use_device="cpu",
                                strategy_name=" (CPU)"
                            )
                            
                            if isinstance(result, bool) and result:
                                transcription_success = True
                                click.echo("✓ Transcription succeeded on CPU")
                                click.echo(f"✓ Transcribed {len(transcription_text)} characters")
                                current_model = whisper_model_cpu  # Update reference
                            else:
                                last_error = result
                                click.echo(f"CPU retry also failed: {result}", err=True)
                        except Exception as cpu_error:
                            click.echo(f"Failed to switch to CPU: {cpu_error}", err=True)

            elif "out of memory" in error_msg:
                click.echo("❌ GPU out of memory during transcription", err=True)
                click.echo("Try using a smaller model or processing shorter audio segments", err=True)
                
                # Try CPU as fallback
                if device == "cuda":
                    click.echo("Retrying with CPU processing...")
                    try:
                        whisper_model_cpu = whisper.load_model(model, device="cpu")
                        transcription_text, result = attempt_transcription(
                            whisper_model_cpu,
                            use_fp16=False,
                            use_device="cpu",
                            strategy_name=" (CPU fallback)"
                        )
                        if isinstance(result, bool) and result:
                            transcription_success = True
                            click.echo("✓ Transcription succeeded on CPU")
                            click.echo(f"✓ Transcribed {len(transcription_text)} characters")
                            current_model = whisper_model_cpu
                    except Exception as cpu_error:
                        click.echo(f"CPU fallback failed: {cpu_error}", err=True)

        # If transcription failed, provide helpful suggestions
        if not transcription_success:
            click.echo("\n❌ Transcription failed. Try these solutions:", err=True)
            click.echo("  1. Use a smaller model: --model=tiny or --model=base", err=True)
            click.echo("  2. Check if the video file is corrupted or has audio issues", err=True)
            click.echo("  3. Ensure sufficient system memory (close other applications)", err=True)
            click.echo("  4. Try CPU processing by temporarily disabling CUDA", err=True)
            if device == "cuda":
                click.echo("  5. Restart system to clear GPU memory", err=True)
            sys.exit(1)

        # Step 5: Save transcription
        click.echo("Saving transcription...")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(transcription_text)

        click.echo(f"✓ Transcription completed! Saved to: {output_path}")

    except KeyboardInterrupt:
        click.echo("\nOperation cancelled by user.", err=True)
        sys.exit(1)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    finally:
        # Clean up temporary file
        if os.path.exists(temp_audio_path):
            os.unlink(temp_audio_path)


if __name__ == '__main__':
    v2t()