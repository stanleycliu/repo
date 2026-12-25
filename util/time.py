from functools import lru_cache
from pandas.tseries.offsets import BDay, Day 

def getTZ(regoin):
    tz_map= {'na': 'America/Eastern',
              'eu': 'Europe/London',
              'as': 'Asia/Hong_Kong',
              'gl': 'UTC'}
    return tz_map.get(regoin, 'UTC')

@lru_cache(maxsize=None)
def getToday(region):
    #region= fetch(regoin,'as')
    tz= getTZ(region)
    today= pd.Timestamp.now(tz).date()
    return today
           