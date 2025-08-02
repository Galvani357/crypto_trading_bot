"""
Unit tests for data collection modules
"""

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
import json
import websocket
from pathlib import Path
import tempfile
import shutil

from data_collection.data_structures import Candle, Tick, OrderBook, Trade
from data_collection.historical_data_collector import HistoricalDataCollector
from data_collection.realtime_data_collector import RealtimeDataCollector
from core.event_types import Event, EventType
from core.message_bus import MessageBus


class TestDataStructures(unittest.TestCase):
    """Test cases for data structure classes"""
    
    def test_candle_creation(self):
        """Test Candle object creation"""
        candle = Candle(
            timestamp=datetime.now(),
            open=100.0,
            high=105.0,
            low=99.0,
            close=103.0,
            volume=1000.0,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertEqual(candle.symbol, 'BTC/USDT')
        self.assertEqual(candle.timeframe, '5m')
        self.assertEqual(candle.open, 100.0)
        self.assertIsInstance(candle.timestamp, datetime)
    
    def test_candle_to_dict(self):
        """Test Candle to dictionary conversion"""
        timestamp = datetime.now()
        candle = Candle(
            timestamp=timestamp,
            open=100.0,
            high=105.0,
            low=99.0,
            close=103.0,
            volume=1000.0,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        candle_dict = candle.to_dict()
        
        self.assertIn('timestamp', candle_dict)
        self.assertIn('open', candle_dict)
        self.assertEqual(candle_dict['symbol'], 'BTC/USDT')
        self.assertEqual(candle_dict['close'], 103.0)
    
    def test_tick_creation(self):
        """Test Tick object creation"""
        tick = Tick(
            timestamp=datetime.now(),
            bid=100.0,
            ask=100.1,
            last=100.05,
            symbol='BTC/USDT'
        )
        
        self.assertEqual(tick.symbol, 'BTC/USDT')
        self.assertEqual(tick.bid, 100.0)
        self.assertEqual(tick.ask, 100.1)
        self.assertEqual(tick.spread, 0.1)
    
    def test_orderbook_creation(self):
        """Test OrderBook object creation"""
        orderbook = OrderBook(
            timestamp=datetime.now(),
            symbol='BTC/USDT',
            bids=[[100.0, 1.0], [99.9, 2.0], [99.8, 1.5]],
            asks=[[100.1, 0.5], [100.2, 1.0], [100.3, 2.0]]
        )
        
        self.assertEqual(orderbook.symbol, 'BTC/USDT')
        self.assertEqual(len(orderbook.bids), 3)
        self.assertEqual(len(orderbook.asks), 3)
        self.assertEqual(orderbook.best_bid, 100.0)
        self.assertEqual(orderbook.best_ask, 100.1)
        self.assertEqual(orderbook.spread, 0.1)
    
    def test_orderbook_depth(self):
        """Test OrderBook depth calculation"""
        orderbook = OrderBook(
            timestamp=datetime.now(),
            symbol='BTC/USDT',
            bids=[[100.0, 1.0], [99.9, 2.0], [99.8, 1.5]],
            asks=[[100.1, 0.5], [100.2, 1.0], [100.3, 2.0]]
        )
        
        bid_depth = orderbook.get_bid_depth(2)
        ask_depth = orderbook.get_ask_depth(2)
        
        self.assertEqual(bid_depth, 3.0)  # 1.0 + 2.0
        self.assertEqual(ask_depth, 1.5)  # 0.5 + 1.0
    
    def test_trade_creation(self):
        """Test Trade object creation"""
        trade = Trade(
            timestamp=datetime.now(),
            symbol='BTC/USDT',
            price=100.0,
            quantity=0.5,
            side='buy',
            trade_id='12345'
        )
        
        self.assertEqual(trade.symbol, 'BTC/USDT')
        self.assertEqual(trade.price, 100.0)
        self.assertEqual(trade.quantity, 0.5)
        self.assertEqual(trade.side, 'buy')
        self.assertEqual(trade.trade_id, '12345')


class TestHistoricalDataCollector(unittest.TestCase):
    """Test cases for Historical Data Collector"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'exchange': 'binance',
            'symbols': ['BTC/USDT', 'ETH/USDT'],
            'timeframes': ['5m', '1h'],
            'data_dir': tempfile.mkdtemp(),
            'max_retries': 3,
            'rate_limit': 10
        }
        self.collector = HistoricalDataCollector(self.config)
    
    def tearDown(self):
        """Clean up test data"""
        shutil.rmtree(self.config['data_dir'], ignore_errors=True)
    
    @patch('ccxt.binance')
    async def test_fetch_ohlcv(self, mock_exchange):
        """Test fetching OHLCV data"""
        # Mock exchange response
        mock_instance = MagicMock()
        mock_exchange.return_value = mock_instance
        
        mock_ohlcv_data = [
            [1609459200000, 30000, 30100, 29900, 30050, 1000],  # timestamp, O, H, L, C, V
            [1609459500000, 30050, 30150, 30000, 30100, 1200],
            [1609459800000, 30100, 30200, 30050, 30150, 1100]
        ]
        
        mock_instance.fetch_ohlcv = AsyncMock(return_value=mock_ohlcv_data)
        
        # Initialize exchange
        await self.collector._initialize_exchange()
        
        # Fetch data
        df = await self.collector.fetch_ohlcv(
            symbol='BTC/USDT',
            timeframe='5m',
            since=datetime(2021, 1, 1),
            limit=100
        )
        
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 3)
        self.assertIn('open', df.columns)
        self.assertIn('close', df.columns)
        self.assertIn('volume', df.columns)
    
    @patch('ccxt.binance')
    async def test_fetch_historical_range(self, mock_exchange):
        """Test fetching historical data for a date range"""
        # Mock exchange
        mock_instance = MagicMock()
        mock_exchange.return_value = mock_instance
        
        # Generate mock data
        mock_data = []
        base_timestamp = 1609459200000  # 2021-01-01
        for i in range(100):
            timestamp = base_timestamp + (i * 300000)  # 5 minute intervals
            mock_data.append([
                timestamp,
                30000 + i * 10,  # open
                30100 + i * 10,  # high
                29900 + i * 10,  # low
                30050 + i * 10,  # close
                1000 + i * 10    # volume
            ])
        
        mock_instance.fetch_ohlcv = AsyncMock(return_value=mock_data)
        
        # Initialize exchange
        await self.collector._initialize_exchange()
        
        # Fetch range
        start_date = datetime(2021, 1, 1)
        end_date = datetime(2021, 1, 2)
        
        df = await self.collector.fetch_historical_range(
            symbol='BTC/USDT',
            timeframe='5m',
            start_date=start_date,
            end_date=end_date
        )
        
        self.assertIsInstance(df, pd.DataFrame)
        self.assertGreater(len(df), 0)
    
    def test_save_to_csv(self):
        """Test saving data to CSV"""
        # Create sample data
        data = pd.DataFrame({
            'timestamp': pd.date_range('2021-01-01', periods=10, freq='5min'),
            'open': np.random.random(10) * 100,
            'high': np.random.random(10) * 100,
            'low': np.random.random(10) * 100,
            'close': np.random.random(10) * 100,
            'volume': np.random.random(10) * 1000
        })
        
        # Save to CSV
        filepath = self.collector.save_to_csv(
            data=data,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertTrue(Path(filepath).exists())
        
        # Read back and verify
        loaded_data = pd.read_csv(filepath)
        self.assertEqual(len(loaded_data), len(data))
        self.assertIn('timestamp', loaded_data.columns)
    
    def test_load_from_csv(self):
        """Test loading data from CSV"""
        # Create and save sample data
        data = pd.DataFrame({
            'timestamp': pd.date_range('2021-01-01', periods=10, freq='5min'),
            'open': np.random.random(10) * 100,
            'high': np.random.random(10) * 100,
            'low': np.random.random(10) * 100,
            'close': np.random.random(10) * 100,
            'volume': np.random.random(10) * 1000
        })
        
        filepath = self.collector.save_to_csv(
            data=data,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        # Load data
        loaded_data = self.collector.load_from_csv(
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertIsInstance(loaded_data, pd.DataFrame)
        self.assertEqual(len(loaded_data), len(data))
        self.assertIsInstance(loaded_data.index, pd.DatetimeIndex)
    
    @patch('ccxt.binance')
    async def test_update_historical_data(self, mock_exchange):
        """Test updating existing historical data"""
        # Create initial data
        initial_data = pd.DataFrame({
            'timestamp': pd.date_range('2021-01-01', periods=10, freq='5min'),
            'open': np.random.random(10) * 100,
            'high': np.random.random(10) * 100,
            'low': np.random.random(10) * 100,
            'close': np.random.random(10) * 100,
            'volume': np.random.random(10) * 1000
        })
        
        # Save initial data
        self.collector.save_to_csv(
            data=initial_data,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        # Mock new data
        mock_instance = MagicMock()
        mock_exchange.return_value = mock_instance
        
        new_data = []
        base_timestamp = 1609460100000  # After initial data
        for i in range(5):
            timestamp = base_timestamp + (i * 300000)
            new_data.append([
                timestamp,
                30100 + i * 10,
                30200 + i * 10,
                30000 + i * 10,
                30150 + i * 10,
                1200 + i * 10
            ])
        
        mock_instance.fetch_ohlcv = AsyncMock(return_value=new_data)
        
        # Initialize exchange
        await self.collector._initialize_exchange()
        
        # Update data
        updated = await self.collector.update_historical_data(
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertTrue(updated)
        
        # Verify updated data
        loaded_data = self.collector.load_from_csv(
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertGreater(len(loaded_data), len(initial_data))


class TestRealtimeDataCollector(unittest.TestCase):
    """Test cases for Realtime Data Collector"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'exchange': 'binance',
            'symbols': ['BTC/USDT', 'ETH/USDT'],
            'channels': ['ticker', 'trades', 'orderbook'],
            'orderbook_depth': 20,
            'reconnect_interval': 5,
            'ping_interval': 30
        }
        self.message_bus = MessageBus()
        self.collector = RealtimeDataCollector(self.config, self.message_bus)
    
    @patch('websocket.WebSocketApp')
    async def test_websocket_connection(self, mock_ws_class):
        """Test WebSocket connection establishment"""
        # Mock WebSocket
        mock_ws = MagicMock()
        mock_ws_class.return_value = mock_ws
        
        # Connect
        await self.collector.connect()
        
        # Verify WebSocket creation
        mock_ws_class.assert_called_once()
        self.assertEqual(self.collector.ws, mock_ws)
    
    async def test_process_ticker_message(self):
        """Test processing ticker messages"""
        # Create mock ticker message
        ticker_msg = {
            'e': '24hrTicker',
            's': 'BTCUSDT',
            'c': '50000.00',
            'b': '49999.00',
            'a': '50001.00',
            'v': '1000.00'
        }
        
        # Process message
        await self.collector._process_ticker_message(ticker_msg)
        
        # Verify tick creation
        self.assertIn('BTC/USDT', self.collector.latest_ticks)
        tick = self.collector.latest_ticks['BTC/USDT']
        self.assertEqual(tick.last, 50000.00)
        self.assertEqual(tick.bid, 49999.00)
        self.assertEqual(tick.ask, 50001.00)
    
    async def test_process_trade_message(self):
        """Test processing trade messages"""
        # Subscribe to trade events
        trade_events = []
        
        async def on_trade(event):
            trade_events.append(event)
        
        await self.message_bus.subscribe(EventType.TRADE, on_trade)
        
        # Create mock trade message
        trade_msg = {
            'e': 'trade',
            's': 'BTCUSDT',
            'p': '50000.00',
            'q': '0.1',
            'm': True,  # Is buyer maker
            't': 12345
        }
        
        # Process message
        await self.collector._process_trade_message(trade_msg)
        
        # Wait for event processing
        await asyncio.sleep(0.1)
        
        # Verify trade event
        self.assertEqual(len(trade_events), 1)
        event = trade_events[0]
        self.assertEqual(event.type, EventType.TRADE)
        self.assertEqual(event.data['symbol'], 'BTC/USDT')
        self.assertEqual(event.data['price'], 50000.00)
    
    async def test_process_orderbook_message(self):
        """Test processing order book messages"""
        # Create mock orderbook message
        orderbook_msg = {
            'e': 'depthUpdate',
            's': 'BTCUSDT',
            'b': [
                ['49999.00', '1.0'],
                ['49998.00', '2.0'],
                ['49997.00', '1.5']
            ],
            'a': [
                ['50001.00', '0.5'],
                ['50002.00', '1.0'],
                ['50003.00', '2.0']
            ]
        }
        
        # Process message
        await self.collector._process_orderbook_message(orderbook_msg)
        
        # Verify orderbook creation
        self.assertIn('BTC/USDT', self.collector.orderbooks)
        orderbook = self.collector.orderbooks['BTC/USDT']
        self.assertEqual(orderbook.best_bid, 49999.00)
        self.assertEqual(orderbook.best_ask, 50001.00)
        self.assertEqual(len(orderbook.bids), 3)
    
    async def test_candle_aggregation(self):
        """Test candle aggregation from trades"""
        symbol = 'BTC/USDT'
        
        # Simulate trades over time
        base_time = datetime.now()
        trades = [
            Trade(base_time, symbol, 50000, 0.1, 'buy', '1'),
            Trade(base_time + timedelta(seconds=10), symbol, 50010, 0.2, 'sell', '2'),
            Trade(base_time + timedelta(seconds=20), symbol, 50005, 0.15, 'buy', '3'),
            Trade(base_time + timedelta(seconds=30), symbol, 50015, 0.1, 'sell', '4'),
            Trade(base_time + timedelta(minutes=5), symbol, 50020, 0.2, 'buy', '5')
        ]
        
        # Process trades
        for trade in trades:
            self.collector._aggregate_trades_to_candles(trade)
        
        # Force candle completion
        self.collector._complete_candle(symbol, '1m')
        
        # Verify candle creation
        candles_key = f"{symbol}_1m"
        self.assertIn(candles_key, self.collector.candles)
        self.assertGreater(len(self.collector.candles[candles_key]), 0)
        
        candle = self.collector.candles[candles_key][-1]
        self.assertEqual(candle.open, 50000)
        self.assertEqual(candle.close, 50015)
        self.assertEqual(candle.high, 50015)
        self.assertEqual(candle.low, 50000)
    
    async def test_reconnection_logic(self):
        """Test WebSocket reconnection logic"""
        # Simulate connection loss
        self.collector.connected = False
        
        # Mock reconnect
        with patch.object(self.collector, 'connect', new_callable=AsyncMock) as mock_connect:
            await self.collector._reconnect()
            
            # Verify reconnection attempt
            mock_connect.assert_called_once()
    
    def test_message_parsing(self):
        """Test various message format parsing"""
        # Test Binance format
        binance_msg = '{"e":"24hrTicker","s":"BTCUSDT","c":"50000.00"}'
        parsed = json.loads(binance_msg)
        self.assertEqual(parsed['e'], '24hrTicker')
        
        # Test error handling
        invalid_msg = '{"invalid": json}'
        with self.assertRaises(json.JSONDecodeError):
            json.loads(invalid_msg)
    
    async def test_rate_limiting(self):
        """Test rate limiting for data updates"""
        # Configure rate limit
        self.collector.rate_limit = 10  # 10 updates per second
        self.collector.last_update = {}
        
        symbol = 'BTC/USDT'
        
        # Rapid updates
        update_times = []
        for i in range(20):
            if self.collector._should_update(symbol):
                update_times.append(datetime.now())
                self.collector.last_update[symbol] = datetime.now()
            await asyncio.sleep(0.05)  # 50ms between attempts
        
        # Verify rate limiting
        self.assertLessEqual(len(update_times), 11)  # Allow 1 extra for timing
    
    def test_symbol_normalization(self):
        """Test symbol normalization across exchanges"""
        # Binance format
        self.assertEqual(
            self.collector._normalize_symbol('BTCUSDT'),
            'BTC/USDT'
        )
        
        # Already normalized
        self.assertEqual(
            self.collector._normalize_symbol('BTC/USDT'),
            'BTC/USDT'
        )
        
        # Lowercase
        self.assertEqual(
            self.collector._normalize_symbol('btcusdt'),
            'BTC/USDT'
        )


class TestDataQuality(unittest.TestCase):
    """Test cases for data quality and validation"""
    
    def test_candle_validation(self):
        """Test candle data validation"""
        # Valid candle
        valid_candle = Candle(
            timestamp=datetime.now(),
            open=100,
            high=105,
            low=99,
            close=103,
            volume=1000,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertTrue(self._validate_candle(valid_candle))
        
        # Invalid candle (high < low)
        invalid_candle = Candle(
            timestamp=datetime.now(),
            open=100,
            high=99,
            low=105,
            close=103,
            volume=1000,
            symbol='BTC/USDT',
            timeframe='5m'
        )
        
        self.assertFalse(self._validate_candle(invalid_candle))
    
    def _validate_candle(self, candle: Candle) -> bool:
        """Validate candle data"""
        # High should be highest
        if candle.high < max(candle.open, candle.close, candle.low):
            return False
        
        # Low should be lowest
        if candle.low > min(candle.open, candle.close, candle.high):
            return False
        
        # Volume should be positive
        if candle.volume < 0:
            return False
        
        return True
    
    def test_tick_validation(self):
        """Test tick data validation"""
        # Valid tick
        valid_tick = Tick(
            timestamp=datetime.now(),
            bid=100,
            ask=100.1,
            last=100.05,
            symbol='BTC/USDT'
        )
        
        self.assertTrue(self._validate_tick(valid_tick))
        
        # Invalid tick (bid > ask)
        invalid_tick = Tick(
            timestamp=datetime.now(),
            bid=100.1,
            ask=100,
            last=100.05,
            symbol='BTC/USDT'
        )
        
        self.assertFalse(self._validate_tick(invalid_tick))
    
    def _validate_tick(self, tick: Tick) -> bool:
        """Validate tick data"""
        # Bid should be less than ask
        if tick.bid >= tick.ask:
            return False
        
        # Last price should be between bid and ask (usually)
        # Allow some tolerance for fast markets
        tolerance = (tick.ask - tick.bid) * 0.1
        if tick.last < tick.bid - tolerance or tick.last > tick.ask + tolerance:
            return False
        
        return True
    
    def test_data_gaps_detection(self):
        """Test detection of gaps in data"""
        # Create data with gaps
        timestamps = [
            datetime(2021, 1, 1, 12, 0),
            datetime(2021, 1, 1, 12, 5),
            datetime(2021, 1, 1, 12, 10),
            datetime(2021, 1, 1, 12, 20),  # Gap here
            datetime(2021, 1, 1, 12, 25)
        ]
        
        data = pd.DataFrame({
            'timestamp': timestamps,
            'close': [100, 101, 102, 103, 104]
        })
        data.set_index('timestamp', inplace=True)
        
        # Detect gaps
        gaps = self._detect_gaps(data, expected_freq='5min')
        
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]['start'], datetime(2021, 1, 1, 12, 10))
        self.assertEqual(gaps[0]['end'], datetime(2021, 1, 1, 12, 20))
    
    def _detect_gaps(self, data: pd.DataFrame, expected_freq: str) -> list:
        """Detect gaps in time series data"""
        gaps = []
        
        # Convert frequency string to timedelta
        freq_map = {
            '1min': timedelta(minutes=1),
            '5min': timedelta(minutes=5),
            '1h': timedelta(hours=1)
        }
        
        expected_delta = freq_map.get(expected_freq, timedelta(minutes=5))
        
        # Check for gaps
        for i in range(1, len(data)):
            time_diff = data.index[i] - data.index[i-1]
            if time_diff > expected_delta * 1.5:  # Allow 50% tolerance
                gaps.append({
                    'start': data.index[i-1],
                    'end': data.index[i],
                    'duration': time_diff
                })
        
        return gaps


if __name__ == '__main__':
    unittest.main()
