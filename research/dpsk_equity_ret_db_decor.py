import pandas as pd
import numpy as np
from functools import wraps
import database.pg_database as pg
import ta
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

# ------------------------------
# 1. Database Decorators
# ------------------------------

def with_db_connection(func):
    """
    Decorator that automatically handles database connection lifecycle.
    Opens connection before function execution and closes it after.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        db = None
        try:
            # Create database connection
            db = pg.PostgresDatabase()
            print("Database connection established")
            
            # Pass connection to the function
            kwargs['db'] = db
            
            # Execute the function
            result = func(*args, **kwargs)
            
            return result
            
        except Exception as e:
            print(f"Database error: {e}")
            raise
            
        finally:
            # Always close the connection
            if db:
                db.close()
                print("Database connection closed")
    
    return wrapper


def with_db_cursor(func):
    """
    Decorator that provides a database cursor for operations.
    Handles transaction management (commit/rollback).
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        db = None
        cursor = None
        try:
            # Create database connection
            db = pg.PostgresDatabase()
            print("Database connection established")
            
            # Get cursor
            cursor = db.connection.cursor()
            kwargs['cursor'] = cursor
            kwargs['db'] = db
            
            # Execute the function
            result = func(*args, **kwargs)
            
            # Commit if no errors
            if db.connection:
                db.connection.commit()
            
            return result
            
        except Exception as e:
            print(f"Database error: {e}")
            # Rollback on error
            if db and db.connection:
                db.connection.rollback()
            raise
            
        finally:
            # Close cursor and connection
            if cursor:
                cursor.close()
            if db:
                db.close()
                print("Database connection closed")
    
    return wrapper


def with_db_transaction(func):
    """
    Decorator specifically for transaction operations.
    Useful for multiple database operations that need to be atomic.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        db = None
        try:
            db = pg.PostgresDatabase()
            print("Database transaction started")
            
            # Start transaction
            db.connection.autocommit = False
            kwargs['db'] = db
            
            result = func(*args, **kwargs)
            
            # Commit transaction
            db.connection.commit()
            print("Transaction committed successfully")
            
            return result
            
        except Exception as e:
            print(f"Transaction error: {e}")
            if db and db.connection:
                db.connection.rollback()
                print("Transaction rolled back")
            raise
            
        finally:
            if db:
                db.close()
                print("Database connection closed")
    
    return wrapper


def retry_on_db_error(max_retries=3, delay=1):
    """
    Decorator that retries database operations on failure.
    
    Args:
        max_retries: Number of retry attempts
        delay: Seconds to wait between retries
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            import time
            
            last_error = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        print(f"Database operation failed (attempt {attempt + 1}/{max_retries}). Retrying in {delay}s...")
                        time.sleep(delay)
                    else:
                        print(f"Database operation failed after {max_retries} attempts")
                        raise last_error
            return None
        return wrapper
    return decorator


# ------------------------------
# 2. Data Fetching Functions with Decorators
# ------------------------------

@with_db_connection
@retry_on_db_error(max_retries=3, delay=2)
def fetch_stock_data(ticker='QQQ', start_date='2022-01-01', **kwargs):
    """
    Fetch stock data from database with automatic connection handling.
    """
    db = kwargs.get('db')
    
    sql_eq = f"""
        SELECT 
            ticker, 
            dtts as date, 
            open, 
            high, 
            low, 
            close, 
            volume
        FROM dbo.v_equity_price_adj 
        WHERE ticker='{ticker}' 
            AND dtts >= '{start_date}'
        ORDER BY dtts
    """
    
    print(f"Fetching data for {ticker} from {start_date}...")
    df_raw = db.get_data_as_dataframe(sql_eq)
    
    # Convert date column to datetime
    if len(df_raw) > 0:
        df_raw['date'] = pd.to_datetime(df_raw['date'])
        df_raw.set_index('date', inplace=True)
        print(f"Fetched {len(df_raw)} rows of data")
    
    return df_raw


@with_db_connection
def fetch_multiple_stocks(tickers, start_date='2022-01-01', **kwargs):
    """
    Fetch multiple stocks data in a single connection.
    """
    db = kwargs.get('db')
    all_data = {}
    
    for ticker in tickers:
        sql_eq = f"""
            SELECT 
                ticker, 
                dtts as date, 
                open, 
                high, 
                low, 
                close, 
                volume
            FROM dbo.v_equity_price_adj 
            WHERE ticker='{ticker}' 
                AND dtts >= '{start_date}'
            ORDER BY dtts
        """
        
        print(f"Fetching data for {ticker}...")
        df = db.get_data_as_dataframe(sql_eq)
        
        if len(df) > 0:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            all_data[ticker] = df
            print(f"  Fetched {len(df)} rows for {ticker}")
    
    return all_data


