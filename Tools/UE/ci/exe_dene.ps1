# Yayındaki Windows paketini bir kullanıcının yapacağı gibi çıkarır, CigKofteci.exe ile açar, oyunun kendi testini oynatır.
# Makinede ekran kartı yok: Vulkan'ı işlemciyle çizen Mesa lavapipe kullanılır.
$K = 'D:\kanit'; New-Item -ItemType Directory -Force $K | Out-Null
gh release download gelisim -p 'CigKofteci-Windows.zip' -D D:\indir; Expand-Archive D:\indir\CigKofteci-Windows.zip D:\oyun
gh release download -R pal1000/mesa-dist-win -p 'mesa3d-*-release-msvc.7z' -D D:\mesa; 7z x -y -oD:\mesa (Get-ChildItem D:\mesa\*.7z)[0].FullName | Select-Object -Last 2
$icd = (Get-ChildItem D:\mesa -Recurse -Filter 'lvp_icd.x86_64.json')[0].FullName; $env:VK_DRIVER_FILES = $icd; $env:VK_ICD_FILENAMES = $icd; "lavapipe: $icd"
if (-not (Test-Path C:\Windows\System32\vulkan-1.dll)) { "vulkan-1.dll yok: Vulkan yukleyicisi kuruluyor"; choco install vulkan-runtime -y --no-progress | Select-Object -Last 3 }
Get-ChildItem C:\Windows\System32\vulkan-1.dll, D:\oyun\CigKofteci -ErrorAction SilentlyContinue | Select-Object Name, Length
$S = "$env:LOCALAPPDATA\CigKofteciSimulator\Saved"; New-Item -ItemType Directory -Force $S | Out-Null; Set-Content "$S\KofteSmoke.txt" $env:TEST
$p = Start-Process D:\oyun\CigKofteci\CigKofteci.exe -ArgumentList '-windowed -ResX=960 -ResY=540 -unattended -nosound -AllowCPUDevices -AllowSoftwareRendering' -PassThru
$son = (Get-Date).AddMinutes(75); $n = 0
while (-not $p.HasExited -and (Get-Date) -lt $son) {
  Start-Sleep 60; $n++
  Get-Process CigKofteciSimulator* | ForEach-Object { "{0} dk: bellek {1} MB islemci {2:N0} sn" -f $n, [int]($_.WorkingSet64 / 1MB), $_.CPU }
  if ($n % 5 -eq 1) { Add-Type -AssemblyName System.Windows.Forms, System.Drawing; $b = [System.Windows.Forms.SystemInformation]::VirtualScreen; $m = New-Object System.Drawing.Bitmap $b.Width, $b.Height; [System.Drawing.Graphics]::FromImage($m).CopyFromScreen(0, 0, 0, 0, $m.Size); $m.Save("$K\ekran_$n.png") }
  if (Test-Path "$S\KofteSmoke\sonuc.json") { Start-Sleep 15; break }
}
"cikti: $($p.HasExited) kod: $($p.ExitCode)"; Get-Process CigKofteciSimulator* -ErrorAction SilentlyContinue | Stop-Process -Force
Copy-Item "$S\KofteSmoke\*" $K -Recurse -ErrorAction SilentlyContinue; Copy-Item "$S\Logs\*", "$S\Crashes" $K -Recurse -ErrorAction SilentlyContinue; Get-ChildItem $S -Recurse | Select-Object -First 40 FullName, Length
if (Test-Path "$K\sonuc.json") { Get-Content "$K\sonuc.json" -Encoding UTF8 } else { "sonuc.json yok"; exit 1 }
