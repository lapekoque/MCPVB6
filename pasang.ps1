<#
Pemasang otomatis 1-klik MCP-VB6 (mode HYBRID: offline dari paket_offline\ atau online otomatis).
Biasanya dipanggil dari pasang.cmd (klik 2x).

Yang dikerjakan:
 1. Deteksi mode OFFLINE (folder paket_offline\) atau ONLINE.
 2. Cek / pasang Python 3.12 (64-bit).
 3. Buat .venv dan pasang paket requirements.txt.
 4. Jalankan pasang_broker.ps1 (salin ke Program Files + buat 2 shortcut Start Menu).
 5. Daftarkan vb6-mcp ke harness AI yang terpasang (Claude Code, Antigravity).
 6. Verifikasi akhir lewat jalankan_mcp.py --cek.
#>
param(
    [string]$Repo = $PSScriptRoot,
    [switch]$TanpaHarness,
    [switch]$CekSaja,
    [switch]$TanpaJeda
)

$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path $Repo).Path
$OfflineDir = Join-Path $Repo 'paket_offline'
$WheelsDir = Join-Path $OfflineDir 'wheels'
$PythonUrl = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe'

function Tulis-Judul($teks) { Write-Host "`n=== $teks ===" -ForegroundColor Cyan }
function Tulis-Ok($teks)    { Write-Host "  [OK] $teks" -ForegroundColor Green }
function Tulis-Info($teks)  { Write-Host "  [..] $teks" -ForegroundColor Gray }
function Tulis-Warn($teks)  { Write-Host "  [!]  $teks" -ForegroundColor Yellow }

function Cek-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Uji-Python312($exe) {
    if (-not $exe -or -not (Test-Path $exe)) { return $false }
    $lamaEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $hasil = & $exe -c 'import sys; print(sys.version_info[0], sys.version_info[1], 64 if sys.maxsize > 2**32 else 32)' 2>$null
        return ($LASTEXITCODE -eq 0 -and ($hasil -match '^3 12 64$'))
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $lamaEap
    }
}

function Cari-Python312 {
    $kandidat = New-Object System.Collections.ArrayList
    $cfgVenv = Join-Path $Repo '.venv\pyvenv.cfg'
    if (Test-Path $cfgVenv) {
        $homePy = ((Get-Content $cfgVenv | Where-Object { $_ -match '^home\s*=' }) -replace '^home\s*=\s*', '').Trim()
        if ($homePy) { [void]$kandidat.Add((Join-Path $homePy 'python.exe')) }
    }
    $pyExe = $null
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) { $pyExe = $pyLauncher.Source }
    elseif (Test-Path 'C:\Windows\py.exe') { $pyExe = 'C:\Windows\py.exe' }
    if ($pyExe) {
        $lamaEap = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $jalur = (& $pyExe -3.12 -c 'import sys; print(sys.executable)' 2>$null)
            if ($LASTEXITCODE -eq 0 -and $jalur) { [void]$kandidat.Add($jalur.Trim()) }
        } catch {} finally {
            $ErrorActionPreference = $lamaEap
        }
    }
    foreach ($p in @(
        (Join-Path $env:LOCALAPPDATA 'Python\pythoncore-3.12-64\python.exe'),
        (Join-Path $env:ProgramFiles 'Python312\python.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        'C:\Python312\python.exe'
    )) {
        if ($p) { [void]$kandidat.Add($p) }
    }
    foreach ($cmd in (Get-Command python -All -ErrorAction SilentlyContinue)) {
        [void]$kandidat.Add($cmd.Source)
    }
    foreach ($exe in $kandidat) {
        if (Uji-Python312 $exe) { return $exe }
    }
    return $null
}

function Cari-Claude {
    $cmd = Get-Command claude -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($p in @(
        (Join-Path $env:USERPROFILE '.local\bin\claude.exe'),
        (Join-Path $env:APPDATA 'npm\claude.cmd'),
        (Join-Path $env:LOCALAPPDATA 'Programs\claude-code\claude.exe')
    )) {
        if (Test-Path $p) { return $p }
    }
    return $null
}

