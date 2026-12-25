import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import TimeSeriesSplit, RandomizedSearchCV
from sklearn.preprocessing import RobustScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, classification_report
from ta import add_all_ta_features
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.trend import MACD, EMAIndicator, SMAIndicator, ADXIndicator
from ta.momentum import StochRSIIndicator
import warnings
warnings.filterwarnings('ignore')

class StockPriceForecaster:
    def __init__(self, forecast_days=5, n_estimators=200, max_depth=15):
        """
        Enhanced Stock Price Forecaster with Regression and Classification
        
        Parameters:
        -----------
        forecast_days : int, days to forecast ahead (1-10)
        n_estimators : int, number of trees in Random Forest
        max_depth : int, maximum depth of trees
        """
        self.forecast_days = forecast_days
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.scaler = RobustScaler()
        self.models = {}  # Regression models
        self.classifiers = {}  # Classification models
        self.feature_importance = {}
        self.classifier_importance = {}
        self.is_fitted = False
        self.training_features = None
        self.label_encoders = {}
        
    def standardize_columns(self, df):
        """
        Standardize column names to lowercase for consistency
        """
        df = df.copy()
        
        # Rename columns to lowercase
        rename_map = {}
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in ['date', 'open', 'high', 'low', 'close', 'volume']:
                rename_map[col] = col_lower
        
        if rename_map:
            df = df.rename(columns=rename_map)
        
        return df
    
    def add_technical_indicators(self, df):
        """
        Add simplified but essential technical indicators
        """
        df = df.copy()
        
        # Standardize column names first
        df = self.standardize_columns(df)
        
        # Check if we have the required columns
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing columns: {missing_cols}. Available columns: {df.columns.tolist()}")
        
        # 1. Price-based features
        df['daily_return'] = df['close'].pct_change() * 100
        df['daily_range'] = (df['high'] - df['low']) / df['close'] * 100
        
        # 2. Moving Averages (SMA and EMA)
        for period in [5, 10, 20, 50]:
            try:
                # SMA
                sma = SMAIndicator(df['close'], window=period)
                df[f'sma_{period}'] = sma.sma_indicator()
                df[f'price_vs_sma_{period}'] = (df['close'] / df[f'sma_{period}'] - 1) * 100
                
                # EMA
                ema = EMAIndicator(df['close'], window=period)
                df[f'ema_{period}'] = ema.ema_indicator()
                df[f'price_vs_ema_{period}'] = (df['close'] / df[f'ema_{period}'] - 1) * 100
            except:
                pass
        
        # 3. RSI (Relative Strength Index)
        try:
            rsi = RSIIndicator(df['close'], window=14)
            df['rsi_14'] = rsi.rsi()
            df['rsi_overbought'] = (df['rsi_14'] > 70).astype(int)
            df['rsi_oversold'] = (df['rsi_14'] < 30).astype(int)
        except:
            pass
        
        # 4. Stochastic RSI
        try:
            stoch_rsi = StochRSIIndicator(df['close'], window=14, smooth1=3, smooth2=3)
            df['stoch_rsi_k'] = stoch_rsi.stochrsi_k()
            df['stoch_rsi_d'] = stoch_rsi.stochrsi_d()
            df['stoch_rsi_diff'] = df['stoch_rsi_k'] - df['stoch_rsi_d']
        except:
            pass
        
        # 5. Stochastic Oscillator
        try:
            stoch = StochasticOscillator(df['high'], df['low'], df['close'], window=14, smooth_window=3)
            df['stoch_k'] = stoch.stoch()
            df['stoch_d'] = stoch.stoch_signal()
            df['stoch_diff'] = df['stoch_k'] - df['stoch_d']
        except:
            pass
        
        # 6. MACD
        try:
            macd = MACD(df['close'], window_slow=26, window_fast=12, window_sign=9)
            df['macd'] = macd.macd()
            df['macd_signal'] = macd.macd_signal()
            df['macd_diff'] = macd.macd_diff()
            df['macd_bullish'] = (df['macd'] > df['macd_signal']).astype(int)
        except:
            pass
        
        # 7. ADX (Average Directional Index)
        try:
            adx = ADXIndicator(df['high'], df['low'], df['close'], window=14)
            df['adx'] = adx.adx()
            df['adx_pos'] = adx.adx_pos()
            df['adx_neg'] = adx.adx_neg()
            df['trend_strength'] = np.where(df['adx'] > 25, 1, 0)
        except:
            pass
        
        # 8. Bollinger Bands
        try:
            bb = BollingerBands(df['close'], window=20, window_dev=2)
            df['bb_middle'] = bb.bollinger_mavg()
            df['bb_upper'] = bb.bollinger_hband()
            df['bb_lower'] = bb.bollinger_lband()
            df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle'] * 100
            df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10)
            df['bb_%b'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10)
            df['bb_upper_break'] = (df['close'] > df['bb_upper']).astype(int)
            df['bb_lower_break'] = (df['close'] < df['bb_lower']).astype(int)
        except:
            pass
        
        # 9. ATR (Average True Range)
        try:
            atr = AverageTrueRange(df['high'], df['low'], df['close'], window=14)
            df['atr_14'] = atr.average_true_range()
            df['atr_pct'] = df['atr_14'] / df['close'] * 100
            df['volatility_regime'] = df['atr_pct'] / df['atr_pct'].rolling(50).mean()
        except:
            pass
        
        # 10. Volume indicators
        try:
            df['volume_ma_20'] = df['volume'].rolling(20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_ma_20']
            df['volume_spike'] = (df['volume_ratio'] > 2).astype(int)
        except:
            pass
        
        # 11. Support/Resistance
        try:
            df['resistance_20'] = df['high'].rolling(20).max()
            df['support_20'] = df['low'].rolling(20).min()
            df['dist_to_resistance'] = (df['resistance_20'] - df['close']) / df['close'] * 100
            df['dist_to_support'] = (df['close'] - df['support_20']) / df['close'] * 100
        except:
            pass
        
        # 12. Price momentum
        try:
            df['momentum_5'] = df['close'] / df['close'].shift(5) - 1
            df['momentum_10'] = df['close'] / df['close'].shift(10) - 1
            df['momentum_20'] = df['close'] / df['close'].shift(20) - 1
        except:
            pass
        
        # 13. Gap detection
        try:
            df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
            df['gap_size'] = np.abs(df['gap'])
            df['is_gap_up'] = (df['gap'] > 0.5).astype(int)
            df['is_gap_down'] = (df['gap'] < -0.5).astype(int)
        except:
            pass
        
        # 14. Rolling statistics
        for window in [5, 10, 20]:
            try:
                df[f'return_std_{window}'] = df['daily_return'].rolling(window).std()
                df[f'return_mean_{window}'] = df['daily_return'].rolling(window).mean()
                df[f'return_skew_{window}'] = df['daily_return'].rolling(window).skew()
            except:
                pass
        
        # Drop NaN values created by rolling calculations
        df = df.dropna()
        
        return df
    
    def create_features_and_targets(self, df, for_training=True):
        """
        Create features and targets including classification targets
        """
        if df is None or df.empty:
            print("Warning: Input DataFrame is empty")
            return pd.DataFrame(), {}, {}
        
        # Add technical indicators
        try:
            df = self.add_technical_indicators(df)
        except Exception as e:
            print(f"Error adding technical indicators: {e}")
            return pd.DataFrame(), {}, {}
        
        if df.empty:
            print("Warning: DataFrame is empty after adding indicators")
            return pd.DataFrame(), {}, {}
        
        # Define features (exclude raw price columns)
        exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'date']
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        
        # Remove constant columns
        df_features = df[feature_cols].copy()
        if not df_features.empty:
            nunique = df_features.nunique()
            df_features = df_features.loc[:, nunique > 1]
            feature_cols = df_features.columns.tolist()
        
        if not feature_cols:
            print("Warning: No features available after removing constant columns")
            return pd.DataFrame(), {}, {}
        
        # Create regression targets
        reg_targets = {}
        
        # Price targets (next N days)
        for days in range(1, self.forecast_days + 1):
            try:
                # Actual close price
                reg_targets[f'close_{days}d'] = df['close'].shift(-days)
                
                # Percentage change
                reg_targets[f'return_{days}d'] = (df['close'].shift(-days) / df['close'] - 1) * 100
                
                # High and Low for confidence intervals
                if days > 1:
                    reg_targets[f'high_{days}d'] = df['high'].rolling(days).max().shift(-days)
                    reg_targets[f'low_{days}d'] = df['low'].rolling(days).min().shift(-days)
                else:
                    reg_targets[f'high_{days}d'] = df['high'].shift(-days)
                    reg_targets[f'low_{days}d'] = df['low'].shift(-days)
            except Exception as e:
                print(f"Warning: Could not create regression targets for day {days}: {e}")
        
        # Create classification targets
        class_targets = {}
        
        for days in range(1, self.forecast_days + 1):
            try:
                # Calculate future return
                future_return = (df['close'].shift(-days) / df['close'] - 1) * 100
                
                # 1. Binary classification: Up vs Down (threshold: 0%)
                class_targets[f'direction_{days}d'] = np.where(future_return > 0, 1, 0)
                
                # 2. Multi-class classification: Strong Down, Down, Neutral, Up, Strong Up
                class_targets[f'signal_{days}d'] = np.where(
                    future_return < -2, 0,  # Strong Down
                    np.where(future_return < -0.5, 1,  # Down
                    np.where(future_return < 0.5, 2,  # Neutral
                    np.where(future_return < 2, 3,  # Up
                    4)))  # Strong Up
                )
                
                # 3. Risk-adjusted classification: Is it safe to buy? (e.g., return > 1% with low volatility)
                volatility = df['daily_range'].rolling(14).mean().shift(-days)
                risk_adjusted_return = future_return / (volatility + 0.001)
                class_targets[f'safe_buy_{days}d'] = np.where(
                    (future_return > 0.5) & (risk_adjusted_return > 0.5), 1, 0
                )
                
                # 4. Classification based on risk threshold (e.g., 1% threshold for options)
                class_targets[f'above_1pct_{days}d'] = np.where(future_return > 1, 1, 0)
                class_targets[f'below_minus_1pct_{days}d'] = np.where(future_return < -1, 1, 0)
                
            except Exception as e:
                print(f"Warning: Could not create classification targets for day {days}: {e}")
        
        # Convert to DataFrames
        reg_target_df = pd.DataFrame(reg_targets)
        class_target_df = pd.DataFrame(class_targets)
        
        # Combine features with targets
        combined = pd.concat([df_features, reg_target_df, class_target_df], axis=1).dropna()
        
        if combined.empty:
            print("Warning: Combined DataFrame is empty after dropping NaN")
            return pd.DataFrame(), {}, {}
        
        X = combined[feature_cols]
        y_reg = {col: combined[col] for col in reg_target_df.columns}
        y_class = {col: combined[col] for col in class_target_df.columns}
        
        if for_training:
            self.training_features = feature_cols
        
        return X, y_reg, y_class
    
    def train_models(self, X, y_reg, y_class, tune_hyperparams=False):
        """
        Train both regression and classification models
        """
        if X is None or X.empty:
            raise ValueError("No training data available")
        
        print(f"Training with {X.shape[0]} samples and {X.shape[1]} features")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        self.training_features = X.columns.tolist()
        
        # Train Regression Models
        print("\n" + "="*70)
        print("TRAINING REGRESSION MODELS")
        print("="*70)
        
        for target_name, y in y_reg.items():
            print(f"\n{'='*60}")
            print(f"Training Regression: {target_name}")
            print(f"{'='*60}")
            
            y_array = y.values if isinstance(y, pd.Series) else np.array(y)
            y_array = np.nan_to_num(y_array, nan=0.0)
            
            # Time series split
            split_idx = int(len(X_scaled) * 0.8)
            X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
            y_train, y_test = y_array[:split_idx], y_array[split_idx:]
            
            # Train model
            if tune_hyperparams:
                model = self.hyperparameter_tuning_regression(X_train, y_train)
            else:
                model = RandomForestRegressor(
                    n_estimators=self.n_estimators,
                    max_depth=self.max_depth,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1
                )
                model.fit(X_train, y_train)
            
            # Evaluate
            y_pred = model.predict(X_test)
            
            mae = mean_absolute_error(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            r2 = r2_score(y_test, y_pred)
            
            print(f"MAE: {mae:.4f}, RMSE: {rmse:.4f}, R²: {r2:.4f}")
            
            # Store model
            self.models[target_name] = {
                'model': model,
                'metrics': {'mae': mae, 'rmse': rmse, 'r2': r2}
            }
            
            # Feature importance
            if hasattr(model, 'feature_importances_'):
                importance = pd.DataFrame({
                    'feature': X.columns,
                    'importance': model.feature_importances_
                }).sort_values('importance', ascending=False)
                self.feature_importance[target_name] = importance
                print(f"\nTop 5 features:")
                print(importance.head(5))
        
        # Train Classification Models
        print("\n" + "="*70)
        print("TRAINING CLASSIFICATION MODELS")
        print("="*70)
        
        for target_name, y in y_class.items():
            print(f"\n{'='*60}")
            print(f"Training Classification: {target_name}")
            print(f"{'='*60}")
            
            y_array = y.values if isinstance(y, pd.Series) else np.array(y)
            y_array = np.nan_to_num(y_array, nan=0.0)
            
            # Check if binary or multi-class
            n_classes = len(np.unique(y_array))
            is_binary = n_classes == 2
            
            # Time series split
            split_idx = int(len(X_scaled) * 0.8)
            X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
            y_train, y_test = y_array[:split_idx], y_array[split_idx:]
            
            # Train classifier
            classifier = RandomForestClassifier(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
            classifier.fit(X_train, y_train)
            
            # Evaluate
            y_pred = classifier.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            print(f"Accuracy: {accuracy:.4f}")
            print(f"Number of classes: {n_classes}")
            
            # Classification report for multi-class
            if n_classes > 2:
                print("\nClassification Report:")
                print(classification_report(y_test, y_pred))
            
            # Store classifier
            self.classifiers[target_name] = {
                'model': classifier,
                'is_binary': is_binary,
                'n_classes': n_classes,
                'metrics': {'accuracy': accuracy}
            }
            
            # Feature importance
            if hasattr(classifier, 'feature_importances_'):
                importance = pd.DataFrame({
                    'feature': X.columns,
                    'importance': classifier.feature_importances_
                }).sort_values('importance', ascending=False)
                self.classifier_importance[target_name] = importance
                print(f"\nTop 5 features:")
                print(importance.head(5))
        
        self.is_fitted = True
        return self.models, self.classifiers
    
    def hyperparameter_tuning_regression(self, X_train, y_train):
        """Hyperparameter tuning for regression"""
        param_dist = {
            'n_estimators': [100, 200, 300],
            'max_depth': [10, 15, 20],
            'min_samples_split': [2, 5, 10],
            'min_samples_leaf': [1, 2, 4]
        }
        
        rf = RandomForestRegressor(random_state=42, n_jobs=-1)
        random_search = RandomizedSearchCV(
            rf, param_dist, n_iter=10, cv=3,
            scoring='neg_mean_absolute_error', random_state=42, n_jobs=-1
        )
        random_search.fit(X_train, y_train)
        return random_search.best_estimator_
    
    def predict_future(self, latest_data_df, days_to_predict=None, risk_threshold=1.0):
        """
        Generate price predictions with confidence intervals and buy/sell recommendations
        
        Parameters:
        -----------
        latest_data_df : DataFrame with latest price data
        days_to_predict : int, number of days to predict
        risk_threshold : float, threshold for buy/sell recommendation (default 1%)
        """
        if not self.is_fitted:
            raise ValueError("Model must be trained before making predictions")
        
        if days_to_predict is None:
            days_to_predict = self.forecast_days
        
        print(f"\nPredicting next {days_to_predict} days...")
        
        # Standardize column names
        latest_data_df = self.standardize_columns(latest_data_df)
        
        # Create features
        try:
            X_latest, _, _ = self.create_features_and_targets(latest_data_df, for_training=False)
            print(f"Features created: {X_latest.shape if not X_latest.empty else 'Empty'}")
        except Exception as e:
            print(f"Error creating features: {e}")
            X_latest = self.create_fallback_features(latest_data_df)
        
        if X_latest is None or X_latest.empty:
            print("Trying fallback feature creation...")
            X_latest = self.create_fallback_features(latest_data_df)
            
            if X_latest is None or X_latest.empty:
                raise ValueError("Cannot generate features from latest data")
        
        # Get the latest row
        X_latest = X_latest.iloc[-1:].copy()
        
        # Ensure columns match training
        if self.training_features is not None:
            for col in self.training_features:
                if col not in X_latest.columns:
                    X_latest[col] = 0
            X_latest = X_latest[self.training_features]
        else:
            raise ValueError("Training features not available")
        
        # Scale
        X_latest_scaled = self.scaler.transform(X_latest)
        
        # Get current price
        try:
            current_price = latest_data_df['close'].iloc[-1]
        except:
            raise ValueError("Cannot get current price from data")
        
        predictions = []
        
        for day in range(1, days_to_predict + 1):
            pred = {
                'Day': day,
                'Current_Price': current_price,
                'Buy_Signal': 'NEUTRAL',
                'Sell_Signal': 'NEUTRAL',
                'Confidence': 0
            }
            
            # Get close price prediction (regression)
            close_target = f'close_{day}d'
            if close_target in self.models:
                model_data = self.models[close_target]
                model = model_data['model']
                
                pred_close = model.predict(X_latest_scaled)[0]
                pred['Predicted_Close'] = pred_close
                pred['Expected_Return_%'] = (pred_close / current_price - 1) * 100
                
                # Confidence interval
                try:
                    tree_preds = np.array([tree.predict(X_latest_scaled) for tree in model.estimators_])
                    std = np.std(tree_preds)
                    pred['Lower_Bound'] = pred_close - 1.96 * std
                    pred['Upper_Bound'] = pred_close + 1.96 * std
                    pred['Confidence_Interval_%'] = (1.96 * std / pred_close) * 100
                except:
                    if 'daily_range' in latest_data_df.columns:
                        hist_vol = latest_data_df['daily_range'].iloc[-20:].mean() * 0.5
                    else:
                        hist_vol = 1.0
                    pred['Lower_Bound'] = pred_close * (1 - hist_vol / 100)
                    pred['Upper_Bound'] = pred_close * (1 + hist_vol / 100)
                    pred['Confidence_Interval_%'] = hist_vol * 2
            
            # Get classification predictions for buy/sell signals
            pred['Signals'] = {}
            
            # 1. Direction signal (up/down)
            direction_target = f'direction_{day}d'
            if direction_target in self.classifiers:
                classifier = self.classifiers[direction_target]['model']
                direction_prob = classifier.predict_proba(X_latest_scaled)[0, 1]
                pred['Direction_Probability'] = direction_prob
                pred['Direction'] = 'BULLISH' if direction_prob > 0.5 else 'BEARISH'
            
            # 2. Signal strength (multi-class)
            signal_target = f'signal_{day}d'
            if signal_target in self.classifiers:
                classifier = self.classifiers[signal_target]['model']
                signal_probs = classifier.predict_proba(X_latest_scaled)[0]
                pred['Signal_Probabilities'] = {
                    'Strong_Down': signal_probs[0] if len(signal_probs) > 0 else 0,
                    'Down': signal_probs[1] if len(signal_probs) > 1 else 0,
                    'Neutral': signal_probs[2] if len(signal_probs) > 2 else 0,
                    'Up': signal_probs[3] if len(signal_probs) > 3 else 0,
                    'Strong_Up': signal_probs[4] if len(signal_probs) > 4 else 0
                }
            
            # 3. Safe buy signal (risk-adjusted)
            safe_buy_target = f'safe_buy_{day}d'
            if safe_buy_target in self.classifiers:
                classifier = self.classifiers[safe_buy_target]['model']
                safe_buy_prob = classifier.predict_proba(X_latest_scaled)[0, 1]
                pred['Safe_Buy_Probability'] = safe_buy_prob
            
            # 4. Threshold-based signals
            above_threshold = f'above_{risk_threshold}pct_{day}d' if risk_threshold > 0 else None
            if above_threshold and above_threshold in self.classifiers:
                classifier = self.classifiers[above_threshold]['model']
                above_prob = classifier.predict_proba(X_latest_scaled)[0, 1]
                pred[f'Above_{risk_threshold}%_Probability'] = above_prob
            
            below_threshold = f'below_minus_{risk_threshold}pct_{day}d' if risk_threshold > 0 else None
            if below_threshold and below_threshold in self.classifiers:
                classifier = self.classifiers[below_threshold]['model']
                below_prob = classifier.predict_proba(X_latest_scaled)[0, 1]
                pred[f'Below_-{risk_threshold}%_Probability'] = below_prob
            
            # Generate Buy/Sell Recommendations
            pred = self.generate_trading_recommendations(pred, risk_threshold)
            
            predictions.append(pred)
        
        return pd.DataFrame(predictions)
    
    def generate_trading_recommendations(self, pred, risk_threshold=1.0):
        """
        Generate buy/sell recommendations based on multiple signals
        """
        # Get expected return
        expected_return = pred.get('Expected_Return_%', 0)
        
        # Get direction probability
        direction_prob = pred.get('Direction_Probability', 0.5)
        
        # Get safe buy probability
        safe_buy_prob = pred.get('Safe_Buy_Probability', 0)
        
        # Get threshold probabilities
        above_prob = pred.get(f'Above_{risk_threshold}%_Probability', 0)
        below_prob = pred.get(f'Below_-{risk_threshold}%_Probability', 0)
        
        # Composite score for buying
        buy_score = (
            direction_prob * 0.3 +  # Direction (30%)
            safe_buy_prob * 0.25 +  # Safe buy (25%)
            above_prob * 0.25 +     # Above threshold (25%)
            max(0, expected_return / 5) * 0.2  # Expected return (20%)
        )
        
        # Composite score for selling
        sell_score = (
            (1 - direction_prob) * 0.3 +  # Bearish direction (30%)
            below_prob * 0.35 +           # Below threshold (35%)
            (1 - safe_buy_prob) * 0.35    # Not safe to buy (35%)
        )
        
        # Determine signals
        if buy_score > 0.7:
            pred['Buy_Signal'] = 'STRONG BUY'
            pred['Confidence'] = buy_score
        elif buy_score > 0.55:
            pred['Buy_Signal'] = 'BUY'
            pred['Confidence'] = buy_score
        elif buy_score > 0.4:
            pred['Buy_Signal'] = 'CAUTIOUS BUY'
            pred['Confidence'] = buy_score
        else:
            pred['Buy_Signal'] = 'NO BUY'
            
        if sell_score > 0.7:
            pred['Sell_Signal'] = 'STRONG SELL'
        elif sell_score > 0.55:
            pred['Sell_Signal'] = 'SELL'
        elif sell_score > 0.4:
            pred['Sell_Signal'] = 'CAUTIOUS SELL'
        else:
            pred['Sell_Signal'] = 'NO SELL'
        
        # Overall recommendation
        if buy_score > 0.6 and sell_score < 0.4:
            pred['Recommendation'] = 'BUY'
        elif sell_score > 0.6 and buy_score < 0.4:
            pred['Recommendation'] = 'SELL'
        elif buy_score > sell_score:
            pred['Recommendation'] = 'HOLD/BUY'
        else:
            pred['Recommendation'] = 'HOLD/SELL'
        
        pred['Buy_Score'] = buy_score
        pred['Sell_Score'] = sell_score
        
        return pred
    
    def create_fallback_features(self, df):
        """
        Create minimal features when normal feature generation fails
        """
        try:
            print("Creating fallback features...")
            df = df.tail(50).copy()
            
            features = pd.DataFrame()
            features['daily_return'] = df['close'].pct_change() * 100
            features['daily_range'] = (df['high'] - df['low']) / df['close'] * 100
            
            # Simple moving averages
            features['sma_5'] = df['close'].rolling(5).mean()
            features['sma_10'] = df['close'].rolling(10).mean()
            features['sma_20'] = df['close'].rolling(20).mean()
            
            features['price_vs_sma_5'] = (df['close'] / features['sma_5'] - 1) * 100
            features['price_vs_sma_10'] = (df['close'] / features['sma_10'] - 1) * 100
            
            # Simple volatility
            features['atr'] = (df['high'] - df['low']).rolling(14).mean() / df['close'] * 100
            
            # Volume
            features['volume_ratio'] = df['volume'] / df['volume'].rolling(20).mean()
            
            # Price position
            features['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)
            
            # Drop NaN
            features = features.dropna()
            print(f"Fallback features created: {features.shape}")
            
            return features
        except Exception as e:
            print(f"Error creating fallback features: {e}")
            return pd.DataFrame()
    
    def get_feature_importance_summary(self, top_n=15):
        """Get summary of feature importance from both regression and classification"""
        all_importance = {}
        
        # Regression importance
        for target_name, importance_df in self.feature_importance.items():
            if importance_df.empty:
                continue
            temp = importance_df.copy()
            temp.rename(columns={'importance': f'reg_{target_name}'}, inplace=True)
            all_importance[target_name] = temp
        
        # Classification importance
        for target_name, importance_df in self.classifier_importance.items():
            if importance_df.empty:
                continue
            temp = importance_df.copy()
            temp.rename(columns={'importance': f'cls_{target_name}'}, inplace=True)
            all_importance[f'cls_{target_name}'] = temp
        
        # Combine
        summary = pd.DataFrame()
        for name, df_imp in all_importance.items():
            if summary.empty:
                summary = df_imp
            else:
                summary = summary.merge(df_imp, on='feature', how='outer').fillna(0)
        
        if summary.empty:
            return pd.DataFrame()
        
        # Calculate average importance
        imp_cols = [col for col in summary.columns if col.startswith('reg_') or col.startswith('cls_')]
        summary['avg_importance'] = summary[imp_cols].mean(axis=1)
        summary = summary.sort_values('avg_importance', ascending=False)
        
        return summary.head(top_n)

# Main execution example
def main():
    """
    Complete example for price forecasting with buy/sell recommendations
    """
    print("="*70)
    print("STOCK PRICE FORECASTER WITH BUY/SELL RECOMMENDATIONS")
    print("="*70)
    
    # Load data
    print("\nLoading data...")
    try:
        # Try to load your data
        import database.pg_database as pg
        db= pg.PostgresDatabase()
        sql_eq="""
        select dtts as date, open, high, low,close, volume 
        from dbo.ohlcv where entity_id =3 and dtts >'2020-01-01'
        order by 1 """
        df = db.get_data_as_dataframe(sql_eq)
        db.close()
        #df = pd.read_csv('SPY_data.csv')
        print(f"Loaded {len(df)} rows of data")
        print(f"Columns: {df.columns.tolist()}")
        
        # Rename to lowercase for consistency
        rename_map = {}
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in ['date', 'open', 'high', 'low', 'close', 'volume']:
                rename_map[col] = col_lower
        
        if rename_map:
            df = df.rename(columns=rename_map)
            print(f"Renamed columns: {rename_map}")
        
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        else:
            df['date'] = pd.date_range(end=pd.Timestamp.now(), periods=len(df), freq='D')
            print("Created date column")
            
    except Exception as e:
        print(f"Error loading data: {e}")
        print("Generating sample data...")
        np.random.seed(42)
        dates = pd.date_range('2020-01-01', periods=1000, freq='D')
        
        base_price = 400
        returns = np.random.randn(len(dates)) * 0.01
        
        for i in range(200, len(returns), 150):
            returns[i:i+30] += 0.003
        for i in range(500, 700):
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
    
    # Split data
    train_size = int(len(df) * 0.8)
    train_df = df[:train_size]
    test_df = df[train_size:]
    
    print(f"\nTraining data: {len(train_df)} rows")
    print(f"Test data: {len(test_df)} rows")
    
    # Initialize forecaster
    forecaster = StockPriceForecaster(
        forecast_days=5,
        n_estimators=150,
        max_depth=15
    )
    
    # Create features and targets
    print("\nCreating features and targets...")
    X, y_reg, y_class = forecaster.create_features_and_targets(train_df, for_training=True)
    
    if X.empty:
        print("Error: Could not create features")
        return
    
    print(f"Features shape: {X.shape}")
    print(f"Number of features: {len(forecaster.training_features)}")
    print(f"Regression targets: {len(y_reg)}")
    print(f"Classification targets: {len(y_class)}")
    
    # Show classification targets
    print("\nClassification targets:")
    for target in list(y_class.keys())[:5]:
        print(f"  {target}")
    
    # Train models
    print("\nTraining models...")
    forecaster.train_models(X, y_reg, y_class, tune_hyperparams=False)
    
    # Make predictions
    print("\n" + "="*70)
    print("PRICE FORECAST & TRADING SIGNALS")
    print("="*70)
    
    latest_data = df.tail(100)
    current_price = latest_data['close'].iloc[-1]
    print(f"\nCurrent Price: ${current_price:.2f}")
    
    # Predict with risk threshold
    predictions = forecaster.predict_future(
        latest_data, 
        days_to_predict=5,
        risk_threshold=1.0
    )
    
    if predictions is not None and not predictions.empty:
        # Select and display key columns
        display_cols = ['Day', 'Predicted_Close', 'Expected_Return_%', 
                       'Lower_Bound', 'Upper_Bound',
                       'Recommendation', 'Buy_Signal', 'Sell_Signal',
                       'Confidence', 'Direction']
        
        available_cols = [col for col in display_cols if col in predictions.columns]
        
        print("\nForecast Results with Trading Signals:")
        print("-"*80)
        print(predictions[available_cols].round(3).to_string(index=False))
        
        # Summary
        print("\n" + "="*70)
        print("TRADING RECOMMENDATION SUMMARY")
        print("="*70)
        
        # Count recommendations
        recommendations = predictions['Recommendation'].value_counts()
        print("\nRecommendation Distribution:")
        for rec, count in recommendations.items():
            print(f"  {rec}: {count} days")
        
        # Best day for trading
        print("\nBest Trading Day:")
        best_buy = predictions[predictions['Buy_Signal'].str.contains('STRONG|BUY', na=False)]
        if not best_buy.empty:
            best = best_buy.iloc[0]
            print(f"  Day {int(best['Day'])}: {best['Buy_Signal']}")
            print(f"  Expected Return: {best['Expected_Return_%']:.2f}%")
            print(f"  Confidence: {best['Confidence']:.2%}")
            print(f"  Price Range: ${best['Lower_Bound']:.2f} - ${best['Upper_Bound']:.2f}")
    else:
        print("No predictions generated")
    
    # Feature importance
    print("\n" + "="*70)
    print("TOP FEATURES")
    print("="*70)
    importance = forecaster.get_feature_importance_summary(top_n=10)
    if not importance.empty:
        print(importance[['feature', 'avg_importance']].to_string(index=False))
    
    return forecaster, predictions

if __name__ == "__main__":
    forecaster, predictions = main()