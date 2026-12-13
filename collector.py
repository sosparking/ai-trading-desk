"""Public CCXT Pro only. Sampled diagnostic feed; no order execution."""
import asyncio, datetime as dt, hashlib, json, math, os, time, uuid
from collections import deque

VENUES = ('kraken', 'coinbase')  # Comparable USD spot; expand after smoke test.
SYMBOL = 'BTC/USD'
UTC = dt.timezone.utc
RUN = uuid.uuid4()

def now(): return dt.datetime.now(UTC)
def canonical(obj): return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)
def positive(x):
    try: return not isinstance(x,bool) and math.isfinite(float(x)) and float(x)>0
    except (ValueError,TypeError,OverflowError): return False

def valid_book(b):
    try:
        bids,asks=b['bids'],b['asks']
        return bool(bids and asks and all(positive(x[0]) and positive(x[1]) for x in bids+asks) and all(float(a[0])>=float(c[0]) for a,c in zip(bids,bids[1:])) and all(float(a[0])<=float(c[0]) for a,c in zip(asks,asks[1:])) and float(bids[0][0])<float(asks[0][0]))
    except (KeyError,TypeError,IndexError,ValueError): return False

def valid_trade(t): return isinstance(t,dict) and t.get('symbol')==SYMBOL and positive(t.get('price')) and positive(t.get('amount'))

def health(start, counts, last, t):
    if not all(k in last and 0<=t-last[k]<=30 for k in ('book','trade')): return 'BLOCKED_REAL_FEED'
    if t-start<60 or min(counts.values())<3: return 'WARMUP'
    return 'SMOKE_PASS_RECEIVE_ONLY'

async def venue(name, pro, version, dsn):
    import psycopg
    from psycopg.types.json import Jsonb
    while True:
        ex=None; tasks=[]
        try:
            async with await psycopg.AsyncConnection.connect(dsn,autocommit=True,connect_timeout=15) as db:
                ex=getattr(pro,name)({'enableRateLimit':True,'newUpdates':True,'timeout':30000})
                last_cleanup=0; start=time.monotonic(); counts={'book':0,'trade':0}; last={}; received={}; latest={}; last_saved={}; seen=deque(maxlen=10000); seen_set=set(); last_book=None
                async def publish(status,error=None):
                    await db.execute('''insert into trading_desk.feed_status values (%s,%s,%s,now(),%s,%s,%s,%s,%s,%s,%s) on conflict (venue,symbol) do update set run_id=excluded.run_id,updated_at=excluded.updated_at,status=excluded.status,book_received_at=excluded.book_received_at,trade_received_at=excluded.trade_received_at,book_updates=excluded.book_updates,trade_updates=excluded.trade_updates,ccxt_version=excluded.ccxt_version,error=excluded.error''',(name,SYMBOL,RUN,status,received.get('book'),received.get('trade'),counts['book'],counts['trade'],version,error))
                await publish('WARMUP')
                try:
                    markets=await asyncio.wait_for(ex.load_markets(),30)
                    m=markets.get(SYMBOL,{})
                    if not (m.get('spot') is True and m.get('active') is True and m.get('id') and all(ex.has.get(c) is True for c in ('watchOrderBook','watchTrades'))): raise RuntimeError('Unsupported or unverified spot instrument')
                    start=time.monotonic()
                    async def stream(kind):
                        nonlocal last_book
                        while True:
                            obj=await asyncio.wait_for(ex.watch_order_book(SYMBOL) if kind=='book' else ex.watch_trades(SYMBOL),30)
                            if kind=='book':
                                if not valid_book(obj): raise RuntimeError('Invalid book')
                                # Preserve only top 10 levels in sample; original full book is not archived.
                                key=hashlib.sha256(canonical([obj['bids'],obj['asks'],obj.get('nonce'),obj.get('timestamp')]).encode()).hexdigest()
                                if key==last_book: continue
                                last_book=key
                                sample={'bids':[list(x) for x in obj['bids'][:10]],'asks':[list(x) for x in obj['asks'][:10]],'nonce':obj.get('nonce'),'timestamp':obj.get('timestamp')}
                            else:
                                if not isinstance(obj,list): raise RuntimeError('Invalid trade batch')
                                sample=None
                                for t in obj:
                                    if not valid_trade(t): continue
                                    key=str(t['id']) if t.get('id') is not None else hashlib.sha256(canonical(t).encode()).hexdigest()
                                    if key in seen_set: continue
                                    if len(seen)==seen.maxlen: seen_set.remove(seen.popleft())
                                    seen.append(key); seen_set.add(key); sample=t
                                if sample is None: continue
                            latest[kind]=json.loads(canonical(sample)); last[kind]=time.monotonic(); received[kind]=now(); counts[kind]+=1
                    tasks=[asyncio.create_task(stream(k)) for k in ('book','trade')]
                    while True:
                        await asyncio.sleep(5)
                        for task in tasks:
                            if task.done(): task.result(); raise RuntimeError('Stream stopped')
                        t=time.monotonic(); await publish(health(start,counts,last,t))
                        for kind,payload in list(latest.items()):
                            at=received[kind]
                            if last_saved.get(kind) and (at-last_saved[kind]).total_seconds()<60: continue
                            h=hashlib.sha256(canonical(payload).encode()).hexdigest()
                            await db.execute('insert into trading_desk.market_samples values (%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict do nothing',(name,SYMBOL,kind,at,payload.get('timestamp'),RUN,h,Jsonb(payload),version))
                            last_saved[kind]=at
                        # Bounded diagnostic storage; NOT a replay-grade archive.
                        if t-last_cleanup>=3600 or last_cleanup==0:
                            await db.execute("delete from trading_desk.market_samples where venue=%s and received_at<now()-interval '7 days'",(name,))
                            last_cleanup=t
                except Exception as e:
                    await publish('BLOCKED_REAL_FEED',type(e).__name__)
                    raise
        except asyncio.CancelledError: raise
        except Exception as e: print(name,'BLOCKED_REAL_FEED',type(e).__name__,flush=True)
        finally:
            for task in tasks: task.cancel()
            if tasks: await asyncio.gather(*tasks,return_exceptions=True)
            if ex:
                try: await asyncio.wait_for(ex.close(),10)
                except Exception: pass
        await asyncio.sleep(15)

async def main():
    import ccxt, ccxt.pro as pro
    dsn=os.environ['DATABASE_URL']
    await asyncio.gather(*(venue(n,pro,ccxt.__version__,dsn) for n in VENUES))

if __name__=='__main__': asyncio.run(main())
