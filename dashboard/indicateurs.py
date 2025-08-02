"""
Indicateurs Widget - Technical indicators configuration and display
"""

import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State
import plotly.graph_objs as go
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime

from dashboard.widgets import BaseWidget
from strategies.technical_indicators import TechnicalIndicators


class IndicateursWidget(BaseWidget):
    """
    Widget for configuring and displaying technical indicators
    """
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.indicators = TechnicalIndicators()
        
        # Available indicators configuration
        self.available_indicators = {
            'trend': {
                'sma': {'name': 'Simple Moving Average', 'params': {'period': 20}},
                'ema': {'name': 'Exponential Moving Average', 'params': {'period': 20}},
                'wma': {'name': 'Weighted Moving Average', 'params': {'period': 20}},
                'tema': {'name': 'Triple EMA', 'params': {'period': 20}},
                'kama': {'name': 'Kaufman Adaptive MA', 'params': {'period': 10}}
            },
            'momentum': {
                'rsi': {'name': 'RSI', 'params': {'period': 14}},
                'stoch': {'name': 'Stochastic', 'params': {'k_period': 14, 'd_period': 3}},
                'cci': {'name': 'CCI', 'params': {'period': 20}},
                'williams_r': {'name': 'Williams %R', 'params': {'period': 14}},
                'mfi': {'name': 'Money Flow Index', 'params': {'period': 14}}
            },
            'volatility': {
                'bb': {'name': 'Bollinger Bands', 'params': {'period': 20, 'std_dev': 2}},
                'atr': {'name': 'Average True Range', 'params': {'period': 14}},
                'keltner': {'name': 'Keltner Channels', 'params': {'period': 20, 'atr_mult': 2}},
                'donchian': {'name': 'Donchian Channels', 'params': {'period': 20}},
                'chandelier': {'name': 'Chandelier Exit', 'params': {'period': 22, 'mult': 3}}
            },
            'volume': {
                'obv': {'name': 'On Balance Volume', 'params': {}},
                'cmf': {'name': 'Chaikin Money Flow', 'params': {'period': 20}},
                'vwap': {'name': 'VWAP', 'params': {}},
                'mfi': {'name': 'Money Flow Index', 'params': {'period': 14}},
                'ad': {'name': 'Accumulation/Distribution', 'params': {}}
            },
            'trend_strength': {
                'adx': {'name': 'ADX', 'params': {'period': 14}},
                'aroon': {'name': 'Aroon', 'params': {'period': 25}},
                'psar': {'name': 'Parabolic SAR', 'params': {'af': 0.02, 'max_af': 0.2}},
                'supertrend': {'name': 'Supertrend', 'params': {'period': 10, 'mult': 3}},
                'ichimoku': {'name': 'Ichimoku Cloud', 'params': {'conv': 9, 'base': 26, 'span': 52}}
            }
        }
        
        # Active indicators
        self.active_indicators = config.get('default_indicators', ['rsi', 'bb', 'macd'])
    
    def create_layout(self) -> html.Div:
        """Create the indicators widget layout"""
        return html.Div([
            # Indicator categories tabs
            dbc.Tabs([
                dbc.Tab(label="Trend", tab_id="trend"),
                dbc.Tab(label="Momentum", tab_id="momentum"),
                dbc.Tab(label="Volatility", tab_id="volatility"),
                dbc.Tab(label="Volume", tab_id="volume"),
                dbc.Tab(label="Trend Strength", tab_id="trend_strength")
            ], id="indicator-tabs", active_tab="momentum"),
            
            # Indicator selection and configuration
            html.Div(id="indicator-config-container", className="mt-3"),
            
            # Current values display
            html.Hr(),
            html.H5("Current Indicator Values"),
            html.Div(id="indicator-values-container")
        ])
    
    def create_indicators_display(self, df: pd.DataFrame) -> html.Div:
        """Create a display of current indicator values"""
        if df.empty:
            return self.create_empty_state("No data available")
        
        # Calculate indicators
        indicator_values = self._calculate_current_indicators(df)
        
        # Create cards for each indicator
        cards = []
        
        for indicator, value in indicator_values.items():
            # Determine color based on indicator type and value
            color = self._get_indicator_color(indicator, value)
            
            # Format value
            if isinstance(value, dict):
                # Multi-value indicator (like Bollinger Bands)
                content = []
                for k, v in value.items():
                    content.append(html.Div([
                        html.Small(k.replace('_', ' ').title() + ": "),
                        html.Strong(f"{v:.2f}")
                    ]))
                card_content = html.Div(content)
            else:
                card_content = html.H4(f"{value:.2f}", className="mb-0")
            
            card = dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.P(indicator.upper(), className="text-muted small mb-1"),
                        card_content,
                        self._get_indicator_signal(indicator, value)
                    ], className="text-center p-3")
                ], color=color, outline=True)
            ], width=6, lg=3, className="mb-3")
            
            cards.append(card)
        
        return dbc.Row(cards)
    
    def _calculate_current_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate current values for all active indicators"""
        values = {}
        
        # RSI
        if 'rsi' in self.active_indicators and len(df) >= 14:
            rsi = self.indicators.calculate_rsi(df, period=14)
            if not rsi.empty:
                values['rsi'] = rsi.iloc[-1]
        
        # MACD
        if 'macd' in self.active_indicators and len(df) >= 26:
            macd_data = self.indicators.calculate_macd(df)
            if not macd_data['macd'].empty:
                values['macd'] = {
                    'macd': macd_data['macd'].iloc[-1],
                    'signal': macd_data['signal'].iloc[-1],
                    'histogram': macd_data['histogram'].iloc[-1]
                }
        
        # Bollinger Bands
        if 'bb' in self.active_indicators and len(df) >= 20:
            bb_data = self.indicators.calculate_bollinger_bands(df, period=20)
            if not bb_data['upper'].empty:
                current_price = df['close'].iloc[-1]
                values['bb'] = {
                    'upper': bb_data['upper'].iloc[-1],
                    'middle': bb_data['middle'].iloc[-1],
                    'lower': bb_data['lower'].iloc[-1],
                    'position': (current_price - bb_data['lower'].iloc[-1]) / 
                               (bb_data['upper'].iloc[-1] - bb_data['lower'].iloc[-1])
                }
        
        # ATR
        if 'atr' in self.active_indicators and len(df) >= 14:
            atr = self.indicators.calculate_atr(df, period=14)
            if not atr.empty:
                values['atr'] = atr.iloc[-1]
                # Calculate ATR percentage
                values['atr_pct'] = (atr.iloc[-1] / df['close'].iloc[-1]) * 100
        
        # ADX
        if 'adx' in self.active_indicators and len(df) >= 14:
            adx = self.indicators.calculate_adx(df, period=14)
            if not adx.empty:
                values['adx'] = adx.iloc[-1]
        
        # Stochastic
        if 'stoch' in self.active_indicators and len(df) >= 14:
            stoch_k, stoch_d = self._calculate_stochastic(df)
            if stoch_k is not None:
                values['stoch'] = {
                    'k': stoch_k,
                    'd': stoch_d
                }
        
        # OBV
        if 'obv' in self.active_indicators:
            obv = self._calculate_obv(df)
            if not obv.empty:
                values['obv'] = obv.iloc[-1]
                # Calculate OBV trend
                if len(obv) >= 20:
                    obv_sma = obv.rolling(window=20).mean()
                    values['obv_trend'] = 'up' if obv.iloc[-1] > obv_sma.iloc[-1] else 'down'
        
        return values
    
    def _get_indicator_color(self, indicator: str, value: Any) -> str:
        """Get color coding for indicator based on its value"""
        if indicator == 'rsi':
            if value > 70:
                return "danger"  # Overbought
            elif value < 30:
                return "success"  # Oversold
            else:
                return "secondary"  # Neutral
        
        elif indicator == 'adx':
            if value > 25:
                return "success"  # Strong trend
            else:
                return "warning"  # Weak trend
        
        elif indicator == 'macd':
            if isinstance(value, dict):
                if value['histogram'] > 0:
                    return "success"  # Bullish
                else:
                    return "danger"  # Bearish
        
        elif indicator == 'bb':
            if isinstance(value, dict):
                position = value.get('position', 0.5)
                if position > 0.8:
                    return "danger"  # Near upper band
                elif position < 0.2:
                    return "success"  # Near lower band
                else:
                    return "secondary"
        
        elif indicator == 'stoch':
            if isinstance(value, dict):
                k = value.get('k', 50)
                if k > 80:
                    return "danger"  # Overbought
                elif k < 20:
                    return "success"  # Oversold
                else:
                    return "secondary"
        
        return "primary"  # Default
    
    def _get_indicator_signal(self, indicator: str, value: Any) -> html.Div:
        """Get trading signal interpretation for indicator"""
        signal_text = ""
        signal_icon = ""
        
        if indicator == 'rsi':
            if value > 70:
                signal_text = "Overbought"
                signal_icon = "fa-arrow-down"
            elif value < 30:
                signal_text = "Oversold"
                signal_icon = "fa-arrow-up"
            else:
                signal_text = "Neutral"
                signal_icon = "fa-minus"
        
        elif indicator == 'macd':
            if isinstance(value, dict):
                if value['histogram'] > 0 and value['macd'] > value['signal']:
                    signal_text = "Bullish"
                    signal_icon = "fa-arrow-up"
                else:
                    signal_text = "Bearish"
                    signal_icon = "fa-arrow-down"
        
        elif indicator == 'adx':
            if value > 25:
                signal_text = "Strong Trend"
                signal_icon = "fa-fire"
            else:
                signal_text = "Weak Trend"
                signal_icon = "fa-wind"
        
        elif indicator == 'bb':
            if isinstance(value, dict):
                position = value.get('position', 0.5)
                if position > 0.8:
                    signal_text = "Upper Band"
                    signal_icon = "fa-arrow-down"
                elif position < 0.2:
                    signal_text = "Lower Band"
                    signal_icon = "fa-arrow-up"
                else:
                    signal_text = "Middle Range"
                    signal_icon = "fa-minus"
        
        if signal_text:
            return html.Small([
                html.I(className=f"fas {signal_icon} me-1"),
                signal_text
            ], className="text-muted")
        
        return html.Div()
    
    def _calculate_stochastic(self, df: pd.DataFrame, k_period: int = 14, 
                            d_period: int = 3) -> tuple:
        """Calculate Stochastic oscillator"""
        if len(df) < k_period:
            return None, None
        
        # Calculate %K
        low_min = df['low'].rolling(window=k_period).min()
        high_max = df['high'].rolling(window=k_period).max()
        
        k_percent = 100 * ((df['close'] - low_min) / (high_max - low_min))
        
        # Calculate %D (SMA of %K)
        d_percent = k_percent.rolling(window=d_period).mean()
        
        return k_percent.iloc[-1], d_percent.iloc[-1]
    
    def _calculate_obv(self, df: pd.DataFrame) -> pd.Series:
        """Calculate On Balance Volume"""
        obv = pd.Series(index=df.index, dtype=float)
        obv.iloc[0] = df['volume'].iloc[0]
        
        for i in range(1, len(df)):
            if df['close'].iloc[i] > df['close'].iloc[i-1]:
                obv.iloc[i] = obv.iloc[i-1] + df['volume'].iloc[i]
            elif df['close'].iloc[i] < df['close'].iloc[i-1]:
                obv.iloc[i] = obv.iloc[i-1] - df['volume'].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]
        
        return obv
    
    def create_indicator_config_form(self, category: str) -> html.Div:
        """Create configuration form for indicators in a category"""
        indicators = self.available_indicators.get(category, {})
        
        forms = []
        for key, config in indicators.items():
            # Create parameter inputs
            param_inputs = []
            for param_name, default_value in config['params'].items():
                param_inputs.append(
                    dbc.Col([
                        dbc.Label(param_name.replace('_', ' ').title()),
                        dbc.Input(
                            id=f"{key}-{param_name}",
                            type="number",
                            value=default_value,
                            size="sm"
                        )
                    ], width=6)
                )
            
            # Create indicator card
            card = dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Checkbox(
                                id=f"{key}-enabled",
                                label=config['name'],
                                value=key in self.active_indicators
                            )
                        ], width=12)
                    ]),
                    dbc.Row(param_inputs) if param_inputs else html.Div()
                ])
            ], className="mb-2")
            
            forms.append(card)
        
        return html.Div(forms)
    
    def create_indicator_comparison_table(self, df: pd.DataFrame, 
                                        timeframes: List[str]) -> dbc.Table:
        """Create a table comparing indicator values across timeframes"""
        # This would calculate indicators for multiple timeframes
        # and display them in a comparison table
        pass
    
    def create_indicator_heatmap(self, symbols: List[str], 
                               indicators: List[str]) -> go.Figure:
        """Create a heatmap of indicator values across multiple symbols"""
        # This would create a heatmap showing indicator strength
        # across different symbols for screening
        pass
