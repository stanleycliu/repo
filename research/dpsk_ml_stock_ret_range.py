import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit, RandomizedSearchCV
from sklearn.preprocessing import RobustScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from ta import add_all_ta_features
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.trend import MACD, EMAIndicator, SMAIndicator, ADXIndicator
from ta.volume import VolumeWeightedAveragePrice, OnBalanceVolumeIndicator
import warnings
warnings.filterwarnings('ignore')

class SPYRangeAndReturnForecasterTA:
    def __init__(self, forecast_days=10, n_estimators=500, max_depth=20):
        """
        Initialize SPY Range & Return Forecaster using 'ta' package and RandomForest
        """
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
        """
        Add basic features without relying on ta package
        """
        df = df.copy()
        
        # Basic price features
        df['Daily_Range'] = (df['High'] - df['Low']) / df['Close'] * 100
        df['Daily_Return'] = (df['Close'] - df['Open']) / df['Open'] * 100
        df['Body_Size'] = abs(df['Close'] - df['Open']) / df['Close'] * 100
        df['Upper_Wick'] = (df['High'] - df[['Close', 'Open']].max(axis=1)) / df['Close'] * 100
        df['Lower_Wick'] = (df[['Close', 'Open']].min(axis=1) - df['Low']) / df['Close'] * 100
        
        # Moving averages (manual)
        for period in [5, 10, 20, 50]:
            df[f'SMA_{period}'] = df['Close'].rolling(period).mean()
            df[f'Dist_SMA_{period}'] = (df['Close'] / df[f'SMA_{period}'] - 1) * 100
            df[f'EMA_{period}'] = df['Close'].ewm(span=period, adjust=False).mean()
            df[f'Dist_EMA_{period}'] = (df['Close'] / df[f'EMA_{period}'] - 1) * 100
        
        # Volatility
        df['ATR_14'] = self.calculate_atr(df, 14)
        df['ATR_14_Pct'] = df['ATR_14'] / df['Close'] * 100
        
        # Bollinger Bands (manual)
        for std in [2, 2.5]:
            df[f'BB_Middle'] = df['Close'].rolling(20).mean()
            bb_std = df['Close'].rolling(20).std()
            df[f'BB_Upper_{std}'] = df['BB_Middle'] + std * bb_std
            df[f'BB_Lower_{std}'] = df['BB_Middle'] - std * bb_std
            df[f'BB_Width_{std}'] = (df[f'BB_Upper_{std}'] - df[f'BB_Lower_{std}']) / df['BB_Middle'] * 100
        
        # RSI (manual)
        df['RSI_14'] = self.calculate_rsi(df['Close'], 14)
        
        # Volume features
        df['Volume_MA_20'] = df['Volume'].rolling(20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA_20']
        
        # Price position
        df['High_Low_Ratio'] = df['High'] / df['Low'] - 1
        df['Close_Position'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
        
        # Rolling statistics
        for window in [5, 10, 20]:
            df[f'Return_Std_{window}'] = df['Daily_Return'].rolling(window).std()
            df[f'Return_Mean_{window}'] = df['Daily_Return'].rolling(window).mean()
            df[f'Return_Max_{window}'] = df['Daily_Return'].rolling(window).max()
            df[f'Return_Min_{window}'] = df['Daily_Return'].rolling(window).min()
        
        # Gap detection
        df['Gap'] = (df['Open'] - df['Close'].shift(1)) / df['Close'].shift(1) * 100
        df['Gap_Size'] = np.abs(df['Gap'])
        df['Is_Gap_Up'] = (df['Gap'] > 0.5).astype(int)
        df['Is_Gap_Down'] = (df['Gap'] < -0.5).astype(int)
        
        # Momentum
        df['ROC_5'] = df['Close'].pct_change(5) * 100
        df['ROC_10'] = df['Close'].pct_change(10) * 100
        
        # Volatility clustering
        df['Range_MA_5'] = df['Daily_Range'].rolling(5).mean()
        df['Range_MA_20'] = df['Daily_Range'].rolling(20).mean()
        df['Range_Clustering'] = df['Range_MA_5'] / df['Range_MA_20']
        
        return df.dropna()
    
    def calculate_atr(self, df, period):
        """Calculate Average True Range"""
        high = df['High']
        low = df['Low']
        close = df['Close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        return atr
    
    def calculate_rsi(self, prices, period=14):
        """Calculate RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def add_all_ta_features_custom(self, df):
        """
        Add comprehensive technical indicators with fallback to basic features
        """
        df = df.copy()
        
        # Try to use ta package, fall back to basic features if it fails
        try:
            # Use ta package's all-in-one function
            df = add_all_ta_features(
                df, 
                open="Open", 
                high="High", 
                low="Low", 
                close="Close", 
                volume="Volume",
                fillna=True
            )
            
            # Additional calculations using ta
            try:
                vwap = VolumeWeightedAveragePrice(high=df['High'], low=df['Low'], close=df['Close'], volume=df['Volume'])
                df['VWAP'] = vwap.vwap
                df['VWAP_Dist'] = (df['Close'] / df['VWAP'] - 1) * 100
            except:
                pass
            
            try:
                adx = ADXIndicator(high=df['High'], low=df['Low'], close=df['Close'], window=14)
                df['ADX'] = adx.adx()
            except:
                pass
            
            # Basic features that should always work
            df = self.add_basic_features(df)
            
        except Exception as e:
            print(f"Warning: ta package failed ({e}), using basic features only")
            df = self.add_basic_features(df)
        
        return df.dropna()
    
    def create_features_and_targets(self, df, for_training=True):
        """
        Create features and multi-step targets for both range and returns
        """
        if df is None or df.empty:
            print("Error: Input DataFrame is empty")
            return pd.DataFrame(), {}
        
        # Ensure we have required columns
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            print(f"Error: Missing columns: {missing_cols}")
            return pd.DataFrame(), {}
        
        # Add technical indicators
        df = self.add_all_ta_features_custom(df)
        
        # Check if we have data
        if df.empty:
            print("Warning: No data after adding indicators")
            return pd.DataFrame(), {}
        
        # Exclude raw price columns from features
        exclude_cols = ['Open', 'High', 'Low', 'Close', 'Volume', 'Date']
        feature_cols = [col for col in df.columns if col not in exclude_cols and not col.startswith('Unnamed')]
        
        # Remove features that are all NaN or constant
        df_clean = df[feature_cols].copy()
        if df_clean.empty:
            print("Warning: No feature columns available")
            return pd.DataFrame(), {}
        
        # Remove constant columns
        nunique = df_clean.nunique()
        df_clean = df_clean.loc[:, nunique > 1]
        feature_cols = df_clean.columns.tolist()
        
        if not feature_cols:
            print("Warning: No valid features after cleaning")
            return pd.DataFrame(), {}
        
        # Create multi-step targets
        targets = {}
        
        # 1. Range targets (volatility)
        for days in range(1, min(self.forecast_days + 1, len(df) - 1)):
            targets[f'Range_{days}d'] = df['Daily_Range'].shift(-days)
        
        # 2. Return targets
        for days in range(1, min(self.forecast_days + 1, len(df) - 1)):
            targets[f'Return_{days}d'] = (df['Close'].shift(-days) / df['Close'] - 1) * 100
            if days > 1:
                targets[f'Cumulative_Return_{days}d'] = (df['Close'].shift(-days) / df['Close'] - 1) * 100
        
        target_df = pd.DataFrame(targets)
        
        if target_df.empty:
            print("Warning: No targets created")
            return pd.DataFrame(), {}
        
        # Combine and drop NaN
        combined = pd.concat([df_clean, target_df], axis=1).dropna()
        
        if combined.empty:
            print("Warning: No data after combining features and targets")
            return pd.DataFrame(), {}
        
        X = combined[feature_cols]
        y_dict = {col: combined[col] for col in target_df.columns}
        
        if for_training:
            self.feature_names = feature_cols
            self.training_features = feature_cols
        
        return X, y_dict
    
    def encode_categorical_features(self, X, fit=True):
        """
        Encode any categorical features to numeric
        """
        X_encoded = X.copy()
        
        for col in X_encoded.columns:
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
        
        return X_encoded
    
    def train_models(self, X, y_dict, tune_hyperparams=True):
        """
        Train Random Forest models for each forecast horizon
        """
        if X is None or X.empty:
            raise ValueError("No training data available")
        
        if not y_dict:
            raise ValueError("No target variables available")
        
        print(f"Training with {X.shape[0]} samples and {X.shape[1]} features")
        
        # Store training features
        self.training_features = X.columns.tolist()
        
        # Encode categorical features
        X_encoded = self.encode_categorical_features(X, fit=True)
        self.X_encoded_columns = X_encoded.columns.tolist()
        
        # Convert to numpy
        X_array = X_encoded.values.astype(np.float64)
        X_array = np.nan_to_num(X_array, nan=0.0, posinf=0.0, neginf=0.0)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X_array)
        
        for target_name, y in y_dict.items():
            print(f"\n{'='*60}")
            print(f"Training model for: {target_name}")
            print(f"{'='*60}")
            
            y_array = y.values if isinstance(y, pd.Series) else np.array(y)
            y_array = np.nan_to_num(y_array, nan=0.0)
            
            # Split data
            split_idx = int(len(X_scaled) * 0.8)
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
                    'feature': X_encoded.columns,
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
    
    def predict_future(self, latest_data_df, days_to_predict=None):
        """
        Generate predictions for future days
        """
        if not self.is_fitted:
            raise ValueError("Model must be trained before making predictions")
        
        if days_to_predict is None:
            days_to_predict = self.forecast_days
        
        print(f"Predicting next {days_to_predict} days...")
        print(f"Latest data shape: {latest_data_df.shape}")
        
        # Debug: Check if we have enough data
        if len(latest_data_df) < 50:
            print(f"Warning: Only {len(latest_data_df)} rows in latest data. Using all available data.")
        
        # Create features from latest data
        try:
            X_latest, _ = self.create_features_and_targets(latest_data_df, for_training=False)
            print(f"Generated features shape: {X_latest.shape if not X_latest.empty else 'Empty'}")
        except Exception as e:
            print(f"Error creating features: {e}")
            raise ValueError(f"Failed to create features: {e}")
        
        if X_latest is None or X_latest.empty:
            print("No features generated. Trying with minimum data...")
            # Try with just the last few rows
            min_data = latest_data_df.tail(100)
            X_latest, _ = self.create_features_and_targets(min_data, for_training=False)
            
            if X_latest is None or X_latest.empty:
                print("Still no features. Creating fallback features...")
                # Create fallback features directly
                X_latest = self.create_fallback_features(latest_data_df)
                
                if X_latest is None or X_latest.empty:
                    raise ValueError("Cannot generate features from latest data")
        
        # Get only the last row
        X_latest = X_latest.iloc[-1:].copy()
        
        # Ensure columns match training
        if self.training_features is not None:
            # Add missing columns
            for col in self.training_features:
                if col not in X_latest.columns:
                    X_latest[col] = 0
            X_latest = X_latest[self.training_features]
        
        # Encode categorical features
        X_latest_encoded = self.encode_categorical_features(X_latest, fit=False)
        
        # Ensure encoded columns match
        if self.X_encoded_columns is not None:
            for col in self.X_encoded_columns:
                if col not in X_latest_encoded.columns:
                    X_latest_encoded[col] = 0
            X_latest_encoded = X_latest_encoded[self.X_encoded_columns]
        
        # Convert to numpy
        X_latest_array = X_latest_encoded.values.astype(np.float64)
        X_latest_array = np.nan_to_num(X_latest_array, nan=0.0, posinf=0.0, neginf=0.0)
        
        if X_latest_array.shape[1] == 0:
            raise ValueError("No features available for prediction")
        
        # Scale
        X_latest_scaled = self.scaler.transform(X_latest_array.reshape(1, -1))
        
        # Generate predictions
        predictions = []
        for day in range(1, days_to_predict + 1):
            day_pred = {'Day': day}
            
            # Range prediction
            range_target = f'Range_{day}d'
            if range_target in self.models:
                pred = self.models[range_target]['model'].predict(X_latest_scaled)[0]
                day_pred['Expected_Range_Pct'] = max(0, pred)
            
            # Return prediction
            return_target = f'Return_{day}d'
            if return_target in self.models:
                pred = self.models[return_target]['model'].predict(X_latest_scaled)[0]
                day_pred['Expected_Return_Pct'] = pred
                day_pred['Return_Direction'] = 'Bullish' if pred > 0 else 'Bearish' if pred < 0 else 'Neutral'
            
            predictions.append(day_pred)
        
        return pd.DataFrame(predictions)
    
    def create_fallback_features(self, df):
        """
        Create minimal fallback features when normal feature generation fails
        """
        try:
            df = df.tail(50).copy()
            
            # Basic features
            features = pd.DataFrame()
            features['Daily_Range'] = (df['High'] - df['Low']) / df['Close'] * 100
            features['Daily_Return'] = (df['Close'] - df['Open']) / df['Open'] * 100
            features['Close_MA_5'] = df['Close'].rolling(5).mean()
            features['Close_MA_20'] = df['Close'].rolling(20).mean()
            features['Volume_Ratio'] = df['Volume'] / df['Volume'].rolling(20).mean()
            features['ATR'] = (df['High'] - df['Low']).rolling(14).mean() / df['Close'] * 100
            
            # Price position
            features['Close_Position'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
            
            # Rolling returns
            features['Return_Std_5'] = features['Daily_Return'].rolling(5).std()
            features['Return_Mean_5'] = features['Daily_Return'].rolling(5).mean()
            
            # Gap
            features['Gap'] = (df['Open'] - df['Close'].shift(1)) / df['Close'].shift(1) * 100
            
            # Drop NaN
            features = features.dropna()
            
            return features
        except Exception as e:
            print(f"Error creating fallback features: {e}")
            return pd.DataFrame()

# Complete usage example
def main():
    """
    Complete example of using the SPY Range & Return Forecaster
    """
    print("Loading data...")
    
    # Try to load real data, or generate sample data
    try:
        # Try to load your actual data
        df = pd.read_csv('SPY_data.csv')
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date')
        print(f"Loaded {len(df)} rows of data")
    except:
        print("No data file found. Generating sample data...")
        # Generate sample data
        np.random.seed(42)
        dates = pd.date_range('2018-01-01', periods=1500, freq='D')
        
        # Simulate SPY price
        base_price = 250
        returns = np.random.randn(len(dates)) * 0.01
        
        # Add volatility clustering and trends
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
            'Date': dates,
            'Open': open_p,
            'High': high,
            'Low': low,
            'Close': close,
            'Volume': volume
        })
        print(f"Generated {len(df)} rows of sample data")
    df= pd.read_csv(r"c:\Data\SPY_Data.csv")  
    # Ensure data is sorted
    df = df.sort_values('Date').reset_index(drop=True)
    
    # Split data
    train_size = int(len(df) * 0.8)
    train_df = df[:train_size]
    test_df = df[train_size:]
    
    print(f"Training data: {len(train_df)} rows")
    print(f"Test data: {len(test_df)} rows")
    
    # Initialize forecaster
    forecaster = SPYRangeAndReturnForecasterTA(
        forecast_days=5,
        n_estimators=100,
        max_depth=15
    )
    
    # Create features and targets
    print("\nCreating features...")
    X, y_dict = forecaster.create_features_and_targets(train_df, for_training=True)
    
    if X.empty:
        print("Error: Could not create features. Check your data format.")
        return None, None, None
    
    print(f"Features shape: {X.shape}")
    print(f"Number of features: {len(forecaster.feature_names)}")
    print(f"Available targets: {list(y_dict.keys())[:5]}...")
    
    # Train models
    print("\nTraining models...")
    forecaster.train_models(X, y_dict, tune_hyperparams=False)
    
    # Generate predictions
    print("\n" + "="*70)
    print("SPY Range & Return Forecast")
    print("="*70)
    
    # Use last 100 days for prediction context
    latest_data = df.tail(100)
    predictions = forecaster.predict_future(latest_data, days_to_predict=5)
    
    if predictions is not None and not predictions.empty:
        print("\nPredictions:")
        print(predictions.round(2).to_string(index=False))
    else:
        print("Could not generate predictions")
    
    return forecaster, df, predictions

if __name__ == "__main__":
    forecaster, data, predictions = main()