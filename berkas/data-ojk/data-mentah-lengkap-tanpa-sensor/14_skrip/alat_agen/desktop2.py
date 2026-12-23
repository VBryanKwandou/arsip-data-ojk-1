# Desktop kedua untuk browser agen: "AgenDesktop2", objek desktop Win32 di WinSta0.
# Jendela di desktop ini tidak pernah tampil di layar pengguna dan tidak mengambil fokus dari presentasi.
# Desktop ini tidak pernah dijadikan desktop masukan (tidak ada SwitchDesktop), jadi tidak ada pengguna
# yang dipaksa pindah desktop. Desktop ini juga tidak muncul di Task View.
#
#   import desktop2
#   DI_D2 = desktop2.jalankan_di_desktop2()   # di awal skrip, sebelum Playwright
#   ... launch(headless=not DI_D2) ...         # berjendela hanya di desktop 2; di luar itu selalu headless
#
# jalankan_di_desktop2() menjalankan ulang skrip pemanggil di desktop 2, meneruskan keluarannya, lalu keluar
# dengan kode yang sama. Seluruh pohon prosesnya (python, driver Playwright, Chrome) diikat ke satu job Windows.
# Pohon itu ikut berhenti bila pemanggil berhenti atau melewati AGEN_BATAS_DETIK (default 900).
# Fungsi ini kembali True bila skrip sudah berada di desktop 2. Kembali False bila desktop 2 tidak bisa dibuat;
# dalam hal itu pemanggil wajib headless.
#
# mulai_lepas_di_desktop2(argv) menjalankan program (misalnya Chrome milik satu agen untuk tab.py) di desktop 2
# tanpa job, supaya tetap hidup setelah pemanggil selesai. Nilai kembaliannya PID, atau 0 bila gagal.
import os, sys, re, time, ctypes, subprocess
from ctypes import wintypes as wt

NAMA = 'AgenDesktop2'


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [('cb', wt.DWORD), ('lpReserved', wt.LPWSTR), ('lpDesktop', wt.LPWSTR), ('lpTitle', wt.LPWSTR),
                ('dwX', wt.DWORD), ('dwY', wt.DWORD), ('dwXSize', wt.DWORD), ('dwYSize', wt.DWORD),
                ('dwXCountChars', wt.DWORD), ('dwYCountChars', wt.DWORD), ('dwFillAttribute', wt.DWORD),
                ('dwFlags', wt.DWORD), ('wShowWindow', wt.WORD), ('cbReserved2', wt.WORD),
                ('lpReserved2', ctypes.c_void_p), ('hStdInput', wt.HANDLE), ('hStdOutput', wt.HANDLE), ('hStdError', wt.HANDLE)]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [('hProcess', wt.HANDLE), ('hThread', wt.HANDLE), ('dwProcessId', wt.DWORD), ('dwThreadId', wt.DWORD)]


class _BASIC(ctypes.Structure):
    _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64), ('LimitFlags', wt.DWORD),
                ('MinimumWorkingSetSize', ctypes.c_size_t), ('MaximumWorkingSetSize', ctypes.c_size_t),
                ('ActiveProcessLimit', wt.DWORD), ('Affinity', ctypes.c_size_t), ('PriorityClass', wt.DWORD),
                ('SchedulingClass', wt.DWORD)]


class _EXT(ctypes.Structure):
    _fields_ = [('Basic', _BASIC), ('Io', ctypes.c_uint64 * 6), ('ProcessMemoryLimit', ctypes.c_size_t),
                ('JobMemoryLimit', ctypes.c_size_t), ('PeakProcessMemoryUsed', ctypes.c_size_t),
                ('PeakJobMemoryUsed', ctypes.c_size_t)]


