#!/usr/bin/env python3
"""미리보기(preview/)를 운영 페이지(저장소 맨 위 폴더)로 배포한다.

    python3 _tools/deploy.py                # 배포
    python3 _tools/deploy.py --check        # 쓰지 않고 결과만 확인
    python3 _tools/deploy.py --out 폴더     # 다른 폴더에 만들어 보기 (assets 는 따로 복사)

하는 일
  1. preview/ 의 html, css, js 를 모두 가져온다 (demo.html 과 preview/manual/ 은 제외)
  2. <!-- PREVIEW-ONLY:START --> ~ <!-- PREVIEW-ONLY:END --> 구간과 제목의 [미리보기] 를 지운다
  3. ../assets/ → assets/ 로 바꾼다
  4. 남은 흔적, 없는 파일, 끊어진 링크가 있으면 아무것도 쓰지 않고 멈춘다

2026년 12월까지 쓰던 예전 가이드로 되돌리려면 git 기록에서 index.html 을 꺼내면 된다.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'preview')
SKIP = {'demo.html'}
# 구간 안에 또 다른 START가 끼면 매칭하지 않음. END 하나가 빠졌을 때 본문까지 지우는 사고를 막는다.
BLOCK = re.compile(r'<!-- PREVIEW-ONLY:START(?:(?!<!-- PREVIEW-ONLY:START).)*?<!-- PREVIEW-ONLY:END -->[ \t]*\n?', re.S)


def build():
    out, bad = {}, []
    for name in sorted(os.listdir(SRC)):
        if name in SKIP or not name.endswith(('.html', '.css', '.js')):
            continue
        with open(os.path.join(SRC, name), encoding='utf-8') as f:
            t = f.read()
        t = BLOCK.sub('', t).replace('<title>[미리보기] ', '<title>')
        t = re.sub(r'(["\'(])\.\./assets/', r'\1assets/', t)
        for mark in ('PREVIEW-ONLY', '[미리보기]', 'noindex', 'data-todo='):
            if mark in t:
                bad.append('%s: %s 이(가) 남아 있음' % (name, mark))
        if name != 'search.js' and re.search(r'["\'(]\.\./', t):
            bad.append('%s: preview 밖을 가리키는 ../ 경로가 남아 있음' % name)
        if name.endswith('.html') and '</html>' not in t:
            bad.append('%s: 파일이 잘렸을 수 있음' % name)
        for a in set(re.findall(r'["\'(](assets/[^"\')\s]+)', t)):
            if not os.path.exists(os.path.join(ROOT, a)):
                bad.append('%s: 없는 파일 %s' % (name, a))
        out[name] = t
    for name, t in out.items():
        for h in set(re.findall(r'(?:href|src)="([\w-]+\.(?:html|css|js))', t)):
            if h not in out:
                bad.append('%s: 배포되지 않는 파일로 가는 링크 %s' % (name, h))
    if 'index.html' not in out:
        bad.append('preview/index.html 이 없음')
    return out, bad


def main():
    dst = os.path.abspath(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else ROOT
    out, bad = build()
    if bad:
        sys.exit('중단. 확인 필요:\n  ' + '\n  '.join(bad))
    changed = []
    for name, t in out.items():
        p = os.path.join(dst, name)
        old = open(p, encoding='utf-8').read() if os.path.exists(p) else None
        if old != t:
            changed.append(name)
            if '--check' not in sys.argv:
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(t)
    print('미리보기 → 운영: 파일 %d개 중 %d개 %s' % (len(out), len(changed), '바뀔 예정 (--check, 쓰지 않음)' if '--check' in sys.argv else '바꿈'))
    for n in changed:
        print('  ' + n)
    extra = sorted(f for f in os.listdir(dst) if f.endswith('.html') and f not in out)
    if extra:
        print('미리보기에 없는 운영 파일 (필요 없으면 직접 삭제): ' + ', '.join(extra))


if __name__ == '__main__':
    main()
