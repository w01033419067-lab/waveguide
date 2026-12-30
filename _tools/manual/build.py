#!/usr/bin/env python3
"""웹전산 사용설명서 만들기

    python3 _tools/manual/build.py      # pages/ 원고 → preview/*.html

내용은 _tools/manual/pages/*.html 만 고친다. preview 의 html은 결과물이다.
(예외: preview/demo.html, manual.css, manual.js 는 직접 고친다)
운영에 넘길 때: python3 _tools/deploy.py

원고 문법 (한 줄에 하나, 칸은 | 로 나눔)
  [[shot 이미지경로 | 설명]]  … 번호 x% y% | 이름 | 하는 일 …  [[/shot]]   그림 + 번호 표
  [[pic 이미지경로 | 설명]]  번호 x% y%  [[/pic]]               그림에 번호만
  [[fields]]  # 묶음  /  칸 | 구분 | 넣는 값                  [[/fields]]  칸 앞에 '3) '을 쓰면 그림 번호
  [[trouble]] 화면 표시 | 이유 | 할 일                         [[/trouble]]  → 부록 '알림 문구별 해결법'에도 모임
  [[two 머리1 | 머리2]] 왼쪽 | 오른쪽                          [[/two]]
  [[stage 이름]] 한 줄 = 한 단계                               [[/stage]]
  [[form 파일 | 제목]] 양식 보기+복사   [[copy 파일 | 버튼 이름]] 복사 버튼만
"""
import html, json, os, re, struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'preview')
A = '../assets/'

TOC = [
    ('1. 시작하기', ['start', 'menu']),
    ('2. 고객등록', ['auto', 'usim', 'manual']),
    ('3. 개인 고객관리', ['list', 'detail', 'history', 'pay', 'biz']),
    ('4. 조회 · 기타', ['avail', 'report']),
    ('부록', ['forms', 'carriers', 'messages', 'changes']),
]
ORDER = [p for _, ps in TOC for p in ps]
CH = {t: i + 1 for i, (t, _) in enumerate(TOC)}
# 장마다 붙는 그림(선 하나로 그린 아이콘)
ICON = dict(zip([t for t, _ in TOC], [
    '<path d="M6 21V4M6 5h11l-2.5 4L17 13H6"/>',
    '<path d="M14 4H6v16h12v-6M9 14l1-4 8-8 3 3-8 8z"/>',
    '<circle cx="9" cy="8" r="3.5"/><path d="M3 20c0-4 2.500-6 6-6s6 2 6 6M16 5a3.500 3.500 0 0 1 0 6.500M18 14.500c2 .8 3 2.700 3 5.500"/>',
    '<circle cx="10.500" cy="10.500" r="6"/><path d="M15 15l5.500 5.500"/>',
    '<path d="M12 6.500C10 5 7 4.500 4 5v13c3-.5 6 0 8 1.500 2-1.500 5-2 8-1.500V5c-3-.5-6 0-8 1.500zM12 6.500v13"/>']))
FIND = ('<div class="find"><input id="q" type="search" placeholder="칸 이름, 화면 문구로 찾기" aria-label="사용설명서 검색" autocomplete="off" '
        'role="combobox" aria-expanded="false" aria-controls="res"><ul id="res" role="listbox" hidden></ul></div>')
# 어느 장에서나 같은 색으로 보이는 말. 통신사는 표 머리와 양식 제목에서만 칠한다
WORDS = {'인터넷 줄': 'w-net', '모바일 줄': 'w-mob', '노란 줄': 'w-yel', '분홍 줄': 'w-pink'}
TAG = {'필수': 'r', '확인': 'y', '입력': 'b', '비움': 'g'}


def read(*p):
    with open(os.path.join(HERE, *p), encoding='utf8') as f:
        return f.read()


def plain(t):
    t = re.sub(r'<(button|textarea)[^>]*>.*?</\1>', ' ', t, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).strip()


def rows(body):
    return [l.strip() for l in body.strip().split('\n') if l.strip()]


