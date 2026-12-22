# Menyeragamkan author dan committer semua commit repo tesis menjadi satu identitas,
# lalu mengunggah sisa data mentah bertahap (potongan <= 350 MB per push).
# Token GitHub dibaca dari Windows Credential Manager ke memori proses ini saja:
# tidak ditulis ke disk, tidak masuk config repo, tidak muncul di baris perintah.
param(
  [string]$Repo  = 'C:\Users\arche\Documents\Referensi Usulan TA 2361021',
  [string]$Nama  = 'V Bryan K',
  [string]$Email = 'nayrbryangaming02@gmail.com',
  [string]$Log   = 'E:\Download\draf skripsi fintech ai agentic multiagent 18 nov 2026\13_penelitian_skripsi_des2026\04_data_lengkap\log_50\push_4.txt',
  [string]$RepoGH = 'VBryanKwandou/referensi-usulan-ta-2361021',
  [long]$BatasPotong = 350MB,
  [string]$PesanPerbarui = 'Perbarui paket data: profil gabungan, uji buta tersensor, dan peta penguji'
)
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$OutputEncoding = [Console]::OutputEncoding
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$utf8 = New-Object System.Text.UTF8Encoding $false

function Log([string]$m) {
  $l = '{0}  {1}' -f (Get-Date -Format 'HH:mm:ss'), $m
  Add-Content -LiteralPath $Log -Value $l -Encoding UTF8
  Write-Output $l
}
function G([string]$a) {
  $o = & cmd /c "git $a 2>&1"
  $script:kode = $LASTEXITCODE
  foreach ($x in @($o)) { if ($null -ne $x -and "$x".Trim() -ne '') { Add-Content -LiteralPath $Log -Value ('    ' + $x) -Encoding UTF8 } }
}
function Dorong([string]$sha) {
  for ($c = 1; $c -le 4; $c++) {
    $t0 = Get-Date
    G 'push origin main'
    if ($script:kode -eq 0) { Log ('PUSH_SELESAI {0} ({1:N0} detik)' -f $sha, ((Get-Date) - $t0).TotalSeconds); return }
    Log "push gagal kode $($script:kode), percobaan $c"
    Start-Sleep -Seconds 15
  }
  Log 'BERHENTI: push gagal 4 kali'
  exit 7
}
function Kirim([string]$folder, [string]$pesan) {
  $raw = (& git -c core.quotepath=off ls-files -z --others --exclude-standard -- $folder) -join ''
  $daftar = @($raw -split [char]0 | Where-Object { $_ })
  if ($daftar.Count -eq 0) { Log "kosong, dilewati: $folder"; return }
  $potong = New-Object System.Collections.Generic.List[object]
  $kini = New-Object System.Collections.Generic.List[string]; $uk = 0L
  foreach ($p in $daftar) {
    $len = (Get-Item -LiteralPath (Join-Path $Repo $p) -Force).Length
    if ($kini.Count -gt 0 -and ($uk + $len) -gt $BatasPotong) { $potong.Add(@{ b = $kini.ToArray(); u = $uk }); $kini = New-Object System.Collections.Generic.List[string]; $uk = 0L }
    $kini.Add($p); $uk += $len
  }
  if ($kini.Count -gt 0) { $potong.Add(@{ b = $kini.ToArray(); u = $uk }) }
  $n = $potong.Count; $i = 0
  foreach ($bag in $potong) {
    $i++
    [IO.File]::WriteAllText((Join-Path $Repo '.git\daftar_tambah.txt'), (($bag.b -join [char]0) + [char]0), $utf8)
    $kunci = Join-Path $Repo '.git\index.lock'
    for ($w = 0; $w -lt 60 -and (Test-Path -LiteralPath $kunci); $w++) { Start-Sleep -Seconds 1 }
    & git --literal-pathspecs add --pathspec-from-file=.git/daftar_tambah.txt --pathspec-file-nul
    if ($LASTEXITCODE -ne 0) { Log "BERHENTI: git add gagal di $folder bagian $i"; exit 6 }
    $m = if ($n -gt 1) { "$pesan (bagian $i dari $n)" } else { $pesan }
    [IO.File]::WriteAllText((Join-Path $Repo '.git\pesan_commit.txt'), $m, $utf8)
    & git commit -q -F .git/pesan_commit.txt
    if ($LASTEXITCODE -ne 0) { Log "BERHENTI: commit gagal di $folder bagian $i"; exit 6 }
    $sha = (& git rev-parse --short HEAD).Trim()
    Log ('commit {0}  {1}  ({2} berkas, {3:N1} MB)' -f $sha, $m, $bag.b.Count, ($bag.u / 1MB))
    Dorong $sha
  }
}

