import datetime
import logging
#import click
from ib_insync import IB, Stock, util

logger = logging.getLogger(__name__)

LOCAL_TZ = datetime.datetime.now(datetime.timezone.utc).astimezone().tzinfo


def _fetch_to_df(ib, symbol, exchange, end_datetime, duration, bar_size):
    logger.info(f'Downloading historical data of {symbol} for {duration} '
                f'with {bar_size} resolution')

    contract = Stock(symbol, exchange=exchange, currency='USD')
    bars = ib.reqHistoricalData(
        contract, endDateTime=end_datetime, durationStr=duration,
        barSizeSetting=bar_size, whatToShow='TRADES', useRTH=True)

    df = util.df(bars)
    df.set_index('date', inplace=True)
    df.insert(loc=0,column ='ticker',value=symbol)
    if bar_size == '1 min':
        df.index = df.index.tz_localize(LOCAL_TZ).tz_convert('UTC')
    #df['volume'] *= 100

    return df


def download(symbols, end_datetime, duration, bar_size, dest_dir, host, port,
             client_id):
    ib = IB()
    ib.connect(host, port, client_id, timeout=10)

    for full_symbol in symbols:
        if '@' in full_symbol:
            symbol, exchange = full_symbol.split('@', 1)
            exchange = 'SMART:%s' % exchange
        else:
            symbol, exchange = full_symbol, 'SMART'

        df = _fetch_to_df(ib, symbol, exchange,
                          end_datetime, duration, bar_size)
        df.drop(columns=['average', 'barCount'], inplace=True)

        start_date = df.first_valid_index().strftime("%Y%m%d")
        end_date = df.last_valid_index().strftime("%Y%m%d")

        bar_size_short = "1M" if bar_size == "1 min" else "1D"
        filename = f'{dest_dir}/HC-' \
            f'{full_symbol}-{bar_size_short}-{start_date}-{end_date}-ib.csv'
        df.to_csv(filename)
        logger.info(f'Created file: {filename}')

        # Throttle to avoid 'Pacing violation'
        ib.sleep(1)



if __name__ == '__main__':
    host, port, client_id= "127.0.0.1", 7496, 1
    locTZ=' 16:00:00 US/Eastern'
    '''
        '--bar-size' ['1 min', '1 day']
        '--duration'['1 D', '1 M', '3 M', '6 M', '1 Y']
    '''
    end_datetime=datetime.datetime.today().strftime("%Y%m%d")
    end_datetime= end_datetime+locTZ
    symbols=['TSLA','AAPL','QLD']
    duration='1 M'
    bar_size='1 day'
    dest_dir= r"C:\data"
    download(symbols, end_datetime, duration, bar_size, dest_dir, host, port,
             client_id)
    #main()