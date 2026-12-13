#!/bin/sh
# 영상까지 HTML 안에 넣은 완성본을 만든다. 이 결과 파일 하나만 보내면 받는 사람도 영상을 재생할 수 있다.
# 쓰는 법: sh complete.sh   (slide-creator 빌드가 덱 HTML 옆에 만들어 둔다. 다시 빌드했으면 이것도 다시 실행)
# 크기는 대략 (덱 HTML + 영상 합계) x 1.35다.
set -e
cd "$(dirname "$0")"
page={{PAGE}}
python3 - "$page" "${page%.html}-완성본.html" <<'PY'
import base64, mimetypes, os, re, sys, urllib.parse
from html import unescape

page, out = sys.argv[1], sys.argv[2]
with open(page, encoding='utf-8') as f:
    html = f.read()
count = 0


def inline(m):
    global count
    src = m.group(3)
    if re.match(r'(https?|data|blob):', src):
        return m.group(0)
    path = urllib.parse.unquote(unescape(src))
    if not os.path.isfile(path):
        sys.exit('영상 파일이 없습니다: %s' % path)
    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('ascii')
    count += 1
    return '%s"data:%s;base64,%s"' % (m.group(1), mimetypes.guess_type(path)[0] or 'video/mp4', data)


html = re.sub(r"""(<(?:video|audio|source)\b[^>]*?\ssrc\s*=\s*)(["'])(.*?)\2""", inline, html, flags=re.I)
with open(out, 'w', encoding='utf-8') as f:
    f.write(html)
print('영상 %d개를 넣었습니다 -> %s (%.1f MB)' % (count, os.path.abspath(out), os.path.getsize(out) / 1e6))
PY
