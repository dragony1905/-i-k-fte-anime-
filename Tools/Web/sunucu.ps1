# Çiğ Köfteci Simulator'ü bu bilgisayarda, tarayıcıda açar. Windows'ta ek program istemez (BASLAT.bat çağırır).
# Oyunun iş parçacıkları için gereken başlıkları ve parçalı indirmeyi sağlar; yalnızca bu bilgisayardan erişilir.
$ErrorActionPreference = 'Stop'
$kok = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'Wasm'))
$tur = @{ '.wasm' = 'application/wasm'; '.js' = 'text/javascript'; '.json' = 'application/json'; '.html' = 'text/html; charset=utf-8'; '.png' = 'image/png' }
$kapi = 8080
while ($true) {
    $d = [System.Net.HttpListener]::new()
    try { $d.Prefixes.Add("http://localhost:$kapi/"); $d.Start(); break } catch { $kapi++; if ($kapi -gt 8100) { throw } }
}
Write-Host "Cig Kofteci Simulator: http://localhost:$kapi/   (kapatmak icin bu pencereyi kapat)"
if (-not $env:KOFTE_ACMA) { Start-Process "http://localhost:$kapi/" }
$tampon = [byte[]]::new(1MB)
while ($d.IsListening) {
    $c = $d.GetContext(); $i = $c.Request; $o = $c.Response
    try {
        foreach ($b in @(@('Cross-Origin-Opener-Policy', 'same-origin'), @('Cross-Origin-Embedder-Policy', 'require-corp'), @('Cross-Origin-Resource-Policy', 'cross-origin'), @('Cache-Control', 'no-cache'), @('Accept-Ranges', 'bytes'))) { $o.AddHeader($b[0], $b[1]) }
        $yol = [Uri]::UnescapeDataString($i.Url.AbsolutePath).TrimStart('/'); if (-not $yol) { $yol = 'index.html' }
        $dosya = [IO.Path]::GetFullPath((Join-Path $kok $yol))
        if (-not $dosya.StartsWith($kok) -or -not [IO.File]::Exists($dosya)) { $o.StatusCode = 404; $o.Close(); continue }
        $n = [IO.FileInfo]::new($dosya).Length; $bas = [long]0; $son = [long]($n - 1)
        if ($i.Headers['Range'] -match '^bytes=(\d*)-(\d*)$') {
            if ($Matches[1]) { $bas = [long]$Matches[1]; if ($Matches[2]) { $son = [Math]::Min([long]$Matches[2], $n - 1) } } else { $bas = [Math]::Max(0, $n - [long]$Matches[2]) }
            if ($bas -gt $son) { $o.StatusCode = 416; $o.AddHeader('Content-Range', "bytes */$n"); $o.Close(); continue }
            $o.StatusCode = 206; $o.AddHeader('Content-Range', "bytes $bas-$son/$n")
        }
        $t = $tur[[IO.Path]::GetExtension($dosya).ToLower()]; $o.ContentType = $(if ($t) { $t } else { 'application/octet-stream' })
        $o.ContentLength64 = $son - $bas + 1
        if ($i.HttpMethod -ne 'HEAD') {
            $f = [IO.File]::OpenRead($dosya)
            try {
                [void]$f.Seek($bas, 'Begin'); $kalan = $son - $bas + 1
                while ($kalan -gt 0) { $p = $f.Read($tampon, 0, [int][Math]::Min($tampon.Length, $kalan)); if ($p -le 0) { break }; $o.OutputStream.Write($tampon, 0, $p); $kalan -= $p }
            } finally { $f.Dispose() }
        }
        $o.Close()
    } catch { try { $o.Abort() } catch { } }
}
