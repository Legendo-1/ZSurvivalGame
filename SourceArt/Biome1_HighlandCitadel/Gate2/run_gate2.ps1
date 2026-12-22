# Run the Gate 2 editor script headless. Close the editor first.
#   powershell -File SourceArt/Biome1_HighlandCitadel/Gate2/run_gate2.ps1 -Mode build
#   powershell -File SourceArt/Biome1_HighlandCitadel/Gate2/run_gate2.ps1 -Mode verify
# Needs the HCCheckpoint helper plugin (Saved/HighlandPhase3A/Plugins/HCCheckpoint, with ApplyHeights)
# and Saved/HighlandGate2/gate2.r16 from stamp_routes.py.
param([ValidateSet('build','verify')][string]$Mode='verify', [string]$WalksFile='')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$out="$root/Saved/HighlandGate2"
New-Item -ItemType Directory -Force $out | Out-Null
Remove-Item "$out/$Mode.ok","$out/$Mode.error" -ErrorAction SilentlyContinue
$argsForEditor=@(
    ('"'+$root+'/ZSurvivalGame.uproject"'), '/Engine/Maps/Entry',
    ('-PLUGIN="'+$root+'/Saved/HighlandPhase3A/Plugins/HCCheckpoint/HCCheckpoint.uplugin"'),
    '-EnablePlugins=HCCheckpoint,PythonScriptPlugin',
    ('-ExecutePythonScript="'+$PSScriptRoot+'/gate2_editor.py"'),
    ('-AbsLog="'+$out+'/'+$Mode+'.log"'), '-RenderOffscreen', '-unattended',
    '-NoSound','-nosplash','-nop4','-NoRestoreOpenAssetTabs'
)
$env:HC_GATE2_MODE=$Mode
if ($WalksFile) { $env:HC_GATE2_WALKS_FILE=(Resolve-Path $WalksFile).Path } else { Remove-Item Env:HC_GATE2_WALKS_FILE -ErrorAction SilentlyContinue }
$proc=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' -ArgumentList $argsForEditor -WindowStyle Hidden -Wait -PassThru
if (Test-Path "$out/$Mode.ok") { "OK" } else { "FAILED (exit $($proc.ExitCode))"; exit 1 }