Set-Location -LiteralPath $Repo
Log "mulai; repo $Repo"

# 1. Token dari Credential Manager (hanya di memori)
Add-Type -Namespace Kred -Name Api -MemberDefinition @'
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
if (-not [Kred.Api]::CredRead('gh:github.com:VBryanKwandou', 1, 0, [ref]$p)) { Log 'BERHENTI: kredensial gh VBryanKwandou tidak ada di Credential Manager'; exit 1 }
$c = [Runtime.InteropServices.Marshal]::PtrToStructure($p, [type]'Kred.Api+CREDENTIAL')
$b = New-Object byte[] $c.CredentialBlobSize
[Runtime.InteropServices.Marshal]::Copy($c.CredentialBlob, $b, 0, $c.CredentialBlobSize)
[Kred.Api]::CredFree($p)
$tok = [Text.Encoding]::UTF8.GetString($b)
if ($tok.Contains([string][char]0)) { $tok = [Text.Encoding]::Unicode.GetString($b) }
$tok = $tok.Trim()
if ($tok.StartsWith('go-keyring-base64:')) { $tok = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($tok.Substring(18))).Trim() }
$H = @{ Authorization = "token $tok"; 'User-Agent' = 'git-skrip-lokal'; Accept = 'application/vnd.github+json' }
try { $u = Invoke-RestMethod -Uri 'https://api.github.com/user' -Headers $H -TimeoutSec 60 } catch { Log ('BERHENTI: token ditolak GitHub: ' + $_.Exception.Message); exit 1 }
Log "login GitHub: $($u.login)"
$basic = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("x-access-token:$tok"))
$env:GIT_CONFIG_COUNT = '2'
$env:GIT_CONFIG_KEY_0 = 'http.https://github.com/.extraheader'
$env:GIT_CONFIG_VALUE_0 = "AUTHORIZATION: basic $basic"
$env:GIT_CONFIG_KEY_1 = 'credential.interactive'
$env:GIT_CONFIG_VALUE_1 = 'false'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'never'
$env:FILTER_BRANCH_SQUELCH_WARNING = '1'

# 2. Identitas untuk commit berikutnya
& git config user.name $Nama
& git config user.email $Email

# 3. Keadaan main di GitHub
$lsr = @(& cmd /c "git ls-remote origin 2>&1")
foreach ($x in $lsr) { Add-Content -LiteralPath $Log -Value ('    ls-remote: ' + $x) -Encoding UTF8 }
$baris = @($lsr | Where-Object { $_ -match '^[0-9a-f]{40}\s+refs/heads/main$' })
if ($baris.Count -ne 1) { Log 'BERHENTI: main di GitHub tidak terbaca'; exit 2 }
$remSha = ($baris[0] -split '\s+')[0]
$headLama = (& git rev-parse main).Trim()
Log "main GitHub $remSha ; main lokal $headLama"
try {
  $cmLama = Invoke-RestMethod -Uri "https://api.github.com/repos/$RepoGH/commits?sha=main&per_page=100" -Headers $H -TimeoutSec 60
  $idLama = @($cmLama) | ForEach-Object { '{0} <{1}> | {2} <{3}>' -f $_.commit.author.name, $_.commit.author.email, $_.commit.committer.name, $_.commit.committer.email } | Sort-Object -Unique
  Log ("identitas di GitHub sebelum ditimpa ($(@($cmLama).Count) commit): " + ($idLama -join ' ;; '))
} catch { Log ('daftar commit GitHub tidak terbaca: ' + $_.Exception.Message) }
& git cat-file -e "$remSha^{commit}" 2>$null
if ($LASTEXITCODE -ne 0) {
  # Commit GitHub tidak ada di laptop (riwayat lokal sudah ditulis ulang). Timpa hanya kalau isinya identik.
  try { $rc = Invoke-RestMethod -Uri "https://api.github.com/repos/$RepoGH/git/commits/$remSha" -Headers $H -TimeoutSec 60 } catch { Log ('BERHENTI: commit GitHub tidak terbaca: ' + $_.Exception.Message); exit 2 }
  $pohonLokal = (& git rev-parse 'main^{tree}').Trim()
  Log "commit GitHub $remSha pohon $($rc.tree.sha) ; pohon main lokal $pohonLokal"
  if ($rc.tree.sha -ne $pohonLokal) { Log 'BERHENTI: isi main GitHub berbeda dengan main lokal; tidak ditimpa'; exit 2 }
  Log 'isi main GitHub identik byte demi byte dengan main lokal (hash pohon sama); yang berbeda hanya identitas commit'
} else {
  & git merge-base --is-ancestor $remSha $headLama
  if ($LASTEXITCODE -ne 0) { Log 'BERHENTI: main GitHub bukan leluhur main lokal; tidak ditimpa'; exit 2 }
}