function Pasang-Python312($installerOffline) {
    $installer = $installerOffline
    $unduhanSementara = $null
    if ($installer) {
        Tulis-Info "Memasang Python 3.12 dari paket offline: $installer"
    } else {
        $winget = Get-Command winget -ErrorAction SilentlyContinue
        if ($winget) {
            Tulis-Info "Mengunduh & memasang Python 3.12 lewat winget..."
            $lamaEap = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            try {
                & winget install --id Python.Python.3.12 -e --source winget --accept-source-agreements --accept-package-agreements --silent
            } catch {} finally {
                $ErrorActionPreference = $lamaEap
            }
            $py = Cari-Python312
            if ($py) { return $py }
            Tulis-Warn "winget belum memunculkan Python 3.12; beralih ke installer resmi python.org..."
        }
        $unduhanSementara = Join-Path $env:TEMP 'python-3.12.10-amd64.exe'
        Tulis-Info "Mengunduh installer Python 3.12 resmi dari python.org..."
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri $PythonUrl -OutFile $unduhanSementara -UseBasicParsing
        } catch {
            throw ("Gagal mengunduh Python 3.12 ($($_.Exception.Message)). " +
                   "Alternatif: pasang manual Python 3.12 (64-bit) dari https://www.python.org/downloads/release/python-31210/ " +
                   "atau sertakan folder paket_offline\, lalu jalankan ulang pasang.cmd.")
        }
        $installer = $unduhanSementara
    }

    try {
        Tulis-Info "Menjalankan installer Python 3.12 (silent)..."
        $proc = Start-Process -FilePath $installer -ArgumentList '/quiet InstallAllUsers=1 PrependPath=1 Include_launcher=1 Include_test=0' -Wait -PassThru
        if ($proc.ExitCode -notin 0, 3010) {
            throw ("Installer Python 3.12 gagal dengan kode $($proc.ExitCode). " +
                   "Alternatif: pasang manual Python 3.12 (64-bit) dari https://www.python.org/downloads/release/python-31210/ " +
                   "atau gunakan paket_offline\, lalu jalankan ulang pasang.cmd.")
        }
    } finally {
        if ($unduhanSementara -and (Test-Path $unduhanSementara)) {
            Remove-Item $unduhanSementara -Force -ErrorAction SilentlyContinue
        }
    }
    $py = Cari-Python312
    if (-not $py) { throw "Python 3.12 sudah dipasang tetapi belum terdeteksi. Tutup dan buka ulang pemasangan." }
    return $py
}

