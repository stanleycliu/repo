import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import ta
import warnings
warnings.filterwarnings('ignore')

# ------------------------------
# 1. Download historical stock data
# ------------------------------
import database.pg_database as pg
db= pg.PostgresDatabase()
sql_eq="""
select ticker, dtts as date, open, high, low, close, volume
from dbo.v_equity_price_adj where ticker='QQQ' 
and dtts >='2022-01-01'
order by 2 """
df_raw = db.get_data_as_dataframe(sql_eq)
db.close()
if df_raw['date'].dtype in ['int64', 'float64']:
    # If it's Unix timestamp (seconds since 1970-01-01)
    df_raw['date'] = pd.to_datetime(df_raw['date'], unit='s')
elif df_raw['date'].dtype == 'object':
    # If it's string format, try common formats
    try:
        df_raw['date'] = pd.to_datetime(df_raw['date'])
    except:
        # Try with explicit format if needed
        df_raw['date'] = pd.to_datetime(df_raw['date'], format='%Y-%m-%d')
else:
    # Already datetime, keep as is
    pass
df_raw.set_index('date', inplace=True)
print(f"Downloaded {len(df_raw)} days of data")
print(f"Date range: {df_raw.index[0].strftime('%Y-%m-%d')} to {df_raw.index[-1].strftime('%Y-%m-%d')}")
# ------------------------------
# 2. Calculate Technical Indicators using ta
# ------------------------------
print("\nCalculating technical indicators...")
df = df_raw.copy()

# Price features
macd = ta.trend.MACD(df['close'])
df['macd'] = macd.macd()
df['macd_signal'] = macd.macd_signal()
df['macd_diff'] = macd.macd_diff()

df['sma_10'] = ta.trend.sma_indicator(df['close'], window=10)
df['sma_20'] = ta.trend.sma_indicator(df['close'], window=20)
df['sma_50'] = ta.trend.sma_indicator(df['close'], window=50)
df['ema_12'] = ta.trend.ema_indicator(df['close'], window=12)
df['ema_26'] = ta.trend.ema_indicator(df['close'], window=26)

df['adx'] = ta.trend.ADXIndicator(df['high'], df['low'], df['close']).adx()

aroon = ta.trend.AroonIndicator(df['high'], df['low'])
df['aroon_up'] = aroon.aroon_up()
df['aroon_down'] = aroon.aroon_down()

