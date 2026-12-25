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
from ta.volume import volumeWeightedAveragePrice, OnBalancevolumeIndicator
import warnings
warnings.filterwarnings('ignore')

class SPYRangeForecasterTA:
    def __init__(self, forecast_days=10, n_estimators=500, max_depth=20):
        """
        Initialize SPY Range Forecaster using 'ta' package and RandomForest
        
        Parameters:
        -----------
        forecast_days : int, days to forecast ahead (1-10)
        n_estimators : int, number of trees in Random Forest
        max_depth : int, maximum depth of trees
        """
        self.forecast_days = forecast_days
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.scaler = RobustScaler()  # More robust to outliers
        self.models = {}
        self.feature_importance = {}
        
    def add_all_ta_features_custom(self, df):
        """
        Add comprehensive technical indicators using 'ta' package
        """
        df = df.copy()
        
        # Use ta package's all-in-one function for basic indicators
        df = add_all_ta_features(
            df, 
            open="open", 
            high="high", 
            low="low", 
            close="close", 
            volume="volume",
            fillna=True
        )
        
        # Calculate daily range and returns
        df['Daily_Range'] = (df['high'] - df['low']) / df['close'] * 100
        df['Daily_Return'] = (df['close'] - df['open']) / df['open'] * 100
        df['Body_Size'] = abs(df['close'] - df['open']) / df['close'] * 100
        df['Upper_Wick'] = (df['high'] - df[['close', 'open']].max(axis=1)) / df['close'] * 100
        df['lower_Wick'] = (df[['close', 'open']].min(axis=1) - df['low']) / df['close'] * 100
        
        # 1. Enhanced Moving Averages
        for period in [5, 10, 20, 50, 100, 200]:
            # SMA
            sma = SMAIndicator(df['close'], window=period)
            df[f'SMA_{period}'] = sma.sma_indicator()
            df[f'Dist_SMA_{period}'] = (df['close'] / df[f'SMA_{period}'] - 1) * 100
            
            # EMA
            ema = EMAIndicator(df['close'], window=period)
            df[f'EMA_{period}'] = ema.ema_indicator()
            df[f'Dist_EMA_{period}'] = (df['close'] / df[f'EMA_{period}'] - 1) * 100
        
        # 2. volume Weighted Average Price (VWAP)
        vwap = volumeWeightedAveragePrice(df['high'], df['low'], df['close'], df['volume'])
        df['VWAP'] = vwap.vwap()
        df['VWAP_Dist'] = (df['close'] / df['VWAP'] - 1) * 100
        
        # 3. On-Balance volume (OBV)
        obv = OnBalancevolumeIndicator(df['close'], df['volume'])
        df['OBV'] = obv.on_balance_volume()
        df['OBV_MA'] = df['OBV'].rolling(20).mean()
        df['OBV_Ratio'] = df['OBV'] / df['OBV_MA']
        
        # 4. Enhanced Volatility
        for period in [7, 14, 21, 30]:
            atr = AverageTrueRange(df['high'], df['low'], df['close'], window=period)
            df[f'ATR_{period}'] = atr.average_true_range()
            df[f'ATR_{period}_Pct'] = df[f'ATR_{period}'] / df['close'] * 100
            
            # Volatility ratios
            df[f'ATR_{period}_Ratio'] = df[f'ATR_{period}'] / df[f'ATR_{period}'].rolling(period*3).mean()
        
        # Bollinger Bands with multiple standard deviations
        for std in [2, 2.5, 3]:
            bb = BollingerBands(df['close'], window=20, window_dev=std)
            df[f'BB_Upper_{std}'] = bb.bollinger_hband()
            df[f'BB_Middle_{std}'] = bb.bollinger_mavg()
            df[f'BB_lower_{std}'] = bb.bollinger_lband()
            df[f'BB_Width_{std}'] = (df[f'BB_Upper_{std}'] - df[f'BB_lower_{std}']) / df[f'BB_Middle_{std}'] * 100
            df[f'BB_Position_{std}'] = (df['close'] - df[f'BB_lower_{std}']) / (df[f'BB_Upper_{std}'] - df[f'BB_lower_{std}'] + 1e-10)
            df[f'BB_%B_{std}'] = (df['close'] - df[f'BB_lower_{std}']) / (df[f'BB_Upper_{std}'] - df[f'BB_lower_{std}'] + 1e-10)
        
        # 5. Momentum with multiple RSI periods
        for period in [7, 14, 21, 30]:
            rsi = RSIIndicator(df['close'], window=period)
            df[f'RSI_{period}'] = rsi.rsi()
            
            # RSI extremes and divergences
            df[f'RSI_{period}_ZScore'] = (df[f'RSI_{period}'] - df[f'RSI_{period}'].rolling(period*2).mean()) / df[f'RSI_{period}'].rolling(period*2).std()
            
        # 6. Stochastic Oscillator
        stoch = StochasticOscillator(df['high'], df['low'], df['close'], window=14, smooth_window=3)
        df['Stoch_K'] = stoch.stoch()
        df['Stoch_D'] = stoch.stoch_signal()
        df['Stoch_Diff'] = df['Stoch_K'] - df['Stoch_D']
        
        # 7. MACD with custom parameters
        for fast, slow, signal in [(12, 26, 9), (8, 21, 5), (10, 30, 10)]:
            macd = MACD(df['close'], window_slow=slow, window_fast=fast, window_sign=signal)
            df[f'MACD_{fast}_{slow}'] = macd.macd()
            df[f'MACD_Signal_{fast}_{slow}'] = macd.macd_signal()
            df[f'MACD_Diff_{fast}_{slow}'] = macd.macd_diff()
        
        # 8. ADX (Trend Strength)
        adx = ADXIndicator(df['high'], df['low'], df['close'], window=14)
        df['ADX'] = adx.adx()
        df['ADX_Pos'] = adx.adx_pos()
        df['ADX_Neg'] = adx.adx_neg()
        
        # 9. volume indicators
        df['volume_MA_5'] = df['volume'].rolling(5).mean()
        df['volume_MA_20'] = df['volume'].rolling(20).mean()
        df['volume_Ratio'] = df['volume'] / df['volume_MA_20']
        df['volume_Change'] = df['volume'].pct_change() * 100
        
        # 10. Price Patterns
        # Gap detection
        df['Gap'] = (df['open'] - df['close'].shift(1)) / df['close'].shift(1) * 100
        df['Gap_Size'] = np.abs(df['Gap'])
        df['Is_Gap_Up'] = (df['Gap'] > 0.5).astype(int)
        df['Is_Gap_Down'] = (df['Gap'] < -0.5).astype(int)
        
        # Price position in range
        df['high_low_Ratio'] = df['high'] / df['low'] - 1
        df['close_Position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)
        df['close_Position_MA'] = df['close_Position'].rolling(10).mean()
        
        # 11. Custom features - volatility clustering
        df['Range_MA_5'] = df['Daily_Range'].rolling(5).mean()
        df['Range_MA_20'] = df['Daily_Range'].rolling(20).mean()
        df['Range_MA_50'] = df['Daily_Range'].rolling(50).mean()
        df['Range_Clustering'] = df['Range_MA_5'] / df['Range_MA_50']
        
        # 12. Rolling statistics
        for window in [5, 10, 20]:
            df[f'Return_Std_{window}'] = df['Daily_Return'].rolling(window).std()
            df[f'Return_Skew_{window}'] = df['Daily_Return'].rolling(window).skew()
            df[f'Return_Kurt_{window}'] = df['Daily_Return'].rolling(window).kurt()
            df[f'Return_Max_{window}'] = df['Daily_Return'].rolling(window).max()
            df[f'Return_Min_{window}'] = df['Daily_Return'].rolling(window).min()
            
        # 13. Momentum of momentum
        df['Return_Momentum'] = df['Daily_Return'].rolling(3).mean()
        df['Return_Momentum_Change'] = df['Return_Momentum'] - df['Return_Momentum'].shift(5)
        
        return df.dropna()
    
    def create_features_and_targets(self, df):
        """
        Create features and multi-step targets
        """
        # Add technical indicators
        df = self.add_all_ta_features_custom(df)
        
        # Exclude raw price columns from features
        exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'Date']
        feature_cols = [col for col in df.columns if col not in exclude_cols and not col.startswith('Unnamed')]
        
        # Remove features that are all NaN or constant
        df_clean = df[feature_cols].copy()
        df_clean = df_clean.loc[:, df_clean.nunique() > 1]
        feature_cols = df_clean.columns.tolist()
        
        # Create multi-step targets
        targets = {}
        for days in range(1, self.forecast_days + 1):
            # Main target: Daily Range
            targets[f'Range_{days}d'] = df['Daily_Range'].shift(-days)
            # Additional targets for more context
            targets[f'Return_{days}d'] = df['Daily_Return'].shift(-days)
            targets[f'Volatility_{days}d'] = df['Daily_Range'].rolling(5).mean().shift(-days)
        
        target_df = pd.DataFrame(targets)
        
        # Combine and drop NaN
        combined = pd.concat([df_clean, target_df], axis=1).dropna()
        
        X = combined[feature_cols]
        y_dict = {col: combined[col] for col in target_df.columns}
        
        self.feature_names = feature_cols
        
        return X, y_dict
    
    def hyperparameter_tuning(self, X_train, y_train):
        """
        Perform hyperparameter tuning for RandomForest
        """
        # Parameter distribution for randomized search
        param_dist = {
            'n_estimators': [100, 200, 300, 500, 700],
            'max_depth': [10, 15, 20, 25, 30, None],
            'min_samples_split': [2, 5, 10, 15],
            'min_samples_leaf': [1, 2, 4, 8],
            'max_features': ['sqrt', 'log2', None],
            'bootstrap': [True, False],
            'min_impurity_decrease': [0.0, 0.01, 0.05]
        }
        
        # Use TimeSeriesSplit for proper validation
        tscv = TimeSeriesSplit(n_splits=3)
        
        # Initialize base model
        rf = RandomForestRegressor(random_state=42, n_jobs=-1)
        
        # Randomized search
        random_search = RandomizedSearchCV(
            estimator=rf,
            param_distributions=param_dist,
            n_iter=30,
            cv=tscv,
            scoring='neg_mean_absolute_error',
            random_state=42,
            n_jobs=-1,
            verbose=1
        )
        
        # Fit on training data
        random_search.fit(X_train, y_train)
        
        print(f"\nBest parameters: {random_search.best_params_}")
        print(f"Best score: {-random_search.best_score_:.4f}")
        
        return random_search.best_estimator_
    
    def train_models(self, X, y_dict, tune_hyperparams=True):
        """
        Train Random Forest models for each forecast horizon
        """
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        for target_name, y in y_dict.items():
            print(f"\n{'='*50}")
            print(f"Training model for: {target_name}")
            print(f"{'='*50}")
            
            # Split data (time series split)
            split_idx = int(len(X) * 0.8)
            X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
            y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
            
            # Hyperparameter tuning or use default parameters
            if tune_hyperparams:
                model = self.hyperparameter_tuning(X_train, y_train)
            else:
                model = RandomForestRegressor(
                    n_estimators=self.n_estimators,
                    max_depth=self.max_depth,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    max_features='sqrt',
                    random_state=42,
                    n_jobs=-1
                )
                model.fit(X_train, y_train)
            
            # Make predictions
            y_pred = model.predict(X_test)
            
            # Calculate metrics
            mae = mean_absolute_error(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            r2 = r2_score(y_test, y_pred)
            mape = np.mean(np.abs((y_test - y_pred) / (y_test + 1e-10))) * 100
            
            # Direction accuracy (for range prediction)
            direction_accuracy = np.mean(
                np.sign(y_pred[1:] - y_pred[:-1]) == 
                np.sign(y_test.values[1:] - y_test.values[:-1])
            ) * 100
            
            print(f"\nResults for {target_name}:")
            print(f"  MAE: {mae:.4f}")
            print(f"  RMSE: {rmse:.4f}")
            print(f"  R²: {r2:.4f}")
            print(f"  MAPE: {mape:.2f}%")
            print(f"  Direction Accuracy: {direction_accuracy:.2f}%")
            
            # Store model and test data
            self.models[target_name] = {
                'model': model,
                'X_train': X_train,
                'X_test': X_test,
                'y_train': y_train,
                'y_test': y_test,
                'y_pred': y_pred,
                'metrics': {
                    'mae': mae,
                    'rmse': rmse,
                    'r2': r2,
                    'mape': mape,
                    'direction_accuracy': direction_accuracy
                }
            }
            
            # Feature importance
            importance = pd.DataFrame({
                'feature': self.feature_names,
                'importance': model.feature_importances_
            }).sort_values('importance', ascending=False)
            
            self.feature_importance[target_name] = importance
            
            print(f"\nTop 10 Features for {target_name}:")
            print(importance.head(10))
        
        return self.models
    
    def predict_future(self, latest_data_df, days_to_predict=None):
        """
        Generate predictions for future days
        """
        if days_to_predict is None:
            days_to_predict = self.forecast_days
        
        # Get latest features
        X_latest, _ = self.create_features_and_targets(latest_data_df)
        X_latest = X_latest.iloc[-1:].copy()
        
        # Scale features
        X_latest_scaled = self.scaler.transform(X_latest)
        
        # Generate predictions
        predictions = []
        
        for day in range(1, days_to_predict + 1):
            target_name = f'Range_{day}d'
            
            if target_name not in self.models:
                # If model not trained for this horizon, use nearest available
                available_days = [int(k.split('_')[1].replace('d', '')) for k in self.models.keys() if k.startswith('Range_')]
                nearest_day = min(available_days, key=lambda x: abs(x - day))
                target_name = f'Range_{nearest_day}d'
                print(f"Warning: Using {target_name} for day {day} prediction")
            
            # Make prediction
            pred = self.models[target_name]['model'].predict(X_latest_scaled)[0]
            
            predictions.append({
                'Day': day,
                'Expected_Range_Pct': max(0, pred),  # Range cannot be negative
                'lower_Bound': max(0, pred * 0.7),   # Approximate confidence bounds
                'Upper_Bound': max(0, pred * 1.3)
            })
        
        # Add return predictions if available
        for pred_dict in predictions:
            day = pred_dict['Day']
            target_name = f'Return_{day}d'
            if target_name in self.models:
                pred_return = self.models[target_name]['model'].predict(X_latest_scaled)[0]
                pred_dict['Expected_Return_Pct'] = pred_return
        
        predictions_df = pd.DataFrame(predictions)
        
        return predictions_df
    
    def ensemble_with_volatility_adjustment(self, latest_data_df, days_to_predict=5):
        """
        Ensemble predictions with volatility adjustment
        """
        # Get base predictions
        base_predictions = self.predict_future(latest_data_df, days_to_predict)
        
        # Calculate current volatility regime
        X_latest, _ = self.create_features_and_targets(latest_data_df)
        X_latest = X_latest.iloc[-1:].copy()
        
        # Get current ATR and volatility indicators
        latest_features = X_latest.iloc[0]
        
        # Adjust predictions based on volatility regime
        atr_values = [latest_features.get(f'ATR_{p}_Pct', latest_features.get('ATR_14_Pct', 1.0)) 
                     for p in [7, 14, 21] if f'ATR_{p}_Pct' in latest_features.index]
        
        if atr_values:
            current_volatility = np.mean(atr_values)
            historical_volatility = 1.0  # Baseline
            
            volatility_multiplier = current_volatility / historical_volatility
            volatility_multiplier = np.clip(volatility_multiplier, 0.5, 2.0)
        else:
            volatility_multiplier = 1.0
        
        # Apply volatility adjustment
        base_predictions['Adjusted_Range_Pct'] = base_predictions['Expected_Range_Pct'] * volatility_multiplier
        base_predictions['Volatility_Regime'] = f"{volatility_multiplier:.2f}x"
        
        return base_predictions

# Complete usage example
def main():
    """
    Complete example of using the SPY Range Forecaster
    """
    # Generate sample data (replace with actual data loading)
    print("Generating sample data...")
    np.random.seed(42)
    dates = pd.date_range('2018-01-01', periods=1500, freq='D')
    
    # Simulate SPY price with realistic volatility clusters
    base_price = 250
    returns = np.random.randn(len(dates)) * 0.01
    
    # Add volatility clustering
    for i in range(100, len(returns), 200):
        returns[i:i+50] *= 2.0
        returns[i+100:i+130] *= 1.5
    
    price = base_price * np.exp(np.cumsum(returns))
    close = price
    high = close * (1 + np.abs(np.random.randn(len(dates)) * 0.005))
    low = close * (1 - np.abs(np.random.randn(len(dates)) * 0.005))
    open_p = low + np.random.rand(len(dates)) * (high - low)
    volume = np.random.randint(50, 300, len(dates)) * 1e6
    
    df = pd.DataFrame({
        'Date': dates,
        'open': open_p,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })
    
    # Initialize and train forecaster
    print("\nInitializing SPY Range Forecaster...")
    forecaster = SPYRangeForecasterTA(
        forecast_days=10,
        n_estimators=500,
        max_depth=25
    )
    
    # Create features and targets
    print("\nCreating features and targets...")
    X, y_dict = forecaster.create_features_and_targets(df)
    print(f"Features shape: {X.shape}")
    print(f"Number of features: {len(forecaster.feature_names)}")
    
    # Train models
    print("\nTraining Random Forest models...")
    models = forecaster.train_models(X, y_dict, tune_hyperparams=True)
    
    # Generate predictions for next 5 days
    print("\n" + "="*60)
    print("SPY Daily Range Forecast")
    print("="*60)
    
    # Make predictions
    predictions = forecaster.predict_future(df.tail(30), days_to_predict=5)
    print("\nBase Predictions:")
    print(predictions.to_string(index=False))
    
    # Ensemble with volatility adjustment
    ensemble_predictions = forecaster.ensemble_with_volatility_adjustment(
        df.tail(30), days_to_predict=5
    )
    print("\nAdjusted Predictions (with Volatility Regime):")
    print(ensemble_predictions.to_string(index=False))
    
    # Feature importance summary
    print("\n" + "="*60)
    print("Feature Importance Summary")
    print("="*60)
    
    # Average feature importance across all targets
    avg_importance = pd.DataFrame()
    for target_name, importance_df in forecaster.feature_importance.items():
        if avg_importance.empty:
            avg_importance = importance_df.copy()
            avg_importance.rename(columns={'importance': f'imp_{target_name}'}, inplace=True)
        else:
            avg_importance = avg_importance.merge(
                importance_df, 
                on='feature', 
                how='outer'
            ).fillna(0)
            avg_importance.rename(columns={'importance': f'imp_{target_name}'}, inplace=True)
    
    # Calculate average importance
    imp_cols = [col for col in avg_importance.columns if col.startswith('imp_')]
    avg_importance['avg_importance'] = avg_importance[imp_cols].mean(axis=1)
    avg_importance = avg_importance.sort_values('avg_importance', ascending=False)
    
    print("\nTop 15 Most Important Features (Average):")
    print(avg_importance[['feature', 'avg_importance']].head(15).to_string(index=False))
    
    # Model performance summary
    print("\n" + "="*60)
    print("Model Performance Summary")
    print("="*60)
    
    performance_df = pd.DataFrame()
    for target_name, model_data in forecaster.models.items():
        metrics = model_data['metrics']
        temp_df = pd.DataFrame([{
            'Target': target_name,
            'MAE': metrics['mae'],
            'RMSE': metrics['rmse'],
            'R²': metrics['r2'],
            'MAPE (%)': metrics['mape'],
            'Direction_Acc (%)': metrics['direction_accuracy']
        }])
        performance_df = pd.concat([performance_df, temp_df], ignore_index=True)
    
    print(performance_df.to_string(index=False))
    
    return forecaster, df, predictions

# Run the example
if __name__ == "__main__":
    forecaster, data, predictions = main()