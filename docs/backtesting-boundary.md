# Backtesting Boundary

## Overview
This document defines the data interface boundary for the backtesting module. The backtesting engine itself is **not implemented** in MVP — this boundary defines the contracts that future backtesting implementations must follow.

## Data Interface

### Input Data Requirements
A backtest run requires the following data:

1. **Instrument**: The stock/ETF to backtest
   - Must exist in `instruments_instrument` table
   - Must have associated `market_data_daily_bar` records

2. **Historical Bars**: OHLCV data for the backtest period
   - Sourced from `market_data_daily_bar` table
   - Minimum 60 bars required for indicator computation
   - Point-in-time query: only bars with `trade_date <= backtest_date` are visible

3. **Technical Indicators**: Computed from historical bars
   - SMA (20, 60), EMA (12, 26), RSI (14), MACD (12, 26, 9)
   - Computed on-the-fly from daily bars using `apps.analysis.indicators`

### Output Data Model
Backtest results are stored in:

1. **BacktestRun**: Summary statistics
   - `strategy`: Which strategy was tested
   - `instrument`: Which instrument was tested
   - `start_date`, `end_date`: Backtest period
   - `initial_capital`, `final_capital`: Capital tracking
   - `total_return_pct`, `max_drawdown_pct`, `sharpe_ratio`: Performance metrics
   - `total_trades`, `win_rate`: Trade statistics

2. **BacktestTrade**: Individual trade records
   - `entry_date`, `exit_date`: Trade timing
   - `entry_price`, `exit_price`: Trade prices
   - `quantity`, `side`: Trade size and direction
   - `pnl`, `pnl_pct`: Profit/loss tracking

### Strategy Interface
Strategies are defined in `backtesting_strategy` table:

1. **Strategy Types**:
   - `sma_crossover`: SMA (short) crosses above/below SMA (long)
   - `rsi_oversold`: RSI below threshold triggers buy
   - `macd_signal`: MACD line crosses signal line
   - `custom`: User-defined strategy with custom parameters

2. **Strategy Parameters**:
   - Stored as JSON in `parameters` field
   - Type-specific validation rules apply
   - Example for `sma_crossover`:
     ```json
     {
       "short_period": 20,
       "long_period": 60,
       "position_size_pct": 100
     }
     ```

### Point-in-Time Rule
**Critical**: Backtests must simulate real trading conditions:
- At each date, only historical data up to that date is visible
- No future data leakage allowed
- Indicators computed from point-in-time data only
- This prevents look-ahead bias in backtest results

### Performance Metrics
1. **Total Return**: `(final_capital - initial_capital) / initial_capital * 100`
2. **Max Drawdown**: Largest peak-to-trough decline during backtest
3. **Sharpe Ratio**: Risk-adjusted return (not implemented yet)
4. **Win Rate**: Percentage of profitable trades

## Non-Goals (MVP)
The following are explicitly **not** included in MVP:
- Complex order types (stop-loss, take-profit, trailing stops)
- Portfolio backtesting (multiple instruments simultaneously)
- Slippage and commission modeling
- Intraday backtesting (daily bars only)
- Real-time backtest execution
- Strategy optimization (parameter sweeps)
- Monte Carlo simulation

## Contract Tests
The `apps/backtesting` module includes contract tests that validate:
1. `BacktestStrategy` model can store valid parameters
2. `BacktestRun` can compute required metrics
3. `BacktestTrade` correctly links to runs
4. Point-in-time data access works correctly

## Future Implementation Path
When ready to implement a full backtesting engine:
1. Create `apps/backtesting/engine.py` with strategy execution logic
2. Implement indicator computation in point-in-time mode
3. Add order management and position tracking
4. Implement performance metric calculation
5. Add visualization for backtest results

## File Locations
- Models: `apps/backtesting/models.py`
- Contract tests: `tests/unit/test_backtesting_contracts.py`
- This document: `docs/backtesting-boundary.md`