# 2.2 Momentum Indicators
df['rsi'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()

stoch = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'])
df['stoch_k'] = stoch.stoch()
df['stoch_d'] = stoch.stoch_signal()

df['williams_r'] = ta.momentum.WilliamsRIndicator(df['high'], df['low'], df['close']).williams_r()
df['roc'] = ta.momentum.ROCIndicator(df['close'], window=12).roc()
df['awesome'] = ta.momentum.AwesomeOscillatorIndicator(df['high'], df['low']).awesome_oscillator()

# 2.3 Volatility Indicators
bb = ta.volatility.BollingerBands(df['close'], window=20, window_dev=2)
df['bb_high'] = bb.bollinger_hband()
df['bb_mid'] = bb.bollinger_mavg()
df['bb_low'] = bb.bollinger_lband()
df['bb_width'] = bb.bollinger_wband()
df['bb_pct'] = bb.bollinger_pband()

df['atr'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close']).average_true_range()

# 2.4 Volume Indicators
df['vwap'] = ta.volume.VolumeWeightedAveragePrice(df['high'], df['low'], df['close'], df['volume']).volume_weighted_average_price()
df['mfi'] = ta.volume.MFIIndicator(df['high'], df['low'], df['close'], df['volume']).money_flow_index()

# 2.5 Additional Custom Features
df['price_sma_20_ratio'] = df['close'] / df['sma_20']
df['price_sma_50_ratio'] = df['close'] / df['sma_50']
df['price_ema_12_ratio'] = df['close'] / ta.trend.ema_indicator(df['close'], window=12)
df['volatility_10'] = df['close'].pct_change().rolling(10).std()
df['volatility_20'] = df['close'].pct_change().rolling(20).std()
df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1)
df['hl_range'] = (df['high'] - df['low']) / df['close']

# ------------------------------
# 3. Define feature columns FIRST
# ------------------------------
feature_cols = [
    # Trend indicators
    'macd', 'macd_signal', 'macd_diff', 'sma_10', 'sma_20', 'sma_50', 
    'ema_12', 'ema_26',    'adx', 'aroon_up', 'aroon_down',    
    # Momentum indicators
    'rsi', 'stoch_k', 'stoch_d', 'williams_r', 'roc', 'awesome',    
    # Volatility indicators
    'bb_high', 'bb_mid', 'bb_low', 'bb_width', 'bb_pct', 'atr',    
    # Volume indicators
    'vwap', 'mfi',  
    # Custom features
    'price_sma_20_ratio', 'price_sma_50_ratio', 'price_ema_12_ratio',
    'volatility_10', 'volatility_20',
    'gap', 'hl_range']


# 4. Create target variable (returns)
forecast_days = 5
df['future_price'] = df['close'].shift(-forecast_days)
df['return_target'] = (df['future_price'] / df['close']) - 1

# ------------------------------
# 5. Clean data - Keep latest data for prediction
# ------------------------------
print("\nCleaning data...")

# First, remove rows with NaN from indicators
df_clean = df.dropna(subset=feature_cols)

# Split into training data (has target) and prediction data (no target)
df_train = df_clean[df_clean['return_target'].notna()].copy()
print("\n----------last 10 row data after cleaning----------")
print(df_train.tail)
df_predict = df_clean[df_clean['return_target'].isna()].copy()
print(df_predict.tail(10))

print(f"Training data: {len(df_train)} rows (has target)")
print(f"Data to predict: {len(df_predict)} rows (latest data, no target)")
if len(df_train) > 0:
    print(f"Latest date in training: {df_train.index[-1].strftime('%Y-%m-%d')}")
if len(df_predict) > 0:
    print(f"Latest date overall: {df_predict.index[-1].strftime('%Y-%m-%d')}")

# ------------------------------
# 6. Prepare features and target
# ------------------------------
X_train = df_train[feature_cols]
y_train = df_train['return_target']
prices_train = df_train['close'].values
dates_train = df_train.index

# For prediction (latest data)
X_predict = df_predict[feature_cols]
prices_predict = df_predict['close'].values
dates_predict = df_predict.index

print(f"\nFeatures: {len(feature_cols)} indicators")
print(f"Training samples: {len(X_train)}")
print(f"Prediction samples: {len(X_predict)}")

# ------------------------------
# 7. Train-test split (chronological) - ONLY on training data
# ------------------------------
SPLIT_RATIO = 0.9
split_idx = int(SPLIT_RATIO * len(X_train))
X_train_split = X_train.iloc[:split_idx]
X_test = X_train.iloc[split_idx:]
y_train_split = y_train.iloc[:split_idx]
y_test = y_train.iloc[split_idx:]
prices_test = prices_train[split_idx:]

print(f"\nTrain size: {len(X_train_split)}")
print(f"Test size: {len(X_test)}")
if len(X_train) > 0:
    print(f"Train period: {dates_train[0].strftime('%Y-%m-%d')} to {dates_train[split_idx-1].strftime('%Y-%m-%d')}")
    print(f"Test period: {dates_train[split_idx].strftime('%Y-%m-%d')} to {dates_train[-1].strftime('%Y-%m-%d')}")

# ------------------------------
# 8. Feature scaling
# ------------------------------
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_split)
X_test_scaled = scaler.transform(X_test)

# Also scale the prediction data
if len(X_predict) > 0:
    X_predict_scaled = scaler.transform(X_predict)
else:
    X_predict_scaled = None

# ------------------------------
# 9. Train Random Forest model
# ------------------------------
print("\nTraining Random Forest model...")
model = RandomForestRegressor(
    n_estimators=200,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=5,
    random_state=42,
    n_jobs=-1,
    verbose=0
)

model.fit(X_train_scaled, y_train_split)

# Feature importance
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)

print("\n--- Top 10 Most Important Features ---")
print(feature_importance.head(10).to_string(index=False))

# ------------------------------
# 10. Make predictions on test data
# ------------------------------
predicted_returns_test = model.predict(X_test_scaled)

# Convert returns to prices
predicted_prices_test = prices_test * (1 + predicted_returns_test)
actual_prices_test = prices_test * (1 + y_test)

# ------------------------------
# 11. Evaluation metrics on test data
# ------------------------------
print("\n" + "="*50)
print("MODEL PERFORMANCE ON TEST DATA")
print("="*50)

