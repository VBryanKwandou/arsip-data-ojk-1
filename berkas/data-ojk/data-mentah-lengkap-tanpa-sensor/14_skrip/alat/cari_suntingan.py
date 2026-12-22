# Cetak semua Write/Edit/Bash-heredoc di transkrip yang menyentuh berkas tertentu, berurutan.
import sys, json, os
sys.stdout.reconfigure(encoding='utf-8')
jl, nama, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True); n = 0
for ln, line in enumerate(open(jl, encoding='utf-8')):
    try: o = json.loads(line)
    except Exception: continue
    m = o.get('message') or {}
    if m.get('role') != 'assistant': continue
    for c in m.get('content') or []:
        if not isinstance(c, dict) or c.get('type') != 'tool_use': continue
        inp = c.get('input') or {}
        s = json.dumps(inp, ensure_ascii=False)
        if nama not in s: continue
        n += 1
        fn = os.path.join(out, f'{n:03d}_{c.get("name")}_{ln}.json')
        json.dump(inp, open(fn, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(n, c.get('name'), ln, o.get('timestamp', ''), len(s))
