# download_prices
# daily adjusted close prices for current snp500
# convert to month-end prices/simple monthly returns
# in : Wikipedia snp500 list, yahoo finance daily adj close prices
# out : daily price / monthly end prices / monthly percentage change

# 월말 종가 : 특정 월의 마지막 거래일에 기록된 주가/장마감 가격
import random
import time
import numpy as np
import pandas as pd
import requests
import yfinance as yf
from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests
from pandas.tseries.offsets import MonthEnd
from pathlib import Path
from io_config import DATA_RAW, START, END # import config var(could be better use .env file)

# param : none
# returns : "list" of snp500 tickers
def get_sp500_tickers():
    url='https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
    #Obj_read=pd.read_html(url) <- cant crawl, returns 403
    req=requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}) # set common user agent to avoid 403
    soup=BeautifulSoup(req.text,'html.parser')
    table=soup.find("table", id="constituents")
    
    tickers=[]
    for row in table.find("tbody").find_all("tr"):
        cols=row.find_all("td")
        if not cols: continue
        t=cols[0].get_text(strip=True)
        if t : tickers.append(t)
    
    tickers = [t.replace(".", "-") for t in tickers]
    return tickers
    

# param : tickers[list], start[str], end[str]
# returns : prices_daily[df], prices_monthly[df], returns_monthly[df]
def download_prices(tickers, start, end):
    session=cffi_requests.Session(impersonate="chrome")
    #df=ticker.history(interval='1d',start="2024-01-16", end="2024-01-18", auto_adjust=True)#end date not included
    #print(df)
    batch=20
    
    end_plus=(pd.to_datetime(end)+pd.Timedelta(days=2)).strftime("%Y-%m-%d") # data omission with weekends buffer
    frames=[]
    for i in range(0,len(tickers),batch): #avoid limitation of yfinance, use batch of 20 tickers
        #batch download
        chunk=tickers[i:i+batch]
        print("[info] downloading batch:", chunk)
        try:
            raw=yf.download(" ".join(chunk), start=start, end=end_plus, interval="1d", auto_adjust=True,
                            group_by="ticker", progress=False, threads=False, session=session,timeout=40)
            #auto_adjust true -> change close column to adjusted close values
            #thread-> multithreading, progress-> progress bar
        except Exception as e: #exception handling for dl errors
            print("[err] Batch download error:"+str(e))
            time.sleep(3)
            continue
        
        #"close" col extraction
        closes={} #dict for df concat
        if isinstance(raw.columns, pd.MultiIndex): #downloaded multiple tickers
            for t in chunk:
                key = (t, "Close")
                if key in raw.columns:
                    s=raw[key].dropna() #empty value remove
                    if not s.empty:
                        closes[t]=s
        else: #downloaded single ticker
            if "Close" in raw.columns:
                t=chunk[0]
                s=raw["Close"].dropna().rename(t)
                if not s.empty:
                    closes[t]=s
        
        if closes:
            frames.append(pd.DataFrame(closes))
            
        time.sleep(random.uniform(1,3))#wait between batch downloads to avoid blocking
    
    if not frames:
        raise ValueError("No price data downloaded.")
    
    #daily price concat
    prices_daily=pd.concat(frames,axis=1).sort_index()
    prices_daily.index=pd.to_datetime(prices_daily.index)
        
    #montly end price
    prices_monthly=prices_daily.resample("M").last()
    #monthly simple return
    returns_monthly=prices_monthly.pct_change()
    
    for df in (prices_monthly, returns_monthly):
        df.index = (pd.to_datetime(df.index) + MonthEnd(0))# ensure month-end index
    
    all_nan_cols=returns_monthly.columns[returns_monthly.isna().all()] #find all nan columns
    if len(all_nan_cols)>0:
        print(f"[warn] All NaN columns found and removed: {list(all_nan_cols)}")
        prices_daily=prices_daily.drop(columns=all_nan_cols, errors='ignore')
        prices_monthly=prices_monthly.drop(columns=all_nan_cols)
        returns_monthly=returns_monthly.drop(columns=all_nan_cols)
        
    return prices_daily, prices_monthly, returns_monthly    

if __name__ == "__main__":
    print("[info] Download snp500 tickers from wikipedia")
    tickers=get_sp500_tickers()
    print("[info] Complete without any errors")
    
    print("[info] Download daily prices")
    prices_d, prices_m, returns_m = download_prices(tickers, START, END)
    
    print("[info] Save parquet files")
    raw_path=Path(DATA_RAW)
    prices_d.to_parquet(raw_path / "prices_daily.parquet", index=True)
    prices_m.to_parquet(raw_path / "prices_monthly.parquet", index=True)
    returns_m.to_parquet(raw_path / "returns_monthly.parquet", index=True)

    print("[info] All tasks completed successfully")
