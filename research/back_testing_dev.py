# Backtesting
initial_capital = 10000
capital = initial_capital
position = 0

for i in range(len(new_data)):
    if new_data['prediction'].iloc[i] == 1 and position == 0:
        # Buy signal
        position = capital / new_data['Close'].iloc[i]
        capital = 0
    elif new_data['prediction'].iloc[i] == 0 and position > 0:
        # Sell signal
        capital = position * new_data['Close'].iloc[i]
        position = 0

# Final capital
if position > 0:
    capital = position * new_data['Close'].iloc[-1]

print(f'Initial Capital: {initial_capital}')
print(f'Final Capital: {capital:.2f}')