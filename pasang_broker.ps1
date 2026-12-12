#Requires -RunAsAdministrator
<#
Pasang vb6-broker MODE PAKAI ke C:\Program Files\vb6-mcp-bundle (rancangan C9 par. 3 no. 5).

DIJALANKAN PENGGUNA, bukan AI: klik kanan PowerShell -> Run as administrator, lalu
    powershell -ExecutionPolicy Bypass -File C:\MCPVB6\pasang_broker.ps1
Tinjau dulu perubahan kode broker sejak pemasangan terakhir (git log / git diff) sebelum menjalankan.

Yang dilakukan:
 1. Menyalin Python dasar (home di .venv\pyvenv.cfg) + paket .venv\Lib\site-packages -> ...\python
    (Python di folder pengguna bisa diubah tanpa Admin; salinan di Program Files tidak).
 2. Menyalin kode src\vb6_mcp + jalankan_broker.py -> ...\app, lalu membuat manifest.json (hash setiap file).
    Broker mode pakai menolak menyala bila ada file yang berubah/hilang/bertambah.
 3. Membuat ...\config.json milik broker (hanya Admin yang bisa mengubah): path VB6.EXE, folder repo,
    db_target_declared, folder_project. Nilai lama dipertahankan (db_target_declared bawaan "belum").
    folder_project = folder project VB6 yang boleh dibaca/ditulis/di-compile MCP (selain folder uji repo);
    dibaca vb6-mcp DAN broker. AI tidak bisa mengubahnya (Program Files).

Mengatur folder project (12-12-2026):
    ... pasang_broker.ps1 -TambahFolderProject "D:\Project\AplikasiA","D:\Project\AplikasiB"
    ... pasang_broker.ps1 -HapusFolderProject "D:\Project\AplikasiA"
    tambah -HanyaFolder untuk mengubah daftar saja tanpa menyalin ulang Python/kode (beberapa detik).
    Sesudahnya: nyalakan ulang broker + /mcp Reconnect di harness.
 4. Memeriksa: Python terpasang hanya memuat folder di Program Files (sys.path), paket broker bisa diimpor,
    dan grup Users tidak punya hak tulis.
 5. Membuat shortcut Start Menu (semua pengguna) "Broker VB6 (MCP)" yang selalu minta Admin:
    python.exe -I -B app\jalankan_broker.py  (-I: abaikan variabel lingkungan & folder pengguna; -B: tanpa .pyc)
#>
param([string]$Repo = $PSScriptRoot, [string[]]$TambahFolderProject = @(), [string[]]$HapusFolderProject = @(),
      [switch]$HanyaFolder)

$ErrorActionPreference = 'Stop'
$tujuan  = Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'vb6-mcp-bundle'
$python  = Join-Path $tujuan 'python'
$app     = Join-Path $tujuan 'app'
$config  = Join-Path $tujuan 'config.json'
$pintas  = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Broker VB6 (MCP).lnk'
$pintasFolder = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'Atur Folder Project (MCP).lnk'

function Tulis-Langkah($teks) { Write-Host "`n== $teks" -ForegroundColor Cyan }
function Salin-Folder($dari, $ke) {
    robocopy $dari $ke /E /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy gagal ($LASTEXITCODE): $dari -> $ke" }
}

# ---- 0. pemeriksaan awal
Tulis-Langkah "0. Pemeriksaan awal"
$cfgVenv = Join-Path $Repo '.venv\pyvenv.cfg'
if (-not (Test-Path $cfgVenv)) { throw "Tidak ada $cfgVenv. Jalankan dari folder repo MCP-VB6." }
$homePy = ((Get-Content $cfgVenv | Where-Object { $_ -match '^home\s*=' }) -replace '^home\s*=\s*', '').Trim()
if (-not (Test-Path (Join-Path $homePy 'python.exe'))) { throw "Python dasar tidak ditemukan: $homePy" }
$jalan = Get-Process python, pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$tujuan*" }
if ($jalan) { throw "Broker mode pakai sedang menyala (pid $($jalan.Id -join ',')). Tutup jendela broker dulu." }
Write-Host "Repo        : $Repo"
Write-Host "Python dasar: $homePy"
Write-Host "Tujuan      : $tujuan"

