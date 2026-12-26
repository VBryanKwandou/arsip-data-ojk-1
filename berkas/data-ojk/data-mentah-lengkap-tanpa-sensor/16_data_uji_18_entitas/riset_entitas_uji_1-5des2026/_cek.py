import sys,glob,re
q=sys.argv[1]
n=lambda s:re.sub(r'\s+',' ',s).lower()
for f in glob.glob('*.txt'):
    t=n(open(f,encoding='utf8',errors='ignore').read())
    if n(q) in t: print('ADA',f)
