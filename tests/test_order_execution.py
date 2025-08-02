"""
Unit tests for order execution modules
"""

import unittest
import asyncio
from decimal import Decimal
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock, MagicMock
import pandas as pd
import numpy as np

from order_execution.order_executor import OrderExecutor, Order, OrderStatus, OrderType
from order_execution.validation import OrderValidator
from strategies.base_strategy import Signal, Position
from core.event_types import Event, EventType
from core.message_bus import MessageBus
from risk_management.risk_manager import RiskManager


class TestOrderStructures(unittest.TestCase):
    """Test cases for order-related data structures"""
    
    def test_order_creation(self):
        """Test Order object creation"""
        order = Order(
            order_id='TEST123',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1'),
            price=None,
            status=OrderStatus.PENDING
        )
        
        self.assertEqual(order.order_id, 'TEST123')
        self.assertEqual(order.symbol, 'BTC/USDT')
        self.assertEqual(order.side, 'buy')
        self.assertEqual(order.order_type, OrderType.MARKET)
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertIsNone(order.price)
    
    def test_limit_order_creation(self):
        """Test limit order creation"""
        order = Order(
            order_id='TEST124',
            symbol='ETH/USDT',
            side='sell',
            order_type=OrderType.LIMIT,
            quantity=Decimal('1.0'),
            price=Decimal('3000'),
            status=OrderStatus.PENDING
        )
        
        self.assertEqual(order.order_type, OrderType.LIMIT)
        self.assertEqual(order.price, Decimal('3000'))
        self.assertIsNotNone(order.created_at)
    
    def test_order_status_transitions(self):
        """Test order status transitions"""
        order = Order(
            order_id='TEST125',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1'),
            status=OrderStatus.PENDING
        )
        
        # Valid transitions
        order.status = OrderStatus.SUBMITTED
        self.assertEqual(order.status, OrderStatus.SUBMITTED)
        
        order.status = OrderStatus.FILLED
        self.assertEqual(order.status, OrderStatus.FILLED)
        
        # Test filled order properties
        order.filled_quantity = Decimal('0.1')
        order.average_price = Decimal('50000')
        order.filled_at = datetime.now()
        
        self.assertEqual(order.filled_quantity, order.quantity)
        self.assertTrue(order.is_filled())


