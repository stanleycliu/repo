import os

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import TimeSeriesSplit, RandomizedSearchCV
from sklearn.preprocessing import RobustScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score
from scipy import stats
from ta import add_all_ta_features
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.trend import MACD, EMAIndicator, SMAIndicator, ADXIndicator
from ta.volume import VolumeWeightedAveragePrice, OnBalanceVolumeIndicator
import warnings
warnings.filterwarnings('ignore')

class EquityRangeAndReturnForecasterTA:
    def __init__(self, forecast_days=10, n_estimators=500, max_depth=20):
        """
        Initialize Equity Range & Return Forecaster with position analysis
        """
        self.forecast_days = forecast_days
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.scaler = RobustScaler()
        self.models = {}
        self.classification_models = {}  # For position classification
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
        df['Daily_Range'] = (df['high'] - df['low']) / df['close'] * 100
        df['Daily_Return'] = (df['close'] - df['open']) / df['open'] * 100
        df['Body_Size'] = abs(df['close'] - df['open']) / df['close'] * 100
        df['Upper_Wick'] = (df['high'] - df[['close', 'open']].max(axis=1)) / df['close'] * 100
        df['Lower_Wick'] = (df[['close', 'open']].min(axis=1) - df['low']) / df['close'] * 100
        
        # Moving averages
        for period in [5, 10, 20, 50]:
            df[f'SMA_{period}'] = df['close'].rolling(period).mean()
            df[f'Dist_SMA_{period}'] = (df['close'] / df[f'SMA_{period}'] - 1) * 100
            df[f'EMA_{period}'] = df['close'].ewm(span=period, adjust=False).mean()
            df[f'Dist_EMA_{period}'] = (df['close'] / df[f'EMA_{period}'] - 1) * 100
        
        # Volatility
        df['ATR_14'] = self.calculate_atr(df, 14)
        df['ATR_14_Pct'] = df['ATR_14'] / df['close'] * 100
        
        # Bollinger Bands
        for std in [2, 2.5]:
            df[f'BB_Middle'] = df['close'].rolling(20).mean()
            bb_std = df['close'].rolling(20).std()
            df[f'BB_Upper_{std}'] = df['BB_Middle'] + std * bb_std
            df[f'BB_Lower_{std}'] = df['BB_Middle'] - std * bb_std
            df[f'BB_Width_{std}'] = (df[f'BB_Upper_{std}'] - df[f'BB_Lower_{std}']) / df['BB_Middle'] * 100
        
        # RSI
        df['RSI_14'] = self.calculate_rsi(df['close'], 14)
        
        # Volume features
        df['Volume_MA_20'] = df['volume'].rolling(20).mean()
        df['Volume_Ratio'] = df['volume'] / df['Volume_MA_20']
        
        # Price position
        df['High_Low_Ratio'] = df['high'] / df['low'] - 1
        df['Close_Position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)
        
        # Rolling statistics
        for window in [5, 10, 20]:
            df[f'Return_Std_{window}'] = df['Daily_Return'].rolling(window).std()
            df[f'Return_Mean_{window}'] = df['Daily_Return'].rolling(window).mean()
            df[f'Return_Max_{window}'] = df['Daily_Return'].rolling(window).max()
            df[f'Return_Min_{window}'] = df['Daily_Return'].rolling(window).min()
        
        # Gap detection
        df['Gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
        df['Gap_Size'] = np.abs(df['Gap'])
        df['Is_Gap_Up'] = (df['Gap'] > 0.5).astype(int)
        df['Is_Gap_Down'] = (df['Gap'] < -0.5).astype(int)
        
        # Momentum
        df['ROC_5'] = df['close'].pct_change(5) * 100
        df['ROC_10'] = df['close'].pct_change(10) * 100
        
        # Volatility clustering
        df['Range_MA_5'] = df['Daily_Range'].rolling(5).mean()
        df['Range_MA_20'] = df['Daily_Range'].rolling(20).mean()
        df['Range_Clustering'] = df['Range_MA_5'] / df['Range_MA_20']
        
        return df.dropna()
    
    def calculate_atr(self, df, period):
        """Calculate Average True Range"""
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
            ta_features=['open', 'high', 'low', 'close', 'volume', 
                'volume_cmf','volume_mfi','trend_macd','trend_macd_signal','trend_macd_diff','trend_vortex_ind_diff','trend_adx','trend_adx_pos',
                         'trend_adx_neg','momentum_rsi','momentum_stoch_rsi','others_dr']
            df= df[ta_features]
            try:
                vwap = VolumeWeightedAveragePrice(high=df['high'], low=df['low'], close=df['close'], volume=df['volume'])
                df['VWAP'] = vwap.vwap
                df['VWAP_Dist'] = (df['close'] / df['VWAP'] - 1) * 100
            except:
                pass
            
            try:
                adx = ADXIndicator(high=df['high'], low=df['low'], close=df['close'], window=14)
                df['ADX'] = adx.adx()
            except:
                pass
            
            df = self.add_basic_features(df)
            
        except Exception as e:
            print(f"Warning: ta package failed ({e}), using basic features only")
            df = self.add_basic_features(df)
        
        return df.dropna()
    
    def create_features_and_targets(self, df, for_training=True):
        """
        Create features and multi-step targets including position analysis
        """
        if df is None or df.empty:
            print("Error: Input DataFrame is empty")
            return pd.DataFrame(), {}
        
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            print(f"Error: Missing columns: {missing_cols}")
            return pd.DataFrame(), {}
        
        df = self.add_all_ta_features_custom(df)
        
        if df.empty:
            print("Warning: No data after adding indicators")
            return pd.DataFrame(), {}
        
        exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'date']
        feature_cols = [col for col in df.columns if col not in exclude_cols and not col.startswith('Unnamed')]
        
        df_clean = df[feature_cols].copy()
        if df_clean.empty:
            print("Warning: No feature columns available")
            return pd.DataFrame(), {}
        
        nunique = df_clean.nunique()
        #Remove columnns with only one unique value (constant features)
        df_clean = df_clean.loc[:, nunique > 1]
        feature_cols = df_clean.columns.tolist()
        
        if not feature_cols:
            print("Warning: No valid features after cleaning")
            return pd.DataFrame(), {}
        
        targets = {}
        
        # 1. Range targets (volatility)
        for days in range(1, min(self.forecast_days + 1, len(df) - 1)):
            targets[f'Range_{days}d'] = df['Daily_Range'].shift(-days)
        
        # 2. Return targets
        for days in range(1, min(self.forecast_days + 1, len(df) - 1)):
            targets[f'Return_{days}d'] = (df['close'].shift(-days) / df['close'] - 1) * 100
            if days > 1:
                targets[f'Cumulative_Return_{days}d'] = (df['close'].shift(-days) / df['close'] - 1) * 100
        
        # 3. POSITION TARGETS - where does the close fall within the range?
        for days in range(1, min(self.forecast_days + 1, len(df) - 1)):
            future_high = df['high'].shift(-days)
            future_low = df['low'].shift(-days)
            future_close = df['close'].shift(-days)
            
            # Position within range (0 to 1)
            targets[f'Position_{days}d'] = (future_close - future_low) / (future_high - future_low + 1e-10)
            
            # Position categories
            position = (future_close - future_low) / (future_high - future_low + 1e-10)
            targets[f'Position_Category_{days}d'] = np.where(
                position < 0.33, 0,  # Lower third
                np.where(position < 0.67, 1,  # Middle third
                        2)  # Upper third
            )
            
            # Return relative to range
            targets[f'Return_Range_Ratio_{days}d'] = targets[f'Return_{days}d'] / (targets[f'Range_{days}d'] + 0.001)
            
            # Bullish/Bearish intensity (how strong is the move)
            targets[f'Bullish_Intensity_{days}d'] = np.where(
                targets[f'Return_{days}d'] > 0,
                targets[f'Return_{days}d'] / (targets[f'Range_{days}d'] + 0.001),
                0
            )
            targets[f'Bearish_Intensity_{days}d'] = np.where(
                targets[f'Return_{days}d'] < 0,
                -targets[f'Return_{days}d'] / (targets[f'Range_{days}d'] + 0.001),
                0
            )
            
            # High/Low extremes relative to close
            targets[f'Upside_Potential_{days}d'] = (future_high / future_close - 1) * 100
            targets[f'Downside_Risk_{days}d'] = (future_close / future_low - 1) * 100
        
        target_df = pd.DataFrame(targets)
        
        if target_df.empty:
            print("Warning: No targets created")
            return pd.DataFrame(), {}
        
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
        """Encode categorical features to numeric"""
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
        Train models including position classification
        """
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
            # Check if it's a classification target
            is_classification = 'Category' in target_name or 'Direction' in target_name
            
            print(f"\n{'='*60}")
            print(f"Training model for: {target_name} ({'Classification' if is_classification else 'Regression'})")
            print(f"{'='*60}")
            
            y_array = y.values if isinstance(y, pd.Series) else np.array(y)
            y_array = np.nan_to_num(y_array, nan=0.0)
            
            split_idx = int(len(X_scaled) * 0.8)
            X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
            y_train, y_test = y_array[:split_idx], y_array[split_idx:]
            
            if is_classification:
                # Use RandomForestClassifier for categorical targets
                model = RandomForestClassifier(
                    n_estimators=self.n_estimators,
                    max_depth=self.max_depth,
                    random_state=42,
                    n_jobs=-1
                )
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                accuracy = accuracy_score(y_test, y_pred)
                print(f"Accuracy: {accuracy:.4f}")
            else:
                # Use RandomForestRegressor for continuous targets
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
                
                y_pred = model.predict(X_test)
                mae = mean_absolute_error(y_test, y_pred)
                rmse = np.sqrt(mean_squared_error(y_test, y_pred))
                r2 = r2_score(y_test, y_pred)
                print(f"MAE: {mae:.4f}, RMSE: {rmse:.4f}, R²: {r2:.4f}")
            
            self.models[target_name] = {
                'model': model,
                'is_classification': is_classification
            }
            
            if hasattr(model, 'feature_importances_'):
                importance = pd.DataFrame({
                    'feature': X_encoded.columns,
                    'importance': model.feature_importances_
                }).sort_values('importance', ascending=False)
                self.feature_importance[target_name] = importance
        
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
        Generate comprehensive predictions including position analysis
        """
        if not self.is_fitted:
            raise ValueError("Model must be trained before making predictions")
        
        if days_to_predict is None:
            days_to_predict = self.forecast_days
        
        print(f"Predicting next {days_to_predict} days...")
        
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
        
        predictions = []
        
        for day in range(1, days_to_predict + 1):
            day_pred = {
                'Day': day,
                'Trading_Zone': 'Unknown',
                'Risk_Level': 'Medium'
            }
            
            # Get range prediction
            range_target = f'Range_{day}d'
            if range_target in self.models:
                pred = self.models[range_target]['model'].predict(X_latest_scaled)[0]
                day_pred['Expected_Range_Pct'] = max(0, pred)
            
            # Get return prediction
            return_target = f'Return_{day}d'
            if return_target in self.models:
                pred = self.models[return_target]['model'].predict(X_latest_scaled)[0]
                day_pred['Expected_Return_Pct'] = pred
                day_pred['Return_Direction'] = 'Bullish' if pred > 0 else 'Bearish' if pred < 0 else 'Neutral'
            
            # Get position within range (0 to 1)
            position_target = f'Position_{day}d'
            if position_target in self.models:
                pred_position = self.models[position_target]['model'].predict(X_latest_scaled)[0]
                pred_position = np.clip(pred_position, 0, 1)
                day_pred['Position_In_Range'] = pred_position
                
                # Determine position category
                if pred_position < 0.33:
                    day_pred['Position_Category'] = 'Lower Third'
                    day_pred['Trading_Zone'] = 'Support Zone'
                elif pred_position < 0.67:
                    day_pred['Position_Category'] = 'Middle Third'
                    day_pred['Trading_Zone'] = 'Neutral Zone'
                else:
                    day_pred['Position_Category'] = 'Upper Third'
                    day_pred['Trading_Zone'] = 'Resistance Zone'
            
            # Get position category (classification)
            cat_target = f'Position_Category_{day}d'
            if cat_target in self.models:
                pred_cat = self.models[cat_target]['model'].predict(X_latest_scaled)[0]
                categories = ['Lower Third (Support)', 'Middle Third (Neutral)', 'Upper Third (Resistance)']
                day_pred['Position_Class'] = categories[int(pred_cat)] if 0 <= pred_cat < 3 else 'Unknown'
            
            # Get return/range ratio
            ratio_target = f'Return_Range_Ratio_{day}d'
            if ratio_target in self.models:
                pred_ratio = self.models[ratio_target]['model'].predict(X_latest_scaled)[0]
                day_pred['Return_Range_Ratio'] = pred_ratio
                
                # Interpret the ratio
                if day_pred.get('Expected_Return_Pct', 0) > 0:
                    if pred_ratio > 0.5:
                        day_pred['Efficiency'] = 'High (Strong Bullish)'
                    elif pred_ratio > 0.3:
                        day_pred['Efficiency'] = 'Medium (Moderate Bullish)'
                    else:
                        day_pred['Efficiency'] = 'Low (Weak Bullish)'
                else:
                    if pred_ratio < -0.5:
                        day_pred['Efficiency'] = 'High (Strong Bearish)'
                    elif pred_ratio < -0.3:
                        day_pred['Efficiency'] = 'Medium (Moderate Bearish)'
                    else:
                        day_pred['Efficiency'] = 'Low (Weak Bearish)'
            
            # Get bullish intensity
            bull_target = f'Bullish_Intensity_{day}d'
            if bull_target in self.models:
                day_pred['Bullish_Intensity'] = self.models[bull_target]['model'].predict(X_latest_scaled)[0]
            
            # Get bearish intensity
            bear_target = f'Bearish_Intensity_{day}d'
            if bear_target in self.models:
                day_pred['Bearish_Intensity'] = self.models[bear_target]['model'].predict(X_latest_scaled)[0]
            
            # Get upside potential
            upside_target = f'Upside_Potential_{day}d'
            if upside_target in self.models:
                day_pred['Upside_Potential_Pct'] = max(0, self.models[upside_target]['model'].predict(X_latest_scaled)[0])
            
            # Get downside risk
            downside_target = f'Downside_Risk_{day}d'
            if downside_target in self.models:
                day_pred['Downside_Risk_Pct'] = max(0, self.models[downside_target]['model'].predict(X_latest_scaled)[0])
            
            # Calculate Risk/Reward ratio
            if 'Upside_Potential_Pct' in day_pred and 'Downside_Risk_Pct' in day_pred:
                if day_pred['Downside_Risk_Pct'] > 0:
                    day_pred['Risk_Reward_Ratio'] = day_pred['Upside_Potential_Pct'] / day_pred['Downside_Risk_Pct']
                else:
                    day_pred['Risk_Reward_Ratio'] = 0
                
                # Risk level assessment
                if day_pred['Risk_Reward_Ratio'] > 2:
                    day_pred['Risk_Level'] = 'Low (Favorable)'
                elif day_pred['Risk_Reward_Ratio'] > 1:
                    day_pred['Risk_Level'] = 'Medium'
                else:
                    day_pred['Risk_Level'] = 'High (Unfavorable)'
            
            # Generate trading signal based on position + return
            if all(k in day_pred for k in ['Expected_Return_Pct', 'Position_Category']):
                ret = day_pred['Expected_Return_Pct']
                pos = day_pred['Position_Category']
                
                if ret > 0 and pos in ['Lower Third', 'Middle Third']:
                    day_pred['Signal'] = 'STRONG BUY'
                    day_pred['Signal_Strength'] = 'high'
                elif ret > 0 and pos == 'Upper Third':
                    day_pred['Signal'] = 'CAUTIOUS BUY'
                    day_pred['Signal_Strength'] = 'Medium'
                elif ret < 0 and pos in ['Upper Third', 'Middle Third']:
                    day_pred['Signal'] = 'STRONG SELL'
                    day_pred['Signal_Strength'] = 'high'
                elif ret < 0 and pos == 'Lower Third':
                    day_pred['Signal'] = 'CAUTIOUS SELL'
                    day_pred['Signal_Strength'] = 'Medium'
                else:
                    day_pred['Signal'] = 'HOLD'
                    day_pred['Signal_Strength'] = 'low'
            
            predictions.append(day_pred)
        
        return pd.DataFrame(predictions)
    
    def create_fallback_features(self, df):
        """Create minimal fallback features"""
        try:
            df = df.tail(50).copy()
            
            features = pd.DataFrame()
            features['Daily_Range'] = (df['high'] - df['low']) / df['close'] * 100
            features['Daily_Return'] = (df['close'] - df['open']) / df['open'] * 100
            features['Close_MA_5'] = df['close'].rolling(5).mean()
            features['Close_MA_20'] = df['close'].rolling(20).mean()
            features['Volume_Ratio'] = df['volume'] / df['volume'].rolling(20).mean()
            features['ATR'] = (df['high'] - df['low']).rolling(14).mean() / df['close'] * 100
            features['Close_Position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)
            features['Return_Std_5'] = features['Daily_Return'].rolling(5).std()
            features['Return_Mean_5'] = features['Daily_Return'].rolling(5).mean()
            features['Gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
            
            return features.dropna()
        except Exception as e:
            print(f"Error creating fallback features: {e}")
            return pd.DataFrame()

# Complete usage example
def main():
    """
    Complete example with position analysis
    """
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
        #df = pd.read_csv('Equity_data.csv')
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        print(f"Loaded {len(df)} rows of data")
    except:
        print("No data file found. Generating sample data...")
        np.random.seed(42)
        dates = pd.date_range('2020-01-01', periods=1500, freq='D')
        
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
        df= pd.read_csv(r"c:\Data\Equity_Data.csv")  
        print(f"Generated {len(df)} rows of sample data")
    
    df = df.sort_values('date').reset_index(drop=True)
    SPLIT_RATIO =0.92
    train_size = int(len(df) * SPLIT_RATIO)
    train_df = df[:train_size]
    test_df = df[train_size:]
    
    print(f"Training data: {len(train_df)} rows")
    print(f"Test data: {len(test_df)} rows")
    
    forecaster = EquityRangeAndReturnForecasterTA(
        forecast_days=5,
        n_estimators=100,
        max_depth=15
    )
    
    print("\nCreating features...")
    X, y_dict = forecaster.create_features_and_targets(train_df, for_training=True)
    
    if X.empty:
        print("Error: Could not create features. Check your data format.")
        return None, None, None
    
    print(f"Features shape: {X.shape}")
    print(f"Number of features: {len(forecaster.feature_names)}")
    
    
    print("\nTraining models...")
    forecaster.train_models(X, y_dict, tune_hyperparams=False)
    
    print("\n" + "="*70)
    print("Equity Range & Return Forecast with Position Analysis")
    print("="*70)
    
    latest_data = df.tail(100)
    predictions = forecaster.predict_future(latest_data, days_to_predict=5)
    
    if predictions is not None and not predictions.empty:
        # Select and reorder columns for better readability
        display_cols = ['Day', 'Expected_Range_Pct', 'Expected_Return_Pct', 
                       'Return_Direction', 'Position_In_Range', 'Position_Category',
                       'Trading_Zone', 'Signal', 'Signal_Strength', 'Risk_Level',
                       'Risk_Reward_Ratio', 'Efficiency']
        
        available_cols = [col for col in display_cols if col in predictions.columns]
        print("\nPredictions with Position Analysis:")
        print(predictions[available_cols].round(3).to_string(index=False))
        
        # Print summary
        print("\n" + "="*70)
        print("Trading Summary")
        print("="*70)
        for _, row in predictions.iterrows():
            print(f"Day {int(row['Day'])}: {row.get('Signal', 'N/A')} - "
                  f"Expected Return: {row.get('Expected_Return_Pct', 0):.2f}%, "
                  f"Position: {row.get('Position_Category', 'N/A')}, "
                  f"Risk/Reward: {row.get('Risk_Reward_Ratio', 0):.2f}")
    else:
        print("Could not generate predictions")
    
    return forecaster, df, predictions

if __name__ == "__main__":
    forecaster, data, predictions = main()