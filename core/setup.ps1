# A.R.C.H.I.E. Core - setup (CPU only). Safe to run again: it keeps your settings.
param(
    [switch]$Window,   # SETUP.bat: opens the setup window, and goes on in the console only if that fails
    [switch]$InPlace   # set by the setup itself after it has copied everything to its final folder
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # the progress bar makes downloads many times slower
Set-Location -LiteralPath $PSScriptRoot

# The last Python 3.13 with an installer for Windows. Pocket TTS runs on 3.10 to 3.14, not on 3.15.
$PyVersion = "3.13.17"
$PyUrl = "https://www.python.org/ftp/python/$PyVersion/python-$PyVersion-amd64.exe"
$PySha256 = "5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190"
$Torch = "torch==2.16.0"

$German = (Get-UICulture).TwoLetterISOLanguageName -eq "de"
function T($de, $en) { if ($German) { $de } else { $en } }
function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }
function Stop-Setup($text) { Write-Host ""; Write-Host $text -ForegroundColor Yellow; exit 1 }

function Confirm-Yes($question) {
    while ($true) {
        $answer = "$(Read-Host "$question [Y/N]")".Trim()
        if ($answer -match '^(y|yes|j|ja)$') { return $true }
        if ($answer -match '^(n|no|nein)$') { return $false }
    }
}

function Test-Python($exe) {
    if (-not $exe -or -not (Test-Path -LiteralPath $exe)) { return $false }
    try { & $exe -I -c "import sys, venv, ensurepip; sys.exit(not ((3, 12) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32))" }
    catch { return $false }
    return $LASTEXITCODE -eq 0
}

# Looks where installers register Python. The "py" command is not needed, it may be missing.
function Find-Python {
    foreach ($v in "3.13", "3.12", "3.14") {
        $found = @()
        foreach ($hive in "HKCU:", "HKLM:") {
            foreach ($tag in $v, "$v-64") {
                $key = "$hive\Software\Python\PythonCore\$tag\InstallPath"
                if (Test-Path $key) {
                    $folder = (Get-Item $key).GetValue("")
                    if ($folder) { $found += Join-Path $folder "python.exe" }
                }
            }
        }
        $found += "$env:LOCALAPPDATA\Programs\Python\Python$($v.Replace('.', ''))\python.exe"
        $found += "$env:LOCALAPPDATA\Python\pythoncore-$v-64\python.exe"
        foreach ($exe in $found) { if (Test-Python $exe) { return $exe } }
    }
}

function Install-Python {
    Write-Host (T "Lade Python $PyVersion von python.org ..." "Downloading Python $PyVersion from python.org ...")
    $file = Join-Path ([IO.Path]::GetTempPath()) "archie-python-$PyVersion.exe"
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $PyUrl -OutFile $file -UseBasicParsing
    } catch {
        Stop-Setup (T "Der Download hat nicht geklappt: $($_.Exception.Message)`nInternet pruefen und SETUP.bat nochmal starten, oder selbst installieren: $PyUrl" "The download failed: $($_.Exception.Message)`nCheck your connection and run SETUP.bat again, or install it yourself: $PyUrl")
    }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $PySha256) {
        Remove-Item -LiteralPath $file
        Stop-Setup (T "Die heruntergeladene Datei ist beschaedigt und wurde geloescht. Bitte SETUP.bat nochmal starten." "The downloaded file is damaged and was deleted. Please run SETUP.bat again.")
    }
    Write-Host (T "Installiere Python, das dauert etwa eine Minute ..." "Installing Python, this takes about a minute ...")
    # Only for this user (no admin rights), without touching PATH or another Python version.
    $setup = Start-Process -FilePath $file -Wait -PassThru -ArgumentList "/passive", "InstallAllUsers=0",
        "PrependPath=0", "AssociateFiles=0", "Shortcuts=0", "Include_launcher=0", "Include_test=0", "Include_doc=0", "Include_tcltk=1"
    Remove-Item -LiteralPath $file -ErrorAction SilentlyContinue
    if ($setup.ExitCode -notin 0, 3010) {
        Stop-Setup (T "Python wurde nicht installiert (Code $($setup.ExitCode))." "Python was not installed (code $($setup.ExitCode)).")
    }
}

