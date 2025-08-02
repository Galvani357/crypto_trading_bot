"""
Unit tests for trading strategies
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from decimal import Decimal
import asyncio
from unittest.mock import Mock, patch, AsyncMock

from strategies.base_strategy import BaseStrategy, Signal, Position
from strategies.advanced_pump_detection import AdvancedPumpDetectionStrategy
from strategies.dynamic_support_resistance import DynamicSupportResistanceStrategy
from strategies.scalping_adaptive import ScalpingAdaptiveStrategy
from strategies.mean_reversion_dynamic import MeanReversionDynamicStrategy
from strategies.breakout_volatility import BreakoutVolatilityStrategy
from strategies.technical_indicators import TechnicalIndicators


class TestBaseStrategy(unittest.TestCase):
    """Test cases for base strategy functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'min_confidence': 0.6,
            'max_position_size': 0.1,
            'stop_loss_pct': 0.02,
            'take_profit_pct': 0.05
        }
        self.strategy = BaseStrategy(self.config)
        
        # Create sample data
        self.sample_data = self._create_sample_data(100)
    
    def _create_sample_data(self, periods: int) -> pd.DataFrame:
        """Create sample OHLCV data for testing"""
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        # Generate realistic price data
        np.random.seed(42)
        price = 100
        prices = []
        
        for _ in range(periods):
            change = np.random.normal(0, 0.01)
            price *= (1 + change)
            prices.append(price)
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p * 1.002 for p in prices],
            'low': [p * 0.998 for p in prices],
            'close': [p * 1.001 for p in prices],
            'volume': np.random.randint(1000, 10000, periods)
        })
        
        return data.set_index('timestamp')
    
    def test_signal_creation(self):
        """Test signal creation"""
        signal = Signal(
            symbol='BTC/USDT',
            timeframe='5m',
            direction='long',
            entry_price=Decimal('50000'),
            stop_loss=Decimal('49000'),
            take_profit=Decimal('52000'),
            confidence=0.75,
            strategy_name='TestStrategy'
        )
        
        self.assertEqual(signal.symbol, 'BTC/USDT')
        self.assertEqual(signal.direction, 'long')
        self.assertEqual(signal.confidence, 0.75)
        self.assertIsInstance(signal.entry_price, Decimal)
    
    def test_position_creation(self):
        """Test position creation"""
        position = Position(
            symbol='BTC/USDT',
            direction='long',
            entry_price=Decimal('50000'),
            quantity=Decimal('0.1'),
            entry_time=datetime.now()
        )
        
        self.assertEqual(position.symbol, 'BTC/USDT')
        self.assertEqual(position.direction, 'long')
        self.assertEqual(position.quantity, Decimal('0.1'))
        self.assertIsNone(position.current_price)
        self.assertIsNone(position.unrealized_pnl)
    
    async def test_should_exit(self):
        """Test position exit conditions"""
        position = Position(
            symbol='BTC/USDT',
            direction='long',
            entry_price=Decimal('50000'),
            quantity=Decimal('0.1'),
            entry_time=datetime.now(),
            stop_loss=Decimal('49000'),
            take_profit=Decimal('51000')
        )
        
        # Test stop loss hit
        data = self.sample_data.copy()
        data.loc[data.index[-1], 'close'] = 48900
        
        should_exit, reason = await self.strategy.should_exit(position, data)
        self.assertTrue(should_exit)
        self.assertEqual(reason, 'stop_loss')
        
        # Test take profit hit
        data.loc[data.index[-1], 'close'] = 51100
        should_exit, reason = await self.strategy.should_exit(position, data)
        self.assertTrue(should_exit)
        self.assertEqual(reason, 'take_profit')


