from datetime import date, datetime
from decimal import Decimal

import pytest
from django.test import TestCase
from zoneinfo import ZoneInfo

from apps.backtesting.models import BacktestStrategy, BacktestStrategyType, BacktestRun, BacktestTrade
from apps.instruments.models import Instrument


@pytest.mark.django_db
class TestBacktestStrategy(TestCase):
    def test_create_sma_crossover_strategy(self):
        strategy = BacktestStrategy.objects.create(
            name="SMA 20/60 Crossover",
            strategy_type=BacktestStrategyType.SMA_CROSSOVER,
            description="Buy when SMA20 crosses above SMA60",
            parameters={
                "short_period": 20,
                "long_period": 60,
                "position_size_pct": 100,
            },
        )

        self.assertEqual(strategy.name, "SMA 20/60 Crossover")
        self.assertEqual(strategy.strategy_type, BacktestStrategyType.SMA_CROSSOVER)
        self.assertEqual(strategy.parameters["short_period"], 20)
        self.assertEqual(strategy.parameters["long_period"], 60)

    def test_create_rsi_oversold_strategy(self):
        strategy = BacktestStrategy.objects.create(
            name="RSI Oversold",
            strategy_type=BacktestStrategyType.RSI_OVERSOLD,
            description="Buy when RSI < 30",
            parameters={
                "rsi_period": 14,
                "oversold_threshold": 30,
                "overbought_threshold": 70,
                "position_size_pct": 50,
            },
        )

        self.assertEqual(strategy.strategy_type, BacktestStrategyType.RSI_OVERSOLD)
        self.assertEqual(strategy.parameters["oversold_threshold"], 30)

    def test_strategy_str(self):
        strategy = BacktestStrategy.objects.create(
            name="Test Strategy",
            strategy_type=BacktestStrategyType.CUSTOM,
            parameters={},
        )

        self.assertEqual(str(strategy), "Test Strategy (custom)")


@pytest.mark.django_db
class TestBacktestRun(TestCase):
    def setUp(self):
        self.strategy = BacktestStrategy.objects.create(
            name="Test Strategy",
            strategy_type=BacktestStrategyType.SMA_CROSSOVER,
            parameters={"short_period": 20, "long_period": 60},
        )
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

    def test_create_backtest_run(self):
        run = BacktestRun.objects.create(
            strategy=self.strategy,
            instrument=self.instrument,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            initial_capital=Decimal("1000000"),
            status="pending",
        )

        self.assertEqual(run.strategy, self.strategy)
        self.assertEqual(run.instrument, self.instrument)
        self.assertEqual(run.start_date, date(2025, 1, 1))
        self.assertEqual(run.end_date, date(2025, 12, 31))
        self.assertEqual(run.initial_capital, Decimal("1000000"))
        self.assertEqual(run.status, "pending")

    def test_backtest_run_with_results(self):
        run = BacktestRun.objects.create(
            strategy=self.strategy,
            instrument=self.instrument,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            initial_capital=Decimal("1000000"),
            final_capital=Decimal("1150000"),
            total_return_pct=Decimal("15.0"),
            max_drawdown_pct=Decimal("-8.5"),
            sharpe_ratio=Decimal("1.25"),
            total_trades=24,
            win_rate=Decimal("0.5833"),
            status="completed",
        )

        self.assertEqual(run.final_capital, Decimal("1150000"))
        self.assertEqual(run.total_return_pct, Decimal("15.0"))
        self.assertEqual(run.total_trades, 24)

    def test_backtest_run_str(self):
        run = BacktestRun.objects.create(
            strategy=self.strategy,
            instrument=self.instrument,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            initial_capital=Decimal("1000000"),
        )

        run_str = str(run)
        self.assertIn("Test Strategy", run_str)
        self.assertIn("2330", run_str)
        self.assertIn("2025-01-01", run_str)
        self.assertIn("2025-12-31", run_str)