def cells(line, n):
    c = [x.strip() for x in line.split('|')]
    assert len(c) == n, '칸 수가 %d개가 아님: %s' % (n, line)
    return c


class Page:
    def __init__(self, key):
        raw = read('pages', key + '.html')
        self.key, self.n, self.index, self.rows_t = key, 0, [], []
        head, body = raw.split('\n---\n', 1)
        self.meta = {k: v.strip() for k, _, v in (l.partition(':') for l in head.strip().split('\n'))}
        self.title = self.meta['title']
        self.body = re.sub(r'<section id="(\w+)">(.*?)</section>', self.section, body, flags=re.S)

    def rid(self):
        self.n += 1
        return '%s-%d' % (self.sec, self.n)

    def hit(self, rid, title, text):
        self.index.append([self.key + '.html#' + rid, plain(title), self.title, plain(text)])

    def section(self, m):
        self.sec, self.n, inner = m[1], 0, m[2]
        h2 = plain(re.search(r'<h2>(.*?)</h2>', inner, re.S)[1])
        for name in ('shot', 'pic', 'fields', 'trouble', 'two', 'stage'):
            inner = re.sub(r'\[\[%s ?([^\]]*)\]\](.*?)\[\[/%s\]\]' % (name, name),
                           lambda k, f=getattr(self, name): f(k[1], k[2]), inner, flags=re.S)
        inner = re.sub(r'\[\[form ([\w-]+) \| ([^\]]+)\]\]', self.form, inner)
        inner = re.sub(r'\[\[copy ([\w-]+) \| ([^\]]+)\]\]', lambda k: self.copy(k[1], k[2]), inner)
        inner = re.sub(r'<ul class="chk">.*?</ul>', lambda k: re.sub(
            r'<li>(.*?)</li>', r'<li><label><input type="checkbox"><span>\1</span></label></li>', k[0]), inner, flags=re.S)
        assert '[[' not in inner, inner[inner.index('[['):][:80]
        rest = re.sub(r'<table.*?</table>', ' ', inner, flags=re.S)
        self.index.append([self.key + '.html#' + self.sec, h2, self.title, plain(rest)])
        return '<section id="%s">%s</section>' % (self.sec, inner)

    def pic(self, arg, body):
        return '<div class="pic">%s</div>' % self.figure(arg, ''.join('<span class="pin no" data-n="%s" style="left:%s%%;top:%s%%">%s</span>' % (n, x, y, n)
                                        for n, x, y in (l.split() for l in rows(body))))

    def figure(self, arg, pins):
        src, alt = cells(arg, 2)
        with open(os.path.join(ROOT, 'assets', src), 'rb') as f:
            w, h = struct.unpack('>II', f.read(24)[16:])
        return ('<div class="shot" style="max-width:%dpx"><img src="%s%s" width="%d" height="%d" alt="%s">%s'
                '<button class="open" type="button" aria-label="그림 크게 보기"></button></div>\n'
                % (w, A, src, w, h, html.escape(alt), pins))

    def shot(self, arg, body):
        pins, trs = '', ''
        for l in rows(body):
            pos, name, text = cells(l, 3)
            n, x, y = pos.split()
            pins += '<span class="pin no" data-n="%s" style="left:%s%%;top:%s%%">%s</span>' % (n, x, y, n)
            trs += '<tr data-n="%s"><td><span class="no">%s</span></td><th scope="row">%s</th><td>%s</td></tr>\n' % (n, n, name, text)
            self.hit(self.sec, name, text)
        return (self.figure(arg, pins) +
                '<table class="parts"><thead><tr><th><span class="sr">번호</span></th><th>이름</th><th>하는 일</th></tr></thead><tbody>\n%s</tbody></table>'
                % trs)

    def fields(self, _, body):
        out = ''
        for l in rows(body):
            if l[0] == '#':
                out += '<tr class="grp"><th colspan="3">%s</th></tr>\n' % l[1:].strip()
                continue
            name, tag, text = cells(l, 3)
            i, num, m = self.rid(), '', re.match(r'(\d+)\) (.*)', name)
            if m:
                num, name = ' data-n="%s"' % m[1], '<span class="no">%s</span>%s' % (m[1], m[2])
            self.hit(i, m[2] if m else name, text)
            out += '<tr id="%s"%s><th scope="row">%s</th><td><span class="tag %s">%s</span></td><td>%s</td></tr>\n' % (i, num, name, TAG.get(tag, ''), tag, text)
        return '<table class="fields"><thead><tr><th>칸</th><th>구분</th><th>넣는 값</th></tr></thead><tbody>\n%s</tbody></table>' % out

    def trouble_row(self, i, c, extra=''):
        return ('<tr%s><th scope="row">%s%s</th><td data-l="이유">%s</td><td data-l="할 일">%s</td></tr>\n'
                % (' id="%s"' % i if i else '', c[0], extra, c[1], c[2]))

    def trouble(self, _, body):
        out = ''
        for l in rows(body):
            c, i = cells(l, 3), self.rid()
            self.hit(i, c[0], c[1] + ' ' + c[2])
            self.rows_t.append((i, c))
            out += self.trouble_row(i, c)
        return TROUBLE % out

    def two(self, arg, body):
        a, b = cells(arg, 2)
        out = ''
        for l in rows(body):
            c, i = cells(l, 2), self.rid()
            self.hit(i, c[0], c[1])
            out += '<tr id="%s"><th scope="row">%s</th><td>%s</td></tr>\n' % (i, c[0], c[1])
        return '<table class="two"><thead><tr><th>%s</th><th>%s</th></tr></thead><tbody>\n%s</tbody></table>' % (a, b, out)

    def stage(self, arg, body):
        self.st = getattr(self, 'st', 0) + 1
        return '<div class="stage"><h3><i>%d</i>%s</h3><ol>%s</ol></div>' % (
            self.st, arg, ''.join('<li>%s</li>' % l for l in rows(body)))

    def copy(self, f, label):
        return '<span class="cp"><button class="copy" type="button">%s</button><textarea hidden readonly aria-hidden="true">%s</textarea></span>' % (
            label, html.escape(read('forms', f + '.txt').rstrip('\n')))

    def form(self, m):
        text = read('forms', m[1] + '.txt').rstrip('\n')
        self.hit('form-' + m[1], m[2] + ' 양식', text)
        return '<div class="form" id="form-%s"><div class="fh"><h3>%s</h3>%s</div><pre tabindex="0" aria-label="%s 양식">%s</pre></div>' % (
            m[1], m[2], self.copy(m[1], '양식 복사'), html.escape(m[2]), html.escape(text))