class TestAdvancedPumpDetectionStrategy(unittest.TestCase):
    """Test cases for Advanced Pump Detection Strategy"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'volume_threshold': 2.0,
            'price_spike_threshold': 0.03,
            'lookback_periods': 10,
            'order_book_depth': 20,
            'min_order_book_imbalance': 0.7
        }
        self.strategy = AdvancedPumpDetectionStrategy(self.config)
        self.sample_data = self._create_pump_data()
    
    def _create_pump_data(self) -> pd.DataFrame:
        """Create sample data with pump pattern"""
        periods = 100
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        # Normal price movement
        prices = [100] * 80
        
        # Pump pattern
        for i in range(80, 90):
            prices.append(prices[-1] * 1.005)  # 0.5% increase per period
        
        # Post-pump
        for i in range(90, 100):
            prices.append(prices[-1] * 0.995)  # Slight decline
        
        # Volume spike during pump
        volumes = [5000] * 80 + [15000] * 10 + [8000] * 10
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p * 1.002 for p in prices],
            'low': [p * 0.998 for p in prices],
            'close': [p * 1.001 for p in prices],
            'volume': volumes
        })
        
        return data.set_index('timestamp')
    
    @patch('strategies.advanced_pump_detection.AdvancedPumpDetectionStrategy._get_order_book')
    async def test_pump_detection(self, mock_order_book):
        """Test pump detection logic"""
        # Mock order book with buy pressure
        mock_order_book.return_value = {
            'bids': [[100, 1000], [99.9, 2000], [99.8, 1500]],
            'asks': [[100.1, 500], [100.2, 600], [100.3, 700]],
            'timestamp': datetime.now()
        }
        
        # Test during pump period
        pump_data = self.sample_data.iloc[:85]
        signal = await self.strategy.analyze('BTC/USDT', '5m', pump_data)
        
        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, 'long')
        self.assertGreater(signal.confidence, 0.6)
    
    def test_volume_analysis(self):
        """Test volume spike detection"""
        data = self.sample_data
        
        # Calculate volume metrics
        volume_sma = data['volume'].rolling(window=20).mean()
        volume_ratio = data['volume'] / volume_sma
        
        # Check pump period has volume spike
        pump_period_ratio = volume_ratio.iloc[80:90].mean()
        self.assertGreater(pump_period_ratio, 2.0)
    
    @patch('strategies.advanced_pump_detection.AdvancedPumpDetectionStrategy._analyze_social_sentiment')
    async def test_multi_layer_analysis(self, mock_sentiment):
        """Test multi-layer pump detection"""
        # Mock positive sentiment
        mock_sentiment.return_value = 0.8
        
        # Test with all signals aligned
        signal = await self.strategy.analyze('DOGE/USDT', '5m', self.sample_data.iloc[:85])
        
        self.assertIsNotNone(signal)
        self.assertGreater(signal.confidence, 0.7)
        self.assertIn('pump_score', signal.metadata)


class TestDynamicSupportResistanceStrategy(unittest.TestCase):
    """Test cases for Dynamic Support Resistance Strategy"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'lookback_period': 50,
            'min_touches': 3,
            'tolerance': 0.003,
            'breakout_confirmation': 0.005,
            'use_volume_profile': True
        }
        self.strategy = DynamicSupportResistanceStrategy(self.config)
        self.sample_data = self._create_sr_data()
    
    def _create_sr_data(self) -> pd.DataFrame:
        """Create data with clear support/resistance levels"""
        periods = 200
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        prices = []
        support = 98
        resistance = 102
        
        # Create price bouncing between support and resistance
        for i in range(periods):
            if i % 40 < 20:
                # Move towards resistance
                price = support + (resistance - support) * (i % 20) / 20
            else:
                # Move towards support
                price = resistance - (resistance - support) * ((i % 20) / 20)
            
            prices.append(price + np.random.normal(0, 0.1))
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p + 0.2 for p in prices],
            'low': [p - 0.2 for p in prices],
            'close': [p + 0.05 for p in prices],
            'volume': np.random.randint(5000, 10000, periods)
        })
        
        return data.set_index('timestamp')
    
    def test_support_resistance_identification(self):
        """Test S/R level identification"""
        levels = self.strategy._identify_sr_levels(self.sample_data)
        
        self.assertGreater(len(levels), 0)
        
        # Check if levels are around expected values
        support_found = any(97.5 < level['price'] < 98.5 for level in levels)
        resistance_found = any(101.5 < level['price'] < 102.5 for level in levels)
        
        self.assertTrue(support_found)
        self.assertTrue(resistance_found)
    
    async def test_breakout_signal(self):
        """Test breakout signal generation"""
        # Add breakout to data
        breakout_data = self.sample_data.copy()
        breakout_data.iloc[-5:]['close'] = 103  # Break above resistance
        
        signal = await self.strategy.analyze('BTC/USDT', '5m', breakout_data)
        
        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, 'long')
        self.assertIn('breakout_level', signal.metadata)
    
    def test_dynamic_adjustment(self):
        """Test dynamic S/R adjustment"""
        # Test with trending data
        trending_data = self.sample_data.copy()
        for i in range(len(trending_data)):
            trending_data.iloc[i]['close'] += i * 0.01  # Add upward trend
        
        initial_levels = self.strategy._identify_sr_levels(trending_data[:100])
        updated_levels = self.strategy._identify_sr_levels(trending_data)
        
        # Check if levels have adjusted upward
        initial_avg = np.mean([l['price'] for l in initial_levels])
        updated_avg = np.mean([l['price'] for l in updated_levels])
        
        self.assertGreater(updated_avg, initial_avg)