class TestOrderValidator(unittest.TestCase):
    """Test cases for order validation"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'min_order_size': {'BTC/USDT': 0.001, 'ETH/USDT': 0.01},
            'max_order_size': {'BTC/USDT': 10.0, 'ETH/USDT': 100.0},
            'tick_size': {'BTC/USDT': 0.01, 'ETH/USDT': 0.01},
            'min_notional': {'BTC/USDT': 10.0, 'ETH/USDT': 10.0},
            'max_price_deviation': 0.05  # 5%
        }
        self.validator = OrderValidator(self.config)
    
    def test_validate_order_size(self):
        """Test order size validation"""
        # Valid size
        order = Order(
            order_id='TEST200',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1')
        )
        
        is_valid, error = self.validator.validate_order_size(order)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        
        # Too small
        order.quantity = Decimal('0.0001')
        is_valid, error = self.validator.validate_order_size(order)
        self.assertFalse(is_valid)
        self.assertIn('minimum', error)
        
        # Too large
        order.quantity = Decimal('20.0')
        is_valid, error = self.validator.validate_order_size(order)
        self.assertFalse(is_valid)
        self.assertIn('maximum', error)
    
    def test_validate_price_tick(self):
        """Test price tick size validation"""
        # Valid tick size
        order = Order(
            order_id='TEST201',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('50000.00')
        )
        
        is_valid, error = self.validator.validate_price_tick(order)
        self.assertTrue(is_valid)
        
        # Invalid tick size
        order.price = Decimal('50000.005')  # 0.005 not divisible by 0.01
        is_valid, error = self.validator.validate_price_tick(order)
        self.assertFalse(is_valid)
        self.assertIn('tick size', error)
    
    def test_validate_notional_value(self):
        """Test minimum notional value validation"""
        # Valid notional
        order = Order(
            order_id='TEST202',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.001'),
            price=Decimal('50000')
        )
        
        notional = order.quantity * order.price  # 50 USDT
        is_valid, error = self.validator.validate_notional_value(order)
        self.assertTrue(is_valid)
        
        # Too small notional
        order.quantity = Decimal('0.0001')
        order.price = Decimal('50000')
        notional = order.quantity * order.price  # 5 USDT
        is_valid, error = self.validator.validate_notional_value(order)
        self.assertFalse(is_valid)
        self.assertIn('notional', error)
    
    def test_validate_price_deviation(self):
        """Test price deviation validation"""
        current_price = Decimal('50000')
        
        # Acceptable deviation
        order = Order(
            order_id='TEST203',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('51000')  # 2% above
        )
        
        is_valid, error = self.validator.validate_price_deviation(order, current_price)
        self.assertTrue(is_valid)
        
        # Excessive deviation
        order.price = Decimal('55000')  # 10% above
        is_valid, error = self.validator.validate_price_deviation(order, current_price)
        self.assertFalse(is_valid)
        self.assertIn('deviation', error)
    
    def test_complete_order_validation(self):
        """Test complete order validation flow"""
        order = Order(
            order_id='TEST204',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('50000.00')
        )
        
        current_price = Decimal('50000')
        
        is_valid, errors = self.validator.validate_order(order, current_price)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)


class TestOrderExecutor(unittest.TestCase):
    """Test cases for order execution"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'exchange': 'binance',
            'use_testnet': True,
            'order_timeout': 30,
            'max_retries': 3,
            'enable_margin': False,
            'default_order_type': 'market',
            'slippage_tolerance': 0.001
        }
        self.message_bus = MessageBus()
        self.risk_manager = Mock()
        self.executor = OrderExecutor(self.config, self.message_bus, self.risk_manager)
    
    @patch('ccxt.binance')
    async def test_execute_market_order(self, mock_exchange_class):
        """Test market order execution"""
        # Mock exchange
        mock_exchange = MagicMock()
        mock_exchange_class.return_value = mock_exchange
        
        # Mock order response
        mock_order_response = {
            'id': 'EXCHANGE123',
            'symbol': 'BTC/USDT',
            'side': 'buy',
            'type': 'market',
            'amount': 0.1,
            'price': None,
            'status': 'closed',
            'filled': 0.1,
            'average': 50000,
            'timestamp': datetime.now().timestamp() * 1000
        }
        
        mock_exchange.create_order = AsyncMock(return_value=mock_order_response)
        
        # Initialize exchange
        await self.executor._initialize_exchange()
        
        # Create order
        order = Order(
            order_id='TEST300',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1')
        )
        
        # Execute order
        result = await self.executor.execute_order(order)
        
        self.assertTrue(result)
        self.assertEqual(order.status, OrderStatus.FILLED)
        self.assertEqual(order.exchange_order_id, 'EXCHANGE123')
        self.assertEqual(order.average_price, Decimal('50000'))
    
    @patch('ccxt.binance')
    async def test_execute_limit_order(self, mock_exchange_class):
        """Test limit order execution"""
        # Mock exchange
        mock_exchange = MagicMock()
        mock_exchange_class.return_value = mock_exchange
        
        # Mock order response
        mock_order_response = {
            'id': 'EXCHANGE124',
            'symbol': 'BTC/USDT',
            'side': 'sell',
            'type': 'limit',
            'amount': 0.1,
            'price': 51000,
            'status': 'open',
            'filled': 0,
            'average': None,
            'timestamp': datetime.now().timestamp() * 1000
        }
        
        mock_exchange.create_order = AsyncMock(return_value=mock_order_response)
        
        # Initialize exchange
        await self.executor._initialize_exchange()
        
        # Create order
        order = Order(
            order_id='TEST301',
            symbol='BTC/USDT',
            side='sell',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('51000')
        )
        
        # Execute order
        result = await self.executor.execute_order(order)
        
        self.assertTrue(result)
        self.assertEqual(order.status, OrderStatus.OPEN)
        self.assertEqual(order.exchange_order_id, 'EXCHANGE124')
    
    @patch('ccxt.binance')
    async def test_cancel_order(self, mock_exchange_class):
        """Test order cancellation"""
        # Mock exchange
        mock_exchange = MagicMock()
        mock_exchange_class.return_value = mock_exchange
        
        # Mock cancel response
        mock_cancel_response = {
            'id': 'EXCHANGE125',
            'status': 'canceled',
            'info': {'status': 'CANCELED'}
        }
        
        mock_exchange.cancel_order = AsyncMock(return_value=mock_cancel_response)
        
        # Initialize exchange
        await self.executor._initialize_exchange()
        
        # Create order
        order = Order(
            order_id='TEST302',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('49000'),
            status=OrderStatus.OPEN,
            exchange_order_id='EXCHANGE125'
        )
        
        # Cancel order
        result = await self.executor.cancel_order(order)
        
        self.assertTrue(result)
        self.assertEqual(order.status, OrderStatus.CANCELLED)
    
    @patch('ccxt.binance')
    async def test_order_status_update(self, mock_exchange_class):
        """Test order status update"""
        # Mock exchange
        mock_exchange = MagicMock()
        mock_exchange_class.return_value = mock_exchange
        
        # Mock status response
        mock_status_response = {
            'id': 'EXCHANGE126',
            'symbol': 'BTC/USDT',
            'status': 'closed',
            'filled': 0.1,
            'average': 50000,
            'fee': {'cost': 0.001, 'currency': 'BTC'}
        }
        
        mock_exchange.fetch_order = AsyncMock(return_value=mock_status_response)
        
        # Initialize exchange
        await self.executor._initialize_exchange()
        
        # Create order
        order = Order(
            order_id='TEST303',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1'),
            status=OrderStatus.OPEN,
            exchange_order_id='EXCHANGE126'
        )
        
        # Update status
        await self.executor.update_order_status(order)
        
        self.assertEqual(order.status, OrderStatus.FILLED)
        self.assertEqual(order.filled_quantity, Decimal('0.1'))
        self.assertEqual(order.average_price, Decimal('50000'))
        self.assertEqual(order.commission, Decimal('0.001'))
    
    async def test_order_timeout_handling(self):
        """Test order timeout handling"""
        # Create order with timestamp in the past
        order = Order(
            order_id='TEST304',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('45000'),
            status=OrderStatus.OPEN
        )
        order.created_at = datetime.now() - timedelta(minutes=35)  # Past timeout
        
        # Check if order is timed out
        is_timeout = self.executor._is_order_timeout(order)
        self.assertTrue(is_timeout)
        
        # Handle timeout
        with patch.object(self.executor, 'cancel_order', new_callable=AsyncMock) as mock_cancel:
            await self.executor._handle_timeout_orders()
            # Would be called if order was in active orders
    
    async def test_position_creation_from_order(self):
        """Test position creation from filled order"""
        # Create filled order
        order = Order(
            order_id='TEST305',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1'),
            status=OrderStatus.FILLED,
            average_price=Decimal('50000'),
            filled_quantity=Decimal('0.1')
        )
        
        # Create position from order
        position = self.executor._create_position_from_order(order)
        
        self.assertEqual(position.symbol, 'BTC/USDT')
        self.assertEqual(position.direction, 'long')
        self.assertEqual(position.entry_price, Decimal('50000'))
        self.assertEqual(position.quantity, Decimal('0.1'))
    
    @patch('ccxt.binance')
    async def test_stop_loss_order_execution(self, mock_exchange_class):
        """Test stop loss order execution"""
        # Mock exchange
        mock_exchange = MagicMock()
        mock_exchange_class.return_value = mock_exchange
        
        # Mock stop order response
        mock_stop_response = {
            'id': 'EXCHANGE127',
            'symbol': 'BTC/USDT',
            'side': 'sell',
            'type': 'stop_loss',
            'amount': 0.1,
            'stopPrice': 48000,
            'status': 'open',
            'info': {'stopPrice': '48000'}
        }
        
        mock_exchange.create_order = AsyncMock(return_value=mock_stop_response)
        
        # Initialize exchange
        await self.executor._initialize_exchange()
        
        # Create stop loss order
        order = Order(
            order_id='TEST306',
            symbol='BTC/USDT',
            side='sell',
            order_type=OrderType.STOP_LOSS,
            quantity=Decimal('0.1'),
            stop_price=Decimal('48000')
        )
        
        # Execute order
        result = await self.executor.execute_order(order)
        
        self.assertTrue(result)
        self.assertEqual(order.exchange_order_id, 'EXCHANGE127')
    
    async def test_batch_order_execution(self):
        """Test batch order execution"""
        # Create multiple orders
        orders = [
            Order(
                order_id=f'BATCH{i}',
                symbol='BTC/USDT',
                side='buy' if i % 2 == 0 else 'sell',
                order_type=OrderType.MARKET,
                quantity=Decimal('0.01')
            )
            for i in range(5)
        ]
        
        # Mock execution
        with patch.object(self.executor, 'execute_order', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = True
            
            # Execute batch
            results = await self.executor.execute_batch_orders(orders)
            
            self.assertEqual(len(results), 5)
            self.assertEqual(mock_execute.call_count, 5)
    
    async def test_order_modification(self):
        """Test order modification"""
        # Create original order
        order = Order(
            order_id='TEST307',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('49000'),
            status=OrderStatus.OPEN,
            exchange_order_id='EXCHANGE128'
        )
        
        # New parameters
        new_price = Decimal('49500')
        new_quantity = Decimal('0.15')
        
        # Mock modification
        with patch.object(self.executor, 'cancel_order', new_callable=AsyncMock) as mock_cancel:
            with patch.object(self.executor, 'execute_order', new_callable=AsyncMock) as mock_execute:
                mock_cancel.return_value = True
                mock_execute.return_value = True
                
                # Modify order
                result = await self.executor.modify_order(
                    order,
                    new_price=new_price,
                    new_quantity=new_quantity
                )
                
                self.assertTrue(result)
                mock_cancel.assert_called_once()
                mock_execute.assert_called_once()


class TestOrderExecutionIntegration(unittest.TestCase):
    """Integration tests for order execution flow"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'exchange': 'binance',
            'use_testnet': True,
            'max_position_size': 0.1,
            'max_open_positions': 5,
            'daily_loss_limit': 0.05
        }
        self.message_bus = MessageBus()
        self.risk_manager = RiskManager(self.config, self.message_bus)
        self.executor = OrderExecutor(self.config, self.message_bus, self.risk_manager)
    
    async def test_signal_to_order_flow(self):
        """Test complete flow from signal to order"""
        # Create signal
        signal = Signal(
            symbol='BTC/USDT',
            timeframe='5m',
            direction='long',
            entry_price=Decimal('50000'),
            stop_loss=Decimal('49000'),
            take_profit=Decimal('52000'),
            confidence=0.8,
            strategy_name='TestStrategy'
        )
        
        # Subscribe to order events
        order_events = []
        
        async def on_order_event(event):
            order_events.append(event)
        
        await self.message_bus.subscribe(EventType.ORDER_FILLED, on_order_event)
        
        # Create order from signal
        order = self.executor.create_order_from_signal(signal, Decimal('0.1'))
        
        self.assertEqual(order.symbol, signal.symbol)
        self.assertEqual(order.side, 'buy')
        self.assertEqual(order.quantity, Decimal('0.1'))
    
    async def test_risk_check_before_execution(self):
        """Test risk management checks before order execution"""
        # Create order that exceeds position size
        order = Order(
            order_id='RISK001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('1.0'),  # Large size
            price=Decimal('50000')
        )
        
        # Mock current balance
        self.risk_manager.current_balance = Decimal('10000')
        
        # Check risk
        is_approved = await self.risk_manager.check_order_risk(order)
        
        # Should be rejected due to position size
        self.assertFalse(is_approved)
    
    async def test_position_tracking_after_fill(self):
        """Test position tracking after order fill"""
        # Create and "fill" order
        order = Order(
            order_id='TRACK001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1'),
            status=OrderStatus.FILLED,
            average_price=Decimal('50000'),
            filled_quantity=Decimal('0.1')
        )
        
        # Track position
        position = self.executor._create_position_from_order(order)
        self.executor.open_positions[order.symbol] = position
        
        # Verify position tracking
        self.assertIn('BTC/USDT', self.executor.open_positions)
        tracked_position = self.executor.open_positions['BTC/USDT']
        self.assertEqual(tracked_position.quantity, Decimal('0.1'))
    
    async def test_order_event_publishing(self):
        """Test order event publishing to message bus"""
        # Subscribe to events
        events_received = []
        
        async def event_handler(event):
            events_received.append(event)
        
        await self.message_bus.subscribe(EventType.ORDER_SUBMITTED, event_handler)
        await self.message_bus.subscribe(EventType.ORDER_FILLED, event_handler)
        
        # Create order
        order = Order(
            order_id='EVENT001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.1')
        )
        
        # Publish submitted event
        await self.executor._publish_order_event(order, EventType.ORDER_SUBMITTED)
        
        # Update to filled
        order.status = OrderStatus.FILLED
        order.average_price = Decimal('50000')
        
        # Publish filled event
        await self.executor._publish_order_event(order, EventType.ORDER_FILLED)
        
        # Wait for events
        await asyncio.sleep(0.1)
        
        # Verify events
        self.assertEqual(len(events_received), 2)
        self.assertEqual(events_received[0].type, EventType.ORDER_SUBMITTED)
        self.assertEqual(events_received[1].type, EventType.ORDER_FILLED)
    
    async def test_emergency_close_all_positions(self):
        """Test emergency close all positions functionality"""
        # Create mock positions
        positions = {
            'BTC/USDT': Position(
                symbol='BTC/USDT',
                direction='long',
                entry_price=Decimal('50000'),
                quantity=Decimal('0.1'),
                entry_time=datetime.now()
            ),
            'ETH/USDT': Position(
                symbol='ETH/USDT',
                direction='short',
                entry_price=Decimal('3000'),
                quantity=Decimal('1.0'),
                entry_time=datetime.now()
            )
        }
        
        self.executor.open_positions = positions
        
        # Mock order execution
        with patch.object(self.executor, 'execute_order', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = True
            
            # Close all positions
            await self.executor.close_all_positions('emergency_stop')
            
            # Verify close orders were created
            self.assertEqual(mock_execute.call_count, 2)
            
            # Check order parameters
            calls = mock_execute.call_args_list
            
            # First call (BTC close)
            btc_order = calls[0][0][0]
            self.assertEqual(btc_order.symbol, 'BTC/USDT')
            self.assertEqual(btc_order.side, 'sell')  # Opposite of long
            self.assertEqual(btc_order.quantity, Decimal('0.1'))
            
            # Second call (ETH close)
            eth_order = calls[1][0][0]
            self.assertEqual(eth_order.symbol, 'ETH/USDT')
            self.assertEqual(eth_order.side, 'buy')  # Opposite of short
            self.assertEqual(eth_order.quantity, Decimal('1.0'))


class TestOrderValidationEdgeCases(unittest.TestCase):
    """Test edge cases in order validation"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'min_order_size': {'BTC/USDT': 0.001},
            'tick_size': {'BTC/USDT': 0.01},
            'min_notional': {'BTC/USDT': 10.0}
        }
        self.validator = OrderValidator(self.config)
    
    def test_decimal_precision_handling(self):
        """Test decimal precision in calculations"""
        # Test with high precision decimals
        order = Order(
            order_id='PREC001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.123456789'),
            price=Decimal('50000.123456789')
        )
        
        # Round to valid precision
        rounded_quantity = self.validator._round_quantity(order.quantity, 'BTC/USDT')
        rounded_price = self.validator._round_price(order.price, 'BTC/USDT')
        
        self.assertEqual(rounded_quantity, Decimal('0.123'))  # Assuming 3 decimal places
        self.assertEqual(rounded_price, Decimal('50000.12'))  # Tick size 0.01
    
    def test_edge_case_order_sizes(self):
        """Test edge case order sizes"""
        # Exactly minimum size
        order = Order(
            order_id='EDGE001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0.001')
        )
        
        is_valid, error = self.validator.validate_order_size(order)
        self.assertTrue(is_valid)
        
        # Just below minimum
        order.quantity = Decimal('0.0009999')
        is_valid, error = self.validator.validate_order_size(order)
        self.assertFalse(is_valid)
    
    def test_zero_and_negative_values(self):
        """Test handling of zero and negative values"""
        # Zero quantity
        order = Order(
            order_id='ZERO001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.MARKET,
            quantity=Decimal('0')
        )
        
        is_valid, error = self.validator.validate_order_size(order)
        self.assertFalse(is_valid)
        self.assertIn('positive', error.lower())
        
        # Negative price (should never happen but test anyway)
        order = Order(
            order_id='NEG001',
            symbol='BTC/USDT',
            side='buy',
            order_type=OrderType.LIMIT,
            quantity=Decimal('0.1'),
            price=Decimal('-50000')
        )
        
        is_valid, error = self.validator.validate_order(order, Decimal('50000'))
        self.assertFalse(is_valid)


if __name__ == '__main__':
    unittest.main()
