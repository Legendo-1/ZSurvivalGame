# Run the concept-match editor script headless. Close the editor first.
#   powershell -File SourceArt/Biome1_HighlandCitadel/Concept/ue/run_concept.ps1 -Mode build|verify|capture
# Needs the HCCheckpoint helper plugin (Saved/HighlandPhase3A/Plugins/HCCheckpoint) and the bake
# (blender -b --factory-startup --python SourceArt/Biome1_HighlandCitadel/Concept/ue/bake.py).
param([ValidateSet('build','greybox','verify','capture')][string]$Mode='verify')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../../..").Path
$out="$root/Saved/HighlandConcept/ue"
Remove-Item "$out/$Mode.ok","$out/$Mode.error" -ErrorAction SilentlyContinue
$argsForEditor=@(
    ('"'+$root+'/ZSurvivalGame.uproject"'), '/Engine/Maps/Entry',
    ('-PLUGIN="'+$root+'/Saved/HighlandPhase3A/Plugins/HCCheckpoint/HCCheckpoint.uplugin"'),
    '-EnablePlugins=HCCheckpoint,PythonScriptPlugin', '-DisablePlugins=Aura',   # Aura's plugin would launch the Aura app and its own 4 GB headless editor
    ('-ExecutePythonScript="'+$PSScriptRoot.Replace([char]92,[char]47)+'/concept_editor.py"'),
    ('-AbsLog="'+$out+'/'+$Mode+'.log"'), '-unattended',
    '-NoSound','-nosplash','-nop4','-NoRestoreOpenAssetTabs'
)
$argsForEditor += '-RenderOffscreen'
$env:HC_CONCEPT_MODE=$Mode
$proc=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' -ArgumentList $argsForEditor -WindowStyle Hidden -Wait -PassThru
if (Test-Path "$out/$Mode.ok") { "OK" } else { "FAILED (exit $($proc.ExitCode))"; exit 1 }