class TestScalpingAdaptiveStrategy(unittest.TestCase):
    """Test cases for Scalping Adaptive Strategy"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'scalp_timeframe': '1m',
            'atr_period': 10,
            'tp_atr_multiplier': 1.5,
            'sl_atr_multiplier': 1.0,
            'min_spread_ratio': 0.001,
            'order_book_imbalance_threshold': 0.7
        }
        self.strategy = ScalpingAdaptiveStrategy(self.config)
        self.sample_data = self._create_scalping_data()
    
    def _create_scalping_data(self) -> pd.DataFrame:
        """Create high-frequency data suitable for scalping"""
        periods = 500
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='1min')
        
        # High-frequency price movements
        np.random.seed(42)
        prices = [100]
        
        for _ in range(1, periods):
            change = np.random.normal(0, 0.0005)  # Small movements
            prices.append(prices[-1] * (1 + change))
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p * 1.001 for p in prices],
            'low': [p * 0.999 for p in prices],
            'close': [p * (1 + np.random.normal(0, 0.0002)) for p in prices],
            'volume': np.random.randint(1000, 5000, periods)
        })
        
        return data.set_index('timestamp')
    
    @patch('strategies.scalping_adaptive.ScalpingAdaptiveStrategy._get_order_book')
    async def test_scalping_opportunity(self, mock_order_book):
        """Test scalping opportunity detection"""
        # Mock order book with imbalance
        mock_order_book.return_value = {
            'bids': [[100, 5000], [99.99, 4000], [99.98, 3000]],
            'asks': [[100.01, 1000], [100.02, 1500], [100.03, 2000]],
            'timestamp': datetime.now()
        }
        
        signal = await self.strategy.analyze('BTC/USDT', '1m', self.sample_data)
        
        self.assertIsNotNone(signal)
        
        # Check tight stops for scalping
        if signal.stop_loss and signal.entry_price:
            sl_distance = abs(signal.entry_price - signal.stop_loss) / signal.entry_price
            self.assertLess(sl_distance, 0.005)  # Less than 0.5%
    
    def test_adaptive_targets(self):
        """Test adaptive target calculation based on ATR"""
        # Calculate ATR
        atr = self.strategy.indicators.calculate_atr(self.sample_data, period=10)
        current_atr = atr.iloc[-1]
        
        # Check if ATR is reasonable for scalping
        atr_pct = current_atr / self.sample_data['close'].iloc[-1]
        self.assertLess(atr_pct, 0.01)  # ATR should be less than 1% for scalping
    
    async def test_spread_filter(self):
        """Test spread filtering for scalping"""
        # Create data with wide spread
        wide_spread_data = self.sample_data.copy()
        wide_spread_data['high'] = wide_spread_data['close'] * 1.005  # 0.5% spread
        wide_spread_data['low'] = wide_spread_data['close'] * 0.995
        
        signal = await self.strategy.analyze('BTC/USDT', '1m', wide_spread_data)
        
        # Should reject due to wide spread
        self.assertIsNone(signal)


class TestMeanReversionDynamicStrategy(unittest.TestCase):
    """Test cases for Mean Reversion Dynamic Strategy"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'ema_period': 20,
            'bb_period': 20,
            'bb_std': 2,
            'rsi_period': 14,
            'rsi_oversold': 30,
            'rsi_overbought': 70,
            'min_bb_width': 0.01
        }
        self.strategy = MeanReversionDynamicStrategy(self.config)
        self.sample_data = self._create_mean_reverting_data()
    
    def _create_mean_reverting_data(self) -> pd.DataFrame:
        """Create data with mean-reverting characteristics"""
        periods = 200
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        # Mean-reverting price series
        mean_price = 100
        prices = [mean_price]
        
        for i in range(1, periods):
            # Add mean reversion
            deviation = prices[-1] - mean_price
            mean_reversion = -deviation * 0.1
            
            # Add random walk
            random_walk = np.random.normal(0, 1)
            
            new_price = prices[-1] + mean_reversion + random_walk
            prices.append(new_price)
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p + abs(np.random.normal(0, 0.5)) for p in prices],
            'low': [p - abs(np.random.normal(0, 0.5)) for p in prices],
            'close': [p + np.random.normal(0, 0.1) for p in prices],
            'volume': np.random.randint(5000, 10000, periods)
        })
        
        return data.set_index('timestamp')
    
    async def test_oversold_signal(self):
        """Test oversold condition detection"""
        # Create oversold condition
        oversold_data = self.sample_data.copy()
        oversold_data.iloc[-10:]['close'] = 95  # Push price below mean
        
        signal = await self.strategy.analyze('BTC/USDT', '5m', oversold_data)
        
        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, 'long')
        
        # Check if RSI is oversold
        rsi = self.strategy.indicators.calculate_rsi(oversold_data, period=14)
        self.assertLess(rsi.iloc[-1], 30)
    
    async def test_overbought_signal(self):
        """Test overbought condition detection"""
        # Create overbought condition
        overbought_data = self.sample_data.copy()
        overbought_data.iloc[-10:]['close'] = 105  # Push price above mean
        
        signal = await self.strategy.analyze('BTC/USDT', '5m', overbought_data)
        
        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, 'short')
        
        # Check if RSI is overbought
        rsi = self.strategy.indicators.calculate_rsi(overbought_data, period=14)
        self.assertGreater(rsi.iloc[-1], 70)
    
    def test_bollinger_band_squeeze(self):
        """Test Bollinger Band squeeze detection"""
        # Create low volatility period
        squeeze_data = self.sample_data.copy()
        squeeze_data.iloc[-30:]['close'] = 100  # Flat price
        squeeze_data.iloc[-30:]['high'] = 100.1
        squeeze_data.iloc[-30:]['low'] = 99.9
        
        bb_data = self.strategy.indicators.calculate_bollinger_bands(squeeze_data)
        bb_width = bb_data['upper'].iloc[-1] - bb_data['lower'].iloc[-1]
        bb_width_pct = bb_width / bb_data['middle'].iloc[-1]
        
        # Check for squeeze
        self.assertLess(bb_width_pct, 0.02)  # Less than 2% width


