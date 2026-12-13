"""Resolve official CKAN resource URLs at runtime and download to local raw folder."""
from pathlib import Path
import requests
RESOURCES={2023:'e6013a93-1321-4f2a-bf91-8d8a02f1e62f',2024:'dff4d804-5031-443a-8409-8344efd0e5c8'}
def download():
    p=Path('data/raw');p.mkdir(parents=True,exist_ok=True)
    for year,rid in RESOURCES.items():
        r=requests.get('https://data.boston.gov/api/3/action/resource_show',params={'id':rid},timeout=60);r.raise_for_status();j=r.json()
        if not j.get('success'):raise RuntimeError(j)
        url=j['result']['url']; target=p/f'311_{year}.csv';temp=target.with_suffix('.part')
        with requests.get(url,stream=True,timeout=(30,180)) as response:
            response.raise_for_status()
            with temp.open('wb') as f:
                for chunk in response.iter_content(1024*1024):f.write(chunk)
        if temp.stat().st_size<1000:raise ValueError('Unexpected small response')
        temp.replace(target); print(year,target,url)
if __name__=='__main__':download()
