# D122: speaks the training-video narration with a male Windows voice (no internet, no key, nothing to install).
# Reads scripts\training\narration.json and writes one .wav per screen into scripts\training\voice\.
# Run from the pkbs folder:   powershell -ExecutionPolicy Bypass -File scripts\training\make_training_voice.ps1
# Optional: -Voice "Microsoft Mark"  (list the voices on this PC with -List)
param([string]$Voice = "", [switch]$List)

Add-Type -AssemblyName System.Speech
$here = $PSScriptRoot
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $synth.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo }
if ($List) { $voices | ForEach-Object { "{0}  ({1}, {2})" -f $_.Name, $_.Gender, $_.Culture }; exit }

if ($Voice) { $synth.SelectVoice($Voice) }
else {                                                   # a male voice: David, then Mark, then any male, else default
    $pick = ($voices | Where-Object { $_.Name -like "*David*" } | Select-Object -First 1)
    if (-not $pick) { $pick = ($voices | Where-Object { $_.Name -like "*Mark*" } | Select-Object -First 1) }
    if (-not $pick) { $pick = ($voices | Where-Object { $_.Gender -eq "Male" } | Select-Object -First 1) }
    if ($pick) { $synth.SelectVoice($pick.Name) }
}
$synth.Rate = -1                                         # a little slower than normal, easier to follow
$out = Join-Path $here "voice"
New-Item -ItemType Directory -Force -Path $out | Out-Null
$items = Get-Content -Raw -Encoding UTF8 (Join-Path $here "narration.json") | ConvertFrom-Json
foreach ($it in $items) {
    $synth.SetOutputToWaveFile((Join-Path $out ($it.file + ".wav")))
    $synth.Speak($it.text)
}
$synth.SetOutputToNull()
$synth.Dispose()
Write-Host ("Wrote {0} voice files into {1}" -f $items.Count, $out)