class TestBreakoutVolatilityStrategy(unittest.TestCase):
    """Test cases for Breakout Volatility Strategy"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'donchian_period': 20,
            'adx_period': 14,
            'adx_threshold': 25,
            'volume_multiplier': 1.5,
            'atr_period': 14,
            'min_breakout_percent': 0.5
        }
        self.strategy = BreakoutVolatilityStrategy(self.config)
        self.sample_data = self._create_breakout_data()
    
    def _create_breakout_data(self) -> pd.DataFrame:
        """Create data with breakout pattern"""
        periods = 100
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        # Consolidation followed by breakout
        prices = []
        
        # Consolidation phase (0-60)
        for i in range(60):
            price = 100 + np.sin(i * 0.1) * 0.5 + np.random.normal(0, 0.1)
            prices.append(price)
        
        # Breakout phase (60-80)
        for i in range(60, 80):
            price = prices[-1] * 1.002  # 0.2% increase per period
            prices.append(price)
        
        # Continuation (80-100)
        for i in range(80, 100):
            price = prices[-1] * 1.0005 + np.random.normal(0, 0.1)
            prices.append(price)
        
        # Volume pattern
        volumes = [5000] * 60 + [10000] * 20 + [7000] * 20
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p * 1.002 for p in prices],
            'low': [p * 0.998 for p in prices],
            'close': [p * 1.001 for p in prices],
            'volume': volumes
        })
        
        return data.set_index('timestamp')
    
    async def test_breakout_detection(self):
        """Test breakout detection from Donchian channel"""
        # Test at breakout point
        breakout_data = self.sample_data.iloc[:65]
        signal = await self.strategy.analyze('BTC/USDT', '5m', breakout_data)
        
        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, 'long')
        self.assertIn('breakout_type', signal.metadata)
        self.assertEqual(signal.metadata['breakout_type'], 'upper_channel')
    
    def test_adx_filter(self):
        """Test ADX trend strength filter"""
        # Calculate ADX
        adx = self.strategy.indicators.calculate_adx(self.sample_data, period=14)
        
        # During consolidation, ADX should be low
        consolidation_adx = adx.iloc[30:50].mean()
        self.assertLess(consolidation_adx, 25)
        
        # During breakout, ADX should increase
        breakout_adx = adx.iloc[70:80].mean()
        self.assertGreater(breakout_adx, 20)
    
    async def test_volume_confirmation(self):
        """Test volume confirmation for breakout"""
        # Test with low volume breakout
        low_volume_data = self.sample_data.copy()
        low_volume_data['volume'] = 3000  # Below average
        
        signal = await self.strategy.analyze('BTC/USDT', '5m', low_volume_data.iloc[:65])
        
        # Should reject due to insufficient volume
        self.assertIsNone(signal)
    
    def test_false_breakout_filter(self):
        """Test false breakout filtering"""
        # Create false breakout data
        false_breakout_data = self.sample_data.copy()
        
        # Spike and return
        false_breakout_data.iloc[65:67]['close'] = 102
        false_breakout_data.iloc[67:70]['close'] = 100.5
        
        # Track breakouts
        self.strategy.recent_breakouts = [{
            'symbol': 'BTC/USDT',
            'direction': 'long',
            'timestamp': datetime.now() - timedelta(hours=1),
            'successful': False
        }]
        
        # Should be more cautious with recent false breakout
        has_false_breakout = self.strategy._has_recent_false_breakout('BTC/USDT', 'long')
        self.assertTrue(has_false_breakout)


class TestTechnicalIndicators(unittest.TestCase):
    """Test cases for technical indicators"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.indicators = TechnicalIndicators()
        self.sample_data = self._create_sample_data()
    
    def _create_sample_data(self) -> pd.DataFrame:
        """Create sample OHLCV data"""
        periods = 100
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        # Create trending data
        prices = []
        base = 100
        for i in range(periods):
            trend = i * 0.1
            cycle = np.sin(i * 0.2) * 2
            noise = np.random.normal(0, 0.5)
            price = base + trend + cycle + noise
            prices.append(price)
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p + abs(np.random.normal(0, 0.5)) for p in prices],
            'low': [p - abs(np.random.normal(0, 0.5)) for p in prices],
            'close': [p + np.random.normal(0, 0.2) for p in prices],
            'volume': np.random.randint(5000, 10000, periods)
        })
        
        return data.set_index('timestamp')
    
    def test_rsi_calculation(self):
        """Test RSI calculation"""
        rsi = self.indicators.calculate_rsi(self.sample_data, period=14)
        
        self.assertIsInstance(rsi, pd.Series)
        self.assertEqual(len(rsi), len(self.sample_data))
        
        # RSI should be between 0 and 100
        self.assertTrue((rsi.dropna() >= 0).all())
        self.assertTrue((rsi.dropna() <= 100).all())
    
    def test_macd_calculation(self):
        """Test MACD calculation"""
        macd_data = self.indicators.calculate_macd(self.sample_data)
        
        self.assertIn('macd', macd_data)
        self.assertIn('signal', macd_data)
        self.assertIn('histogram', macd_data)
        
        # Check calculations
        self.assertEqual(len(macd_data['macd']), len(self.sample_data))
        
        # Histogram should be MACD - Signal
        histogram_check = macd_data['macd'] - macd_data['signal']
        np.testing.assert_array_almost_equal(
            macd_data['histogram'].dropna(),
            histogram_check.dropna()
        )
    
    def test_bollinger_bands_calculation(self):
        """Test Bollinger Bands calculation"""
        bb_data = self.indicators.calculate_bollinger_bands(self.sample_data, period=20)
        
        self.assertIn('upper', bb_data)
        self.assertIn('middle', bb_data)
        self.assertIn('lower', bb_data)
        
        # Check band relationships
        self.assertTrue((bb_data['upper'] >= bb_data['middle']).all())
        self.assertTrue((bb_data['middle'] >= bb_data['lower']).all())
    
    def test_atr_calculation(self):
        """Test ATR calculation"""
        atr = self.indicators.calculate_atr(self.sample_data, period=14)
        
        self.assertIsInstance(atr, pd.Series)
        self.assertEqual(len(atr), len(self.sample_data))
        
        # ATR should be positive
        self.assertTrue((atr.dropna() >= 0).all())
    
    def test_adx_calculation(self):
        """Test ADX calculation"""
        adx = self.indicators.calculate_adx(self.sample_data, period=14)
        
        self.assertIsInstance(adx, pd.Series)
        
        # ADX should be between 0 and 100
        self.assertTrue((adx.dropna() >= 0).all())
        self.assertTrue((adx.dropna() <= 100).all())


