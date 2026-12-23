# Memanggil GitHub REST API dengan token dari Windows Credential Manager.
# Token hanya di memori proses ini: tidak dicetak, tidak ditulis ke disk.
# Pemakaian: gh_api.ps1 -Metode GET -Jalur /user [-BadanBerkas body.json] [-Pilih 'login,plan.name']
param(
  [string]$Metode = 'GET',
  [Parameter(Mandatory = $true)][string]$Jalur,
  [string]$BadanBerkas = '',
  [string]$Pilih = ''
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -Namespace Kred2 -Name Api -MemberDefinition @'
[DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
public static extern bool CredRead(string target, int type, int flags, out IntPtr cred);
[DllImport("advapi32.dll")]
public static extern void CredFree(IntPtr cred);
[StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
public struct CREDENTIAL {
  public int Flags; public int Type; public string TargetName; public string Comment;
  public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
  public int CredentialBlobSize; public IntPtr CredentialBlob; public int Persist;
  public int AttributeCount; public IntPtr Attributes; public string TargetAlias; public string UserName;
}
'@
$p = [IntPtr]::Zero
if (-not [Kred2.Api]::CredRead('gh:github.com:VBryanKwandou', 1, 0, [ref]$p)) { Write-Output 'GAGAL: kredensial tidak ada'; exit 1 }
$c = [Runtime.InteropServices.Marshal]::PtrToStructure($p, [type]'Kred2.Api+CREDENTIAL')
$b = New-Object byte[] $c.CredentialBlobSize
[Runtime.InteropServices.Marshal]::Copy($c.CredentialBlob, $b, 0, $c.CredentialBlobSize)
[Kred2.Api]::CredFree($p)
$tok = [Text.Encoding]::UTF8.GetString($b)
if ($tok.Contains([string][char]0)) { $tok = [Text.Encoding]::Unicode.GetString($b) }
$tok = $tok.Trim()
if ($tok.StartsWith('go-keyring-base64:')) { $tok = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($tok.Substring(18))).Trim() }
$H = @{ Authorization = "token $tok"; 'User-Agent' = 'skrip-lokal'; Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28' }
$arg = @{ Uri = ('https://api.github.com' + $Jalur); Headers = $H; Method = $Metode; TimeoutSec = 90 }
if ($BadanBerkas -ne '') { $arg.Body = [IO.File]::ReadAllBytes($BadanBerkas); $arg.ContentType = 'application/json; charset=utf-8' }
try {
  $r = Invoke-WebRequest @arg -UseBasicParsing
  $kode = [int]$r.StatusCode
  $teks = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
} catch {
  $resp = $_.Exception.Response
  if ($null -eq $resp) { Write-Output ('GAGAL: ' + $_.Exception.Message); exit 2 }
  $kode = [int]$resp.StatusCode
  $sr = New-Object IO.StreamReader($resp.GetResponseStream())
  $teks = $sr.ReadToEnd()
}
Write-Output "HTTP $kode"
if ($Pilih -ne '' -and $teks.Trim().StartsWith('{')) {
  $o = $teks | ConvertFrom-Json
  foreach ($k in $Pilih.Split(',')) {
    $v = $o
    foreach ($bag in $k.Split('.')) { if ($null -ne $v) { $v = $v.$bag } }
    Write-Output ("{0} = {1}" -f $k, $v)
  }
} else {
  Write-Output $teks
}
