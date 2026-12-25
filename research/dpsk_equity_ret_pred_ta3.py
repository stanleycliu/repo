import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit, RandomizedSearchCV
from sklearn.preprocessing import RobustScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from ta import add_all_ta_features
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.trend import MACD, EMAIndicator, SMAIndicator, ADXIndicator
from ta.momentum import StochRSIIndicator
import warnings
import copy
warnings.filterwarnings('ignore')
# Split data
SPLIT_RATIO = 0.9
class StockPriceForecaster:
    def __init__(self, forecast_days=5, n_estimators=200, max_depth=15):
        """
        Simplified SPY Price Forecaster with Confidence Intervals
        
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
        self.models = {}
        self.feature_importance = {}
        self.is_fitted = False
        self.training_features = None
        self.X_encoded_columns = None
        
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
        dfp= copy.deepcopy(df)
        # Standardize column names first
        df = self.standardize_columns(df)
        
        # Check if we have the required columns
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing columns: {missing_cols}. Available columns: {df.columns.tolist()}")
        
        # 1. Price-based features
        df['daily_return'] = df['close'].pct_change() * 100
        #df['daily_range'] = (df['high'] - df['low']) / df['close'] * 100        
        # 2. Moving Averages (SMA and EMA)
        #for period in [5, 10, 20, 50]:
        for period in [5, 14, 50]:
            try:
                # SMA
                """
                sma = SMAIndicator(df['close'], window=period)
                #df[f'sma_{period}'] = sma.sma_indicator()
                #df[f'price_vs_sma_{period}'] = (df['close'] / df[f'sma_{period}'] - 1) * 100
                df[f'price_vs_sma_{period}'] = (df['close'] / sma.sma_indicator() - 1) * 100
                """
                # EMA
                ema = EMAIndicator(df['close'], window=period)
                #df[f'ema_{period}'] = ema.ema_indicator()
                #df[f'price_vs_ema_{period}'] = (df['close'] / df[f'ema_{period}'] - 1) * 100
                df[f'price_vs_ema_{period}'] = (df['close'] / ema.ema_indicator() - 1) * 100
                
            except:
                pass
        
        # 3. RSI (Relative Strength Index)
        try:
            rsi = RSIIndicator(df['close'], window=14)
            df['rsi_14'] = rsi.rsi()
            #df['rsi_overbought'] = (df['rsi_14'] > 70).astype(int)
            #df['rsi_oversold'] = (df['rsi_14'] < 30).astype(int)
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
            #df['macd_bullish'] = (df['macd'] > df['macd_signal']).astype(int)
        except:
            pass
        
        # 7. ADX (Average Directional Index)
        """
        try:
            adx = ADXIndicator(df['high'], df['low'], df['close'], window=14)
            df['adx'] = adx.adx()
            df['adx_pos'] = adx.adx_pos()
            df['adx_neg'] = adx.adx_neg()
            #df['trend_strength'] = np.where(df['adx'] > 25, 1, 0)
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
            #df['atr_14'] = atr.average_true_range()
            #df['atr_pct'] = df['atr_14'] / df['close'] * 100
            df['atr_pct'] = atr.average_true_range() / df['close'] * 100
            #df['volatility_regime'] = df['atr_pct'] / df['atr_pct'].rolling(50).mean()
        except:
            pass
         
        
        # 10. Volume indicators
        try:
            #df['volume_ma_20'] = df['volume'].rolling(20).mean()
            df['volume_ratio'] = df['volume'] / df['volume'].rolling(20).mean()
            df['volume_spike'] = (df['volume_ratio'] > 2).astype(int)
        except:
            pass
        """          
        # 11. Support/Resistance
        """
        try:

            df['resistance_20'] = df['high'].rolling(20).max()
            df['support_20'] = df['low'].rolling(20).min()
            df['dist_to_resistance'] = (df['resistance_20'] - df['close']) / df['close'] * 100
            df['dist_to_support'] = (df['close'] - df['support_20']) / df['close'] * 100

            dfp['resistance_20'] = dfp['high'].rolling(20).max()
            dfp['support_20'] = dfp['low'].rolling(20).min()
            df['dist_to_resistance'] = (dfp['resistance_20'] - dfp['close']) / dfp['close'] * 100
            df['dist_to_support'] = (dfp['close'] - dfp['support_20']) / dfp['close'] * 100            
        except:
            pass
 
        # 12. Price momentum
        try:
            df['momentum_5'] = df['close'] / df['close'].shift(5) - 1
            #df['momentum_10'] = df['close'] / df['close'].shift(10) - 1
            df['momentum_20'] = df['close'] / df['close'].shift(20) - 1
        except:
            pass
        
        # 13. Gap detection
        try:
            df['gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
            #df['gap_size'] = np.abs(df['gap'])
            #df['is_gap_up'] = (df['gap'] > 0.5).astype(int)
            #df['is_gap_down'] = (df['gap'] < -0.5).astype(int)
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
        """        
        
        # Drop NaN values created by rolling calculations
        df = df.dropna()
        
        return df
    
    def create_features_and_targets(self, df, for_training=True):
        """
        Create features and price targets with confidence intervals
        """
        if df is None or df.empty:
            print("Warning: Input DataFrame is empty")
            return pd.DataFrame(), {}
        
        # Add technical indicators
        try:
            df = self.add_technical_indicators(df)
        except Exception as e:
            print(f"Error adding technical indicators: {e}")
            return pd.DataFrame(), {}
        
        if df.empty:
            print("Warning: DataFrame is empty after adding indicators")
            return pd.DataFrame(), {}
        
        # Define features (exclude raw price columns)
        exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'date']
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        
        # Remove constant columns
        df_features = df[feature_cols].copy()
        if not df_features.empty:
            # Remove columns with only one unique value
            nunique = df_features.nunique()
            df_features = df_features.loc[:, nunique > 1]
            feature_cols = df_features.columns.tolist()
        
        if not feature_cols:
            print("Warning: No features available after removing constant columns")
            print(f"Available columns: {df.columns.tolist()}")
            return pd.DataFrame(), {}
        
        # Create targets
        targets = {}
        
        # Price targets (next N days)
        for days in range(1, self.forecast_days + 1):
            try:
                # Actual close price
                #targets[f'close_{days}d'] = df['close'].shift(-days)
                
                # Percentage change
                targets[f'return_{days}d'] = (df['close'].shift(-days) / df['close'] - 1) * 100
                
                # High and Low for confidence intervals
                """
                if days > 1:
                    targets[f'high_{days}d'] = df['high'].rolling(days).max().shift(-days)
                    targets[f'low_{days}d'] = df['low'].rolling(days).min().shift(-days)
                    
                else:
                    targets[f'high_{days}d'] = df['high'].shift(-days)
                    targets[f'low_{days}d'] = df['low'].shift(-days)
                """    
            except Exception as e:
                print(f"Warning: Could not create targets for day {days}: {e}")
        
        if not targets:
            print("Warning: No targets created")
            return pd.DataFrame(), {}
        
        target_df = pd.DataFrame(targets)
        print("target_df head:")
        print(target_df.head())
        
        # Combine and drop NaN
        combined = pd.concat([df_features, target_df], axis=1).dropna()
        
        if combined.empty:
            print("Warning: Combined DataFrame is empty after dropping NaN")
            return pd.DataFrame(), {}
        
        X = combined[feature_cols]
        y_dict = {col: combined[col] for col in target_df.columns}
        
        if for_training:
            self.training_features = feature_cols
        
        return X, y_dict
    
    def train_models(self, X, y_dict, tune_hyperparams=False):
        """
        Train Random Forest models for price forecasting
        """
        if X is None or X.empty:
            raise ValueError("No training data available")
        
        if not y_dict:
            raise ValueError("No target variables available")
        
        print(f"Training with {X.shape[0]} samples and {X.shape[1]} features")
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        self.training_features = X.columns.tolist()
        
        for target_name, y in y_dict.items():
            print(f"\n{'='*60}")
            print(f"Training model for: {target_name}")
            print(f"{'='*60}")
            
            y_array = y.values if isinstance(y, pd.Series) else np.array(y)
            y_array = np.nan_to_num(y_array, nan=0.0)
            
            # Time series split
            split_idx = int(len(X_scaled) * SPLIT_RATIO)
            X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
            y_train, y_test = y_array[:split_idx], y_array[split_idx:]
            
            # Train model
            if tune_hyperparams:
                model = self.hyperparameter_tuning(X_train, y_train)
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
        
        self.is_fitted = True
        return self.models
    
    def hyperparameter_tuning(self, X_train, y_train):
        """Simple hyperparameter tuning"""
        param_dist = {
            'n_estimators': [100, 200],
            'max_depth': [10, 15],
            'min_samples_split': [2, 5],
            'min_samples_leaf': [1, 2]
        }
        
        rf = RandomForestRegressor(random_state=42, n_jobs=-1)
        random_search = RandomizedSearchCV(
            rf, param_dist, n_iter=10, cv=3,
            scoring='neg_mean_absolute_error', random_state=42, n_jobs=-1
        )
        random_search.fit(X_train, y_train)
        return random_search.best_estimator_
    
    def predict_future(self, latest_data_df, days_to_predict=None):
        """
        Generate price predictions with 95% confidence intervals
        """
        if not self.is_fitted:
            raise ValueError("Model must be trained before making predictions")
        
        if days_to_predict is None:
            days_to_predict = self.forecast_days
        
        print(f"\nPredicting next {days_to_predict} days...")
        
        # Standardize column names
        latest_data_df = self.standardize_columns(latest_data_df)
        
        # Check if we have enough data
        if len(latest_data_df) < 50:
            print(f"Warning: Only {len(latest_data_df)} rows available. Using all data.")
        
        # Create features
        try:
            X_latest, _ = self.create_features_and_targets(latest_data_df, for_training=False)
            print(f"Features created: {X_latest.shape if not X_latest.empty else 'Empty'}")
        except Exception as e:
            print(f"Error creating features: {e}")
            X_latest = pd.DataFrame()
        
        # If feature creation failed or returned empty, try with fallback
        if X_latest is None or X_latest.empty:
            print("Trying fallback feature creation...")
            X_latest = self.create_fallback_features(latest_data_df)
            
            if X_latest is None or X_latest.empty:
                print("DEBUG: Latest data info")
                print(f"  Shape: {latest_data_df.shape}")
                print(f"  Columns: {latest_data_df.columns.tolist()}")
                print(f"  Last row close: {latest_data_df['close'].iloc[-1] if 'close' in latest_data_df.columns else 'No close column'}")
                raise ValueError("Cannot generate features from latest data")
        
        # Get the latest row
        X_latest = X_latest.iloc[-1:].copy()

        print(X_latest)
        
        # Ensure columns match training
        if self.training_features is not None:
            # Add missing columns with zeros
            for col in self.training_features:
                if col not in X_latest.columns:
                    X_latest[col] = 0
            # Reorder to match training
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
            pred = {'Day': day, 'Current_Price': current_price}
            
            # Get close price prediction
            close_target = f'close_{day}d'
            if close_target in self.models:
                model_data = self.models[close_target]
                model = model_data['model']
                
                # Predict close price
                pred_close = model.predict(X_latest_scaled)[0]
                pred['Predicted_Close'] = pred_close                
                # Calculate return percentage
                pred['Expected_Return_%'] = (pred_close / current_price - 1) * 100
                
                # Get confidence interval using ensemble std
                try:
                    # Get predictions from all trees
                    tree_preds = np.array([tree.predict(X_latest_scaled) for tree in model.estimators_])
                    std = np.std(tree_preds)
                    
                    # 95% confidence interval (1.96 * std)
                    pred['Lower_Bound'] = pred_close - 1.96 * std
                    pred['Upper_Bound'] = pred_close + 1.96 * std
                    pred['Confidence_Interval_%'] = (1.96 * std / pred_close) * 100
                except Exception as e:
                    print(f"Could not calculate confidence interval: {e}")
                    # Fallback: use historical volatility
                    if 'daily_range' in latest_data_df.columns:
                        hist_vol = latest_data_df['daily_range'].iloc[-20:].mean() * 0.5
                    else:
                        hist_vol = 1.0
                    pred['Lower_Bound'] = pred_close * (1 - hist_vol / 100)
                    pred['Upper_Bound'] = pred_close * (1 + hist_vol / 100)
                    pred['Confidence_Interval_%'] = hist_vol * 2
            
            # Get high prediction (for upside potential)
            high_target = f'high_{day}d'
            if high_target in self.models:
                try:
                    pred_high = self.models[high_target]['model'].predict(X_latest_scaled)[0]
                    pred['Expected_High'] = pred_high
                    pred['Upside_Potential_%'] = (pred_high / pred['Predicted_Close'] - 1) * 100
                except:
                    pass
            
            # Get low prediction (for downside risk)
            low_target = f'low_{day}d'
            if low_target in self.models:
                try:
                    pred_low = self.models[low_target]['model'].predict(X_latest_scaled)[0]
                    pred['Expected_Low'] = pred_low
                    pred['Downside_Risk_%'] = (pred_low / pred['Predicted_Close'] - 1) * 100
                except:
                    pass
            
            predictions.append(pred)
        
        return pd.DataFrame(predictions)
    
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
            features = features.drop(columns=['sma_5', 'sma_10', 'sma_20'],axis=1, errors='ignore')
            print(f"Fallback features created: {features.shape}")
            
            return features
        except Exception as e:
            print(f"Error creating fallback features: {e}")
            return pd.DataFrame()
    
    def get_feature_importance_summary(self, top_n=15):
        """Get summary of feature importance"""
        summary = pd.DataFrame()
        
        for target_name, importance_df in self.feature_importance.items():
            if importance_df.empty:
                continue
            temp = importance_df.copy()
            temp.rename(columns={'importance': f'imp_{target_name}'}, inplace=True)
            if summary.empty:
                summary = temp
            else:
                summary = summary.merge(temp, on='feature', how='outer').fillna(0)
        
        if summary.empty:
            return pd.DataFrame()
        
        # Calculate average importance
        imp_cols = [col for col in summary.columns if col.startswith('imp_')]
        summary['avg_importance'] = summary[imp_cols].mean(axis=1)
        summary = summary.sort_values('avg_importance', ascending=False)
        
        return summary.head(top_n)

# Main execution example
def main():
    """
    Complete example for price forecasting
    """
    print("="*70)
    print("STOCK PRICE FORECASTER")
    print("="*70)
    
    # Load data
    print("\nLoading data...")
    try:
        # Try to load your data
        #df = pd.read_csv('SPY_data.csv')
        import database.pg_database as pg
        db= pg.PostgresDatabase()
        sql_eq="""
        select ticker, dtts as date, open, high, low, close, volume
        from dbo.v_equity_price_adj where ticker='QQQ' 
        and dtts >='2022-01-01'
        order by 2 """
        df = db.get_data_as_dataframe(sql_eq)
        db.close()
        # Convert column names to lowercase
        df.columns = df.columns.str.lower()
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        print(f"Loaded {len(df)} rows of data")
        print(f"Columns: {df.columns.tolist()}")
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
            # If no date column, create one
            df['date'] = pd.date_range(end=pd.Timestamp.now(), periods=len(df), freq='D')
            print("Created date column")
        
        print(f"Final columns: {df.columns.tolist()}")
            
    except Exception as e:
        print(f"Error loading data: {e}")
        print("Generating sample data...")
        np.random.seed(42)
        dates = pd.date_range('2020-01-01', periods=1000, freq='D')        
        # Simulate realistic price data
        base_price = 683
        returns = np.random.randn(len(dates)) * 0.01        
        # Add some patterns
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
    
    # Ensure data is sorted
    df = df.sort_values('date').reset_index(drop=True)
    print(df.head())

    train_size = int(len(df) * SPLIT_RATIO)
    train_df = df[:train_size]
    test_df = df[train_size:]
    
    print(f"\nTraining data: {len(train_df)} rows")
    print(f"Test data: {len(test_df)} rows")
    
    # Initialize forecaster
    forecaster = StockPriceForecaster(
        forecast_days=3,
        n_estimators=100,
        max_depth=15
    )
    
    # Create features and targets
    print("\nCreating features...")
    X, y_dict = forecaster.create_features_and_targets(train_df, for_training=True)
    
    if X.empty:
        print("Error: Could not create features")
        print("Debugging information:")
        print(f"Training data shape: {train_df.shape}")
        print(f"Training data columns: {train_df.columns.tolist()}")
        return
    
    print(f"Features shape: {X.shape}")
    print(f"Number of features: {len(forecaster.training_features)}")
    
    # Show feature list
    print("\nFeature list (first 10):")
    for f in forecaster.training_features[:10]:
        print(f"  {f}")
    
    # Train models
    print("\nTraining models...")
    forecaster.train_models(X, y_dict, tune_hyperparams=False)
    
    # Make predictions
    print("\n" + "="*70)
    print("PRICE FORECAST")
    print("="*70)
    
    latest_data = df.tail(100)  # Use 100 rows for better indicator calculation
    current_price = latest_data['close'].iloc[-1]
    print(f"\nCurrent Stock Price: ${current_price:.2f}")
    print(f"Latest data shape: {latest_data.shape}")
    
    try:
        predictions = forecaster.predict_future(latest_data, days_to_predict=3)
        
        if predictions is not None and not predictions.empty:
            print("\nForecast Results:")
            print("-"*70)
            print(predictions.round(2).to_string(index=False))
            
            # Summary
            print("\n" + "="*70)
            print("FORECAST SUMMARY")
            print("="*70)
            
            for _, row in predictions.iterrows():
                day = int(row['Day'])
                pred_close = row.get('Predicted_Close', 0)
                lower = row.get('Lower_Bound', 0)
                upper = row.get('Upper_Bound', 0)
                ret = row.get('Expected_Return_%', 0)
                
                print(f"\nDay {day}:")
                print(f"  Forecasted Price: ${pred_close:.2f}")
                print(f"  95% Confidence: ${lower:.2f} - ${upper:.2f}")
                print(f"  Expected Return: {ret:.2f}%")
                
                if 'Upside_Potential_%' in row:
                    print(f"  Upside Potential: {row['Upside_Potential_%']:.2f}%")
                if 'Downside_Risk_%' in row:
                    print(f"  Downside Risk: {row['Downside_Risk_%']:.2f}%")
        else:
            print("No predictions generated")
            
    except Exception as e:
        print(f"Error during prediction: {e}")
        import traceback
        traceback.print_exc()
    
    # Feature importance
    print("\n" + "="*70)
    print("TOP FEATURES")
    print("="*70)
    importance = forecaster.get_feature_importance_summary(top_n=10)
    if not importance.empty:
        print(importance[['feature', 'avg_importance']].to_string(index=False))
    
    return forecaster, predictions if 'predictions' in locals() else None

if __name__ == "__main__":
    forecaster, predictions = main()