@with_db_cursor
def fetch_stock_data_with_cursor(ticker='QQQ', start_date='2022-01-01', **kwargs):
    """
    Fetch data using cursor for more control.
    """
    cursor = kwargs.get('cursor')
    
    sql_eq = f"""
        SELECT 
            ticker, 
            dtts as date, 
            open, 
            high, 
            low, 
            close, 
            volume
        FROM dbo.v_equity_price_adj 
        WHERE ticker='{ticker}' 
            AND dtts >= '{start_date}'
        ORDER BY dtts
    """
    
    cursor.execute(sql_eq)
    columns = [desc[0] for desc in cursor.description]
    data = cursor.fetchall()
    
    df_raw = pd.DataFrame(data, columns=columns)
    
    if len(df_raw) > 0:
        df_raw['date'] = pd.to_datetime(df_raw['date'])
        df_raw.set_index('date', inplace=True)
        print(f"Fetched {len(df_raw)} rows for {ticker}")
    
    return df_raw


# ------------------------------
# 3. Main Analysis Function with Decorators
# ------------------------------

@with_db_connection
def calculate_technical_indicators(df, **kwargs):
    """
    Calculate technical indicators for the data.
    """
    db = kwargs.get('db')
    
    print("\nCalculating technical indicators...")
    df_copy = df.copy()
    
    # Ensure we have the right columns
    df_copy['close'] = df_copy['close']
    df_copy['high'] = df_copy['high']
    df_copy['low'] = df_copy['low']
    df_copy['open'] = df_copy['open']
    df_copy['volume'] = df_copy['volume']
    
    # Trend Indicators
    macd = ta.trend.MACD(df_copy['close'])
    df_copy['macd'] = macd.macd()
    df_copy['macd_signal'] = macd.macd_signal()
    df_copy['macd_diff'] = macd.macd_diff()
    
    df_copy['sma_10'] = ta.trend.sma_indicator(df_copy['close'], window=10)
    df_copy['sma_20'] = ta.trend.sma_indicator(df_copy['close'], window=20)
    df_copy['sma_50'] = ta.trend.sma_indicator(df_copy['close'], window=50)
    df_copy['ema_12'] = ta.trend.ema_indicator(df_copy['close'], window=12)
    df_copy['ema_26'] = ta.trend.ema_indicator(df_copy['close'], window=26)
    
    df_copy['adx'] = ta.trend.ADXIndicator(df_copy['high'], df_copy['low'], df_copy['close']).adx()
    
    aroon = ta.trend.AroonIndicator(df_copy['high'], df_copy['low'])
    df_copy['aroon_up'] = aroon.aroon_up()
    df_copy['aroon_down'] = aroon.aroon_down()
    
    # Momentum Indicators
    df_copy['rsi'] = ta.momentum.RSIIndicator(df_copy['close'], window=14).rsi()
    
    stoch = ta.momentum.StochasticOscillator(df_copy['high'], df_copy['low'], df_copy['close'])
    df_copy['stoch_k'] = stoch.stoch()
    df_copy['stoch_d'] = stoch.stoch_signal()
    
    df_copy['williams_r'] = ta.momentum.WilliamsRIndicator(df_copy['high'], df_copy['low'], df_copy['close']).williams_r()
    df_copy['roc'] = ta.momentum.ROCIndicator(df_copy['close'], window=12).roc()
    df_copy['awesome'] = ta.momentum.AwesomeOscillatorIndicator(df_copy['high'], df_copy['low']).awesome_oscillator()
    
    # Volatility Indicators
    bb = ta.volatility.BollingerBands(df_copy['close'], window=20, window_dev=2)
    df_copy['bb_high'] = bb.bollinger_hband()
    df_copy['bb_mid'] = bb.bollinger_mavg()
    df_copy['bb_low'] = bb.bollinger_lband()
    df_copy['bb_width'] = bb.bollinger_wband()
    df_copy['bb_pct'] = bb.bollinger_pband()
    
    df_copy['atr'] = ta.volatility.AverageTrueRange(df_copy['high'], df_copy['low'], df_copy['close']).average_true_range()
    
    # Volume Indicators
    df_copy['vwap'] = ta.volume.VolumeWeightedAveragePrice(df_copy['high'], df_copy['low'], df_copy['close'], df_copy['volume']).volume_weighted_average_price()
    df_copy['mfi'] = ta.volume.MFIIndicator(df_copy['high'], df_copy['low'], df_copy['close'], df_copy['volume']).money_flow_index()
    df_copy['obv'] = ta.volume.OnBalanceVolumeIndicator(df_copy['close'], df_copy['volume']).on_balance_volume()
    
    # Additional Custom Features
    df_copy['price_sma_20_ratio'] = df_copy['close'] / df_copy['sma_20']
    df_copy['price_sma_50_ratio'] = df_copy['close'] / df_copy['sma_50']
    df_copy['volatility_10'] = df_copy['close'].pct_change().rolling(10).std()
    df_copy['volatility_20'] = df_copy['close'].pct_change().rolling(20).std()
    df_copy['gap'] = (df_copy['open'] - df_copy['close'].shift(1)) / df_copy['close'].shift(1)
    df_copy['hl_range'] = (df_copy['high'] - df_copy['low']) / df_copy['close']
    
    return df_copy


# ------------------------------
# 4. Main Execution
# ------------------------------

