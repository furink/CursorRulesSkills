param($cf, $txt)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$d = New-Object System.Windows.Forms.DataObject
$d.SetData('HTML Format', (New-Object System.IO.MemoryStream(,[System.IO.File]::ReadAllBytes($cf))))
$d.SetText([System.IO.File]::ReadAllText($txt, [System.Text.Encoding]::UTF8))
[System.Windows.Forms.Clipboard]::SetDataObject($d, $true)
if ([System.Windows.Forms.Clipboard]::ContainsText('Html')) { 'ok' } else { 'falhou' }
