# Yayındaki Windows paketini bir kullanıcının yapacağı gibi çıkarır, CigKofteci.exe ile açar, oyunun kendi testini oynatır.
# Makinede ekran kartı yok: Vulkan'ı işlemciyle çizen Mesa lavapipe kullanılır. (pwsh ile çalışır)
# Not: Shipping oyun günlük (log) yazmaz. Kanıt: ekran görüntüleri, sonuc.json ve Windows'un olay günlüğü.
$ErrorActionPreference = 'Continue'; $ProgressPreference = 'SilentlyContinue'
$K = 'D:\kanit'; New-Item -ItemType Directory -Force $K, D:\indir, D:\mesa, D:\vk | Out-Null
gh release download gelisim -p 'CigKofteci-Windows.zip' -D D:\indir --clobber
if (-not (Test-Path D:\indir\CigKofteci-Windows.zip)) { "paket indirilemedi"; exit 1 }
Expand-Archive D:\indir\CigKofteci-Windows.zip D:\oyun -Force
$E = 'D:\oyun\CigKofteci\CigKofteci.exe'; if (-not (Test-Path $E)) { "CigKofteci.exe pakette yok"; exit 1 }

$surum = @(); if ($env:MESA) { $surum = @(gh release list -R pal1000/mesa-dist-win -L 60 --json tagName --jq '.[].tagName' | Where-Object { $_.StartsWith($env:MESA) } | Select-Object -First 1); "Mesa: $surum" }
gh release download @surum -R pal1000/mesa-dist-win -p 'mesa3d-*-release-msvc.7z' -D D:\mesa --clobber
$arsiv = Get-ChildItem 'D:\mesa\*.7z' | Select-Object -First 1; if (-not $arsiv) { "Mesa indirilemedi"; exit 1 }
7z x -y '-oD:\mesa' $arsiv.FullName | Select-Object -Last 2
$icd = Get-ChildItem D:\mesa -Recurse -Filter 'lvp_icd.x86_64.json' | Select-Object -First 1 -ExpandProperty FullName
if (-not $icd) { "lvp_icd.x86_64.json yok"; Get-ChildItem D:\mesa -Recurse | Select-Object -First 40 FullName; exit 1 }
# GitHub makinesinde her şey yönetici olarak çalışır; Vulkan yükleyicisi yönetici süreçlerde VK_DRIVER_FILES değişkenini yok sayar.
# Sürücü bu yüzden kayıt defterine yazılır (makine tek kullanımlık).
$anahtar = 'HKLM:\SOFTWARE\Khronos\Vulkan\Drivers'; New-Item -Path $anahtar -Force | Out-Null
New-ItemProperty -Path $anahtar -Name $icd -Value 0 -PropertyType DWord -Force | Out-Null; $env:VK_DRIVER_FILES = $icd; "lavapipe: $icd"

$vk = 'C:\Windows\System32\vulkan-1.dll'
if (-not (Test-Path $vk)) {
  "vulkan-1.dll yok: LunarG'nin Vulkan yukleyicisi kuruluyor"
  curl.exe -sSL --fail --retry 4 -o D:\vk\vk.zip https://sdk.lunarg.com/sdk/download/latest/windows/vulkan-runtime-components.zip
  if (Test-Path D:\vk\vk.zip) { Expand-Archive D:\vk\vk.zip D:\vk -Force }
  $dll = Get-ChildItem D:\vk -Recurse -Filter vulkan-1.dll | Where-Object { $_.FullName -match '\\x64\\' } | Select-Object -First 1
  if ($dll) { Copy-Item $dll.FullName $vk } else { "dogrudan indirilemedi, choco deneniyor"; choco install vulkan-sdk -y --no-progress | Select-Object -Last 3 }
}
if (-not (Test-Path $vk)) { "vulkan-1.dll kurulamadi"; exit 1 }
Get-ChildItem $vk, D:\oyun\CigKofteci | Select-Object Name, Length | Format-Table

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Cek($ad) {
  try {
    $b = [System.Windows.Forms.SystemInformation]::VirtualScreen; $m = [System.Drawing.Bitmap]::new($b.Width, $b.Height); $g = [System.Drawing.Graphics]::FromImage($m)
    $g.CopyFromScreen($b.X, $b.Y, 0, 0, $m.Size); $m.Save("$K\$ad.png"); $g.Dispose(); $m.Dispose()
  } catch { "ekran goruntusu alinamadi: $_" }
}
function Oyunlar { Get-Process CigKofteci* -ErrorAction SilentlyContinue }
function Olaylar { # çökme ve eksik DLL ayrıntısı
  Get-WinEvent -FilterHashtable @{ LogName = 'Application'; StartTime = $basla; ProviderName = 'Application Error', 'SideBySide', 'Windows Error Reporting' } -MaxEvents 6 -ErrorAction SilentlyContinue | ForEach-Object { $_.TimeCreated; $_.Message }
}