# 4. Tulis ulang identitas semua commit (isi berkas tidak berubah)
$pohonLama = (& git rev-parse 'main^{tree}').Trim()
$idt0 = @(& git log main --format='%an <%ae> | %cn <%ce>' | Sort-Object -Unique)
if ($idt0.Count -eq 1 -and $idt0[0] -eq "$Nama <$Email> | $Nama <$Email>") {
  Log 'identitas semua commit lokal sudah satu; tulis ulang dilewati'
} else {
  $filt = "export GIT_AUTHOR_NAME='$Nama' GIT_AUTHOR_EMAIL='$Email' GIT_COMMITTER_NAME='$Nama' GIT_COMMITTER_EMAIL='$Email'"
  $o = & git filter-branch -f --env-filter $filt -- main 2>&1
  $kodeFB = $LASTEXITCODE
  foreach ($x in @($o)) { Add-Content -LiteralPath $Log -Value ('    ' + $x) -Encoding UTF8 }
  if ($kodeFB -ne 0) { Log "BERHENTI: filter-branch gagal ($kodeFB)"; exit 3 }
}
$headBaru = (& git rev-parse main).Trim()
if ((& git rev-parse 'main^{tree}').Trim() -ne $pohonLama) { Log 'BERHENTI: isi pohon berubah'; exit 4 }
$idt = @(& git log main --format='%an <%ae> | %cn <%ce>' | Sort-Object -Unique)
Log ('identitas setelah tulis ulang: ' + ($idt -join ' ;; '))
if ($idt.Count -ne 1) { Log 'BERHENTI: masih lebih dari satu identitas'; exit 4 }
Log "main lokal $headLama -> $headBaru (pohon sama)"
G "push --force-with-lease=main:$remSha origin main"
if ($script:kode -ne 0) { Log "BERHENTI: push riwayat baru gagal ($script:kode)"; exit 5 }
Log "PUSH_RIWAYAT_SATU_AUTHOR_SELESAI $headBaru"

# 5. Salinan arsip situs yang memuat string token pihak ketiga tetap lokal saja
$gi = Join-Path $Repo '.gitignore'
$isi = [IO.File]::ReadAllText($gi)
$pola = 'pt_inclusive_finance_group.html'
if (-not (($isi -split "`r?`n") -contains $pola)) {
  if ($isi.Length -gt 0 -and -not $isi.EndsWith("`n")) { $isi += "`n" }
  $isi += "# semua salinan arsip situs ini memuat string token pihak ketiga; disimpan lokal saja`n$pola`n"
  [IO.File]::WriteAllText($gi, $isi, $utf8)
  & git add .gitignore
  [IO.File]::WriteAllText((Join-Path $Repo '.git\pesan_commit.txt'), 'Abaikan semua salinan arsip situs pt_inclusive_finance_group.html (memuat string token pihak ketiga)', $utf8)
  & git commit -q -F .git/pesan_commit.txt
  Dorong ((& git rev-parse --short HEAD).Trim())
}

