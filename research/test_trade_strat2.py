import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

plt.style.use('seaborn-v0_8-darkgrid')

class EnhancedSPYBacktester:
    def __init__(self, market_data, prediction_data, initial_capital=100000):
        """
        Enhanced backtester with multiple trading strategies
        
        Parameters:
        -----------
        market_data: DataFrame with OHLCV data
        prediction_data: DataFrame with model predictions
        initial_capital: Starting capital
        """
        self.initial_capital = initial_capital
        self.capital = initial_capital
        
        # Prepare data
        self.market_data = market_data.copy()
        self.prediction_data = prediction_data.copy()
        
        # Convert dates
        self.market_data['date'] = pd.to_datetime(self.market_data['date'])
        self.prediction_data['date'] = pd.to_datetime(self.prediction_data['date'])
        
        # Merge and prepare data
        self.data = self._prepare_data()
        
        # Results storage
        self.trades = []
        self.portfolio_history = []
        self.strategy_results = {}
        
    def _prepare_data(self):
        """Prepare and merge all data with technical indicators"""
        # Merge data
        data = pd.merge(self.market_data, self.prediction_data, 
                       on='date', how='inner').sort_values('date').reset_index(drop=True)
        
        # Ensure we have required prediction columns
        required_pred_cols = ['close_p', 'price_low_p', 'price_high_p']
        for col in required_pred_cols:
            if col not in data.columns:
                data[col] = np.nan
        
        # Calculate predicted returns if available
        if 'pred_return_1' in data.columns:
            return_cols = [c for c in data.columns if 'pred_return_' in c]
            if len(return_cols) >= 5:
                data['pred_return_5day_avg'] = data[return_cols[:5]].mean(axis=1)
                data['pred_return_std'] = data[return_cols[:5]].std(axis=1)
                data['pred_sharpe_5day'] = data['pred_return_5day_avg'] / (data['pred_return_std'] + 1e-8)
        
        # Add R-squared confidence if available
        if 'R_square' in data.columns:
            data['pred_confidence'] = data['R_square'].clip(0, 1)
        else:
            data['pred_confidence'] = 0.7  # Default confidence
        
        # Calculate actual returns
        data['returns'] = data['close'].pct_change()
        data['log_returns'] = np.log(data['close'] / data['close'].shift(1))
        
        # Add technical indicators
        data = self._add_technical_indicators(data)
        
        # Add predicted price ratios
        data['pred_return_next'] = (data['close_p'] - data['close']) / data['close']
        
        # Volatility calculation
        data['volatility_20d'] = data['returns'].rolling(20).std()
        data['avg_volatility'] = data['volatility_20d'].rolling(50).mean()
        
        return data
    
    def _add_technical_indicators(self, data):
        """Add technical indicators to data"""
        # Moving averages
        data['SMA_20'] = data['close'].rolling(20).mean()
        data['SMA_50'] = data['close'].rolling(50).mean()
        data['EMA_10'] = data['close'].ewm(span=10, adjust=False).mean()
        
        # Bollinger Bands
        data['BB_middle'] = data['close'].rolling(20).mean()
        data['BB_std'] = data['close'].rolling(20).std()
        data['BB_upper'] = data['BB_middle'] + 2 * data['BB_std']
        data['BB_lower'] = data['BB_middle'] - 2 * data['BB_std']
        data['BB_width'] = (data['BB_upper'] - data['BB_lower']) / data['BB_middle']
        data['BB_position'] = (data['close'] - data['BB_lower']) / (data['BB_upper'] - data['BB_lower'])
        
        # RSI
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / (loss + 1e-8)
        data['RSI'] = 100 - (100 / (1 + rs))
        
        # Volume indicators
        data['volume_sma'] = data['volume'].rolling(20).mean()
        data['volume_ratio'] = data['volume'] / data['volume_sma']
        
        # ATR for volatility
        high_low = data['high'] - data['low']
        high_close = np.abs(data['high'] - data['close'].shift())
        low_close = np.abs(data['low'] - data['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        data['ATR'] = true_range.rolling(14).mean()
        
        # Market regime
        data['trend'] = np.where(data['SMA_20'] > data['SMA_50'], 1, -1)
        data['volatility_regime'] = np.where(
            data['volatility_20d'] > data['avg_volatility'], 'high', 'low'
        )
        
        return data
    
    def calculate_position_size(self, confidence, volatility, risk_per_trade=0.02):
        """
        Calculate position size based on Kelly Criterion
        
        Parameters:
        -----------
        confidence: Prediction confidence (0-1)
        volatility: Current volatility
        risk_per_trade: Maximum risk per trade (default 2%)
        
        Returns:
        --------
        Position size as percentage of capital
        """
        # Kelly fraction with cap
        kelly_fraction = confidence * 0.5  # Conservative Kelly
        
        # Adjust for volatility - reduce position in high volatility
        vol_adjustment = np.exp(-volatility * 10)  # Decay factor
        
        # Risk adjustment
        position_size = min(kelly_fraction * vol_adjustment, risk_per_trade * 5)
        
        return max(0.01, min(position_size, 0.2))  # Cap between 1% and 20%
    
    # ================== STRATEGY 1: Enhanced Predictive Strategy ==================
    def strategy_predictive_enhanced(self, row, lookahead_days=5):
        """
        Enhanced predictive strategy with multiple entry/exit conditions
        
        Rules:
        1. Entry when predicted 5-day return > threshold AND confidence > 0.6
        2. Entry price: predicted low or next day's open with limit order
        3. Multiple exit conditions: target, stop loss, trailing stop, time exit
        4. Position sizing based on confidence and volatility
        """
        signals = {
            'entry_signal': 0,
            'entry_price': None,
            'stop_loss': None,
            'take_profit': None,
            'position_size_pct': 0,
            'exit_conditions': {}
        }
        
        # Check entry conditions
        pred_return_5day = row.get('pred_return_5day_avg', 0)
        confidence = row.get('pred_confidence', 0.5)
        volatility = row.get('volatility_20d', 0.02)
        
        # Enhanced entry conditions
        entry_condition = (
            pred_return_5day > 0.005 and  # Minimum 0.5% predicted return
            confidence > 0.6 and
            row.get('trend', 1) == 1 and  # Uptrend
            row.get('RSI', 50) < 70 and  # Not overbought
            row.get('volume_ratio', 1) > 0.8  # Sufficient volume
        )
        
        if entry_condition:
            signals['entry_signal'] = 1
            
            # Entry price strategy
            predicted_low = row.get('price_low_p', row['low'])
            current_price = row['close']
            
            # Use limit order at predicted low or 0.5% below close
            entry_price = min(predicted_low, current_price * 0.995)
            signals['entry_price'] = entry_price
            
            # Calculate position size
            position_size = self.calculate_position_size(confidence, volatility, risk_per_trade=0.02)
            signals['position_size_pct'] = position_size
            
            # Dynamic stop loss based on ATR
            atr = row.get('ATR', row['high'] - row['low'])
            stop_distance = atr * 1.5
            signals['stop_loss'] = entry_price - stop_distance
            
            # Take profit: predicted high or 2:1 risk-reward
            predicted_high = row.get('price_high_p', row['high'] * 1.02)
            min_target = entry_price + (stop_distance * 2)  # 2:1 risk-reward
            signals['take_profit'] = max(predicted_high, min_target)
            
            # Additional exit conditions
            signals['exit_conditions'] = {
                'trailing_stop_pct': 0.03,  # 3% trailing stop
                'time_exit_days': lookahead_days,
                'volatility_stop': entry_price * 0.95  # 5% hard stop
            }
        
        return signals
    
    # ================== STRATEGY 2: Mean Reversion with Predictions ==================
    def strategy_mean_reversion(self, row):
        """
        Mean reversion strategy enhanced with predictions
        
        Rules:
        1. Enter when price is below Bollinger Lower Band AND predicted to rise
        2. Exit when price reaches middle band or predicted target
        3. Size position based on distance from mean
        """
        signals = {
            'entry_signal': 0,
            'entry_price': None,
            'stop_loss': None,
            'take_profit': None,
            'position_size_pct': 0
        }
        
        # Mean reversion conditions
        bb_position = row.get('BB_position', 0.5)
        predicted_return = row.get('pred_return_next', 0)
        
        entry_condition = (
            bb_position < 0.2 and  # Below lower Bollinger Band
            predicted_return > 0 and  # Predicted to rise
            row['RSI'] < 40 and  # Oversold
            row['volume_ratio'] > 1.2  # High volume (capitulation)
        )
        
        if entry_condition:
            signals['entry_signal'] = 1
            
            # Entry at current close or next open
            signals['entry_price'] = row['close']
            
            # Position size based on distance from mean
            distance_from_mean = (row['BB_middle'] - row['close']) / row['BB_middle']
            position_size = min(0.1, max(0.02, distance_from_mean * 2))
            signals['position_size_pct'] = position_size
            
            # Stop loss below recent low
            signals['stop_loss'] = row['low'] * 0.98
            
            # Take profit at middle band or predicted high
            signals['take_profit'] = min(
                row['BB_middle'],
                row.get('price_high_p', row['close'] * 1.03)
            )
        
        return signals
    
    # ================== STRATEGY 3: Momentum with Confirmation ==================
    def strategy_momentum_confirmation(self, row):
        """
        Momentum strategy confirmed by predictions
        
        Rules:
        1. Enter when momentum is strong AND predictions confirm
        2. Use trailing stops for exits
        3. Add to winning positions
        """
        signals = {
            'entry_signal': 0,
            'entry_price': None,
            'stop_loss': None,
            'take_profit': None,
            'position_size_pct': 0,
            'is_add_to_position': False
        }
        
        # Momentum conditions
        price_above_sma = row['close'] > row['SMA_20'] > row['SMA_50']
        rsi_strong = 50 < row['RSI'] < 70
        volume_confirmation = row['volume_ratio'] > 1.0
        pred_confirmation = row.get('pred_return_5day_avg', 0) > 0.01
        
        entry_condition = (
            price_above_sma and
            rsi_strong and
            volume_confirmation and
            pred_confirmation
        )
        
        if entry_condition:
            signals['entry_signal'] = 1
            signals['entry_price'] = row['close'] * 1.002  # Slight premium for momentum
            
            # Position size based on momentum strength
            momentum_strength = (row['close'] / row['SMA_20'] - 1)
            position_size = min(0.15, max(0.05, momentum_strength * 10))
            signals['position_size_pct'] = position_size
            
            # Trailing stop based on ATR
            atr = row.get('ATR', row['high'] - row['low'])
            signals['stop_loss'] = row['close'] - (atr * 2)
            
            # Dynamic target based on predicted high
            predicted_high = row.get('price_high_p_5day', row['close'] * 1.05)
            signals['take_profit'] = predicted_high
        
        return signals
    
    def execute_trade(self, entry_date, entry_price, stop_loss, take_profit, 
                     position_size_pct, strategy_name, exit_conditions=None):
        """
        Execute and track a trade
        """
        trade = {
            'entry_date': entry_date,
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'position_size_pct': position_size_pct,
            'strategy': strategy_name,
            'shares': 0,
            'exit_date': None,
            'exit_price': None,
            'exit_reason': None,
            'pnl': 0,
            'pnl_pct': 0,
            'max_favorable': 0,
            'max_adverse': 0,
            'trade_duration': 0
        }
        
        # Calculate shares based on position size
        trade_value = self.capital * position_size_pct
        trade['shares'] = int(trade_value / entry_price)
        
        return trade
    
    def simulate_trade_exit(self, trade, start_idx):
        """
        Simulate trade exit based on various conditions
        """
        current_idx = start_idx + 1
        exit_price = None
        exit_reason = None
        max_favorable = 0
        max_adverse = 0
        
        # Track for max favorable/adverse excursion
        for i in range(current_idx, min(current_idx + 10, len(self.data))):
            current_data = self.data.iloc[i]
            current_high = current_data['high']
            current_low = current_data['low']
            current_close = current_data['close']
            
            # Update max favorable/adverse
            current_return = (current_high - trade['entry_price']) / trade['entry_price']
            max_favorable = max(max_favorable, current_return)
            
            current_drawdown = (current_low - trade['entry_price']) / trade['entry_price']
            max_adverse = min(max_adverse, current_drawdown)
            
            # Check exit conditions
            # 1. Stop loss hit
            if current_low <= trade['stop_loss']:
                exit_price = trade['stop_loss']
                exit_reason = 'stop_loss'
                break
            
            # 2. Take profit hit
            if current_high >= trade['take_profit']:
                exit_price = trade['take_profit']
                exit_reason = 'take_profit'
                break
            
            # 3. Time-based exit (5 days)
            if i - start_idx >= 5:
                exit_price = current_close
                exit_reason = 'time_exit'
                break
            
            # 4. Check additional exit conditions
            if trade.get('exit_conditions'):
                # Trailing stop
                trailing_stop_pct = trade['exit_conditions'].get('trailing_stop_pct', 0)
                if trailing_stop_pct > 0:
                    trailing_stop = current_high * (1 - trailing_stop_pct)
                    if current_low <= trailing_stop:
                        exit_price = trailing_stop
                        exit_reason = 'trailing_stop'
                        break
                
                # Volatility stop
                volatility_stop = trade['exit_conditions'].get('volatility_stop')
                if volatility_stop and current_low <= volatility_stop:
                    exit_price = volatility_stop
                    exit_reason = 'volatility_stop'
                    break
        
        # If no exit triggered by day 10, exit at close
        if exit_price is None and current_idx + 10 < len(self.data):
            exit_data = self.data.iloc[current_idx + 9]
            exit_price = exit_data['close']
            exit_reason = 'max_duration_exit'
        
        return exit_price, exit_reason, max_favorable, max_adverse, i - start_idx
    
    def backtest_strategy(self, strategy_name='predictive_enhanced', 
                         commission=0.001, slippage=0.0005):
        """
        Run backtest for a specific strategy
        """
        print(f"\nBacktesting Strategy: {strategy_name}")
        print("=" * 60)
        
        # Reset for new backtest
        self.capital = self.initial_capital
        trades = []
        portfolio_values = [self.capital]
        dates = [self.data.iloc[0]['date']]
        
        position = None
        strategy_method = getattr(self, f'strategy_{strategy_name}')
        
        i = 20  # Start after enough data for indicators
        while i < len(self.data) - 10:  # Leave room for exit
            current_date = self.data.iloc[i]['date']
            current_row = self.data.iloc[i]
            
            # Check for entry if no position
            if position is None:
                signals = strategy_method(current_row)
                
                if signals['entry_signal'] == 1:
                    # Execute trade
                    trade = self.execute_trade(
                        entry_date=current_date,
                        entry_price=signals['entry_price'],
                        stop_loss=signals['stop_loss'],
                        take_profit=signals['take_profit'],
                        position_size_pct=signals['position_size_pct'],
                        strategy_name=strategy_name,
                        exit_conditions=signals.get('exit_conditions')
                    )
                    
                    # Deduct commission and slippage
                    trade_cost = trade['shares'] * trade['entry_price']
                    total_cost = trade_cost * (1 + commission + slippage)
                    
                    if total_cost <= self.capital:
                        self.capital -= total_cost
                        position = trade
                        position['entry_idx'] = i
                    else:
                        position = None  # Insufficient capital
            
            # Manage existing position
            if position is not None:
                # Check for exit
                exit_price, exit_reason, mfe, mae, duration = self.simulate_trade_exit(
                    position, position['entry_idx']
                )
                
                if exit_price is not None:
                    # Calculate exit value
                    exit_value = position['shares'] * exit_price
                    exit_value_net = exit_value * (1 - commission - slippage)
                    
                    # Update capital
                    self.capital += exit_value_net
                    
                    # Calculate P&L
                    pnl = exit_value_net - (position['shares'] * position['entry_price'])
                    pnl_pct = pnl / (position['shares'] * position['entry_price'])
                    
                    # Update trade record
                    position.update({
                        'exit_date': self.data.iloc[position['entry_idx'] + duration]['date'],
                        'exit_price': exit_price,
                        'exit_reason': exit_reason,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct * 100,
                        'max_favorable': mfe * 100,
                        'max_adverse': mae * 100,
                        'trade_duration': duration
                    })
                    
                    trades.append(position)
                    position = None
                    
                    # Skip ahead to avoid re-entry too soon
                    i += 3
            
            # Record portfolio value
            portfolio_values.append(self.capital)
            dates.append(current_date)
            
            i += 1
        
        # Close any open position at end
        if position is not None:
            last_data = self.data.iloc[-1]
            exit_value = position['shares'] * last_data['close']
            exit_value_net = exit_value * (1 - commission - slippage)
            self.capital += exit_value_net
            
            pnl = exit_value_net - (position['shares'] * position['entry_price'])
            pnl_pct = pnl / (position['shares'] * position['entry_price'])
            
            position.update({
                'exit_date': last_data['date'],
                'exit_price': last_data['close'],
                'exit_reason': 'end_of_period',
                'pnl': pnl,
                'pnl_pct': pnl_pct * 100,
                'max_favorable': 0,
                'max_adverse': 0,
                'trade_duration': len(self.data) - position['entry_idx'] - 1
            })
            trades.append(position)
        
        # Create results
        trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()
        
        # Calculate performance metrics
        results = self._calculate_performance_metrics(trades_df, portfolio_values, dates, strategy_name)
        
        self.strategy_results[strategy_name] = {
            'trades': trades_df,
            'portfolio_history': pd.DataFrame({'date': dates, 'portfolio_value': portfolio_values}),
            'results': results
        }
        
        return results
    
    def _calculate_performance_metrics(self, trades_df, portfolio_values, dates, strategy_name):
        """Calculate comprehensive performance metrics"""
        if len(trades_df) == 0:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'total_return_pct': 0,
                'sharpe_ratio': 0,
                'max_drawdown_pct': 0,
                'calmar_ratio': 0,
                'sortino_ratio': 0,
                'profit_factor': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'best_trade': 0,
                'worst_trade': 0,
                'avg_trade_duration': 0,
                'recovery_factor': 0
            }
        
        # Basic metrics
        total_trades = len(trades_df)
        winning_trades = trades_df[trades_df['pnl'] > 0]
        losing_trades = trades_df[trades_df['pnl'] <= 0]
        
        win_rate = len(winning_trades) / total_trades * 100
        
        # Returns
        total_return = (portfolio_values[-1] / self.initial_capital - 1) * 100
        returns_series = pd.Series(portfolio_values).pct_change().dropna()
        
        # Sharpe ratio (annualized)
        if len(returns_series) > 1:
            sharpe = (returns_series.mean() / returns_series.std()) * np.sqrt(252)
        else:
            sharpe = 0
        
        # Sortino ratio (downside deviation)
        downside_returns = returns_series[returns_series < 0]
        if len(downside_returns) > 0:
            downside_dev = downside_returns.std()
            sortino = (returns_series.mean() / downside_dev) * np.sqrt(252) if downside_dev > 0 else 0
        else:
            sortino = 0
        
        # Maximum drawdown
        portfolio_series = pd.Series(portfolio_values)
        rolling_max = portfolio_series.expanding().max()
        drawdown = (portfolio_series - rolling_max) / rolling_max * 100
        max_drawdown = drawdown.min()
        
        # Calmar ratio
        calmar = total_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Profit factor
        gross_profit = winning_trades['pnl'].sum()
        gross_loss = abs(losing_trades['pnl'].sum())
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Average trade metrics
        avg_win = winning_trades['pnl_pct'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['pnl_pct'].mean() if len(losing_trades) > 0 else 0
        
        # Best and worst trades
        best_trade = trades_df['pnl_pct'].max()
        worst_trade = trades_df['pnl_pct'].min()
        
        # Average trade duration
        avg_trade_duration = trades_df['trade_duration'].mean()
        
        # Recovery factor
        recovery_factor = total_return / abs(max_drawdown) if max_drawdown < 0 else float('inf')
        
        # Print results
        print(f"\nStrategy: {strategy_name}")
        print(f"Total Trades: {total_trades}")
        print(f"Win Rate: {win_rate:.1f}%")
        print(f"Total Return: {total_return:.2f}%")
        print(f"Sharpe Ratio: {sharpe:.2f}")
        print(f"Sortino Ratio: {sortino:.2f}")
        print(f"Max Drawdown: {max_drawdown:.2f}%")
        print(f"Calmar Ratio: {calmar:.2f}")
        print(f"Profit Factor: {profit_factor:.2f}")
        print(f"Average Win: {avg_win:.2f}%")
        print(f"Average Loss: {avg_loss:.2f}%")
        print(f"Best Trade: {best_trade:.2f}%")
        print(f"Worst Trade: {worst_trade:.2f}%")
        print(f"Average Duration: {avg_trade_duration:.1f} days")
        print(f"Recovery Factor: {recovery_factor:.2f}")
        
        return {
            'total_trades': total_trades,
            'win_rate': win_rate,
            'total_return_pct': total_return,
            'sharpe_ratio': sharpe,
            'max_drawdown_pct': max_drawdown,
            'calmar_ratio': calmar,
            'sortino_ratio': sortino,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'avg_trade_duration': avg_trade_duration,
            'recovery_factor': recovery_factor
        }
    
    def compare_strategies(self, strategies=None):
        """Compare multiple strategies"""
        if strategies is None:
            strategies = ['predictive_enhanced', 'mean_reversion', 'momentum_confirmation']
        
        comparison_results = {}
        
        for strategy in strategies:
            results = self.backtest_strategy(strategy)
            comparison_results[strategy] = results
        
        # Create comparison DataFrame
        comparison_df = pd.DataFrame(comparison_results).T
        
        print("\n" + "="*60)
        print("STRATEGY COMPARISON")
        print("="*60)
        print(comparison_df.round(2))
        
        return comparison_df
    
    def plot_strategy_comparison(self):
        """Plot comparison of all strategies"""
        if not self.strategy_results:
            print("No strategy results to plot.")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # Plot 1: Portfolio growth comparison
        ax1 = axes[0, 0]
        for strategy_name, results in self.strategy_results.items():
            portfolio_history = results['portfolio_history']
            ax1.plot(portfolio_history['date'], 
                    portfolio_history['portfolio_value'],
                    label=strategy_name, linewidth=2)
        
        ax1.set_title('Portfolio Growth Comparison')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Portfolio Value ($)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Drawdown comparison
        ax2 = axes[0, 1]
        for strategy_name, results in self.strategy_results.items():
            portfolio_history = results['portfolio_history']
            portfolio_series = portfolio_history['portfolio_value']
            rolling_max = portfolio_series.expanding().max()
            drawdown = (portfolio_series - rolling_max) / rolling_max * 100
            
            ax2.plot(portfolio_history['date'], drawdown, label=strategy_name, alpha=0.7)
        
        ax2.set_title('Drawdown Comparison')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Drawdown (%)')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Trade returns distribution
        ax3 = axes[1, 0]
        all_returns = []
        labels = []
        for strategy_name, results in self.strategy_results.items():
            trades_df = results['trades']
            if len(trades_df) > 0:
                returns = trades_df['pnl_pct'].values
                all_returns.append(returns)
                labels.append(strategy_name)
        
        ax3.boxplot(all_returns, labels=labels)
        ax3.set_title('Trade Returns Distribution')
        ax3.set_ylabel('Return (%)')
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: Win rate and profit factor
        ax4 = axes[1, 1]
        strategies = list(self.strategy_results.keys())
        win_rates = [self.strategy_results[s]['results']['win_rate'] for s in strategies]
        profit_factors = [min(self.strategy_results[s]['results']['profit_factor'], 10) 
                         for s in strategies]  # Cap at 10 for visualization
        
        x = np.arange(len(strategies))
        width = 0.35
        
        ax4.bar(x - width/2, win_rates, width, label='Win Rate (%)', alpha=0.7)
        ax4.bar(x + width/2, profit_factors, width, label='Profit Factor', alpha=0.7)
        
        ax4.set_title('Win Rate vs Profit Factor')
        ax4.set_xlabel('Strategy')
        ax4.set_xticks(x)
        ax4.set_xticklabels(strategies, rotation=45)
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
    
    def plot_trade_analysis(self, strategy_name='predictive_enhanced'):
        """Detailed trade analysis for a specific strategy"""
        if strategy_name not in self.strategy_results:
            print(f"No results for strategy: {strategy_name}")
            return
        
        results = self.strategy_results[strategy_name]
        trades_df = results['trades']
        
        if len(trades_df) == 0:
            print(f"No trades for strategy: {strategy_name}")
            return
        
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        
        # Plot 1: Cumulative P&L
        ax1 = axes[0, 0]
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        ax1.plot(trades_df['entry_date'], trades_df['cumulative_pnl'], 
                linewidth=2, color='blue')
        ax1.fill_between(trades_df['entry_date'], 0, trades_df['cumulative_pnl'], 
                        alpha=0.3, color='blue')
        ax1.set_title('Cumulative P&L')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Cumulative P&L ($)')
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Trade returns histogram
        ax2 = axes[0, 1]
        ax2.hist(trades_df['pnl_pct'], bins=20, edgecolor='black', alpha=0.7)
        ax2.axvline(x=0, color='red', linestyle='--', alpha=0.7)
        ax2.set_title('Trade Returns Distribution')
        ax2.set_xlabel('Return (%)')
        ax2.set_ylabel('Frequency')
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: MFE vs MAE
        ax3 = axes[0, 2]
        winning = trades_df[trades_df['pnl'] > 0]
        losing = trades_df[trades_df['pnl'] <= 0]
        
        if len(winning) > 0:
            ax3.scatter(winning['max_favorable'], winning['pnl_pct'], 
                       alpha=0.6, label='Winning Trades', color='green')
        if len(losing) > 0:
            ax3.scatter(losing['max_favorable'], losing['pnl_pct'], 
                       alpha=0.6, label='Losing Trades', color='red')
        
        ax3.set_title('MFE vs Actual Return')
        ax3.set_xlabel('Max Favorable Excursion (%)')
        ax3.set_ylabel('Actual Return (%)')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: Duration vs Return
        ax4 = axes[1, 0]
        scatter = ax4.scatter(trades_df['trade_duration'], trades_df['pnl_pct'], 
                             c=trades_df['pnl_pct'], cmap='RdYlGn', alpha=0.7)
        ax4.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax4.set_title('Trade Duration vs Return')
        ax4.set_xlabel('Duration (days)')
        ax4.set_ylabel('Return (%)')
        plt.colorbar(scatter, ax=ax4)
        ax4.grid(True, alpha=0.3)
        
        # Plot 5: Exit reasons
        ax5 = axes[1, 1]
        exit_counts = trades_df['exit_reason'].value_counts()
        ax5.pie(exit_counts.values, labels=exit_counts.index, autopct='%1.1f%%')
        ax5.set_title('Exit Reasons')
        
        # Plot 6: Rolling win rate
        ax6 = axes[1, 2]
        trades_df['win'] = trades_df['pnl'] > 0
        trades_df['rolling_win_rate'] = trades_df['win'].rolling(10).mean() * 100
        ax6.plot(trades_df['entry_date'], trades_df['rolling_win_rate'], linewidth=2)
        ax6.axhline(y=50, color='red', linestyle='--', alpha=0.5)
        ax6.set_title('Rolling 10-Trade Win Rate')
        ax6.set_xlabel('Date')
        ax6.set_ylabel('Win Rate (%)')
        ax6.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
        
        # Print trade statistics
        print(f"\nTrade Analysis for {strategy_name}:")
        print(f"Total Trades: {len(trades_df)}")
        print(f"Average Return: {trades_df['pnl_pct'].mean():.2f}%")
        print(f"Return Std Dev: {trades_df['pnl_pct'].std():.2f}%")
        print(f"Skewness: {stats.skew(trades_df['pnl_pct']):.2f}")
        print(f"Kurtosis: {stats.kurtosis(trades_df['pnl_pct']):.2f}")