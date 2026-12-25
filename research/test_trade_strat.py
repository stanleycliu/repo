import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

class SPYBacktester:
    def __init__(self, market_data, prediction_data):
        """
        Initialize backtester with market data and prediction data
        
        Parameters:
        -----------
        market_data: DataFrame with columns: date, high, low, close, volume
        prediction_data: DataFrame with predictions for each day
        """
        self.market_data = market_data.copy()
        self.prediction_data = prediction_data.copy()
        
        # Ensure dates are datetime
        self.market_data['date'] = pd.to_datetime(self.market_data['date'])
        self.prediction_data['date'] = pd.to_datetime(self.prediction_data['date'])
        
        # Merge data
        self.data = self._prepare_data()
        
        # Trading results
        self.trades = []
        self.positions = []
        self.results = None
        
    def _prepare_data(self):
        """Merge market data with prediction data"""
        # Merge on date
        merged = pd.merge(self.market_data, self.prediction_data, 
                         on='date', how='inner')
        
        # Sort by date
        merged = merged.sort_values('date').reset_index(drop=True)
        
        # Calculate predicted returns
        merged['pred_return_5day_avg'] = merged['pred_return_5day_avg'] if 'pred_return_5day_avg' in merged.columns else None
        
        # Add next day's actual data for stop loss calculation
        merged['next_close'] = merged['close'].shift(-1)
        merged['next_high'] = merged['high'].shift(-1)
        merged['next_low'] = merged['low'].shift(-1)
        
        return merged
    
    def calculate_predicted_returns(self, window=5):
        """
        Calculate average predicted returns for next N days
        This assumes you have predicted returns in your prediction_data
        """
        # If you have individual day predictions, calculate the average
        if 'pred_return_1' in self.data.columns:
            return_cols = [f'pred_return_{i}' for i in range(1, window+1)]
            self.data['pred_return_5day_avg'] = self.data[return_cols].mean(axis=1)
        return self.data
    
    def execute_trade(self, trade_date, entry_price, target_price, stop_price, trade_type='long'):
        """
        Execute a single trade
        
        Returns:
        --------
        dict with trade details and P&L
        """
        idx = self.data[self.data['date'] == trade_date].index[0]
        
        # Initialize trade record
        trade = {
            'entry_date': trade_date,
            'entry_price': entry_price,
            'target_price': target_price,
            'stop_price': stop_price,
            'trade_type': trade_type,
            'exit_date': None,
            'exit_price': None,
            'exit_reason': None,
            'pnl': None,
            'pnl_pct': None
        }
        
        # Check next day for stop loss
        next_day_data = self.data.iloc[idx + 1] if idx + 1 < len(self.data) else None
        
        if next_day_data is not None:
            # Check if stop loss hit (using next day's close as per your rule)
            if stop_price is not None:
                trade['exit_date'] = next_day_data['date']
                trade['exit_price'] = next_day_data['close']  # Stop at next day's close
                trade['exit_reason'] = 'stop_loss'
            
            # Check if target hit within next 5 days
            else:
                # Look ahead up to 5 days
                for lookahead in range(1, 6):
                    if idx + lookahead >= len(self.data):
                        break
                    
                    future_data = self.data.iloc[idx + lookahead]
                    future_high = future_data['high']
                    
                    if future_high >= target_price:
                        trade['exit_date'] = future_data['date']
                        trade['exit_price'] = target_price
                        trade['exit_reason'] = 'target_hit'
                        break
                
                # If target not hit in 5 days, exit at 5th day's close
                if trade['exit_date'] is None and idx + 5 < len(self.data):
                    future_data = self.data.iloc[idx + 5]
                    trade['exit_date'] = future_data['date']
                    trade['exit_price'] = future_data['close']
                    trade['exit_reason'] = 'time_exit'
        
        # Calculate P&L
        if trade['exit_price'] is not None:
            if trade_type == 'long':
                trade['pnl'] = trade['exit_price'] - trade['entry_price']
                trade['pnl_pct'] = (trade['exit_price'] - trade['entry_price']) / trade['entry_price'] * 100
        
        return trade
    
    def backtest_strategy(self, lookback_days=5, hold_days=5):
        """
        Backtest the trading strategy
        
        Parameters:
        -----------
        lookback_days: Number of days to average predicted returns
        hold_days: Maximum holding period for trades
        """
        print("Starting backtest...")
        
        # Ensure we have predicted returns
        self.data = self.calculate_predicted_returns(lookback_days)
        
        # Initialize trading columns
        self.data['signal'] = 0
        self.data['position'] = 0
        self.data['entry_price'] = np.nan
        self.data['exit_price'] = np.nan
        
        # Track active trades
        active_trades = []
        
        for i in range(len(self.data) - hold_days - 1):
            current_date = self.data.iloc[i]['date']
            
            # Check entry signal (next 5 days averaged predicted return goes up)
            if self.data.iloc[i]['pred_return_5day_avg'] > 0:
                
                # Entry price: price_low_p for next day
                entry_price = self.data.iloc[i].get('price_low_p_next', 
                                                   self.data.iloc[i].get('pred_low_next',
                                                   self.data.iloc[i+1]['low']))  # Fallback to actual next low
                
                # Target price: 5-day predicted high
                # You might need to adjust column names based on your prediction data
                target_price = self.data.iloc[i].get('price_high_p_5day',
                                                    self.data.iloc[i].get('pred_high_5day',
                                                    None))
                
                # If no 5-day high prediction, use max of next 5 predicted highs
                if target_price is None and 'pred_high_1' in self.data.columns:
                    high_cols = [f'pred_high_{j}' for j in range(1, 6)]
                    target_price = self.data.iloc[i][high_cols].max()
                
                # Stop price: next day's close (as per your rule for out of range)
                stop_price = self.data.iloc[i+1]['close']  # Next day's close
                
                # Check if entry price is within next day's range
                next_low = self.data.iloc[i+1]['low']
                next_high = self.data.iloc[i+1]['high']
                
                if entry_price >= next_low and entry_price <= next_high:
                    # Execute trade
                    trade = self.execute_trade(
                        trade_date=current_date,
                        entry_price=entry_price,
                        target_price=target_price,
                        stop_price=stop_price,
                        trade_type='long'
                    )
                    
                    self.trades.append(trade)
                    
                    # Update data
                    self.data.at[self.data.index[i], 'signal'] = 1
                    self.data.at[self.data.index[i], 'entry_price'] = entry_price
                    
                    # Mark position for next few days
                    for j in range(i, min(i + hold_days + 1, len(self.data))):
                        if self.data.index[j] > i:
                            self.data.at[self.data.index[j], 'position'] = 1
                        
                        # If this is the exit date, mark exit
                        if (j < len(self.data) and 
                            self.data.iloc[j]['date'] == trade.get('exit_date')):
                            self.data.at[self.data.index[j], 'exit_price'] = trade['exit_price']
                            self.data.at[self.data.index[j], 'position'] = 0
                            break
        
        # Generate performance metrics
        self._calculate_performance()
        
        return self.results
    
    def _calculate_performance(self):
        """Calculate performance metrics"""
        if not self.trades:
            print("No trades executed.")
            return
        
        trades_df = pd.DataFrame(self.trades)
        
        # Basic metrics
        total_trades = len(trades_df)
        winning_trades = trades_df[trades_df['pnl'] > 0]
        losing_trades = trades_df[trades_df['pnl'] <= 0]
        
        win_rate = len(winning_trades) / total_trades * 100 if total_trades > 0 else 0
        avg_win = winning_trades['pnl_pct'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['pnl_pct'].mean() if len(losing_trades) > 0 else 0
        
        # Cumulative returns
        trades_df = trades_df.sort_values('entry_date')
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['cumulative_pnl_pct'] = trades_df['pnl_pct'].cumsum()
        
        # Sharpe ratio (assuming 252 trading days)
        if len(trades_df) > 1:
            returns_std = trades_df['pnl_pct'].std()
            if returns_std > 0:
                sharpe_ratio = (trades_df['pnl_pct'].mean() / returns_std) * np.sqrt(252)
            else:
                sharpe_ratio = 0
        else:
            sharpe_ratio = 0
        
        # Maximum drawdown
        cumulative = trades_df['cumulative_pnl_pct'].values
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max * 100
        max_drawdown = np.min(drawdown) if len(drawdown) > 0 else 0
        
        self.results = {
            'total_trades': total_trades,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate,
            'avg_win_pct': avg_win,
            'avg_loss_pct': avg_loss,
            'total_pnl': trades_df['pnl'].sum(),
            'total_return_pct': trades_df['pnl_pct'].sum(),
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown_pct': max_drawdown,
            'profit_factor': abs(winning_trades['pnl'].sum() / losing_trades['pnl'].sum()) if losing_trades['pnl'].sum() != 0 else np.inf,
            'trades_df': trades_df
        }
        
        print("\n" + "="*50)
        print("BACKTEST RESULTS")
        print("="*50)
        print(f"Total Trades: {total_trades}")
        print(f"Winning Trades: {len(winning_trades)} ({win_rate:.2f}%)")
        print(f"Losing Trades: {len(losing_trades)}")
        print(f"Average Win: {avg_win:.2f}%")
        print(f"Average Loss: {avg_loss:.2f}%")
        print(f"Total Return: {self.results['total_return_pct']:.2f}%")
        print(f"Sharpe Ratio: {sharpe_ratio:.2f}")
        print(f"Max Drawdown: {max_drawdown:.2f}%")
        print(f"Profit Factor: {self.results['profit_factor']:.2f}")
        print("="*50)
    
    def plot_results(self):
        """Plot trading results"""
        if self.results is None or len(self.trades) == 0:
            print("No results to plot.")
            return
        
        trades_df = self.results['trades_df']
        
        fig, axes = plt.subplots(3, 1, figsize=(12, 10))
        
        # Plot 1: Cumulative P&L
        ax1 = axes[0]
        ax1.plot(trades_df['entry_date'], trades_df['cumulative_pnl_pct'], 
                label='Cumulative Return %', linewidth=2, color='blue')
        ax1.fill_between(trades_df['entry_date'], 0, trades_df['cumulative_pnl_pct'], 
                        alpha=0.3, color='blue')
        ax1.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax1.set_title('Cumulative Returns Over Time')
        ax1.set_ylabel('Return (%)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Individual Trade Returns
        ax2 = axes[1]
        colors = ['green' if pnl > 0 else 'red' for pnl in trades_df['pnl_pct']]
        ax2.bar(range(len(trades_df)), trades_df['pnl_pct'], color=colors, alpha=0.7)
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax2.set_title('Individual Trade Returns')
        ax2.set_xlabel('Trade Number')
        ax2.set_ylabel('Return (%)')
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Drawdown
        ax3 = axes[2]
        cumulative = trades_df['cumulative_pnl_pct'].values
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max * 100
        ax3.fill_between(trades_df['entry_date'], drawdown, 0, color='red', alpha=0.3)
        ax3.plot(trades_df['entry_date'], drawdown, color='red', linewidth=1)
        ax3.set_title('Drawdown Over Time')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Drawdown (%)')
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
    
    def get_trade_details(self):
        """Return detailed trade information"""
        if self.results is None:
            return None
        
        trades_df = self.results['trades_df'].copy()
        
        # Format for display
        display_cols = ['entry_date', 'entry_price', 'exit_date', 'exit_price', 
                       'exit_reason', 'pnl', 'pnl_pct']
        
        return trades_df[display_cols].round(2)

# Example usage function
def run_backtest_example():
    """
    Example of how to use the backtester with your data
    """
    # Load your data (replace with your actual data loading)
    # market_data should have: date, high, low, close, volume
    # prediction_data should have: date, and various prediction columns
    
    # Example data structure - replace with your actual data
    market_data = pd.DataFrame({
        'date': pd.date_range(start='2024-01-01', periods=60, freq='B'),
        'high': np.random.uniform(450, 500, 60),
        'low': np.random.uniform(440, 450, 60),
        'close': np.random.uniform(445, 455, 60),
        'volume': np.random.randint(1000000, 5000000, 60)
    })
    
    # Prediction data example - adjust column names based on your actual data
    prediction_data = pd.DataFrame({
        'date': pd.date_range(start='2024-01-01', periods=60, freq='B'),
        'close_p': np.random.uniform(445, 455, 60),
        'price_low_p': np.random.uniform(440, 450, 60),
        'price_high_p': np.random.uniform(450, 460, 60),
        'pred_return_1': np.random.uniform(-0.02, 0.02, 60),
        'pred_return_2': np.random.uniform(-0.02, 0.02, 60),
        'pred_return_3': np.random.uniform(-0.02, 0.02, 60),
        'pred_return_4': np.random.uniform(-0.02, 0.02, 60),
        'pred_return_5': np.random.uniform(-0.02, 0.02, 60),
        'price_high_p_5day': np.random.uniform(455, 465, 60),
        'R_square': np.random.uniform(0.7, 0.9, 60)
    })
    
    # Calculate 5-day average predicted return
    return_cols = [f'pred_return_{i}' for i in range(1, 6)]
    prediction_data['pred_return_5day_avg'] = prediction_data[return_cols].mean(axis=1)
    
    # Initialize backtester
    backtester = SPYBacktester(market_data, prediction_data)
    
    # Run backtest
    results = backtester.backtest_strategy(lookback_days=5, hold_days=5)
    
    # Plot results
    backtester.plot_results()
    
    # Get trade details
    trade_details = backtester.get_trade_details()
    print("\nTrade Details:")
    print(trade_details.to_string())
    
    return backtester, results

# If you have your data ready, you can run it like this:
def run_with_your_data():
    """
    Template for running with your actual data
    """
    # Load your market data
    # market_data = pd.read_csv('your_market_data.csv')
    
    # Load your prediction data  
    # prediction_data = pd.read_csv('your_prediction_data.csv')
    
    # Ensure columns match expected names:
    # market_data needs: date, high, low, close, volume
    # prediction_data needs at minimum: date, and some prediction columns
    
    # Initialize backtester
    # backtester = SPYBacktester(market_data, prediction_data)
    
    # Run backtest
    # results = backtester.backtest_strategy()
    
    # Plot and show results
    # backtester.plot_results()
    # print(backtester.get_trade_details())
    
    pass

# Main execution
if __name__ == "__main__":
    # For testing with example data
    backtester, results = run_backtest_example()
    
    # For your actual data, use:
    # run_with_your_data()