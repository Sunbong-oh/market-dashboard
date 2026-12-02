# dash2.html -> ../../index.html (rates/index.html) (배포용 단일 파일)
import os
here = os.path.dirname(os.path.abspath(__file__))
b = open(os.path.join(here, 'dash2.html')).read()
head = '<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<meta name="robots" content="noindex">\n'
b = b.replace('<style>', '<style>\n:root{padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom)}body{margin:0;font-size:14px}img{max-width:100%}\n', 1)
out = head + b + '\n</html>\n'
open(os.path.join(here, '..', '..', 'index.html'), 'w').write(out)
print(len(out))