def _api():
    u32 = ctypes.WinDLL('user32', use_last_error=True)
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    u32.CreateDesktopW.restype = wt.HANDLE
    u32.CreateDesktopW.argtypes = [wt.LPCWSTR, wt.LPCWSTR, ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.c_void_p]
    u32.CloseDesktop.argtypes = [wt.HANDLE]
    k32.CreateProcessW.argtypes = [wt.LPCWSTR, wt.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wt.BOOL, wt.DWORD,
                                   ctypes.c_void_p, wt.LPCWSTR, ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION)]
    k32.CreateJobObjectW.restype = wt.HANDLE
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wt.LPCWSTR]
    k32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
    k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    k32.TerminateJobObject.argtypes = [wt.HANDLE, wt.UINT]
    k32.ResumeThread.argtypes = [wt.HANDLE]
    k32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
    k32.WaitForSingleObject.restype = wt.DWORD
    k32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
    k32.CloseHandle.argtypes = [wt.HANDLE]
    return u32, k32


def _buka_desktop(u32):
    # GENERIC_ALL. CreateDesktop membuka desktop yang sudah ada bila namanya sama.
    return u32.CreateDesktopW(NAMA, None, None, 0, 0x10000000, None)


def jalankan_di_desktop2():
    if os.environ.get('AGEN_DESKTOP2') == '1':
        return True
    if os.name != 'nt' or os.environ.get('AGEN_TANPA_DESKTOP2') == '1':
        return False
    mulai_anak = False
    try:
        import msvcrt
        u32, k32 = _api()
        hdesk = _buka_desktop(u32)
        if not hdesk:
            return False
        K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        d = os.path.join(K, 'tugas', 'desktop2_keluaran')
        os.makedirs(d, exist_ok=True)
        jalur = os.path.join(d, '%d_%d.txt' % (os.getpid(), int(time.time() * 1000)))
        f = open(jalur, 'w+b')
        h = msvcrt.get_osfhandle(f.fileno()); os.set_handle_inheritable(h, True)
        nul = open(os.devnull, 'rb')
        hn = msvcrt.get_osfhandle(nul.fileno()); os.set_handle_inheritable(hn, True)
        job = k32.CreateJobObjectW(None, None)
        if job:
            info = _EXT(); info.Basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        si = STARTUPINFOW(); si.cb = ctypes.sizeof(STARTUPINFOW)
        si.lpDesktop = 'WinSta0\\' + NAMA
        si.dwFlags = 0x100 | 0x1  # STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW
        si.wShowWindow = 0        # SW_HIDE (jendela konsol, di desktop 2 pun disembunyikan)
        si.hStdInput = hn; si.hStdOutput = h; si.hStdError = h
        pi = PROCESS_INFORMATION()
        argv = [sys.executable] + (['-I'] if sys.flags.isolated else []) + [os.path.abspath(sys.argv[0])] + sys.argv[1:]
        buf = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
        os.environ['AGEN_DESKTOP2'] = '1'
        # CREATE_NEW_CONSOLE | CREATE_SUSPENDED | BELOW_NORMAL_PRIORITY_CLASS: satu konsol tersembunyi di desktop 2,
        # dan seluruh pohon proses agen berprioritas di bawah normal supaya presentasi pengguna tetap lancar
        ok = k32.CreateProcessW(None, buf, None, None, True, 0x10 | 0x4 | 0x4000, None, os.getcwd(), ctypes.byref(si), ctypes.byref(pi))
        os.environ.pop('AGEN_DESKTOP2', None)
        if not ok:
            if job: k32.CloseHandle(job)
            u32.CloseDesktop(hdesk); f.close(); nul.close()
            try: os.remove(jalur)
            except OSError: pass
            return False
        mulai_anak = True
        if job:
            k32.AssignProcessToJobObject(job, pi.hProcess)
        k32.ResumeThread(pi.hThread)
        batas = max(30, int(os.environ.get('AGEN_BATAS_DETIK', '900') or 900)) * 1000
        r = k32.WaitForSingleObject(pi.hProcess, batas)
        if r != 0:
            if job: k32.TerminateJobObject(job, 124)
            k32.WaitForSingleObject(pi.hProcess, 15000)
        kode = wt.DWORD(1)
        k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(kode))
        k32.CloseHandle(pi.hProcess); k32.CloseHandle(pi.hThread)
        if job: k32.CloseHandle(job)  # menghentikan sisa proses (misalnya Chrome yatim) bila masih ada
        u32.CloseDesktop(hdesk)
        f.seek(0); data = f.read(); f.close(); nul.close()
        try: os.remove(jalur)
        except OSError: pass
        sys.stdout.flush()
        sys.stdout.buffer.write(data)
        if r != 0:
            sys.stdout.buffer.write(('\nBATAS WAKTU %d detik di desktop 2; proses dihentikan.\n' % (batas // 1000)).encode())
        sys.stdout.flush()
        os._exit(kode.value if r == 0 else 124)
    except Exception as e:
        os.environ.pop('AGEN_DESKTOP2', None)
        if mulai_anak:  # anak sudah berjalan; jangan jalankan pekerjaan yang sama dua kali
            print('desktop2: galat setelah proses anak dimulai:', e)
            os._exit(1)
        return False


def mulai_lepas_di_desktop2(argv, cwd=None):
    if os.name != 'nt':
        return 0
    try:
        u32, k32 = _api()
        hdesk = _buka_desktop(u32)
        if not hdesk:
            return 0
        si = STARTUPINFOW(); si.cb = ctypes.sizeof(STARTUPINFOW)
        si.lpDesktop = 'WinSta0\\' + NAMA
        pi = PROCESS_INFORMATION()
        buf = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB (dicoba dulu, lalu tanpa breakaway)
        ok = k32.CreateProcessW(None, buf, None, None, False, 0x8 | 0x200 | 0x4000 | 0x01000000, None, cwd, ctypes.byref(si), ctypes.byref(pi))
        if not ok:
            ok = k32.CreateProcessW(None, buf, None, None, False, 0x8 | 0x200 | 0x4000, None, cwd, ctypes.byref(si), ctypes.byref(pi))
        if not ok:
            u32.CloseDesktop(hdesk)
            return 0
        pid = pi.dwProcessId
        k32.CloseHandle(pi.hProcess); k32.CloseHandle(pi.hThread)
        # Pegangan desktop ditutup setelah program sempat menempel ke desktop (desktop tetap hidup selama dipakai).
        time.sleep(3)
        u32.CloseDesktop(hdesk)
        return pid
    except Exception:
        return 0


def id_agen():
    return re.sub(r'[^A-Za-z0-9_-]', '', os.environ.get('AGEN_ID', ''))[:40]


# Bendera Chrome hemat memori untuk semua Chrome agen.
ARGS_HEMAT = ['--renderer-process-limit=2', '--disable-extensions', '--disable-background-networking',
              '--disable-component-update', '--disable-default-apps', '--disable-sync', '--no-pings',
              '--disable-features=Translate,OptimizationHints,MediaRouter', '--js-flags=--max-old-space-size=512']


def jatah_chrome(K, maks=None, tunggu_detik=900):
    """Ambil satu jatah Chrome global, berbagi antaragen (default 1 sekaligus, AGEN_MAKS_CHROME).
    Nilai kembaliannya berkas terkunci; jatah lepas saat berkas ditutup atau proses selesai. None bila waktu habis."""
    import msvcrt
    maks = maks or int(os.environ.get('AGEN_MAKS_CHROME', '1') or 1)
    d = os.path.join(K, 'tugas', 'jatah_chrome'); os.makedirs(d, exist_ok=True)
    akhir = time.time() + tunggu_detik
    while True:
        for i in range(maks):
            f = open(os.path.join(d, 'jatah_%d.kunci' % i), 'a+b')
            try:
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return f
            except OSError:
                f.close()
        if time.time() > akhir:
            return None
        time.sleep(1.0)