@pytest.mark.django_db
class TestBacktestTrade(TestCase):
    def setUp(self):
        self.strategy = BacktestStrategy.objects.create(
            name="Test Strategy",
            strategy_type=BacktestStrategyType.SMA_CROSSOVER,
            parameters={},
        )
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        self.run = BacktestRun.objects.create(
            strategy=self.strategy,
            instrument=self.instrument,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            initial_capital=Decimal("1000000"),
        )

    def test_create_buy_trade(self):
        trade = BacktestTrade.objects.create(
            run=self.run,
            entry_date=date(2025, 1, 15),
            entry_price=Decimal("600.00"),
            quantity=100,
            side="buy",
        )

        self.assertEqual(trade.entry_date, date(2025, 1, 15))
        self.assertEqual(trade.entry_price, Decimal("600.00"))
        self.assertEqual(trade.quantity, 100)
        self.assertEqual(trade.side, "buy")
        self.assertIsNone(trade.exit_date)
        self.assertIsNone(trade.exit_price)

    def test_create_closed_trade(self):
        trade = BacktestTrade.objects.create(
            run=self.run,
            entry_date=date(2025, 1, 15),
            exit_date=date(2025, 2, 1),
            entry_price=Decimal("600.00"),
            exit_price=Decimal("650.00"),
            quantity=100,
            side="buy",
            pnl=Decimal("5000"),
            pnl_pct=Decimal("8.3333"),
        )

        self.assertEqual(trade.exit_date, date(2025, 2, 1))
        self.assertEqual(trade.exit_price, Decimal("650.00"))
        self.assertEqual(trade.pnl, Decimal("5000"))

    def test_trade_str(self):
        trade = BacktestTrade.objects.create(
            run=self.run,
            entry_date=date(2025, 1, 15),
            entry_price=Decimal("600.00"),
            quantity=100,
            side="buy",
        )

        trade_str = str(trade)
        self.assertIn("buy", trade_str)
        self.assertIn("2025-01-15", trade_str)
        self.assertIn("100", trade_str)
        self.assertIn("600", trade_str)


@pytest.mark.django_db
class TestBacktestDataInterface(TestCase):
    def test_strategy_parameters_are_json_serializable(self):
        import json

        strategy = BacktestStrategy.objects.create(
            name="Complex Strategy",
            strategy_type=BacktestStrategyType.CUSTOM,
            parameters={
                "sma_short": 20,
                "sma_long": 60,
                "rsi_period": 14,
                "rsi_oversold": 30,
                "position_sizing": "fixed",
                "max_positions": 5,
            },
        )

        json_str = json.dumps(strategy.parameters)
        self.assertIn("sma_short", json_str)

    def test_run_metrics_are_nullable(self):
        strategy = BacktestStrategy.objects.create(
            name="Test Strategy",
            strategy_type=BacktestStrategyType.SMA_CROSSOVER,
            parameters={},
        )
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        run = BacktestRun.objects.create(
            strategy=strategy,
            instrument=instrument,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            initial_capital=Decimal("1000000"),
            status="pending",
        )

        self.assertIsNone(run.final_capital)
        self.assertIsNone(run.total_return_pct)
        self.assertIsNone(run.max_drawdown_pct)
        self.assertIsNone(run.sharpe_ratio)
        self.assertIsNone(run.win_rate)

    def test_trade_can_exist_without_exit(self):
        strategy = BacktestStrategy.objects.create(
            name="Test Strategy",
            strategy_type=BacktestStrategyType.SMA_CROSSOVER,
            parameters={},
        )
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        run = BacktestRun.objects.create(
            strategy=strategy,
            instrument=instrument,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            initial_capital=Decimal("1000000"),
        )

        trade = BacktestTrade.objects.create(
            run=run,
            entry_date=date(2025, 12, 30),
            entry_price=Decimal("600.00"),
            quantity=100,
            side="buy",
        )

        self.assertIsNone(trade.exit_date)
        self.assertIsNone(trade.exit_price)
        self.assertIsNone(trade.pnl)
