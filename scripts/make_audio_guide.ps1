# Makes the spoken site guide: docs\PKBS_Audio_Guide.txt  ->  docs\PKBS_Audio_Guide.wav
# Uses the voice built into Windows (no internet, no key, nothing to install).
# Run from the pkbs folder:   powershell -ExecutionPolicy Bypass -File scripts\make_audio_guide.ps1
# Change the words in the .txt file and run it again to make a new recording.

Add-Type -AssemblyName System.Speech
$root = Split-Path -Parent $PSScriptRoot
$text = Get-Content -Raw -Encoding UTF8 (Join-Path $root "docs\PKBS_Audio_Guide.txt")
$out  = Join-Path $root "docs\PKBS_Audio_Guide.wav"

$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
# Prefer a female English voice if Windows has one (Zira); otherwise the default voice.
$zira = $voice.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Name -like "*Zira*" } | Select-Object -First 1
if ($zira) { $voice.SelectVoice($zira.VoiceInfo.Name) }
$voice.Rate = -1          # a little slower than normal, easier to follow
$voice.SetOutputToWaveFile($out)
$voice.Speak($text)
$voice.Dispose()
Write-Host "Wrote $out"
