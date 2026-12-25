import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import ta
import warnings
warnings.filterwarnings('ignore')

# 1. Get data from db
import database.pg_database as pg
db= pg.PostgresDatabase()
sql_eq="""
select ticker, dtts as date, open, high, low, close, volume
from dbo.v_equity_price_adj where ticker='QQQ' 
and dtts >='2022-01-01'
order by 2 """
df_raw = db.get_data_as_dataframe(sql_eq)
db.close()
print("------------raw data from db ------------------")
print(df_raw.tail(10)   )

# 2. Calculate Technical Indicators using ta
print("\nCalculating technical indicators...")
df = df_raw.copy()

# 2.1 Trend Indicators
# MACD (Moving Average Convergence Divergence)
macd = ta.trend.MACD(df['close'])
df['macd'] = macd.macd()
df['macd_signal'] = macd.macd_signal()
df['macd_diff'] = macd.macd_diff()

# Moving Averages
df['sma_10'] = ta.trend.sma_indicator(df['close'], window=10)
df['sma_20'] = ta.trend.sma_indicator(df['close'], window=20)
df['sma_50'] = ta.trend.sma_indicator(df['close'], window=50)
df['ema_12'] = ta.trend.ema_indicator(df['close'], window=12)
df['ema_26'] = ta.trend.ema_indicator(df['close'], window=26)

# ADX (Average Directional Index)
df['adx'] = ta.trend.ADXIndicator(df['high'], df['low'], df['close']).adx()

# Aroon
aroon = ta.trend.AroonIndicator(df['high'], df['low'])
df['aroon_up'] = aroon.aroon_up()
df['aroon_down'] = aroon.aroon_down()

