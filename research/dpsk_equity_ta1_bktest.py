import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import ta
import warnings
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
import database.pg_database as pg
warnings.filterwarnings('ignore')

# ------------------------------
# 1. Database Function
# ------------------------------

def get_db_stock_data(ticker='QQQ', start_date='2025-01-01', end_date='2026-08-03'):
    """
    Fetch stock data from database.
    
    Args:
        ticker: Stock symbol
        start_date: Start date in 'YYYY-MM-DD' format
        end_date: End date in 'YYYY-MM-DD' format
    
    Returns:
        DataFrame with stock data and datetime index
    """
    db = pg.PostgresDatabase()
    sql_eq = f"""
        SELECT ticker, dtts as date, open, high, low, close, volume
        FROM dbo.v_equity_price_adj 
        WHERE ticker='{ticker}' 
            AND (dtts >= '{start_date}' AND dtts <= '{end_date}')
        ORDER BY dtts
    """
    df = db.get_data_as_dataframe(sql_eq)
    db.close()
    
    # Convert date to datetime and set as index
    if len(df) > 0:
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        print(f"Fetched {len(df)} rows for {ticker} from {start_date} to {end_date}")
    
    return df


# ------------------------------
# 2. Backtesting Class
# ------------------------------

class BacktestEngine:
    def __init__(self, initial_capital=100000, commission=0.001, slippage=0.0005):
        """
        Initialize backtesting engine.
        
        Args:
            initial_capital: Starting capital for backtest
            commission: Trading commission (0.1% by default)
            slippage: Slippage for market orders (0.05% by default)
        """
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self.results = None
        self.trades = None
        self.metrics = None
        
    def calculate_technical_indicators(self, df):
        """Calculate all technical indicators."""
        df_copy = df.copy()
        
        # Price features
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
        df_copy['vwap'] = ta.volume.VolumeWeightedAveragePrice(
            df_copy['high'], df_copy['low'], df_copy['close'], df_copy['volume']
        ).volume_weighted_average_price()
        df_copy['mfi'] = ta.volume.MFIIndicator(
            df_copy['high'], df_copy['low'], df_copy['close'], df_copy['volume']
        ).money_flow_index()
        df_copy['obv'] = ta.volume.OnBalanceVolumeIndicator(
            df_copy['close'], df_copy['volume']
        ).on_balance_volume()
        
        # Additional Custom Features
        #df_copy['price_sma_20_ratio'] = df_copy['close'] / df_copy['sma_20']
        df_copy['price_sma_20_ratio'] = df_copy['close'] / ta.trend.sma_indicator(df_copy['close'], window=20)
        df_copy['price_sma_50_ratio'] = df_copy['close'] / df_copy['sma_50']
        #df_copy['price_sma_50_ratio'] = df_copy['close'] / ta.trend.sma_indicator(df_copy['close'], window=50)
        df_copy['price_ema_10_ratio'] = df_copy['close'] / ta.trend.sma_indicator(df_copy['close'], window=10)
        df_copy['volatility_10'] = df_copy['close'].pct_change().rolling(10).std()
        df_copy['volatility_20'] = df_copy['close'].pct_change().rolling(20).std()
        df_copy['gap'] = (df_copy['open'] - df_copy['close'].shift(1)) / df_copy['close'].shift(1)
        df_copy['hl_range'] = (df_copy['high'] - df_copy['low']) / df_copy['close']
        
        return df_copy
    
    def prepare_data(self, df, forecast_days=5):
        """Prepare data for backtesting with rolling window approach."""
        
        # Feature columns
        self.feature_cols = [
            'macd', 'macd_signal', 'macd_diff',
            #'sma_10', 'sma_20', 'sma_50', 'ema_12', 'ema_26',
            'price_ema_10_ratio','price_sma_20_ratio', 'price_sma_50_ratio',
            'adx', 'aroon_up', 'aroon_down',
            'rsi', 'stoch_k', 'stoch_d', 'williams_r', 'roc', 'awesome',
            'bb_high', 'bb_mid', 'bb_low', 'bb_width', 'bb_pct', 'atr',
            'vwap', 'mfi', 'obv',
            'price_sma_20_ratio', 'price_sma_50_ratio',
            'volatility_10', 'volatility_20',
            'gap', 'hl_range'
        ]
        
        # Ensure index is datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            try:
                df.index = pd.to_datetime(df.index)
            except:
                # If index is numeric (Unix timestamp), convert
                df.index = pd.to_datetime(df.index, unit='s')
        
        # Calculate indicators
        df = self.calculate_technical_indicators(df)
        
        # Create target
        df['future_price'] = df['close'].shift(-forecast_days)
        df['return_target'] = (df['future_price'] / df['close']) - 1
        
        # Drop NaN values
        df_clean = df.dropna(subset=self.feature_cols + ['return_target'])
        
        return df_clean
    
    def train_model(self, train_data, forecast_days=5):
        """Train model on training data."""
        
        X_train = train_data[self.feature_cols]
        y_train = train_data['return_target']
        
        # Scale features
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        
        # Train model
        self.model = RandomForestRegressor(
            n_estimators=200,
            max_depth=15,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
            verbose=0
        )
        
        self.model.fit(X_train_scaled, y_train)
        self.forecast_days = forecast_days
        
        return self.model
    
    def generate_signals(self, data, threshold=0.02):
        """
        Generate trading signals based on model predictions.
        
        Args:
            data: DataFrame with features
            threshold: Minimum predicted return to trigger a signal
        
        Returns:
            DataFrame with signals (1=buy, -1=sell, 0=hold)
        """
        X = data[self.feature_cols]
        X_scaled = self.scaler.transform(X)
        
        # Predict returns
        predicted_returns = self.model.predict(X_scaled)
        
        # Generate signals
        signals = pd.Series(index=data.index)
        signals[predicted_returns > threshold] = 1  # Buy
        signals[predicted_returns < -threshold] = -1  # Sell
        signals[(predicted_returns >= -threshold) & (predicted_returns <= threshold)] = 0  # Hold
        
        # Store predictions for analysis
        data['predicted_return'] = predicted_returns
        data['signal'] = signals
        
        return data
    
    def run_backtest(self, data, signal_data, position_size=1.0):
        """
        Run the backtest simulation.
        
        Args:
            data: Original price data
            signal_data: DataFrame with signals
            position_size: Fraction of capital to use per trade (0-1)
        
        Returns:
            Dictionary with backtest results
        """
        
        self.results = signal_data.copy()
        self.results['close'] = data['close']
        
        # Initialize tracking variables
        capital = self.initial_capital
        position = 0  # Number of shares
        equity = []
        trades = []
        
        for i in range(len(self.results)):
            current_price = self.results['close'].iloc[i]
            signal = self.results['signal'].iloc[i]
            
            # Check if we have a signal
            if signal != 0:
                # Calculate trade size with slippage
                effective_price = current_price * (1 + self.slippage * np.sign(signal))
                trade_size = (capital * position_size) / effective_price
                
                # Apply commission
                commission_cost = trade_size * effective_price * self.commission
                capital -= commission_cost
                
                if signal == 1:  # Buy
                    # Close any existing position first
                    if position > 0:
                        # Already long, no action
                        pass
                    elif position < 0:
                        # Close short position
                        capital += abs(position) * effective_price
                        position = 0
                    else:
                        # Open long position
                        position = trade_size
                        capital -= trade_size * effective_price
                        trades.append({
                            'date': self.results.index[i],
                            'type': 'BUY',
                            'price': effective_price,
                            'shares': trade_size,
                            'value': trade_size * effective_price
                        })
                
                elif signal == -1:  # Sell
                    if position < 0:
                        # Already short, no action
                        pass
                    elif position > 0:
                        # Close long position
                        capital += position * effective_price
                        trades.append({
                            'date': self.results.index[i],
                            'type': 'SELL',
                            'price': effective_price,
                            'shares': position,
                            'value': position * effective_price
                        })
                        position = 0
                    else:
                        # Open short position
                        position = -trade_size
                        capital += trade_size * effective_price  # Receive cash from short sale
                        trades.append({
                            'date': self.results.index[i],
                            'type': 'SHORT',
                            'price': effective_price,
                            'shares': -trade_size,
                            'value': -trade_size * effective_price
                        })
            
            # Calculate current equity
            current_equity = capital + position * current_price
            equity.append(current_equity)
        
        self.results['equity'] = equity
        self.trades = pd.DataFrame(trades) if trades else pd.DataFrame()
        
        # Calculate performance metrics
        self.metrics = self.calculate_metrics()
        
        return self.metrics
    
    def calculate_metrics(self):
        """Calculate comprehensive performance metrics."""
        
        if self.results is None or len(self.results) == 0:
            return {}
        
        # Basic metrics
        final_equity = self.results['equity'].iloc[-1]
        total_return = (final_equity / self.initial_capital) - 1
        
        # Calculate daily returns
        self.results['daily_return'] = self.results['equity'].pct_change()
        
        # Risk metrics
        daily_returns = self.results['daily_return'].dropna()
        sharpe_ratio = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252) if daily_returns.std() > 0 else 0
        
        # Maximum drawdown
        cumulative = (1 + daily_returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative / running_max) - 1
        max_drawdown = drawdown.min()
        
        # Win rate
        if len(self.trades) > 0:
            # Calculate trade P&L
            self.trades['pnl'] = 0
            for i in range(0, len(self.trades), 2):
                if i+1 < len(self.trades):
                    buy_trade = self.trades.iloc[i]
                    sell_trade = self.trades.iloc[i+1]
                    if buy_trade['type'] == 'BUY' and sell_trade['type'] == 'SELL':
                        pnl = (sell_trade['price'] - buy_trade['price']) * buy_trade['shares']
                        self.trades.loc[i, 'pnl'] = pnl
                    elif buy_trade['type'] == 'SHORT' and sell_trade['type'] == 'BUY':
                        pnl = (buy_trade['price'] - sell_trade['price']) * abs(buy_trade['shares'])
                        self.trades.loc[i, 'pnl'] = pnl
            
            winning_trades = len(self.trades[self.trades['pnl'] > 0])
            losing_trades = len(self.trades[self.trades['pnl'] < 0])
            win_rate = winning_trades / (winning_trades + losing_trades) if (winning_trades + losing_trades) > 0 else 0
            avg_win = self.trades[self.trades['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
            avg_loss = self.trades[self.trades['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
            profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else np.inf
        else:
            win_rate = 0
            avg_win = 0
            avg_loss = 0
            profit_factor = 0
        
        metrics = {
            'Total Return': total_return,
            'CAGR': (1 + total_return) ** (252 / len(self.results)) - 1,
            'Sharpe Ratio': sharpe_ratio,
            'Max Drawdown': max_drawdown,
            'Win Rate': win_rate,
            'Average Win': avg_win,
            'Average Loss': avg_loss,
            'Profit Factor': profit_factor,
            'Number of Trades': len(self.trades),
            'Final Equity': final_equity,
            'Total Return %': total_return * 100,
            'Max Drawdown %': max_drawdown * 100
        }
        
        return metrics
    
    def plot_results(self):
        """Plot backtest results."""
        
        if self.results is None:
            print("No results to plot. Run backtest first.")
            return
        
        fig, axes = plt.subplots(3, 1, figsize=(15, 12))
        
        # Plot 1: Equity curve
        ax1 = axes[0]
        ax1.plot(self.results.index, self.results['equity'], label='Portfolio Equity', color='blue', linewidth=2)
        ax1.axhline(y=self.initial_capital, color='gray', linestyle='--', alpha=0.5, label='Initial Capital')
        ax1.set_title('Equity Curve', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Portfolio Value ($)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Drawdown
        ax2 = axes[1]
        self.results['daily_return'] = self.results['equity'].pct_change()
        cumulative = (1 + self.results['daily_return']).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative / running_max) - 1
        ax2.fill_between(self.results.index, 0, drawdown * 100, color='red', alpha=0.3, label='Drawdown')
        ax2.set_title('Drawdown', fontsize=14, fontweight='bold')
        ax2.set_ylabel('Drawdown (%)')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Price with buy/sell signals
        ax3 = axes[2]
        ax3.plot(self.results.index, self.results['close'], label='Close Price', color='black', linewidth=1, alpha=0.7)
        
        # Mark buy and sell signals
        buy_signals = self.results[self.results['signal'] == 1]
        sell_signals = self.results[self.results['signal'] == -1]
        
        ax3.scatter(buy_signals.index, buy_signals['close'], color='green', marker='^', s=100, label='Buy Signal', alpha=0.8)
        ax3.scatter(sell_signals.index, sell_signals['close'], color='red', marker='v', s=100, label='Sell Signal', alpha=0.8)
        
        ax3.set_title('Price with Trading Signals', fontsize=14, fontweight='bold')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Price ($)')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
    
    def print_summary(self):
        """Print detailed summary of backtest results."""
        
        if self.metrics is None:
            print("No metrics available. Run backtest first.")
            return
        
        print("\n" + "="*60)
        print("BACKTEST RESULTS SUMMARY")
        print("="*60)
        
        print(f"\n{'Performance Metrics':^60}")
        print("-"*60)
        print(f"Initial Capital:        ${self.initial_capital:,.2f}")
        print(f"Final Equity:           ${self.metrics['Final Equity']:,.2f}")
        print(f"Total Return:           {self.metrics['Total Return %']:.2f}%")
        print(f"CAGR:                   {self.metrics['CAGR']*100:.2f}%")
        print(f"Sharpe Ratio:           {self.metrics['Sharpe Ratio']:.3f}")
        print(f"Max Drawdown:           {self.metrics['Max Drawdown %']:.2f}%")
        
        print(f"\n{'Trade Statistics':^60}")
        print("-"*60)
        print(f"Number of Trades:       {self.metrics['Number of Trades']}")
        print(f"Win Rate:               {self.metrics['Win Rate']*100:.2f}%")
        print(f"Average Win:            ${self.metrics['Average Win']:,.2f}")
        print(f"Average Loss:           ${self.metrics['Average Loss']:,.2f}")
        print(f"Profit Factor:          {self.metrics['Profit Factor']:.2f}")
        
        print("\n" + "="*60)


# ------------------------------
# 3. Helper Functions for Date Formatting
# ------------------------------

def format_date(date_obj):
    """Helper function to safely format dates."""
    try:
        if isinstance(date_obj, (np.int64, int, float)):
            # Convert Unix timestamp to datetime
            date_obj = pd.to_datetime(date_obj, unit='s')
        if hasattr(date_obj, 'strftime'):
            return date_obj.strftime('%Y-%m-%d')
        else:
            return str(date_obj)
    except:
        return str(date_obj)


# ------------------------------
# 4. Main Backtest Execution
# ------------------------------

def run_backtest(ticker='QQQ', start_date='2025-01-01', end_date='2026-10-06', 
                 initial_capital=100000, forecast_days=5, threshold=0.02):
    """
    Run complete backtest for a stock using database data.
    
    Args:
        ticker: Stock symbol
        start_date: Start date for backtest (YYYY-MM-DD)
        end_date: End date for backtest (YYYY-MM-DD)
        initial_capital: Initial capital
        forecast_days: Number of days to forecast
        threshold: Signal threshold for predicted returns
    """
    
    print("="*60)
    print(f"BACKTESTING {ticker} FROM {start_date} TO {end_date}")
    print("="*60)
    
    # 1. Fetch data from database
    print("\n1. Fetching data from database...")
    df_raw = get_db_stock_data(ticker, start_date, end_date)
    
    if len(df_raw) == 0:
        print("No data fetched. Exiting.")
        return None
    
    # 2. Initialize backtest engine
    engine = BacktestEngine(initial_capital=initial_capital)
    
    # 3. Prepare data
    print("\n2. Preparing data...")
    df = engine.prepare_data(df_raw, forecast_days=forecast_days)
    print(f"   Prepared {len(df)} rows for analysis")
    
    if len(df) == 0:
        print("No data available after preparing. Exiting.")
        return None
    
    # 4. Split data for backtesting
    print("\n3. Training model...")
    TRAIN_SPLIT_RATIO=0.9
    split_idx = int(TRAIN_SPLIT_RATIO * len(df))
    split_date = df.index[split_idx]
    
    train_data = df.iloc[:split_idx]
    test_data = df.iloc[split_idx:]
    
    # Safely format dates
    train_start = format_date(train_data.index[0])
    train_end = format_date(train_data.index[-1])
    test_start = format_date(test_data.index[0])
    test_end = format_date(test_data.index[-1])
    
    print(f"   Training period: {train_start} to {train_end}")
    print(f"   Testing period: {test_start} to {test_end}")
    
    # 5. Train model
    engine.train_model(train_data, forecast_days=forecast_days)
    
    # 6. Generate signals on test data
    print("\n4. Generating trading signals...")
    test_data_with_signals = engine.generate_signals(test_data, threshold=threshold)
    
    # Print signal distribution
    signal_counts = test_data_with_signals['signal'].value_counts().sort_index()
    print(f"   Signal distribution:")
    print(f"     BUY:  {signal_counts.get(1, 0)} days")
    print(f"     HOLD: {signal_counts.get(0, 0)} days")
    print(f"     SELL: {signal_counts.get(-1, 0)} days")
    
    # 7. Run backtest
    print("\n5. Running backtest simulation...")
    engine.run_backtest(test_data, test_data_with_signals, position_size=0.95)
    
    # 8. Print results
    engine.print_summary()
    
    # 9. Plot results
    print("\n6. Generating plots...")
    engine.plot_results()
    
    return engine


# ------------------------------
# 5. Rolling Window Backtest (Walk-Forward)
# ------------------------------

def run_rolling_backtest(ticker='QQQ', start_date='2025-01-01', end_date='2026-12-24',
                         initial_capital=100000, train_window=100, test_window=20,
                         forecast_days=5, threshold=0.02):
    """
    Run rolling window (walk-forward) backtest using database data.
    
    Args:
        ticker: Stock symbol
        start_date: Start date for backtest
        end_date: End date for backtest
        initial_capital: Initial capital
        train_window: Number of days for training
        test_window: Number of days for testing
        forecast_days: Number of days to forecast
        threshold: Signal threshold for predicted returns
    """
    
    print("="*60)
    print(f"ROLLING BACKTEST FOR {ticker}")
    print("="*60)
    
    # Fetch data from database
    df_raw = get_db_stock_data(ticker, start_date, end_date)
    
    if len(df_raw) == 0:
        print("No data fetched. Exiting.")
        return None
    
    # Initialize backtest engine
    engine = BacktestEngine(initial_capital=initial_capital)
    
    # Prepare data
    df = engine.prepare_data(df_raw, forecast_days=forecast_days)
    print("last 10 rows of prepared data:")
    print(df.tail(10))
    print(f"Prepared {len(df)} rows for analysis")
    
    if len(df) == 0:
        print("No data available after preparing. Exiting.")
        return None
    
    # Rolling window backtest
    all_predictions = []
    all_actual = []
    all_signals = []
    window_results = []
    
    for i in range(0, len(df) - train_window - test_window, test_window):
        train_data = df.iloc[i:i+train_window]
        test_data = df.iloc[i+train_window:i+train_window+test_window]
        
        if len(test_data) < test_window:
            break
        
        # Format dates safely
        train_start = format_date(train_data.index[0])
        train_end = format_date(train_data.index[-1])
        test_start = format_date(test_data.index[0])
        test_end = format_date(test_data.index[-1])
        
        print(f"\nWindow {i//test_window + 1}: {train_start} to {test_end}")
        
        # Train model
        engine.train_model(train_data, forecast_days=forecast_days)
        
        # Generate predictions
        test_data_with_signals = engine.generate_signals(test_data, threshold=threshold)
        
        # Store results
        all_predictions.extend(test_data_with_signals['predicted_return'].values)
        all_actual.extend(test_data_with_signals['return_target'].values)
        all_signals.extend(test_data_with_signals['signal'].values)
        
        # Store window performance
        window_rmse = np.sqrt(mean_squared_error(
            test_data_with_signals['return_target'], 
            test_data_with_signals['predicted_return']
        ))
        window_results.append({
            'window': i//test_window + 1,
            'start': test_start,
            'end': test_end,
            'rmse': window_rmse
        })
    
    # Calculate overall performance
    all_predictions = np.array(all_predictions)
    all_actual = np.array(all_actual)
    
    print("\n" + "="*60)
    print("ROLLING BACKTEST RESULTS")
    print("="*60)
    
    # Calculate metrics
    rmse = np.sqrt(mean_squared_error(all_actual, all_predictions))
    mae = mean_absolute_error(all_actual, all_predictions)
    r2 = r2_score(all_actual, all_predictions)
    
    print(f"\nModel Performance:")
    print(f"  RMSE: {rmse:.6f} ({rmse*100:.2f}%)")
    print(f"  MAE:  {mae:.6f} ({mae*100:.2f}%)")
    print(f"  R²:   {r2:.4f}")
    
    # Signal statistics
    signals = np.array(all_signals)
    print(f"\nSignal Statistics:")
    print(f"  Buy signals:  {np.sum(signals == 1)}")
    print(f"  Hold signals: {np.sum(signals == 0)}")
    print(f"  Sell signals: {np.sum(signals == -1)}")
    
    # Window performance
    print(f"\nWindow Performance:")
    window_df = pd.DataFrame(window_results)
    print(window_df.to_string(index=False))
    
    return engine


# ------------------------------
# 6. Multiple Stock Backtest
# ------------------------------

def run_multi_stock_backtest(tickers=['QQQ', 'SPY'], start_date='2025-01-01', end_date='2026-08-03',
                             initial_capital=100000, forecast_days=5, threshold=0.02):
    """
    Run backtest on multiple stocks and compare performance.
    """
    
    results = {}
    
    print("="*60)
    print("MULTI-STOCK BACKTEST COMPARISON")
    print("="*60)
    
    for ticker in tickers:
        print(f"\n{'-'*60}")
        print(f"Testing {ticker}...")
        print(f"{'-'*60}")
        
        try:
            engine = run_backtest(ticker, start_date, end_date, 
                                 initial_capital, forecast_days, threshold)
            if engine and engine.metrics:
                results[ticker] = engine.metrics
        except Exception as e:
            print(f"Error testing {ticker}: {e}")
            results[ticker] = None
    
    # Compare results
    print("\n" + "="*60)
    print("COMPARISON SUMMARY")
    print("="*60)
    
    # Filter out None values
    valid_results = {k: v for k, v in results.items() if v is not None}
    
    if valid_results:
        comparison_df = pd.DataFrame(valid_results).T
        
        # Select key metrics for comparison
        comparison_cols = ['Total Return %', 'Sharpe Ratio', 'Max Drawdown %', 
                          'Win Rate', 'Number of Trades', 'Profit Factor']
        
        # Only include columns that exist
        available_cols = [col for col in comparison_cols if col in comparison_df.columns]
        print(comparison_df[available_cols].round(3).to_string())
    else:
        print("No valid results to compare.")
    
    return results


# ------------------------------
# 7. Run the Backtest
# ------------------------------

if __name__ == "__main__":
    
    # Example 1: Single stock backtest with database
    print("EXAMPLE 1: SINGLE STOCK BACKTEST")
    engine = run_backtest(
        ticker='QQQ',
        start_date='2025-01-01',
        end_date='2026-12-24',
        initial_capital=100000,
        forecast_days=5,
        threshold=0.02  # Only trade if predicted return > 2% or < -2%
    )
    
    # Example 2: Rolling window backtest (optional)
    # print("\n" + "="*60)
    # print("EXAMPLE 2: ROLLING WINDOW BACKTEST")
    # engine_rolling = run_rolling_backtest(
    #     ticker='QQQ',
    #     start_date='2025-01-01',
    #     end_date='2026-08-03',
    #     initial_capital=100000,
    #     train_window=100,  # 100 days training
    #     test_window=20,    # 20 days testing
    #     forecast_days=5,
    #     threshold=0.02
    # )
    
    # Example 3: Multiple stocks comparison (optional)
    # print("\n" + "="*60)
    # print("EXAMPLE 3: MULTI-STOCK COMPARISON")
    # multi_results = run_multi_stock_backtest(
    #     tickers=['QQQ', 'SPY', 'AAPL', 'MSFT'],
    #     start_date='2025-01-01',
    #     end_date='2026-08-03',
    #     initial_capital=100000,
    #     forecast_days=5,
    #     threshold=0.02
    # )