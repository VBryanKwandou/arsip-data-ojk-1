import re,html
def teks(b):
    s=b.decode('utf-8','ignore')
    s=re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>',' ',s)
    s=re.sub(r'(?s)<!--.*?-->',' ',s); s=re.sub(r'(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>','\n',s)
    s=html.unescape(re.sub(r'<[^>]+>',' ',s)); s=re.sub(r'[ \t\r\f\v]+',' ',s)
    return '\n'.join(l.strip() for l in s.split('\n') if len(l.strip())>2)