def paint(t):
    out, skip = '', 0
    for part in re.split(r'(<[^>]+>)', t):
        if part.startswith('<'):
            if re.match(r'<(textarea|pre|h1|h2|button)\b', part):
                skip += 1
            elif re.match(r'</(textarea|pre|h1|h2|button)>', part):
                skip -= 1
        elif not skip:
            part = re.sub('|'.join(WORDS), lambda m: '<span class="%s">%s</span>' % (WORDS[m[0]], m[0]), part)
        out += part
    out = out.replace('<b>필수</b>', '<b class="w-must">필수</b>')
    return re.sub(r'(<thead>.*?</thead>|<tr class="grp">.*?</tr>|<div class="fh"><h3>.*?</h3>)', lambda m: re.sub(
        r'>(KT|SKT / B|SKT|SKB|SK|LG)\b', lambda k: '><span class="c-%s">%s</span>' % (k[1][:2].lower(), k[1]), m[0]), out, flags=re.S)


TROUBLE = '<table class="trouble"><thead><tr><th>이럴 때</th><th>이유</th><th>할 일</th></tr></thead><tbody>\n%s</tbody></table>'


def toc(pages, cur):
    out = ''
    for name, keys in TOC:
        out += '<h2 class="ch%d">%s</h2><ul>' % (CH[name], name.split('. ')[-1])
        for k in keys:
            p = pages[k]
            out += '<li><a href="%s.html"%s>%s</a>' % (k, ' class="cur" aria-current="page"' if k == cur else '', p.title)
            if k == cur:
                secs = re.findall(r'<section id="(\w+)">.*?<h2>(.*?)</h2>', p.body, re.S)
                if len(secs) > 1:
                    out += '<ul>%s</ul>' % ''.join('<li><a href="#%s">%s</a></li>' % (i, plain(t)) for i, t in secs)
            out += '</li>'
        out += '</ul>'
    return out


