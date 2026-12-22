param([ValidateSet('terrain','layout','travel','check','refresh','lake','detail','valley','gate','village','pass','passlight','mountains','outcrops','chasmfog','shadows','citadel','throne','probe','moor','rivergate','town','rig','strip','landscape','renderflags','step3')][string]$Mode='check',[switch]$RefreshCliffs,[switch]$RefreshBank)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$out="$root/Saved/HighCitadel"
$env:HC_WALKTHROUGH_CLIFFS=[int]$RefreshCliffs.IsPresent
$env:HC_WALKTHROUGH_BANK=[int]$RefreshBank.IsPresent
$env:HC_WALKTHROUGH=$Mode
$env:HC_RUN_ID=[guid]::NewGuid().ToString()
$scriptFile=if($Mode -eq 'travel'){'travel.py'}else{'editor.py'}
$arguments=@(
    ('"'+$root+'/ZSurvivalGame.uproject"'), '/Engine/Maps/Entry',
    ('-PLUGIN="'+$root+'/Saved/HighlandPhase3A/Plugins/HCCheckpoint/HCCheckpoint.uplugin"'),
    '-EnablePlugins=HCCheckpoint,PythonScriptPlugin','-DisablePlugins=Aura',
    ('-ExecutePythonScript="'+$PSScriptRoot.Replace([char]92,[char]47)+'/'+$scriptFile+'"'),
    ('-AbsLog="'+$out+'/'+$Mode+'.log"'), '-RenderOffscreen','-unattended',
    '-NoSound','-nosplash','-nop4','-NoRestoreOpenAssetTabs'
)
# HC_STREAM_TEXTURES=1 keeps texture streaming on, to measure its memory like the game uses it.
if(-not $env:HC_STREAM_TEXTURES -and $Mode -in ('check','valley','gate','village','pass','passlight','mountains','outcrops','chasmfog','shadows','citadel','throne','probe','moor','rivergate','town','rig','strip','landscape','renderflags','step3')){ $arguments+='-NoTextureStreaming' }
# A read-only camera and collision check has no changelist to update.
if ($Mode -eq 'travel') {
    $arguments+=@('-NullRHI','-UseFixedTimeStep','-fps=20','-NoVSync',('-SaveProfile=HCWalk'+$env:HC_RUN_ID.Replace('-','')))
}
if ($Mode -in ('check','shadows','travel','probe')) { $arguments+='-ini:Editor:[/Script/SourceControl.SourceControlPreferences]:bEnableUncontrolledChangelists=False' }
$proc=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru
# A material that fails to compile renders as Unreal's grey default: captures of it mean nothing.
$broken=Select-String -Path "$out/$Mode.log" -Pattern 'Failed to compile Material' -SimpleMatch
# (landscape and step3 rebuild materials the loaded map uses, so their own log always has some: check after it.)
if ($broken -and $Mode -notin ('landscape','step3')) { "MATERIAL COMPILE ERRORS: $($broken.Count) (see $Mode.log)"; $broken | Select-Object -First 3 | ForEach-Object { $_.Line.Substring(0,[Math]::Min(260,$_.Line.Length)) }; exit 2 }
if ((Test-Path "$out/$Mode.ok") -and (Get-Content "$out/$Mode.ok") -eq $env:HC_RUN_ID) { "OK" } else { "FAILED (exit $($proc.ExitCode))"; exit 1 }