try {
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "  Pemasang Otomatis MCP-VB6 (Tim RS)" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Repo : $Repo"

    if (-not $CekSaja -and -not (Cek-Admin)) {
        throw "Skrip pemasangan harus dijalankan sebagai Administrator. Klik kanan pasang.cmd -> Run as administrator."
    }

    # ---- 1. Deteksi mode offline / online
    Tulis-Judul "1. Sumber paket"
    $installerOffline = $null
    if (Test-Path $OfflineDir) {
        $ketemu = Get-ChildItem -Path $OfflineDir -Filter 'python-3.12*.exe' -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($ketemu) { $installerOffline = $ketemu.FullName }
    }
    $punyaWheels = (Test-Path $WheelsDir) -and (@(Get-ChildItem -Path $WheelsDir -Filter '*.whl' -File -ErrorAction SilentlyContinue).Count -gt 0)
    if ($installerOffline -or $punyaWheels) {
        Tulis-Ok "Mode OFFLINE tersedia di $OfflineDir (installer=$([bool]$installerOffline), wheels=$([bool]$punyaWheels))"
    } else {
        Tulis-Info "Mode ONLINE (mengunduh komponen yang belum ada dari internet)"
    }

    # ---- 2. Python 3.12 (64-bit)
    Tulis-Judul "2. Python 3.12 (64-bit)"
    $py312 = Cari-Python312
    if ($py312) {
        Tulis-Ok "Ditemukan: $py312"
    } elseif ($CekSaja) {
        Tulis-Warn "Python 3.12 (64-bit) belum terpasang (akan dipasang otomatis saat pasang.cmd dijalankan)."
    } else {
        $py312 = Pasang-Python312 $installerOffline
        Tulis-Ok "Berhasil dipasang: $py312"
    }

    # ---- 3. Lingkungan .venv & paket requirements.txt
    Tulis-Judul "3. Lingkungan Python (.venv) & paket MCP"
    $venvDir = Join-Path $Repo '.venv'
    $venvPy = Join-Path $venvDir 'Scripts\python.exe'
    $reqFile = Join-Path $Repo 'requirements.txt'

    if ($CekSaja) {
        if (Uji-Python312 $venvPy) { Tulis-Ok ".venv siap ($venvPy)" }
        else { Tulis-Warn ".venv belum ada atau belum memakai Python 3.12" }
    } else {
        if (-not (Uji-Python312 $venvPy)) {
            if (Test-Path $venvDir) {
                Tulis-Info "Membuat ulang .venv dengan Python 3.12..."
                Remove-Item $venvDir -Recurse -Force
            } else {
                Tulis-Info "Membuat .venv..."
            }
            & $py312 -m venv $venvDir
            if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPy)) { throw "Gagal membuat .venv." }
        } else {
            Tulis-Ok ".venv sudah ada dan valid."
        }

        if ($punyaWheels) {
            Tulis-Info "Memasang paket Python dari wheels offline..."
            & $venvPy -m pip install --no-index --find-links $WheelsDir -r $reqFile
        } else {
            Tulis-Info "Memasang paket Python dari PyPI..."
            & $venvPy -m pip install -r $reqFile
        }
        if ($LASTEXITCODE -ne 0) { throw "Gagal memasang paket Python dari $reqFile." }
        Tulis-Ok "Semua paket di requirements.txt terpasang."
    }

    # ---- 4. Broker mode pakai + Shortcut Start Menu
    Tulis-Judul "4. Broker Admin & Shortcut Start Menu"
    $tujuanBroker = Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'vb6-mcp-bundle'
    if ($CekSaja) {
        $manifest = Join-Path $tujuanBroker 'app\manifest.json'
        $pintasBroker = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Broker VB6 (MCP).lnk'
        $pintasFolder = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Atur Folder Project (MCP).lnk'
        Tulis-Info "Broker terpasang     : $(Test-Path $manifest)"
        Tulis-Info "Shortcut Broker      : $(Test-Path $pintasBroker)"
        Tulis-Info "Shortcut Atur Folder : $(Test-Path $pintasFolder)"
    } else {
        $brokerJalan = Get-Process python, pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$tujuanBroker*" }
        if ($brokerJalan) {
            throw "Jendela Broker VB6 (MCP) masih terbuka (PID $($brokerJalan.Id -join ',')). Tutup jendela broker dulu lalu jalankan ulang pasang.cmd."
        }
        & (Join-Path $Repo 'pasang_broker.ps1') -Repo $Repo
        if ($LASTEXITCODE -ne 0) { throw "pasang_broker.ps1 gagal." }
    }

    # ---- 5. Daftarkan MCP ke Harness AI
    Tulis-Judul "5. Pendaftaran MCP ke Harness AI"
    if ($TanpaHarness) {
        Tulis-Info "Dilewati (-TanpaHarness)."
    } else {
        $claudeExe = Cari-Claude
        $mcpScript = Join-Path $Repo 'jalankan_mcp.py'
        if ($claudeExe) {
            if ($CekSaja) {
                Tulis-Ok "Claude Code terdeteksi: $claudeExe"
            } else {
                Tulis-Info "Mendaftarkan vb6-mcp ke Claude Code (scope user)..."
                $ErrorActionPreference = 'Continue'
                & $claudeExe mcp remove --scope user vb6-mcp 2>$null | Out-Null
                $ErrorActionPreference = 'Stop'
                & $claudeExe mcp add --scope user vb6-mcp -- $venvPy $mcpScript
                if ($LASTEXITCODE -eq 0) { Tulis-Ok "Claude Code terdaftar (scope user)." }
                else { Tulis-Warn "Pendaftaran otomatis Claude Code gagal; jalankan manual: claude mcp add --scope user vb6-mcp -- `"$venvPy`" `"$mcpScript`"" }
            }
        } else {
            Tulis-Info "Claude Code belum ditemukan di PATH (dilewati)."
        }

        $geminiDir = Join-Path $env:USERPROFILE '.gemini'
        $punyaAgy = (Test-Path (Join-Path $geminiDir 'antigravity')) -or (Test-Path (Join-Path $geminiDir 'config'))
        if ($punyaAgy) {
            if ($CekSaja) {
                Tulis-Ok "Antigravity terdeteksi ($geminiDir)"
            } elseif (Test-Path $venvPy) {
                Tulis-Info "Mendaftarkan vb6-mcp ke Antigravity (~/.gemini/config/mcp_config.json)..."
                $lamaPyPath = $env:PYTHONPATH
                $env:PYTHONPATH = Join-Path $Repo 'src'
                try {
                    $hasilAgy = & $venvPy -m vb6_mcp.tools.daftar_harness --antigravity --repo $Repo
                } finally {
                    if ($null -eq $lamaPyPath) { Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue }
                    else { $env:PYTHONPATH = $lamaPyPath }
                }
                if ($LASTEXITCODE -eq 0) { Tulis-Ok "Antigravity terdaftar: $hasilAgy" }
                else { Tulis-Warn "Gagal mendaftarkan Antigravity otomatis." }
            }
        } else {
            Tulis-Info "Antigravity belum ditemukan di $geminiDir (dilewati)."
        }

        Tulis-Info "Harness lain (Cursor/Cline): command = $venvPy , args = [$mcpScript]"
    }

    # ---- 6. Verifikasi akhir
    Tulis-Judul "6. Pemeriksaan akhir"
    if (Test-Path $venvPy) {
        $jsonCek = & $venvPy (Join-Path $Repo 'jalankan_mcp.py') --cek
        if ($LASTEXITCODE -eq 0 -and $jsonCek) {
            $dataCek = $jsonCek | ConvertFrom-Json
            Tulis-Ok "Versi MCP    : $($dataCek.versi_mcp)"
            Tulis-Ok "Python       : $($dataCek.python.versi) (sesuai=$($dataCek.python.sesuai_spesifikasi))"
            Tulis-Ok "VB6.EXE ada  : $($dataCek.vb6.exe_ada)"
            Tulis-Ok "Folder aktif : $($dataCek.konfigurasi.folder_project_terdaftar.Count) folder"
        } else {
            Tulis-Warn "jalankan_mcp.py --cek belum lengkap; periksa paket di .venv."
        }
    } else {
        Tulis-Warn ".venv belum tersedia untuk menjalankan pemeriksaan --cek."
    }

    Write-Host "`n============================================================" -ForegroundColor Green
    if ($CekSaja) {
        Write-Host "  CEK SELESAI (tidak ada perubahan dilakukan)." -ForegroundColor Green
    } else {
        Write-Host "  PEMASANGAN SELESAI!" -ForegroundColor Green
        Write-Host "  Langkah pakai:" -ForegroundColor White
        Write-Host "   1. Start Menu -> Broker VB6 (MCP) -> Yes (UAC)" -ForegroundColor White
        Write-Host "   2. Start Menu -> Atur Folder Project (MCP) untuk tambah/hapus proyek," -ForegroundColor White
        Write-Host "      atau langsung minta AI di proyek baru (muncul jendela izin)." -ForegroundColor White
    }
    Write-Host "============================================================" -ForegroundColor Green
} catch {
    Write-Host "`n[GAGAL] $($_.Exception.Message)" -ForegroundColor Red
    if (-not $TanpaJeda -and -not $CekSaja) {
        Read-Host "`nTekan Enter untuk menutup jendela ini"
    }
    exit 1
}

if (-not $TanpaJeda -and -not $CekSaja) {
    Read-Host "`nTekan Enter untuk menutup jendela ini"
}
