import os, json, subprocess, urllib.parse
os.makedirs('v/d', exist_ok=True)
K = os.environ['fred_api_key']
def get(url, out):
    r = subprocess.run(['curl', '-s', '-m', '60', url], capture_output=True, text=True).stdout
    open(out, 'w').write(r); return len(r)
for s in ['DGS10', 'DFII10', 'T10YIE', 'DCOILWTICO', 'DEXKOUS', 'DTWEXBGS', 'DFF']:
    q = urllib.parse.urlencode(dict(series_id=s, api_key=K, file_type='json', observation_start='1990-01-01'))
    print(s, get('https://api.stlouisfed.org/fred/series/observations?' + q, f'v/d/{s}.json'))
for c in ['.IXIC', '.INX', '.N225', '.TWII', '.HSI', '.SSEC']:
    print(c, get(f'https://api.stock.naver.com/chart/foreign/index/{c}/day?startDateTime=19900101&endDateTime=20261114', f'v/d/W{c}.json'))
for c in ['KOSPI', 'KOSDAQ']:
    print(c, get(f'https://api.finance.naver.com/siseJson.naver?symbol={c}&requestType=1&startTime=19900101&endTime=20261114&timeframe=day', f'v/d/{c}.txt'))
