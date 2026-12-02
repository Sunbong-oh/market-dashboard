import os, json, subprocess, urllib.parse
K = os.environ['fred_api_key']
def get(url, out):
    r = subprocess.run(['curl', '-s', '-m', '60', url], capture_output=True, text=True).stdout
    open(out, 'w').write(r); return len(r)
S = ['DGS10', 'DGS2', 'DGS3MO', 'DFII10', 'T10YIE', 'T5YIFR', 'THREEFYTP10', 'DFEDTARU', 'CPIAUCSL', 'CPILFESL', 'PCEPILFE',
     'AHETPI', 'UNRATE', 'GFDEGDQ188S', 'IRLTLT01KRM156N', 'IR3TIB01KRM156N', 'KORCPIALLMINMEI', 'CPALTT01KRM659N', 'MICH', 'EXPINF10YR']
for s in S:
    q = urllib.parse.urlencode(dict(series_id=s, api_key=K, file_type='json', observation_start='2000-01-01'))
    print(s, get('https://api.stlouisfed.org/fred/series/observations?' + q, f'v/d/{s}.json'))
for code in ['KR10YT%3DRR', 'KR3YT%3DRR', 'KR2YT%3DRR', 'US10YT%3DRR']:
    print(code, get(f'https://m.stock.naver.com/front-api/marketIndex/prices?category=bond&reutersCode={code}&pageSize=60', f'v/d/nv_{code[:6]}.json'))