# 6. Sisa data mentah, bertahap
$dasar = 'data-ojk/data-mentah-lengkap-tanpa-sensor'
Kirim "$dasar/07_ojk_go_id" 'Data mentah tanpa sensor: salinan halaman dan PDF ojk.go.id'
Kirim "$dasar/10_arsip_situs_wayback" 'Data mentah tanpa sensor: arsip situs Wayback'
Kirim "$dasar/05_bukti_pdf" 'Data mentah tanpa sensor: PDF bukti per berkas sumber (lanjutan)'
Kirim "$dasar/09_tangkapan_situs_resmi" 'Data mentah tanpa sensor: tangkapan situs resmi'
Kirim "$dasar/06_dokumen_resmi_pdf" 'Data mentah tanpa sensor: dokumen resmi PDF'
Kirim "$dasar/08_pse_komdigi" 'Data mentah tanpa sensor: bukti pendaftaran PSE Komdigi'
Kirim 'data-ojk' 'Data mentah tanpa sensor: berkas lain'

# 6b. Berkas terlacak yang berubah atau dihapus (paket disusun ulang)
$kunci = Join-Path $Repo '.git\index.lock'
for ($w = 0; $w -lt 60 -and (Test-Path -LiteralPath $kunci); $w++) { Start-Sleep -Seconds 1 }
& git add -A -- data-ojk
$berubah = @(& git diff --cached --name-only)
if ($berubah.Count -gt 0) {
  [IO.File]::WriteAllText((Join-Path $Repo '.git\pesan_commit.txt'), $PesanPerbarui, $utf8)
  & git commit -q -F .git/pesan_commit.txt
  if ($LASTEXITCODE -ne 0) { Log 'BERHENTI: commit perubahan gagal'; exit 6 }
  $sha = (& git rev-parse --short HEAD).Trim()
  Log "commit $sha  $PesanPerbarui  ($($berubah.Count) berkas berubah atau terhapus)"
  Dorong $sha
} else { Log 'tidak ada berkas terlacak yang berubah' }

# 7. Pemeriksaan akhir
$idt = @(& git log main --format='%an <%ae> | %cn <%ce>' | Sort-Object -Unique)
Log ('identitas semua commit main: ' + ($idt -join ' ;; ') + " ; jumlah commit $((& git rev-list --count main).Trim())")
$sisa = @(& git -c core.quotepath=off ls-files --others --exclude-standard -- data-ojk).Count
Log "berkas data-ojk yang belum masuk git: $sisa"
Log "berkas terlacak di repo: $(@(& git ls-files).Count)"
$lsr = @(& cmd /c "git ls-remote origin refs/heads/main 2>&1")
Log ("main lokal $((& git rev-parse main).Trim()) ; GitHub " + ($lsr -join ' '))
try {
  $ri = Invoke-RestMethod -Uri "https://api.github.com/repos/$RepoGH" -Headers $H -TimeoutSec 60
  Log "repo: private=$($ri.private) ukuran_KB=$($ri.size) default=$($ri.default_branch)"
  $br = Invoke-RestMethod -Uri "https://api.github.com/repos/$RepoGH/branches" -Headers $H -TimeoutSec 60
  Log ('cabang di GitHub: ' + ((@($br) | ForEach-Object { $_.name }) -join ', '))
  $cm = Invoke-RestMethod -Uri "https://api.github.com/repos/$RepoGH/commits?per_page=100" -Headers $H -TimeoutSec 60
  $ids = @($cm) | ForEach-Object { '{0} <{1}> | {2} <{3}> | akun={4}' -f $_.commit.author.name, $_.commit.author.email, $_.commit.committer.name, $_.commit.committer.email, $(if ($_.author) { $_.author.login } else { '-' }) } | Sort-Object -Unique
  Log ("commit di GitHub: $(@($cm).Count) ; identitas: " + ($ids -join ' ;; '))
} catch { Log ('cek API gagal: ' + $_.Exception.Message) }
Remove-Item -LiteralPath (Join-Path $Repo '.git\daftar_tambah.txt'), (Join-Path $Repo '.git\pesan_commit.txt') -ErrorAction SilentlyContinue
Log 'SELESAI_SEMUA'