def main():
    """
    Main function demonstrating the use of decorators.
    """
    print("="*60)
    print("STOCK PRICE PREDICTION WITH DECORATORS")
    print("="*60)
    
    # Fetch data using the decorated function
    df_raw = fetch_stock_data(ticker='QQQ', start_date='2022-01-01')
    
    if len(df_raw) == 0:
        print("No data fetched. Exiting.")
        return
    
    # Calculate technical indicators
    df = calculate_technical_indicators(df_raw)
    
    # Define feature columns
    feature_cols = [
        'macd', 'macd_signal', 'macd_diff',
        'sma_10', 'sma_20', 'sma_50', 'ema_12', 'ema_26',
        'adx', 'aroon_up', 'aroon_down',
        'rsi', 'stoch_k', 'stoch_d', 'williams_r', 'roc', 'awesome',
        'bb_high', 'bb_mid', 'bb_low', 'bb_width', 'bb_pct', 'atr',
        'vwap', 'mfi', 'obv',
        'price_sma_20_ratio', 'price_sma_50_ratio',
        'volatility_10', 'volatility_20',
        'gap', 'hl_range'
    ]
    
    # Create target
    forecast_days = 5
    df['future_price'] = df['close'].shift(-forecast_days)
    df['return_target'] = (df['future_price'] / df['close']) - 1
    
    # Clean data
    df_clean = df.dropna(subset=feature_cols)
    df_train = df_clean[df_clean['return_target'].notna()].copy()
    df_predict = df_clean[df_clean['return_target'].isna()].copy()
    
    print(f"\nTraining data: {len(df_train)} rows")
    print(f"Data to predict: {len(df_predict)} rows")
    
    if len(df_train) == 0:
        print("No training data available!")
        return
    
    # Prepare features
    X_train = df_train[feature_cols]
    y_train = df_train['return_target']
    prices_train = df_train['close'].values
    
    # Train-test split
    split_idx = int(0.8 * len(X_train))
    X_train_split = X_train.iloc[:split_idx]
    X_test = X_train.iloc[split_idx:]
    y_train_split = y_train.iloc[:split_idx]
    y_test = y_train.iloc[split_idx:]
    prices_test = prices_train[split_idx:]
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_split)
    X_test_scaled = scaler.transform(X_test)
    
    # Train model
    print("\nTraining Random Forest model...")
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=15,
        min_samples_split=10,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train_scaled, y_train_split)
    
    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': feature_cols,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\n--- Top 10 Most Important Features ---")
    print(feature_importance.head(10).to_string(index=False))
    
    # Make predictions
    predicted_returns_test = model.predict(X_test_scaled)
    predicted_prices_test = prices_test * (1 + predicted_returns_test)
    actual_prices_test = prices_test * (1 + y_test)
    
    # Evaluate
    print("\n" + "="*50)
    print("MODEL PERFORMANCE")
    print("="*50)
    rmse = np.sqrt(mean_squared_error(y_test, predicted_returns_test))
    r2 = r2_score(y_test, predicted_returns_test)
    print(f"RMSE: {rmse:.6f} ({rmse*100:.2f}%)")
    print(f"R²:   {r2:.4f}")
    
    # Predict on latest data
    if len(df_predict) > 0:
        X_predict = df_predict[feature_cols]
        prices_predict = df_predict['close'].values
        dates_predict = df_predict.index
        
        X_predict_scaled = scaler.transform(X_predict)
        predicted_returns_latest = model.predict(X_predict_scaled)
        predicted_prices_latest = prices_predict * (1 + predicted_returns_latest)
        
        print("\n" + "="*50)
        print("LATEST PREDICTIONS")
        print("="*50)
        
        latest_predictions = pd.DataFrame({
            'date': dates_predict,
            'current_price': prices_predict,
            'predicted_return': predicted_returns_latest,
            'predicted_future_price': predicted_prices_latest
        })
        
        print(latest_predictions.tail(5).round(4).to_string(index=False))
    
    print("\n" + "="*50)
    print("COMPLETE!")
    print("="*50)


# ------------------------------
# 5. Additional Example: Fetching Multiple Stocks
# ------------------------------

@with_db_connection
def analyze_multiple_stocks(tickers, start_date='2022-01-01', **kwargs):
    """
    Example of fetching and analyzing multiple stocks in one connection.
    """
    db = kwargs.get('db')
    results = {}
    
    for ticker in tickers:
        print(f"\nProcessing {ticker}...")
        
        # Fetch data
        sql_eq = f"""
            SELECT ticker, dtts as date, open, high, low, close, volume
            FROM dbo.v_equity_price_adj 
            WHERE ticker='{ticker}' AND dtts >= '{start_date}'
            ORDER BY dtts
        """
        df = db.get_data_as_dataframe(sql_eq)
        
        if len(df) > 0:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            results[ticker] = df
            print(f"  ✓ Fetched {len(df)} rows for {ticker}")
    
    return results


# ------------------------------
# 6. Run the main function
# ------------------------------

if __name__ == "__main__":
    main()