# Asks in a normal dialog box if there is a window, otherwise in the console.
function Confirm-Python {
    $text = (T "A.R.C.H.I.E. braucht Python 3.13, das fehlt auf diesem PC. Es wird nur fuer dich installiert, andere Python-Versionen bleiben, wie sie sind." "A.R.C.H.I.E. needs Python 3.13, which is missing on this PC. It is installed for your user only, other Python versions stay as they are.")
    $question = (T "Jetzt von python.org herunterladen und installieren?" "Download it from python.org and install it now?")
    if ($Window) {
        try {
            Add-Type -AssemblyName System.Windows.Forms
            return [Windows.Forms.MessageBox]::Show("$text`n`n$question", "A.R.C.H.I.E. Setup", "YesNo", "Question") -eq "Yes"
        } catch { }
    }
    Write-Host $text
    Confirm-Yes $question
}

function Get-Python {
    $python = Find-Python
    if (-not $python) {
        if (-not (Confirm-Python)) { Stop-Setup (T "Abgebrochen, es wurde nichts installiert." "Cancelled, nothing was installed.") }
        Install-Python
        $python = Find-Python
        if (-not $python) { Stop-Setup (T "Python ist noch nicht auffindbar. Bitte SETUP.bat nochmal starten." "Python cannot be found yet. Please run SETUP.bat again.") }
    }
    $python
}

# True once the setup window is on the screen.
function Open-Window($python) {
    $pythonw = Join-Path (Split-Path $python) "pythonw.exe"
    if (-not (Test-Path -LiteralPath $pythonw)) { return $false }
    $ready = Join-Path ([IO.Path]::GetTempPath()) "archie-setup-window.txt"
    Remove-Item -LiteralPath $ready -ErrorAction SilentlyContinue
    try {
        $process = Start-Process -FilePath $pythonw -PassThru -ArgumentList "-B", "`"$(Join-Path $PSScriptRoot 'setup_window.py')`"", "`"$ready`""
        for ($i = 0; $i -lt 100 -and -not $process.HasExited; $i++) {
            if (Test-Path -LiteralPath $ready) { return $true }
            Start-Sleep -Milliseconds 200
        }
        if (-not $process.HasExited) { $process.Kill() }
    } catch { }
    Test-Path -LiteralPath $ready
}

function Install-Packages {
    & $venv -m pip install --disable-pip-version-check --no-cache-dir @args
    if ($LASTEXITCODE -ne 0) {
        Stop-Setup (T "Ein Paket liess sich nicht installieren, der Grund steht oben. Internet und freien Speicherplatz pruefen, dann SETUP.bat nochmal starten." "A package could not be installed, see the reason above. Check your connection and free disk space, then run SETUP.bat again.")
    }
}

# --- where he lives -----------------------------------------------------
$TidiedUp = '\\(Downloads|Temp)(\\|$)'   # folders that get tidied up
$Marker = "START_ARCHIE_CORE.bat"
# In the download only SETUP.bat is visible, all other files are in its subfolder "files".
$Download = $PSScriptRoot
if ((Split-Path $PSScriptRoot -Leaf) -eq "files" -and (Test-Path -LiteralPath (Join-Path (Split-Path $PSScriptRoot) "SETUP.bat")) -and
    -not (Test-Path -LiteralPath (Join-Path (Split-Path $PSScriptRoot) $Marker))) {   # it was extracted into an installed A.R.C.H.I.E.
    $Download = Split-Path $PSScriptRoot }
$Own = "config.json", "reactions.json", "progression.json"   # settings of the user, never replaced