$S = "$env:LOCALAPPDATA\CigKofteciSimulator\Saved"; New-Item -ItemType Directory -Force $S | Out-Null
Set-Content "$S\KofteSmoke.txt" "$env:TEST" -Encoding ascii
if ($env:AYAR) { # denenecek motor ayarları: "r.X=0;r.Y=1"
  New-Item -ItemType Directory -Force "$S\Config\Windows" | Out-Null
  Set-Content "$S\Config\Windows\Engine.ini" (@('[SystemSettings]') + $env:AYAR.Split(';')) -Encoding ascii; Get-Content "$S\Config\Windows\Engine.ini"
}
$secenek = '-windowed -ResX=960 -ResY=540 -nosound -AllowCPUDevices -AllowSoftwareRendering'
$basla = Get-Date; $p = Start-Process $E -ArgumentList "$secenek -unattended" -PassThru; $null = $p.Handle
$son = $basla.AddMinutes(80); $n = 0; $sonuc = "$S\KofteSmoke\sonuc.json"; $cpu = 0; $bos = 0
while (-not $p.HasExited -and (Get-Date) -lt $son) {
  Start-Sleep 30; $n++
  $o = Get-Process CigKofteciSimulator* -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($o) {
    if ($n % 4 -eq 1) { "{0:N1} dk: bellek {1} MB, islemci {2:N0} sn, pencere '{3}'" -f ($n / 2), [int]($o.WorkingSet64 / 1MB), $o.CPU, $o.MainWindowTitle }
    if ($o.CPU - $cpu -lt 0.3) { $bos++ } else { $bos = 0 }; $cpu = $o.CPU
  } else { $bos++ }   # başlatıcı açık ama oyun süreci yok
  if ($n -in 1, 2, 4 -or $n % 10 -eq 0) { Cek ("ekran_{0:D3}" -f $n) }
  if (Test-Path $sonuc) { Start-Sleep 15; break }
  if ($bos -ge 20) { "oyun 10 dakikadir hic islemci kullanmiyor: hata penceresinde ya da takili"; break }
}
"bitti: {0:N1} dk, kapandi: {1}, cikis kodu: {2}" -f ((Get-Date) - $basla).TotalMinutes, $p.HasExited, $(if ($p.HasExited) { $p.ExitCode } else { '-' })
Cek 'ekran_son'; Olaylar

if (-not (Test-Path $sonuc)) {
  # Hata iletisi -unattended iken gösterilmez: bir kez de kullanıcıdaki gibi açılıp ileti penceresi görüntülenir
  Oyunlar | Stop-Process -Force; Start-Sleep 5; "hata penceresini gormek icin yeniden aciliyor"
  Start-Process $E -ArgumentList $secenek | Out-Null
  foreach ($i in 1..4) { Start-Sleep 30; Cek "hata_$i"; Oyunlar | ForEach-Object { "$($_.ProcessName): '$($_.MainWindowTitle)'" } }
  Olaylar
}
Oyunlar | Stop-Process -Force; Start-Sleep 3
Copy-Item "$S\KofteSmoke\*" $K -Recurse -Force -ErrorAction SilentlyContinue
foreach ($d in 'Logs', 'Crashes') { if (Test-Path "$S\$d") { Copy-Item "$S\$d" $K -Recurse -Force -ErrorAction SilentlyContinue } }
Get-ChildItem $K -Recurse -File | Where-Object Length -gt 40MB | Remove-Item -Force   # bellek dökümü dala konmaz
Get-ChildItem $S -Recurse | Select-Object -First 40 FullName, Length | Format-Table -AutoSize | Out-String -Width 220
if (Test-Path "$K\sonuc.json") {
  Get-Content "$K\sonuc.json" -Encoding utf8
  # Oyunun kendi testi renkleri görmez: sahnenin gerçekten renkli çizildiği görüntülerden denetlenir
  $env:PYTHONUTF8 = '1'; pip install -q numpy pillow; python Tools/Kontrol/renk_denetle.py $K ekran hata; $renk = $LASTEXITCODE
  if ((Get-Content "$K\sonuc.json" -Raw) -notmatch '"kalan":\s*0\b') { "oyunun testinde kalan denetim var"; exit 1 }
  exit $renk
}
"sonuc.json yok"; exit 1