def main():
    pages = {k: Page(k) for k in ORDER + ['index']}

    msgs = ''
    for k in ORDER:
        p = pages[k]
        if p.rows_t:
            msgs += '<section id="m_%s"><h2>%s</h2>%s</section>\n' % (k, p.title, TROUBLE % ''.join(
                p.trouble_row('', [re.sub(r'<img[^>]*>', '', x) for x in c]) for i, c in p.rows_t))
    pages['messages'].body = pages['messages'].body.replace('{{messages}}', msgs)

    shell, chapter = read('shell.html'), {k: n for n, ks in TOC for k in ks}
    for k, p in pages.items():
        i = ORDER.index(k) if k in ORDER else None
        nav = ''
        if i is not None:
            if i > 0:
                nav += '<a href="%s.html"><small>이전</small>%s</a>' % (ORDER[i - 1], pages[ORDER[i - 1]].title)
            if i + 1 < len(ORDER):
                nav += '<a class="nx" href="%s.html"><small>다음</small>%s</a>' % (ORDER[i + 1], pages[ORDER[i + 1]].title)
        head = '' if k == 'index' else '<header class="ph"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg><div><p class="where">%s</p><h1>%s</h1></div><p class="lead">%s</p>%s</header>' % (
            ICON[chapter[k]], chapter[k].split('. ')[-1], p.title, p.meta['lead'],
            '<dl class="meta">%s</dl>' % ''.join('<dt>%s</dt><dd>%s</dd>' % (n, p.meta[m]) for n, m in
                                                (('메뉴 위치', 'menu'), ('준비물', 'need')) if m in p.meta)
            if 'menu' in p.meta or 'need' in p.meta else '')
        head = re.sub(r'\[\[copy ([\w-]+) \| ([^\]]+)\]\]', lambda m: p.copy(m[1], m[2]), head)
        page = (shell.replace('{{title}}', p.title + ' · 웹전산 사용설명서' if k != 'index' else '웹전산 사용설명서')
                .replace('{{toc}}', toc(pages, k)).replace('{{body}}', head + paint(p.body)).replace('{{ch}}', 'ch%d' % CH[chapter[k]] if k != 'index' else 'home')
                .replace('{{nav}}', '<nav class="pn" aria-label="이전 · 다음">%s</nav>' % nav if nav else '')
                .replace('{{topfind}}', '' if k == 'index' else FIND).replace('{{find}}', FIND).replace('{{art}}', read('art.svg')).replace('{{assets}}', A).replace('{{key}}', k))
        page = page.replace('{A}', A)
        assert '{{' not in page, k
        with open(os.path.join(OUT, k + '.html'), 'w', encoding='utf8') as f:
            f.write(page)

    index = [x for k in ORDER for x in pages[k].index if k != 'messages']
    with open(os.path.join(OUT, 'search.js'), 'w', encoding='utf8') as f:
        f.write('window.WG_INDEX=' + json.dumps(index, ensure_ascii=False, separators=(',', ':')) + ';\n')

    # 끊어진 링크 검사
    ids = {k: set(re.findall(r'id="([\w-]+)"', open(os.path.join(OUT, k + '.html'), encoding='utf8').read())) for k in pages}
    for k in pages:
        for t, h in re.findall(r'href="(?:(\w+)\.html)?(?:#([\w-]+))?"', open(os.path.join(OUT, k + '.html'), encoding='utf8').read()):
            t = t or k
            if t == 'demo':
                continue
            assert t in ids and (not h or h in ids[t]), '%s: 없는 곳으로 가는 링크 %s#%s' % (k, t, h)
    print('페이지 %d장, 검색 항목 %d개' % (len(pages), len(index)))


if __name__ == '__main__':
    main()
