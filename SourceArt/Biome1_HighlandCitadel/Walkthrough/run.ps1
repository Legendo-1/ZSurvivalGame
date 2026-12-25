param([ValidateSet('terrain','layout','travel','check','refresh','lake','detail','valley','gate','village','pass','passlight','mountains','outcrops','chasmfog','shadows','citadel','throne','probe','moor','rivergate','town','rig','strip','landscape','renderflags','step3','hlod','arch','hub','gametest')][string]$Mode='check',[switch]$RefreshCliffs,[switch]$RefreshBank)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
# One editor at a time (16 GB machine). An editor that was force-stopped can stay behind with a stuck driver thread and keep its
# memory until Windows restarts, so look at the memory too. HC_RUN_ANYWAY=1 skips this.
if (-not $env:HC_RUN_ANYWAY) {
    $open=@(Get-Process -Name 'UnrealEditor*' -ErrorAction SilentlyContinue | Where-Object { -not $_.HasExited })
    if ($open) { "NOT STARTED: an editor is already running (process $($open.Id -join ', '))"; exit 3 }
    $os=Get-CimInstance Win32_OperatingSystem; $spare=$os.FreeVirtualMemory/1MB
    if ($spare -lt 14) { "NOT STARTED: only {0:n1} GB of memory (with page file) is left, the editor needs about 12. Editors left behind: {1}. Restart Windows to free their memory." -f $spare,(@(Get-Process -Name 'UnrealEditor*' -ErrorAction SilentlyContinue).Id -join ', '); exit 3 }
}
$out="$root/Saved/HighCitadel"
$env:HC_WALKTHROUGH_CLIFFS=[int]$RefreshCliffs.IsPresent
$env:HC_WALKTHROUGH_BANK=[int]$RefreshBank.IsPresent
$env:HC_WALKTHROUGH=$Mode
$env:HC_RUN_ID=[guid]::NewGuid().ToString()
# Builds the HLOD actors of trees and big rocks (after step3 with HC_STEP3=hlod, and again after every new planting). No editor may be open.
# Works in rounds of at most 9 minutes: run it again with HC_HLOD_RESUME=<number it prints> until it says OK. Every actor is saved as soon as it is built.
# A round ends early, between two actors, when less than 1 GB of memory is free (16 GB machine): the next one starts with fresh memory.
if ($Mode -eq 'hlod') {
    $map='/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1'; $log="$out/hlod.log"; $resume=$env:HC_HLOD_RESUME
    $steps=if ($resume) { @('-BuildHLODs',"-ResumeBuild=$resume") } else { @('-SetupHLODs','-BuildHLODs') }
    if (Test-Path $log) { Remove-Item $log }
    $arguments=@(('"'+$root+'/ZSurvivalGame.uproject"'),$map,'-run=WorldPartitionBuilderCommandlet','-Builder=WorldPartitionHLODsBuilder')+$steps+@('-AllowCommandletRendering',
        '-DisablePlugins=Aura','-SCCProvider=None','-unattended','-NoSound','-nosplash','-nop4',('-AbsLog="'+$log+'"'),
        # Unreal counts the page file as free memory and otherwise builds so much at once that it fills all 16 GB.
        '-asyncstaticmeshcompilationmaxconcurrency=1','-asynctexturecompilationmaxconcurrency=2','-dpcvars=Editor.AsyncAssetCompilationMaxMemoryUsage=8')
    $proc=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' -ArgumentList $arguments -WindowStyle Hidden -PassThru
    $null=$proc.Handle; $start=Get-Date; $least=999999; $most=0; $low=0; $why=$null; $at=$null; $seen=$null
    while (-not $proc.WaitForExit(1500)) {
        $free=[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024); $proc.Refresh(); $least=[Math]::Min($least,$free); $most=[Math]::Max($most,[int]($proc.WorkingSet64/1MB)); $sec=[int]((Get-Date)-$start).TotalSeconds
        $line=if (Test-Path $log) { Select-String -Path $log -Pattern '\[(\d+) / (\d+)\] Building HLOD actor' | Select-Object -Last 1 }
        $now=if ($line) { [int]$line.Matches[0].Groups[1].Value } else { 0 }
        if ($now -ne $seen -or $sec % 20 -lt 2) { "{0,4} s  free {1,5} MB  Unreal {2,5} MB  actor {3}" -f $sec,$free,[int]($proc.WorkingSet64/1MB),$now }
        if ($free -lt 1024) { $low++ } else { $low=0 }
        if (-not $why -and $low -ge 2) { $why='memory'; $at=$now }
        if (-not $why -and $sec -gt 520) { $why='time'; $at=$now }
        if (($why -and $now -gt $at) -or $free -lt 500 -or $sec -gt 575) {
            Stop-Process -Id $proc.Id -Force; "STOPPED ($why) at actor $now, least free memory $least MB, Unreal at most $most MB. Go on with HC_HLOD_RESUME=$([Math]::Max($now-1,0))"; exit 2
        }
        $seen=$now
    }
    "least free memory $least MB, Unreal at most $most MB"
    if ($proc.ExitCode -eq 0) { "OK" } else { "FAILED (exit $($proc.ExitCode))"; exit 1 }; return
}
# The game's automation tests that need these maps: a player uses the door to the throne hall and the one back (Source/ZSurvivalGame/Tests/ZTravelDoorTests.cpp).
# The real game runs, without pictures and with a folder of its own for its saves. HC_TESTS names other tests, e.g. ZSurvivalGame.LockOn.
if ($Mode -eq 'gametest') {
    $tests=if ($env:HC_TESTS) { $env:HC_TESTS } else { 'ZSurvivalGame.Travel' }; $log="$out/gametest.log"; if (Test-Path $log) { Remove-Item $log }
    $arguments=@(('"'+$root+'/ZSurvivalGame.uproject"'),'/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1','-game',('-ExecCmds="Automation RunTests '+$tests+'; Quit"'),
        '-nullrhi','-DisablePlugins=Aura','-unattended','-NoSound','-nosplash','-nop4',('-UserDir="'+$out+'/GameTest/"'),('-AbsLog="'+$log+'"'))
    $proc=Start-Process -FilePath 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru
    $lines=@(Select-String -Path $log -Pattern 'Test Completed. Result=\{(\w+)\} Name=\{(.*?)\} Path=\{(.*?)\}'); $lines | ForEach-Object { "{0,-8} {1}" -f $_.Matches[0].Groups[1].Value,$_.Matches[0].Groups[3].Value }
    if ($lines -and -not ($lines | Where-Object { $_.Matches[0].Groups[1].Value -ne 'Success' })) { "OK" } else { "FAILED (exit $($proc.ExitCode)), see gametest.log"; exit 1 }; return
}
$scriptFile=if($Mode -eq 'travel'){'travel.py'}else{'editor.py'}
$arguments=@(
    ('"'+$root+'/ZSurvivalGame.uproject"'), '/Engine/Maps/Entry',
    ('-PLUGIN="'+$root+'/Saved/HighlandPhase3A/Plugins/HCCheckpoint/HCCheckpoint.uplugin"'),
    ('-PLUGIN="'+$root+'/Saved/HighCitadel/PolishStage/Plugins/HCPolish/HCPolish.uplugin"'),
    '-EnablePlugins=HCCheckpoint,HCPolish,PythonScriptPlugin','-DisablePlugins=Aura',
    ('-ExecutePythonScript="'+$PSScriptRoot.Replace([char]92,[char]47)+'/'+$scriptFile+'"'),
    ('-AbsLog="'+$out+'/'+$Mode+'.log"'), '-RenderOffscreen','-unattended',
    '-NoSound','-nosplash','-nop4','-NoRestoreOpenAssetTabs'
)
# HC_STREAM_TEXTURES=1 keeps texture streaming on, to measure its memory like the game uses it.
if(-not $env:HC_STREAM_TEXTURES -and $Mode -in ('check','valley','gate','village','pass','passlight','mountains','outcrops','chasmfog','shadows','citadel','throne','probe','moor','rivergate','town','rig','strip','landscape','renderflags','step3','arch','hub')){ $arguments+='-NoTextureStreaming' }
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