class TestIntegration(unittest.TestCase):
    """Integration tests for complete trading flow"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'initial_capital': 10000,
            'commission_rate': 0.001,
            'max_positions': 3,
            'max_position_size': 0.1
        }
        
        # Initialize strategies
        self.strategies = [
            AdvancedPumpDetectionStrategy(self.config),
            DynamicSupportResistanceStrategy(self.config),
            ScalpingAdaptiveStrategy(self.config),
            MeanReversionDynamicStrategy(self.config),
            BreakoutVolatilityStrategy(self.config)
        ]
    
    async def test_strategy_rotation(self):
        """Test running multiple strategies on same data"""
        # Create diverse market data
        data = self._create_diverse_market_data()
        
        signals = []
        for strategy in self.strategies:
            signal = await strategy.analyze('BTC/USDT', '5m', data)
            if signal:
                signals.append({
                    'strategy': strategy.__class__.__name__,
                    'signal': signal
                })
        
        # Should get signals from different strategies
        self.assertGreater(len(signals), 0)
        
        # Check signal diversity
        directions = [s['signal'].direction for s in signals]
        confidences = [s['signal'].confidence for s in signals]
        
        # Log results
        for s in signals:
            print(f"{s['strategy']}: {s['signal'].direction} @ {s['signal'].confidence:.2f}")
    
    def _create_diverse_market_data(self) -> pd.DataFrame:
        """Create market data with multiple patterns"""
        periods = 200
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='5min')
        
        prices = []
        base = 100
        
        # Mix different patterns
        for i in range(periods):
            # Trend component
            trend = i * 0.05
            
            # Cyclical component
            cycle = np.sin(i * 0.1) * 2
            
            # Volatility changes
            if 50 < i < 80:
                volatility = 2.0  # High volatility period
            else:
                volatility = 0.5
            
            # Random component
            random = np.random.normal(0, volatility)
            
            price = base + trend + cycle + random
            prices.append(max(price, base * 0.8))  # Floor at 80% of base
        
        # Volume patterns
        volumes = []
        for i in range(periods):
            if 60 < i < 70:  # Volume spike
                volume = np.random.randint(15000, 20000)
            else:
                volume = np.random.randint(5000, 10000)
            volumes.append(volume)
        
        data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p * 1.002 for p in prices],
            'low': [p * 0.998 for p in prices],
            'close': [p * 1.001 for p in prices],
            'volume': volumes
        })
        
        return data.set_index('timestamp')


if __name__ == '__main__':
    unittest.main()