print(f"\n--- Returns ({forecast_days}-Day Forward) ---")
rmse_returns = np.sqrt(mean_squared_error(y_test, predicted_returns_test))
mae_returns = mean_absolute_error(y_test, predicted_returns_test)
r2_returns = r2_score(y_test, predicted_returns_test)

print(f"RMSE: {rmse_returns:.6f} ({rmse_returns*100:.2f}%)")
print(f"MAE:  {mae_returns:.6f} ({mae_returns*100:.2f}%)")
print(f"R²:   {r2_returns:.4f}")

print(f"\n--- Derived Prices ---")
rmse_prices = np.sqrt(mean_squared_error(actual_prices_test, predicted_prices_test))
mae_prices = mean_absolute_error(actual_prices_test, predicted_prices_test)
r2_prices = r2_score(actual_prices_test, predicted_prices_test)

print(f"RMSE: ${rmse_prices:.2f}")
print(f"MAE:  ${mae_prices:.2f}")
print(f"R²:   {r2_prices:.4f}")

# Directional accuracy
direction_actual = np.sign(y_test)
direction_pred = np.sign(predicted_returns_test)
direction_accuracy = np.mean(direction_actual == direction_pred)

print(f"\nDirectional Accuracy: {direction_accuracy:.2%}")

# ------------------------------
# 12. Display sample predictions from test set - FIXED
# ------------------------------
print("\n" + "="*50)
print("SAMPLE PREDICTIONS FROM TEST SET")
print("="*50)

# Fix: Convert to numpy array and use integer indices
sample_indices = np.random.choice(len(y_test), min(10, len(y_test)), replace=False)

# Create results using iloc for proper indexing
sample_results = pd.DataFrame({
    'date': dates_train[split_idx:][sample_indices],
    'current_price': prices_test[sample_indices],
    'actual_return': y_test.iloc[sample_indices].values,
    'predicted_return': predicted_returns_test[sample_indices],
    'actual_future_price': actual_prices_test[sample_indices],
    'predicted_future_price': predicted_prices_test[sample_indices],
})

print(sample_results.round(4).to_string(index=False))

# ------------------------------
# 13. PREDICT ON LATEST DATA
# ------------------------------
if len(X_predict) > 0:
    print("\n" + "="*50)
    print(f"PREDICTIONS ON LATEST {len(X_predict)} DAYS")
    print("="*50)
    
    # Predict returns on the latest data
    predicted_returns_latest = model.predict(X_predict_scaled)
    predicted_prices_latest = prices_predict * (1 + predicted_returns_latest)
    
    # Display predictions
    latest_predictions = pd.DataFrame({
        'date': dates_predict,
        'current_price': prices_predict,
        'predicted_return': predicted_returns_latest,
        'predicted_future_price': predicted_prices_latest,
        'return_percent': predicted_returns_latest * 100
    })
    
    print(latest_predictions.round(4).to_string(index=False))
    
    # Also show the most recent prediction separately
    print("\n" + "="*50)
    print("MOST RECENT PREDICTION (WHAT YOU NEED)")
    print("="*50)
    
    most_recent = latest_predictions.iloc[-1]
    print(f"Date: {most_recent['date'].strftime('%Y-%m-%d')}")
    print(f"Current Price: ${most_recent['current_price']:.2f}")
    print(f"Predicted {forecast_days}-Day Return: {most_recent['predicted_return']:.2%}")
    print(f"Predicted Future Price: ${most_recent['predicted_future_price']:.2f}")
    print(f"Predicted Change: ${most_recent['predicted_future_price'] - most_recent['current_price']:.2f}")

# 14. Save outputs
# Save feature importance
#feature_importance.to_csv('feature_importance.csv', index=False)
#print(f"\nFeature importance saved to 'feature_importance.csv'")
# Save test predictions
test_predictions_df = pd.DataFrame({
    'date': dates_train[split_idx:],
    'current_price': prices_test,
    'actual_return': y_test,
    'predicted_return': predicted_returns_test,
    'actual_future_price': actual_prices_test,
    'predicted_future_price': predicted_prices_test
})
#test_predictions_df.to_csv('test_predictions.csv', index=False)
#print("Test predictions saved to 'test_predictions.csv'")

# Save latest predictions
#if len(X_predict) > 0:
#    latest_predictions.to_csv('latest_predictions.csv', index=False)
#    print("Latest predictions saved to 'latest_predictions.csv'")

print("\n" + "="*50)
print("COMPLETE! Latest price data is now preserved for prediction.")
print("="*50)
