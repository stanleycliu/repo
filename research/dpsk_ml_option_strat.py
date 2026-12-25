"""
How to Use This for Option Trading:
1. Key Outputs for Each Threshold:
python
Day 1:
  Expected Return: 0.45%        # Expected SPY return
  Expected Min: -0.32%          # Expected minimum price
  Probability of Surviving 1%: 91.2%  # Probability SPY stays above -1%
  Probability of Breach: 8.8%   # Probability of hitting strike
  Signal: SELL PUT              # Trading recommendation
  Suggested Position Size: 2.1% # Kelly-based position sizing
  Estimated Premium: 12.3 bps   # Estimated premium ($1.23 per $100)
  Risk Level: MEDIUM            # Risk assessment
2. Trading Signals Explained:
Signal	Meaning	Action
STRONG SELL PUT	>95% survival, good premium	Sell with confidence
SELL PUT	90-95% survival	Good risk/reward
CAUTIOUS SELL PUT	85-90% survival	Consider with smaller size
CONSIDER SELL PUT	80-85% survival	Only if premium is high
AVOID - HIGH RISK	<60% survival	Do not sell
NEUTRAL - WAIT	Borderline	Wait for better opportunity
3. Position Sizing (Kelly Criterion):
python
# Example output
Position_Size_Pct = 2.1%  # Suggested % of portfolio

# This means if you have $10,000 portfolio:
# Position size = $10,000 * 2.1% = $210
# Number of contracts = $210 / ($strike * 100 * delta)
4. Premium Estimation:
python
Est_Premium_Bps = 12.3  # 12.3 basis points
# For $100 notional:
# Premium = $100 * 0.00123 = $0.123 per share
# For 1 contract (100 shares): $12.30
5. Practical Trading Workflow:
python
# 1. Get latest data
latest_data = get_latest_spy_data()

# 2. Evaluate different strikes
thresholds = [-0.5, -1.0, -1.5, -2.0]
for threshold in thresholds:
    probs = model.predict_options_probabilities(latest_data, thresholds=[threshold])
    signals = model.generate_option_trading_signals(probs, threshold=threshold)
    
    # 3. Filter for best trades
    if signals['Signal'].iloc[0] in ['STRONG SELL PUT', 'SELL PUT']:
        print(f"Sell {abs(threshold)}% OTM Put")
        print(f"Probability of success: {signals['Prob_Survive'].iloc[0]:.1%}")
        print(f"Position size: {signals['Position_Size_Pct'].iloc[0]:.1%}")
6. Risk Management Rules:
python
# Minimum survival probability
MIN_SURVIVAL_PROB = 0.85  # 85%

# Maximum position size (Kelly half)
MAX_POSITION_SIZE = 0.05  # 5% of portfolio

# Stop loss: If SPY drops to strike + 0.5%
STOP_LOSS = threshold + 0.5

# Rules
if prob_survive >= 0.85 and expected_min > threshold:
    if prob_survive >= 0.95:
        size = min(0.05, kelly * 0.5)  # 5% max
    else:
        size = min(0.03, kelly * 0.3)  # 3% max
else:
    size = 0  # No trade
7. Example Trading Decision:
text
Current SPY Price: $450.00

Threshold Analysis:
┌─────────────┬────────────┬──────────┬──────────┬─────────────┐
│ Strike      │ Survival   │ Signal   │ Premium  │ Position    │
├─────────────┼────────────┼──────────┼──────────┼─────────────┤
│ -0.5% ($447.75)│ 94.3%     │ SELL     │ 8.5 bps  │ 3.0%        │
│ -1.0% ($445.50)│ 91.2%     │ SELL     │ 12.3 bps │ 2.1%        │
│ -1.5% ($443.25)│ 87.8%     │ CAUTIOUS │ 15.1 bps │ 1.5%        │
│ -2.0% ($441.00)│ 82.1%     │ CONSIDER │ 18.2 bps │ 1.0%        │
└─────────────┴────────────┴──────────┴──────────┴─────────────┘

Recommendation: 
✅ Sell -1.0% OTM Put at $445.50 strike
   - 91.2% probability of success
   - Collect $12.30 premium per contract
   - Position size: 2.1% of portfolio
   - Risk level: MEDIUM
   - Expected P&L: $12.30 - (breach_prob * max_loss)
This model gives you a complete framework for selling OTM puts with:

Probability-based decisions (not just gut feeling)

Optimal position sizing (Kelly criterion)

Risk assessment for each trade

Premium estimation to evaluate if it's worth it

Multiple strike analysis to pick the best risk/reward
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import TimeSeriesSplit, RandomizedSearchCV
from sklearn.preprocessing import RobustScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, log_loss
from scipy.stats import norm
from ta import add_all_ta_features
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.trend import MACD, EMAIndicator, SMAIndicator, ADXIndicator
from ta.volume import VolumeWeightedAveragePrice, OnBalanceVolumeIndicator
import warnings
warnings.filterwarnings('ignore')

class SPYOptionsProbabilityModel:
    def __init__(self, forecast_days=5, n_estimators=500, max_depth=20):
        self.forecast_days = forecast_days
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.scaler = RobustScaler()
        self.models = {}
        self.feature_importance = {}
        self.is_fitted = False
        self.label_encoders = {}
        self.training_features = None
        self.X_encoded_columns = None
        self.feature_names = None
        
    def add_basic_features(self, df):
        df = df.copy()
        
        df['daily_range'] = (df['high'] - df['low']) / df['close'] * 100
        df['daily_return'] = (df['close'] - df['open']) / df['open'] * 100
        df['body_size'] = abs(df['close'] - df['open']) / df['close'] * 100
        df['upper_wick'] = (df['high'] - df[['close', 'open']].max(axis=1)) / df['close'] * 100
        df['lower_wick'] = (df[['close', 'open']].min(axis=1) - df['low']) / df['close'] * 100
        
        for period in [5, 10, 20, 50]:
            df[f'sma_{period}'] = df['close'].rolling(period).mean()
            df[f'dist_sma_{period}'] = (df['close'] / df[f'sma_{period}'] - 1) * 100
            df[f'ema_{period}'] = df['close'].ewm(span=period, adjust=False).mean()
            df[f'dist_ema_{period}'] = (df['close'] / df[f'ema_{period}'] - 1) * 100
        
        df['atr_14'] = self.calculate_atr(df, 14)
        df['atr_14_pct'] = df['atr_14'] / df['close'] * 100
        
        for std in [2, 2.5]:
            df['bb_middle'] = df['close'].rolling(20).mean()
            bb_std = df['close'].rolling(20).std()
            df[f'bb_upper_{std}'] = df['bb_middle'] + std * bb_std
            df[f'bb_lower_{std}'] = df['bb_middle'] - std * bb_std
            df[f'bb_width_{std}'] = (df[f'bb_upper_{std}'] - df[f'bb_lower_{std}']) / df['bb_middle'] * 100
        
        df['rsi_14'] = self.calculate_rsi(df['close'], 14)
        df['volume_ma_20'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma_20']
        df['high_low_ratio'] = df['high'] / df['low'] - 1
        df['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)
        
        for window in [5, 10, 20]:
            df[f'return_std_{window}'] = df['daily_return'].rolling(window).std()
            df[f'return_mean_{window}'] = df['daily_return'].rolling(window).mean()
            df[f'return_max_{window}'] = df['daily_return'].rolling(window).max()
            df[f'return_min_{window}'] = df['daily_return'].rolling(window).min()
        
        df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
        df['gap_size'] = np.abs(df['gap'])
        df['is_gap_up'] = (df['gap'] > 0.5).astype(int)
        df['is_gap_down'] = (df['gap'] < -0.5).astype(int)
        df['roc_5'] = df['close'].pct_change(5) * 100
        df['roc_10'] = df['close'].pct_change(10) * 100
        df['range_ma_5'] = df['daily_range'].rolling(5).mean()
        df['range_ma_20'] = df['daily_range'].rolling(20).mean()
        df['range_clustering'] = df['range_ma_5'] / df['range_ma_20']
        df['volatility_regime'] = df['atr_14_pct'] / df['atr_14_pct'].rolling(50).mean()
        
        if 'date' in df.columns:
            df['day_of_week'] = df['date'].dt.dayofweek
            df['month'] = df['date'].dt.month
            df['quarter'] = df['date'].dt.quarter
            df['day_of_year'] = df['date'].dt.dayofyear
        
        return df.dropna()
    
    def calculate_atr(self, df, period):
        high = df['high']
        low = df['low']
        close = df['close']
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        return atr
    
    def calculate_rsi(self, prices, period=14):
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def add_all_ta_features_custom(self, df):
        df = df.copy()
        
        date_col = None
        if 'date' in df.columns:
            date_col = df['date']
            df = df.drop('date', axis=1)
        
        try:
            df = add_all_ta_features(
                df, 
                open="open", 
                high="high", 
                low="low", 
                close="close", 
                volume="volume",
                fillna=True
            )
            try:
                vwap = VolumeWeightedAveragePrice(high=df['high'], low=df['low'], close=df['close'], volume=df['volume'])
                df['vwap'] = vwap.vwap
                df['vwap_dist'] = (df['close'] / df['vwap'] - 1) * 100
            except:
                pass
            try:
                adx = ADXIndicator(high=df['high'], low=df['low'], close=df['close'], window=14)
                df['adx'] = adx.adx()
            except:
                pass
            df = self.add_basic_features(df)
        except Exception as e:
            print(f"Warning: ta package failed ({e}), using basic features only")
            df = self.add_basic_features(df)
        
        if date_col is not None:
            df['date'] = date_col
        
        return df.dropna()
    
    def create_options_targets(self, df, thresholds=[-0.5, -1.0, -1.5, -2.0, -3.0]):
        if df is None or df.empty:
            return pd.DataFrame()
        
        targets = {}
        for days in range(1, self.forecast_days + 1):
            future_close = df['close'].shift(-days)
            current_close = df['close']
            pct_change = (future_close / current_close - 1) * 100
            targets[f'expected_return_{days}d'] = pct_change
            
            for threshold in thresholds:
                target_name = f'survived_{abs(threshold)}pct_{days}d'
                targets[target_name] = (pct_change > threshold).astype(int)
            
            if days > 1:
                min_price = df['low'].rolling(days).min().shift(-days)
                max_drawdown = (min_price / current_close - 1) * 100
                targets[f'max_drawdown_{days}d'] = max_drawdown
            
            targets[f'expected_min_{days}d'] = (df['low'].rolling(days).min().shift(-days) / df['close'] - 1) * 100
        
        return pd.DataFrame(targets)
    
    def create_features_and_targets(self, df, for_training=True):
        if df is None or df.empty:
            return pd.DataFrame(), {}
        
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            print(f"Error: Missing columns: {missing_cols}")
            return pd.DataFrame(), {}
        
        date_col = None
        if 'date' in df.columns:
            date_col = df['date']
        
        df = self.add_all_ta_features_custom(df)
        if df.empty:
            return pd.DataFrame(), {}
        
        target_df = self.create_options_targets(df)
        
        exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'date']
        feature_cols = [col for col in df.columns if col not in exclude_cols and not col.startswith('Unnamed')]
        
        df_clean = df[feature_cols].copy()
        if df_clean.empty:
            return pd.DataFrame(), {}
        
        nunique = df_clean.nunique()
        df_clean = df_clean.loc[:, nunique > 1]
        feature_cols = df_clean.columns.tolist()
        
        if not feature_cols:
            return pd.DataFrame(), {}
        
        combined = pd.concat([df_clean, target_df], axis=1).dropna()
        if combined.empty:
            return pd.DataFrame(), {}
        
        X = combined[feature_cols]
        y_dict = {col: combined[col] for col in target_df.columns}
        
        if for_training:
            self.feature_names = feature_cols
            self.training_features = feature_cols
        
        return X, y_dict
    
    def encode_categorical_features(self, X, fit=True):
        X_encoded = X.copy()
        for col in X_encoded.columns:
            if pd.api.types.is_datetime64_any_dtype(X_encoded[col]):
                X_encoded[col] = X_encoded[col].astype('int64') // 10**9
                continue
            
            if X_encoded[col].dtype == 'object':
                if fit:
                    le = LabelEncoder()
                    X_encoded[col] = X_encoded[col].fillna('Unknown').astype(str)
                    X_encoded[col] = le.fit_transform(X_encoded[col])
                    self.label_encoders[col] = le
                else:
                    if col in self.label_encoders:
                        le = self.label_encoders[col]
                        X_encoded[col] = X_encoded[col].fillna('Unknown').astype(str)
                        known_labels = set(le.classes_)
                        X_encoded[col] = X_encoded[col].apply(
                            lambda x: x if x in known_labels else 'Unknown'
                        )
                        X_encoded[col] = le.transform(X_encoded[col])
                    else:
                        X_encoded = X_encoded.drop(columns=[col])
            
            elif pd.api.types.is_categorical_dtype(X_encoded[col]):
                X_encoded[col] = X_encoded[col].astype(str)
                if fit:
                    le = LabelEncoder()
                    X_encoded[col] = le.fit_transform(X_encoded[col])
                    self.label_encoders[col] = le
                else:
                    if col in self.label_encoders:
                        le = self.label_encoders[col]
                        X_encoded[col] = X_encoded[col].fillna('Unknown').astype(str)
                        known_labels = set(le.classes_)
                        X_encoded[col] = X_encoded[col].apply(
                            lambda x: x if x in known_labels else 'Unknown'
                        )
                        X_encoded[col] = le.transform(X_encoded[col])
                    else:
                        X_encoded = X_encoded.drop(columns=[col])
        
        return X_encoded
    
    def train_models(self, X, y_dict, tune_hyperparams=True):
        if X is None or X.empty:
            raise ValueError("No training data available")
        if not y_dict:
            raise ValueError("No target variables available")
        
        print(f"Training with {X.shape[0]} samples and {X.shape[1]} features")
        
        self.training_features = X.columns.tolist()
        X_encoded = self.encode_categorical_features(X, fit=True)
        self.X_encoded_columns = X_encoded.columns.tolist()
        
        X_array = X_encoded.values.astype(np.float64)
        X_array = np.nan_to_num(X_array, nan=0.0, posinf=0.0, neginf=0.0)
        X_scaled = self.scaler.fit_transform(X_array)
        
        for target_name, y in y_dict.items():
            is_classification = 'survived' in target_name.lower()
            print(f"\n{'='*60}")
            print(f"Training model for: {target_name} ({'Classification' if is_classification else 'Regression'})")
            print(f"{'='*60}")
            
            y_array = y.values if isinstance(y, pd.Series) else np.array(y)
            y_array = np.nan_to_num(y_array, nan=0.0)
            
            SPLIT_RATIO =0.95
            split_idx = int(len(X_scaled) * SPLIT_RATIO)
            X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
            y_train, y_test = y_array[:split_idx], y_array[split_idx:]
            
            if is_classification:
                model = RandomForestClassifier(
                    n_estimators=self.n_estimators,
                    max_depth=self.max_depth,
                    random_state=42,
                    n_jobs=-1
                )
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                y_pred_proba = model.predict_proba(X_test)[:, 1]
                accuracy = accuracy_score(y_test, y_pred)
                log_loss_val = log_loss(y_test, y_pred_proba)
                print(f"Accuracy: {accuracy:.4f}, Log Loss: {log_loss_val:.4f}")
                self.models[target_name] = {'model': model, 'is_classification': True}
            else:
                if tune_hyperparams:
                    model = self.hyperparameter_tuning(X_train, y_train)
                else:
                    model = RandomForestRegressor(
                        n_estimators=self.n_estimators,
                        max_depth=self.max_depth,
                        random_state=42,
                        n_jobs=-1
                    )
                    model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                mae = mean_absolute_error(y_test, y_pred)
                rmse = np.sqrt(mean_squared_error(y_test, y_pred))
                r2 = r2_score(y_test, y_pred)
                print(f"MAE: {mae:.4f}, RMSE: {rmse:.4f}, R²: {r2:.4f}")
                self.models[target_name] = {'model': model, 'is_classification': False}
            
            if hasattr(model, 'feature_importances_'):
                importance = pd.DataFrame({
                    'feature': X_encoded.columns,
                    'importance': model.feature_importances_
                }).sort_values('importance', ascending=False)
                self.feature_importance[target_name] = importance
        
        self.is_fitted = True
        return self.models
    
    def hyperparameter_tuning(self, X_train, y_train):
        param_dist = {
            'n_estimators': [100, 200, 300],
            'max_depth': [10, 15, 20],
            'min_samples_split': [2, 5, 10],
        }
        rf = RandomForestRegressor(random_state=42, n_jobs=-1)
        random_search = RandomizedSearchCV(
            rf, param_dist, n_iter=10, cv=3,
            scoring='neg_mean_absolute_error', random_state=42, n_jobs=-1
        )
        random_search.fit(X_train, y_train)
        return random_search.best_estimator_
    
    def predict_options_probabilities(self, latest_data_df, thresholds=[-0.5, -1.0, -1.5, -2.0, -3.0]):
        if not self.is_fitted:
            raise ValueError("Model must be trained before making predictions")
        
        try:
            X_latest, _ = self.create_features_and_targets(latest_data_df, for_training=False)
        except Exception as e:
            print(f"Error creating features: {e}")
            X_latest = self.create_fallback_features(latest_data_df)
        
        if X_latest is None or X_latest.empty:
            X_latest = self.create_fallback_features(latest_data_df)
        
        if X_latest is None or X_latest.empty:
            raise ValueError("Cannot generate features from latest data")
        
        X_latest = X_latest.iloc[-1:].copy()
        
        if self.training_features is not None:
            for col in self.training_features:
                if col not in X_latest.columns:
                    X_latest[col] = 0
            X_latest = X_latest[self.training_features]
        
        X_latest_encoded = self.encode_categorical_features(X_latest, fit=False)
        
        if self.X_encoded_columns is not None:
            for col in self.X_encoded_columns:
                if col not in X_latest_encoded.columns:
                    X_latest_encoded[col] = 0
            X_latest_encoded = X_latest_encoded[self.X_encoded_columns]
        
        X_latest_array = X_latest_encoded.values.astype(np.float64)
        X_latest_array = np.nan_to_num(X_latest_array, nan=0.0, posinf=0.0, neginf=0.0)
        
        if X_latest_array.shape[1] == 0:
            raise ValueError("No features available for prediction")
        
        X_latest_scaled = self.scaler.transform(X_latest_array.reshape(1, -1))
        
        results = []
        current_price = latest_data_df['close'].iloc[-1]
        
        for day in range(1, self.forecast_days + 1):
            day_result = {'Day': day, 'Current_Price': current_price}
            
            return_target = f'expected_return_{day}d'
            if return_target in self.models:
                pred = self.models[return_target]['model'].predict(X_latest_scaled)[0]
                day_result['Expected_Return_Pct'] = pred
                day_result['Expected_Price'] = current_price * (1 + pred / 100)
            
            min_target = f'expected_min_{day}d'
            if min_target in self.models:
                pred_min = self.models[min_target]['model'].predict(X_latest_scaled)[0]
                day_result['Expected_Min_Pct'] = pred_min
                day_result['Expected_Min_Price'] = current_price * (1 + pred_min / 100)
            
            drawdown_target = f'max_drawdown_{day}d'
            if drawdown_target in self.models:
                day_result['Max_Drawdown_Pct'] = self.models[drawdown_target]['model'].predict(X_latest_scaled)[0]
            
            for threshold in thresholds:
                target_name = f'survived_{abs(threshold)}pct_{day}d'
                threshold_price = current_price * (1 + threshold / 100)
                
                if target_name in self.models:
                    prob_survive = self.models[target_name]['model'].predict_proba(X_latest_scaled)[0, 1]
                    prob_breach = 1 - prob_survive
                else:
                    std_ret = day_result.get('Expected_Return_Pct', 0) * 0.5
                    if std_ret == 0:
                        std_ret = 0.5
                    z_score = (threshold - day_result.get('Expected_Return_Pct', 0)) / std_ret
                    prob_survive = norm.cdf(z_score)
                    prob_breach = 1 - prob_survive
                
                day_result[f'Prob_Survive_{abs(threshold)}pct'] = prob_survive
                day_result[f'Prob_Breach_{abs(threshold)}pct'] = prob_breach
                day_result[f'Threshold_Price_{abs(threshold)}pct'] = threshold_price
            
            results.append(day_result)
        
        return pd.DataFrame(results)
    
    def generate_option_trading_signals(self, probabilities_df, threshold=-1.0, 
                                        min_prob=0.85, max_prob_to_sell=0.95):
        """Generate option trading signals based on probability analysis"""
        if probabilities_df.empty:
            return pd.DataFrame()
        
        signals = probabilities_df.copy()
        
        prob_col = f'Prob_Survive_{abs(threshold)}pct'
        breach_col = f'Prob_Breach_{abs(threshold)}pct'
        
        if prob_col not in signals.columns:
            print(f"Warning: No probability data for {threshold}% threshold")
            return signals
        
        # Calculate implied premium
        signals['Implied_Premium'] = signals[breach_col] * 100
        
        # Kelly Criterion for position sizing
        signals['Kelly_Fraction'] = signals.apply(
            lambda row: self.calculate_kelly_fraction(
                row[prob_col], 
                row.get('Expected_Return_Pct', 0) / abs(threshold) if abs(threshold) > 0 else 1
            ), axis=1
        )
        
        # Position sizing (1-5% of portfolio)
        signals['Position_Size_Pct'] = np.clip(signals['Kelly_Fraction'] * 0.5, 0.01, 0.05)
        
        # Generate trading signal
        def generate_signal(row):
            prob = row[prob_col]
            expected_min = row.get('Expected_Min_Pct', -10)
            
            if prob >= min_prob and expected_min > threshold:
                if prob >= 0.95:
                    return 'STRONG SELL PUT'
                elif prob >= 0.90:
                    return 'SELL PUT'
                elif prob >= 0.85:
                    return 'CAUTIOUS SELL PUT'
                else:
                    return 'CONSIDER SELL PUT'
            elif prob >= 0.80 and expected_min > threshold * 1.5:
                return 'CONSIDER SELL PUT'
            elif prob < 0.60 or expected_min < threshold * 1.5:
                return 'AVOID - HIGH RISK'
            else:
                return 'NEUTRAL - WAIT'
        
        signals['Signal'] = signals.apply(generate_signal, axis=1)
        signals['Confidence'] = np.clip(signals[prob_col] * 100, 0, 100)
        
        # Risk assessment
        def assess_risk(row, threshold_val):
            prob = row[prob_col]
            min_price = row.get('Expected_Min_Pct', -10)
            
            if prob >= 0.95 and min_price > threshold_val:
                return 'LOW'
            elif prob >= 0.85 and min_price > threshold_val * 1.2:
                return 'MEDIUM-LOW'
            elif prob >= 0.80:
                return 'MEDIUM'
            elif prob >= 0.70:
                return 'MEDIUM-HIGH'
            else:
                return 'HIGH'
        
        signals['Risk_Level'] = signals.apply(lambda row: assess_risk(row, threshold), axis=1)
        
        # Premium estimate
        signals['Est_Premium_Bps'] = signals[breach_col] * 100 * 0.8
        signals['Est_Premium_Dollars'] = signals['Est_Premium_Bps'] / 10000 * 100
        
        # Breakeven probability
        signals['Breakeven_Prob'] = signals.apply(
            lambda row: self.calculate_breakeven_probability(
                row.get('Est_Premium_Bps', 0) / 100,
                abs(threshold),
                threshold
            ), axis=1
        )
        
        # Final recommendation
        def final_recommendation(row):
            prob = row[prob_col]
            breakeven = row['Breakeven_Prob']
            signal = row['Signal']
            
            if prob < breakeven:
                return f"{signal} (NOT RECOMMENDED - Prob < Breakeven)"
            elif signal in ['STRONG SELL PUT', 'SELL PUT']:
                return f"{signal} (Recommended)"
            else:
                return signal
        
        signals['Final_Recommendation'] = signals.apply(final_recommendation, axis=1)
        
        return signals
    
    def calculate_kelly_fraction(self, win_prob, odds):
        if odds <= 0 or win_prob <= 0 or win_prob >= 1:
            return 0
        loss_prob = 1 - win_prob
        kelly = (win_prob * odds - loss_prob) / odds
        return max(0, min(kelly, 1))
    #minimum probability of success needed for a trade to be profitable in the long run
    def calculate_breakeven_probability(self, premium_received, max_loss, threshold=-1.0):
        if max_loss <= 0:
            return 1.0
        breakeven_prob = 1 - (premium_received / max_loss)
        return max(0, min(breakeven_prob, 1))
    
    def create_fallback_features(self, df):
        try:
            df = df.tail(50).copy()
            features = pd.DataFrame()
            features['daily_range'] = (df['high'] - df['low']) / df['close'] * 100
            features['daily_return'] = (df['close'] - df['open']) / df['open'] * 100
            features['close_ma_5'] = df['close'].rolling(5).mean()
            features['close_ma_20'] = df['close'].rolling(20).mean()
            features['volume_ratio'] = df['volume'] / df['volume'].rolling(20).mean()
            features['atr'] = (df['high'] - df['low']).rolling(14).mean() / df['close'] * 100
            features['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)
            features['return_std_5'] = features['daily_return'].rolling(5).std()
            features['return_mean_5'] = features['daily_return'].rolling(5).mean()
            features['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
            
            if 'date' in df.columns:
                features['day_of_week'] = df['date'].dt.dayofweek
                features['month'] = df['date'].dt.month
            
            return features.dropna()
        except Exception as e:
            print(f"Error creating fallback features: {e}")
            return pd.DataFrame()

# Complete usage example
def main():
    print("Loading data...")    
    try:
        import database.pg_database as pg
        db= pg.PostgresDatabase()
        sql_eq="""
        select dtts as date, open, high, low,close, volume 
        from dbo.ohlcv where entity_id =3 and dtts >'2020-01-01'
        order by 1 """
        df = db.get_data_as_dataframe(sql_eq)
        db.close()
        # Convert column names to lowercase
        df.columns = df.columns.str.lower()
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        print(f"Loaded {len(df)} rows of data")
        print(f"Columns: {df.columns.tolist()}")
    except Exception as e:
        print(f"Error loading data: {e}")
        print("Generating sample data...")
        np.random.seed(42)
        dates = pd.date_range('2018-01-01', periods=1500, freq='D')
        
        base_price = 250
        returns = np.random.randn(len(dates)) * 0.01
        
        for i in range(100, len(returns), 200):
            returns[i:i+50] *= 2.0
        
        for i in range(300, 500):
            returns[i] += 0.002
        
        for i in range(800, 950):
            returns[i] -= 0.002
        
        price = base_price * np.exp(np.cumsum(returns))
        close = price
        high = close * (1 + np.abs(np.random.randn(len(dates)) * 0.005))
        low = close * (1 - np.abs(np.random.randn(len(dates)) * 0.005))
        open_p = low + np.random.rand(len(dates)) * (high - low)
        volume = np.random.randint(50, 300, len(dates)) * 1e6
        
        df = pd.DataFrame({
            'date': dates,
            'open': open_p,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume
        })
        print(f"Generated {len(df)} rows of sample data")
    
    df = df.sort_values('date').reset_index(drop=True)
    
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    
    train_size = int(len(df) * 0.8)
    train_df = df[:train_size]
    test_df = df[train_size:]
    
    print(f"Training data: {len(train_df)} rows")
    print(f"Test data: {len(test_df)} rows")
    
    # Initialize model
    model = SPYOptionsProbabilityModel(
        forecast_days=5,
        n_estimators=100,
        max_depth=15
    )
    
    print("\nCreating features and targets...")
    X, y_dict = model.create_features_and_targets(train_df, for_training=True)
    
    if X.empty:
        print("Error: Could not create features")
        return None, None
    
    print(f"Features shape: {X.shape}")
    print(f"Number of features: {len(model.feature_names)}")
    
    survival_targets = [t for t in y_dict.keys() if 'survived' in t.lower()]
    print(f"\nSurvival targets: {len(survival_targets)}")
    for t in survival_targets[:3]:
        print(f"  {t}")
    
    print("\nTraining models...")
    model.train_models(X, y_dict, tune_hyperparams=False)
    
    # Get latest data for prediction
    latest_data = df.tail(100)
    current_price = latest_data['close'].iloc[-1]
    
    print(f"\nCurrent SPY Price: ${current_price:.2f}")
    print("="*70)
    print("OPTIONS TRADING ANALYSIS")
    print("="*70)
    
    # Test different thresholds
    thresholds = [-0.5, -1.0, -1.5, -2.0]
    all_signals = {}
    
    for threshold in thresholds:
        print(f"\n{'='*60}")
        print(f"Analysis for {abs(threshold)}% OTM Put Options")
        strike_price = current_price * (1 + threshold/100)
        print(f"Strike Price: ${strike_price:.2f}")
        print(f"{'='*60}")
        
        # Get predictions
        probabilities = model.predict_options_probabilities(latest_data, thresholds=[threshold])
        
        if probabilities.empty:
            print("No predictions available")
            continue
        
        # Generate trading signals
        signals = model.generate_option_trading_signals(
            probabilities, 
            threshold=threshold,
            min_prob=0.80
        )
        
        if signals.empty:
            continue
        
        all_signals[threshold] = signals
        
        # Display results
        for _, row in signals.iterrows():
            day = int(row['Day'])
            prob_survive = row.get(f'Prob_Survive_{abs(threshold)}pct', 0) * 100
            prob_breach = row.get(f'Prob_Breach_{abs(threshold)}pct', 0) * 100
            expected_return = row.get('Expected_Return_Pct', 0)
            expected_min = row.get('Expected_Min_Pct', 0)
            signal = row.get('Signal', 'N/A')
            position_size = row.get('Position_Size_Pct', 0) * 100
            
            print(f"\nDay {day}:")
            print(f"  Expected Return: {expected_return:.2f}%")
            print(f"  Expected Min: {expected_min:.2f}%")
            print(f"  Probability of Surviving {abs(threshold)}%: {prob_survive:.1f}%")
            print(f"  Probability of Breach: {prob_breach:.1f}%")
            print(f"  Signal: {signal}")
            print(f"  Suggested Position Size: {position_size:.1f}% of portfolio")
            
            if 'Est_Premium_Bps' in row:
                print(f"  Estimated Premium: {row['Est_Premium_Bps']:.1f} bps")
            if 'Risk_Level' in row:
                print(f"  Risk Level: {row['Risk_Level']}")
    
    # Summary recommendation - FIXED
    print("\n" + "="*70)
    print("RECOMMENDATION SUMMARY")
    print("="*70)
    
    # Check if we have any signals
    if not all_signals:
        print("No trading signals generated. Please check your data and model.")
    else:
        print("\nBest Put Selling Opportunities:")
        found_opportunities = False
        
        for threshold, signals in all_signals.items():
            if not signals.empty:
                # Get Day 1 signal (most relevant for weekly options)
                day1 = signals[signals['Day'] == 1]
                if not day1.empty:
                    row = day1.iloc[0]
                    signal = row.get('Signal', 'N/A')
                    
                    # Debug: Print all signals found
                    print(f"DEBUG: Threshold {threshold}% - Signal: {signal}")
                    
                    # Check for favorable signals (more inclusive)
                    favorable_signals = ['STRONG SELL PUT', 'SELL PUT', 'CAUTIOUS SELL PUT', 'CONSIDER SELL PUT']
                    if signal in favorable_signals:
                        strike = current_price * (1 + threshold/100)
                        prob_survive = row.get(f'Prob_Survive_{abs(threshold)}pct', 0) * 100
                        
                        print(f"\n✅ {abs(threshold)}% OTM Put (Strike: ${strike:.2f})")
                        print(f"   Survival Probability: {prob_survive:.1f}%")
                        print(f"   Signal: {signal}")
                        print(f"   Est. Premium: {row.get('Est_Premium_Bps', 0):.1f} bps")
                        print(f"   Position Size: {row.get('Position_Size_Pct', 0) * 100:.1f}%")
                        print(f"   Risk Level: {row.get('Risk_Level', 'N/A')}")
                        found_opportunities = True
        
        if not found_opportunities:
            print("\nNo favorable put selling opportunities found at the moment.")
            print("Consider:")
            print("  - Lowering your probability threshold")
            print("  - Looking at different strike prices")
            print("  - Waiting for better market conditions")
            
            # Show what signals were generated
            print("\nSignals generated (Day 1):")
            for threshold, signals in all_signals.items():
                if not signals.empty:
                    day1 = signals[signals['Day'] == 1]
                    if not day1.empty:
                        row = day1.iloc[0]
                        signal = row.get('Signal', 'N/A')
                        prob = row.get(f'Prob_Survive_{abs(threshold)}pct', 0) * 100
                        print(f"  {abs(threshold)}% OTM: {signal} (Survival: {prob:.1f}%)")
    
    return model, df

if __name__ == "__main__":
    model, df = main()