# nilai config lama dipertahankan
$exeVb6 = 'C:\Program Files (x86)\Microsoft Visual Studio\VB98\VB6.EXE'
$dbTarget = 'belum'
$folderProject = New-Object System.Collections.ArrayList
if (Test-Path $config) {
    $lama = Get-Content $config -Raw | ConvertFrom-Json
    if ($lama.vb6.exe_path) { $exeVb6 = $lama.vb6.exe_path }
    if ($lama.safety_guardrails.db_target_declared) { $dbTarget = $lama.safety_guardrails.db_target_declared }
    foreach ($f in @($lama.folder_project)) { if ($f) { [void]$folderProject.Add([string]$f) } }
}
if (-not (Test-Path $exeVb6)) { throw "VB6.EXE tidak ditemukan: $exeVb6" }
foreach ($f in $TambahFolderProject) {
    if (-not (Test-Path $f -PathType Container)) { throw "Folder project tidak ada: $f" }
    $penuh = (Resolve-Path $f).Path.TrimEnd('\')
    if ($penuh.Length -le 3) { throw "Akar drive tidak boleh dijadikan folder project: $f" }
    if (-not ($folderProject | Where-Object { $_ -ieq $penuh })) { [void]$folderProject.Add($penuh) }
}
foreach ($f in $HapusFolderProject) {
    $hapus = @($folderProject | Where-Object { $_ -ieq $f.TrimEnd('\') })
    foreach ($h in $hapus) { $folderProject.Remove($h) }
}
if ($HanyaFolder -and -not (Test-Path $config)) { throw "Broker belum terpasang; jalankan tanpa -HanyaFolder dulu." }

function Tulis-Config {
    Tulis-Langkah "3. Config broker"
    $isiConfig = [ordered]@{
        vb6 = [ordered]@{ exe_path = $exeVb6 }
        folder_repo = (Resolve-Path $Repo).Path
        folder_project = @($folderProject)
        safety_guardrails = [ordered]@{ db_target_declared = $dbTarget }
    }
    [IO.File]::WriteAllText($config, (ConvertTo-Json -InputObject $isiConfig -Depth 4), (New-Object Text.UTF8Encoding $false))
    Write-Host "VB6.EXE            : $exeVb6"
    Write-Host "db_target_declared : $dbTarget   (ubah hanya dengan menyunting $config sebagai Admin)"
    if ($folderProject.Count) { $folderProject | ForEach-Object { Write-Host "folder project     : $_" } }
    else { Write-Host "folder project     : (belum ada; tambahkan dengan -TambahFolderProject)" -ForegroundColor Yellow }
}

if ($HanyaFolder) {
    Tulis-Config
    Write-Host "`nSelesai (hanya daftar folder). Nyalakan broker dari Start Menu, lalu /mcp Reconnect di harness." -ForegroundColor Green
    return
}

# ---- 1. Python + paket
Tulis-Langkah "1. Menyalin Python + paket (+-200 MB, bisa 1 menit)"
foreach ($f in $python, $app) { if (Test-Path $f) { Remove-Item $f -Recurse -Force } }
Salin-Folder $homePy $python
Salin-Folder (Join-Path $Repo '.venv\Lib\site-packages') (Join-Path $python 'Lib\site-packages')
$pyExe = Join-Path $python 'python.exe'

# ---- 2. kode + manifest
Tulis-Langkah "2. Menyalin kode broker + manifest"
Salin-Folder (Join-Path $Repo 'src') (Join-Path $app 'src')
Copy-Item (Join-Path $Repo 'jalankan_broker.py') $app

# ---- 3. config milik broker (dibuat sebelum manifest dibaca broker; config di luar folder app)
Tulis-Config

$skrip = "import sys; sys.path.insert(0, r'$app\src'); from vb6_mcp.core import manifest; print(manifest.buat(r'$app'))"
$jumlah = & $pyExe -I -B -c $skrip
if ($LASTEXITCODE -ne 0) { throw "Gagal membuat manifest." }
Write-Host "Manifest: $jumlah file"

# ---- 4. pemeriksaan
Tulis-Langkah "4. Pemeriksaan"
$jalurPy = & $pyExe -I -B -c "import sys; print('\n'.join(p for p in sys.path if p))"
$luar = $jalurPy | Where-Object { -not $_.StartsWith($tujuan, [StringComparison]::OrdinalIgnoreCase) }
if ($luar) { throw "Python terpasang memuat folder di luar Program Files: $($luar -join '; ')" }
Write-Host "sys.path hanya di Program Files: OK"
$cekImpor = "import sys; sys.path.insert(0, r'$app\src'); import win32api, pywinauto, PIL; from vb6_mcp.core import konfigurasi as k; from vb6_mcp.broker import server_broker; print(k.MODE, k.sidik_kode())"
$hasilImpor = & $pyExe -I -B -c $cekImpor
if ($LASTEXITCODE -ne 0 -or -not ($hasilImpor -match '^pakai ')) { throw "Impor broker terpasang gagal: $hasilImpor" }
Write-Host "Impor broker: OK (mode, sidik = $hasilImpor)"
$acl = icacls $tujuan
$tulisUsers = $acl | Where-Object { $_ -match '(BUILTIN\\Users|Authenticated Users|Everyone):.*\((F|M|W)' }
if ($tulisUsers) { throw "Hak tulis untuk pengguna biasa di $tujuan : $tulisUsers" }
Write-Host "Pengguna biasa tidak bisa menulis ke $tujuan : OK"

# ---- 5. shortcut Start Menu (selalu Run as administrator)
Tulis-Langkah "5. Shortcut Start Menu"
function Buat-ShortcutAdmin($jalurShortcut, $target, $argumen, $deskripsi) {
    $wsh = New-Object -ComObject WScript.Shell
    $lnk = $wsh.CreateShortcut($jalurShortcut)
    $lnk.TargetPath = $target
    $lnk.Arguments = $argumen
    $lnk.WorkingDirectory = $app
    $lnk.Description = $deskripsi
    $lnk.Save()
    $bita = [IO.File]::ReadAllBytes($jalurShortcut)
    $bita[0x15] = $bita[0x15] -bor 0x20   # SLDF_RUNAS_USER: selalu minta Admin
    [IO.File]::WriteAllBytes($jalurShortcut, $bita)
}

Buat-ShortcutAdmin $pintas $pyExe "-I -B `"$app\jalankan_broker.py`"" 'Broker VB6 (MCP) mode pakai - bagian Admin MCP-VB6'
Write-Host "Shortcut: $pintas"

$pywExe = Join-Path $python 'pythonw.exe'
if (-not (Test-Path $pywExe)) { $pywExe = $pyExe }
Buat-ShortcutAdmin $pintasFolder $pywExe "-I -B `"$app\jalankan_broker.py`" --atur-folder" 'Atur daftar folder project VB6 yang boleh diakses MCP'
Write-Host "Shortcut: $pintasFolder"

Write-Host "`nSELESAI. Nyalakan broker: Start Menu -> Broker VB6 (MCP) -> Yes di UAC." -ForegroundColor Green
Write-Host "Sidik kode terpasang: $($hasilImpor -replace '^pakai ', '')"