function Get-KnownFolder {
    $file = Join-Path $env:LOCALAPPDATA "ARCHIE\core-path.txt"
    if (-not (Test-Path -LiteralPath $file)) { return }
    $folder = [IO.File]::ReadAllText($file).Trim().TrimEnd('\')
    if ($folder -and (Test-Path -LiteralPath (Join-Path $folder $Marker))) { $folder }
}

# The full path to install to, or nothing if this folder cannot be used.
function Resolve-Target($text) {
    try { $folder = [IO.Path]::GetFullPath($text.Trim().Trim('"')).TrimEnd('\') } catch { return }
    if ($text -notmatch '^\s*"?([a-zA-Z]:|\\\\)') { return }
    $isArchie = $folder -match '\\ARCHIE$' -or (Test-Path -LiteralPath (Join-Path "$folder\" $Marker))
    # "D:\Games" means a folder inside it, unless it is empty or new.
    if (-not $isArchie -and ($folder -match '^[a-zA-Z]:$' -or (Get-ChildItem -LiteralPath $folder -Force -ErrorAction SilentlyContinue | Select-Object -First 1))) {
        $folder = "$folder\ARCHIE"
    }
    $inside = "$folder\".StartsWith("$Download\", "OrdinalIgnoreCase") -and ($folder -ne $PSScriptRoot -or $Download -ne $PSScriptRoot)
    if ($folder -match $TidiedUp -or $inside) { return }
    try {
        New-Item -ItemType Directory -Force -Path $folder | Out-Null
        $probe = Join-Path $folder "archie-test.tmp"
        [IO.File]::WriteAllText($probe, "")
        Remove-Item -LiteralPath $probe
    } catch { return }
    $folder
}

# This folder if he is already set up here, otherwise the one the user wants.
function Select-Folder {
    if ($InPlace) { return $PSScriptRoot }
    $known = Get-KnownFolder
    $passing = $PSScriptRoot -match $TidiedUp
    if (-not $passing -and ($known -eq $PSScriptRoot -or (Test-Path ".venv"))) { return $PSScriptRoot }
    if ($known -match $TidiedUp) { $known = $null }
    $suggested = if ($known) { $known } else { "$env:SystemDrive\Games\ARCHIE" }
    Write-Host ""
    if ($known) {
        Write-Host (T "A.R.C.H.I.E. ist schon installiert. Er wird aktualisiert, Einstellungen und Tagebuch bleiben." "A.R.C.H.I.E. is already installed. He will be updated, settings and diary stay.")
    } else {
        Write-Host (T "A.R.C.H.I.E. bekommt einen festen Platz. Diesen Ordner hier brauchst du danach nicht mehr." "A.R.C.H.I.E. gets a permanent place. You will not need this folder afterwards.")
    }
    Write-Host (T "Ordner: $suggested" "Folder: $suggested") -ForegroundColor Cyan
    while ($true) {
        $answer = "$(Read-Host (T "Enter = dorthin installieren, oder einen anderen Ordner eintippen" "Press Enter to install there, or type another folder"))".Trim()
        if (-not $answer) { $answer = $suggested }
        $folder = Resolve-Target $answer
        if ($folder) { return $folder }
        Write-Host (T "Das geht dort nicht. Bitte einen vollstaendigen Pfad wie D:\Spiele\ARCHIE, nicht in Downloads oder in diesem Ordner." "That does not work there. Please type a full path such as D:\Games\ARCHIE, not in Downloads or in this folder.") -ForegroundColor Yellow
    }
}

# Copies the program. Settings, logs and the diary in the target stay; other files that differ are kept in backup.
function Copy-Archie($target) {
    Write-Host (T "Kopiere nach $target ..." "Copying to $target ...")
    $backup = Join-Path $target ("backup\setup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
    try {
        foreach ($file in Get-ChildItem -LiteralPath $PSScriptRoot -Recurse -File -Force) {
            $name = $file.FullName.Substring($PSScriptRoot.Length + 1)
            if ($name -match '^\.venv\\|^backup\\|(^|\\)__pycache__\\') { continue }
            $to = Join-Path $target $name
            if (Test-Path -LiteralPath $to) {
                if ($Own -contains $name -or $name -match '^logs\\') { continue }
                if ((Get-FileHash -LiteralPath $to).Hash -eq (Get-FileHash -LiteralPath $file.FullName).Hash) { continue }
                $old = Join-Path $backup $name
                New-Item -ItemType Directory -Force -Path (Split-Path $old) | Out-Null
                Copy-Item -LiteralPath $to -Destination $old
            }
            New-Item -ItemType Directory -Force -Path (Split-Path $to) | Out-Null
            try { Copy-Item -LiteralPath $file.FullName -Destination $to -Force }
            catch {   # no right to change the old file: deleting it only needs the right to change the folder
                Remove-Item -LiteralPath $to -Force
                Copy-Item -LiteralPath $file.FullName -Destination $to
            }
        }
    } catch {
        Stop-Setup (T "Kopieren fehlgeschlagen: $($_.Exception.Message)`nSpiel und A.R.C.H.I.E. schliessen, dann SETUP.bat nochmal starten." "Copying failed: $($_.Exception.Message)`nClose the game and A.R.C.H.I.E., then run SETUP.bat again.")
    }
}

if (-not $InPlace) { Write-Host "A.R.C.H.I.E. Setup" -ForegroundColor Green }

if ($Window) {
    Write-Host (T "Das Setup-Fenster oeffnet sich gleich ..." "The setup window opens in a moment ...")
    if (Open-Window (Get-Python)) { exit 0 }
    Write-Host (T "Das Fenster laesst sich hier nicht oeffnen. Es geht in diesem Fenster weiter." "The window cannot be opened here. Continuing in this one.") -ForegroundColor Yellow
    & $PSCommandPath
    Read-Host (T "Enter schliesst dieses Fenster" "Press Enter to close this window") | Out-Null
    exit 0
}

$target = Select-Folder
if ($target -ne $PSScriptRoot) {
    Copy-Archie $target
    # From here on everything happens in the new folder.
    & (Join-Path $target "setup.ps1") -InPlace
    $code = $LASTEXITCODE
    Write-Host ""
    Write-Host (T "A.R.C.H.I.E. wohnt jetzt in $target" "A.R.C.H.I.E. now lives in $target") -ForegroundColor Green
    Write-Host (T "Den Ordner, aus dem du das Setup gestartet hast, kannst du loeschen: $Download" "You can delete the folder you started this setup from: $Download")
    exit $code
}

Step (T "1/3  Python" "1/3  Python")
$venv = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Python $venv) {
    Write-Host (T "Schon eingerichtet." "Already set up.")
} else {
    $python = Get-Python
    Write-Host "Python: $python"
    & $python -m venv --clear .venv
    if ($LASTEXITCODE -ne 0 -or -not (Test-Python $venv)) {
        Stop-Setup (T "Die Python-Umgebung (.venv) liess sich nicht anlegen." "The Python environment (.venv) could not be created.")
    }
}

Step (T "2/3  Programmteile herunterladen (beim ersten Mal einige Minuten)" "2/3  Downloading components (a few minutes the first time)")
# PyTorch for the CPU only: smaller, and it leaves the graphics memory to the game.
Install-Packages $Torch --index-url https://download.pytorch.org/whl/cpu
Install-Packages -r requirements.txt

# Tells the mod where this folder is, so that A.R.C.H.I.E. starts together with the game.
$archieData = Join-Path $env:LOCALAPPDATA "ARCHIE"
New-Item -ItemType Directory -Force -Path $archieData | Out-Null
[IO.File]::WriteAllText((Join-Path $archieData "core-path.txt"), "$PSScriptRoot`n")

Step (T "3/3  Einstellungen" "3/3  Settings")
& $venv setup_wizard.py
exit $LASTEXITCODE
