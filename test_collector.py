from collector import health,positive

def test_empty_is_blocked(): assert health(0,{'book':0,'trade':0},{},100)=='BLOCKED_REAL_FEED'
def test_stale_is_blocked(): assert health(0,{'book':3,'trade':3},{'book':69,'trade':99},100)=='BLOCKED_REAL_FEED'
def test_minimum_time(): assert health(0,{'book':3,'trade':3},{'book':49,'trade':49},50)=='WARMUP'
def test_minimum_updates(): assert health(0,{'book':2,'trade':3},{'book':99,'trade':99},100)=='WARMUP'
def test_receive_only(): assert health(0,{'book':3,'trade':3},{'book':99,'trade':99},100)=='SMOKE_PASS_RECEIVE_ONLY'
def test_numeric(): assert not any(positive(x) for x in (None,True,float('inf'),float('nan'),0,-1))
