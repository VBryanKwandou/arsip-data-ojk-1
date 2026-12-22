# Penjaga layar presentasi. Setiap 0,4 detik memeriksa jendela yang tampil di desktop pengguna.
# Bila ada jendela Chrome/Edge OTOMATIS milik pekerjaan data ini, jendela itu langsung disembunyikan tanpa
# mengambil fokus. Ciri jendela otomatis milik pekerjaan ini: profil Chrome Playwright atau profil di folder
# 04_data_lengkap, dan rantai proses induknya berasal dari skrip di folder ini (alat_agen, skrip_agen).
# Seharusnya tidak pernah terjadi, karena semua Chrome agen berjalan di desktop tersembunyi AgenDesktop2.
# Chrome pribadi pengguna, browser Antigravity, dan aplikasi lain tidak disentuh.
# Pakai: python -I jaga_layar.py [menit=240]
import sys, os, time, ctypes
from ctypes import wintypes as wt
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(K, 'tugas', 'jaga_layar_log.txt')
u32 = ctypes.WinDLL('user32', use_last_error=True); k32 = ctypes.WinDLL('kernel32', use_last_error=True)
nt = ctypes.WinDLL('ntdll')
CB = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
u32.EnumWindows.argtypes = [CB, wt.LPARAM]; u32.IsWindowVisible.argtypes = [wt.HWND]
u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]; u32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
k32.OpenProcess.restype = wt.HANDLE; k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
nt.NtQueryInformationProcess.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.ULONG, ctypes.POINTER(wt.ULONG)]


class PE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD), ('th32ParentProcessID', wt.DWORD),
                ('pcPriClassBase', ctypes.c_long), ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_wchar * 260)]


def induk_semua():
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    e = PE32(); e.dwSize = ctypes.sizeof(PE32); peta = {}
    if k32.Process32FirstW(snap, ctypes.byref(e)):
        while True:
            peta[e.th32ProcessID] = (e.th32ParentProcessID, e.szExeFile.lower())
            if not k32.Process32NextW(snap, ctypes.byref(e)): break
    k32.CloseHandle(snap)
    return peta


def baris_perintah(pid):
    h = k32.OpenProcess(0x1000, False, pid)
    if not h: return ''
    buf = ctypes.create_string_buffer(65536); n = wt.ULONG()
    st = nt.NtQueryInformationProcess(h, 60, buf, 65536, ctypes.byref(n))
    k32.CloseHandle(h)
    if st != 0: return ''
    panjang = ctypes.c_ushort.from_buffer(buf, 0).value
    alamat = ctypes.c_void_p.from_buffer(buf, 8).value
    return ctypes.wstring_at(alamat, panjang // 2) if alamat else ''


CIRI_PROFIL = ('playwright_chromiumdev_profile', '04_data_lengkap', 'profil_browser')
CIRI_SKRIP = ('04_data_lengkap', 'alat_agen', 'skrip_agen', 'profil_browser')
cache = {}


def otomatis_kita(pid, peta):
    # Hanya nilai --user-data-dir yang diperiksa. Chrome pribadi pengguna (profil bawaan, tanpa --user-data-dir)
    # tidak pernah cocok, termasuk bila pengguna membuka PDF dari folder data ini.
    if pid in cache: return cache[pid]
    import re
    cl = baris_perintah(pid).lower(); hasil = False
    m = re.search(r'--user-data-dir=("([^"]+)"|(\S+))', cl)
    ud = (m.group(2) or m.group(3)) if m else ''
    if ud and 'antigravity' not in ud and any(c in ud for c in CIRI_PROFIL):
        if '04_data_lengkap' in ud or 'profil_browser' in ud:
            hasil = True
        else:  # profil sementara Playwright: pastikan asalnya skrip di folder ini
            p, langkah = pid, 0
            while p in peta and langkah < 6:
                p = peta[p][0]; langkah += 1
                if any(c in baris_perintah(p).lower() for c in CIRI_SKRIP):
                    hasil = True; break
    cache[pid] = hasil
    return hasil


def catat(s):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + s + '\n')


akhir = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 240)
catat('penjaga layar mulai')
disembunyikan = 0
while time.time() < akhir:
    calon = []
    def cb(h, l):
        if u32.IsWindowVisible(h):
            pid = wt.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid)); calon.append((h, pid.value))
        return True
    u32.EnumWindows(CB(cb), 0)
    peta = None
    for h, pid in calon:
        if pid in cache and not cache[pid]: continue
        if peta is None: peta = induk_semua()
        if pid not in peta or peta[pid][1] not in ('chrome.exe', 'msedge.exe', 'chromium.exe', 'headless_shell.exe'):
            cache.setdefault(pid, False); continue
        if otomatis_kita(pid, peta):
            u32.ShowWindow(h, 0)  # SW_HIDE: disembunyikan, tidak mengaktifkan jendela lain secara paksa
            t = ctypes.create_unicode_buffer(120); u32.GetWindowTextW(h, t, 120)
            disembunyikan += 1; catat('DISEMBUNYIKAN pid %d jendela "%s"' % (pid, t.value))
            print('DISEMBUNYIKAN pid %d "%s"' % (pid, t.value), flush=True)
    if len(cache) > 5000: cache.clear()
    time.sleep(0.4)
catat('penjaga layar selesai; jendela disembunyikan: %d' % disembunyikan)