# 2.2 Momentum Indicators
# RSI (Relative Strength Index)
df['rsi'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()

# Stochastic Oscillator
stoch = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'])
df['stoch_k'] = stoch.stoch()
df['stoch_d'] = stoch.stoch_signal()

# Williams %R
df['williams_r'] = ta.momentum.WilliamsRIndicator(df['high'], df['low'], df['close']).williams_r()

# ROC (Rate of Change)
df['roc'] = ta.momentum.ROCIndicator(df['close'], window=12).roc()
# Awesome Oscillator
df['awesome'] = ta.momentum.AwesomeOscillatorIndicator(df['high'], df['low']).awesome_oscillator()

# 2.3 Volatility Indicators
# Bollinger Bands
bb = ta.volatility.BollingerBands(df['close'], window=20, window_dev=2)
df['bb_high'] = bb.bollinger_hband()
df['bb_mid'] = bb.bollinger_mavg()
df['bb_low'] = bb.bollinger_lband()
df['bb_width'] = bb.bollinger_wband()
df['bb_pct'] = bb.bollinger_pband()

# Average True Range (ATR)
df['atr'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close']).average_true_range()

# 2.4 Volume Indicators
# Volume Weighted Average Price (VWAP)
df['vwap'] = ta.volume.VolumeWeightedAveragePrice(df['high'], df['low'], df['close'], df['volume']).volume_weighted_average_price()

# Money Flow Index (MFI)
df['mfi'] = ta.volume.MFIIndicator(df['high'], df['low'], df['close'], df['volume']).money_flow_index()

# On-Balance Volume (OBV)
df['obv'] = ta.volume.OnBalanceVolumeIndicator(df['close'], df['volume']).on_balance_volume()

# 2.5 Additional Custom Features
# Price to moving average ratios
df['price_sma_20_ratio'] = df['close'] / df['sma_20']
df['price_sma_50_ratio'] = df['close'] / df['sma_50']

# Volatility (daily returns std)
df['volatility_10'] = df['close'].pct_change().rolling(10).std()
df['volatility_20'] = df['close'].pct_change().rolling(20).std()

# Gap from previous close
#df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1)
# High-Low range
df['hl_range'] = (df['high'] - df['low']) / df['close']

# 3. Create target variable (returns)
# Use 5-day forward return as target
forecast_days = 5
df['future_price'] = df['close'].shift(-forecast_days)
df['return_target'] = (df['future_price'] / df['close']) - 1

# 4. Clean data (remove NaN values)

print("\n----------data before cleaning----------")
print(df.tail(10))
print("\nCleaning data...")
# Drop rows with NaN values (from indicators and shift)
df_clean = df.dropna()

df_clean.set_index('date', inplace=True)
print(f"After cleaning: {len(df_clean)} rows")
print(df_clean.tail(10))

# 5. Prepare features and target
# Select features (exclude price columns and target)
feature_cols = [  # Trend indicators
    'macd', 'macd_signal', 'macd_diff',
    'sma_10', 'sma_20', 'sma_50', 'ema_12', 'ema_26',  'adx',
    # Momentum indicators
    'rsi', 'stoch_k', 'stoch_d', 'williams_r', 'roc', 'awesome',    
    # Volatility indicators
    'bb_high', 'bb_mid', 'bb_low', 'bb_width', 'bb_pct', 'atr',    
    # Volume indicators
    'vwap', 'mfi',     
    # Custom features
    'price_sma_20_ratio','volatility_10']
X = df_clean[feature_cols]
y = df_clean['return_target']
current_prices = df_clean['close'].values

print(f"\nFeatures: {len(feature_cols)} indicators")
print(f"Samples: {len(X)}")

# ------------------------------
# 6. Train-test split (chronological)
# ------------------------------
SPLIT_RATIO =0.9
split_idx = int(SPLIT_RATIO * len(X))
X_train = X.iloc[:split_idx]
X_test = X.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test = y.iloc[split_idx:]
prices_train = current_prices[:split_idx]

x_pred = df[feature_cols].iloc[-20:]  # Last 20 days for prediction
y_pred = df['return_target'].iloc[-20:]  # Corresponding target values
price_prd = df['close'].iloc[-20:]  # Corresponding prices
prices_test = current_prices[split_idx:]

print(f"\nTrain size: {len(X_train)}")
print(f"Test size: {len(X_test)}")
print(f"Train period: {df_clean.index[0]} to {df_clean.index[split_idx-1]}")
print(f"Test period: {df_clean.index[split_idx]} to {df_clean.index[-1]}")

# 7. Feature scaling
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
x_pred_scaled = scaler.transform(x_pred)

# 8. Train Random Forest model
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

model.fit(X_train_scaled, y_train)

# Feature importance
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)

print("\n--- Top 10 Most Important Features ---")
print(feature_importance.head(10).to_string(index=False))

# 9. Make predictions
predicted_returns = model.predict(X_test_scaled)
pred_predicted_returns = model.predict(x_pred_scaled)
# Convert returns to prices
predicted_prices = prices_test * (1 + predicted_returns)
actual_prices = prices_test * (1 + y_test)
predicted_future_prices = price_prd * (1 + pred_predicted_returns)
print([type(pred_predicted_returns),type(predicted_future_prices)])
print("\nPredictions made for test set and last 20 days.")
print( predicted_future_prices)

# ------------------------------
# 10. Evaluation metrics
# ------------------------------
print("\n" + "="*50)
print("MODEL PERFORMANCE")
print("="*50)

print(f"\n--- Returns (5-Day Forward) ---")
rmse_returns = np.sqrt(mean_squared_error(y_test, predicted_returns))
mae_returns = mean_absolute_error(y_test, predicted_returns)
r2_returns = r2_score(y_test, predicted_returns)

print(f"RMSE: {rmse_returns:.6f} ({rmse_returns*100:.2f}%)")
print(f"MAE:  {mae_returns:.6f} ({mae_returns*100:.2f}%)")
print(f"R²:   {r2_returns:.4f}")

print(f"\n--- Derived Prices ---")
rmse_prices = np.sqrt(mean_squared_error(actual_prices, predicted_prices))
mae_prices = mean_absolute_error(actual_prices, predicted_prices)
r2_prices = r2_score(actual_prices, predicted_prices)

print(f"RMSE: ${rmse_prices:.2f}")
print(f"MAE:  ${mae_prices:.2f}")
print(f"R²:   {r2_prices:.4f}")

# Directional accuracy
direction_actual = np.sign(y_test)
direction_pred = np.sign(predicted_returns)
direction_accuracy = np.mean(direction_actual == direction_pred)

print(f"\nDirectional Accuracy: {direction_accuracy:.2%}")

# ------------------------------
# 11. Display sample predictions
# ------------------------------
print("\n" + "="*50)
print("SAMPLE PREDICTIONS (Last 10 Test Days)")
print("="*50)

sample_results = pd.DataFrame({
    'date': df_clean.index[split_idx:][-10:],
    'current_price': prices_test[-10:],
    'actual_return': y_test[-10:],
    'predicted_return': predicted_returns[-10:],
    'actual_future_price': actual_prices[-10:],
    'predicted_future_price': predicted_prices[-10:],
    'direction_correct': direction_actual[-10:] == direction_pred[-10:]
})

print(sample_results.round(4).to_string(index=False))

# 12. Out-of-sample prediction
print("\n" + "="*50)
print("OUT-OF-SAMPLE PREDICTION EXAMPLE")
print("="*50)

# Get the most recent available data point
latest_data = X.iloc[[-1]]
latest_data_scaled = scaler.transform(latest_data)
latest_price = current_prices[-1]
latest_date = df_clean.index[-1]

predicted_return = model.predict(latest_data_scaled)[0]
predicted_price = latest_price * (1 + predicted_return)

print(f"Current Price: ${latest_price:.2f}")
print(f"Predicted {forecast_days}-Day Return: {predicted_return:.2%}")
print(f"Predicted Future Price: ${predicted_price:.2f}")

# 14. Optional: Save predictions
predictions_df = pd.DataFrame({
    'date': df_clean.index[split_idx:],
    'current_price': prices_test,
    'actual_return': y_test,
    'predicted_return': predicted_returns,
    'actual_future_price': actual_prices,
    'predicted_future_price': predicted_prices
})
predictions_df.to_csv(r'C:\data\predictions.csv', index=False)
print("Predictions saved to 'predictions.csv'")

print("\n" + "="*50)
print("COMPLETE!")
print("="*50)