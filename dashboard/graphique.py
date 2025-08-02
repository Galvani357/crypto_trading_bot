"""
Graphique Widget - Advanced charting component for market data visualization
"""

import plotly.graph_objs as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import dash_bootstrap_components as dbc
from dash import html, dcc

from dashboard.widgets import ChartWidget
from strategies.technical_indicators import TechnicalIndicators


class GraphiqueWidget(ChartWidget):
    """
    Advanced charting widget with technical analysis overlays
    """
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.indicators = TechnicalIndicators()
        
        # Chart settings
        self.show_volume = config.get('show_volume', True)
        self.show_indicators = config.get('show_indicators', True)
        self.default_indicators = config.get('default_indicators', [
            'sma_20', 'sma_50', 'bb_bands', 'volume_profile'
        ])
        
        # Color scheme
        self.candle_colors = {
            'up': '#00ff88',
            'down': '#ff3860',
            'wick': '#888888',
            'volume_up': '#00ff8850',
            'volume_down': '#ff386050'
        }
    
    def create_layout(self) -> html.Div:
        """Create the graphique widget layout"""
        return html.Div([
            # Controls
            dbc.Row([
                dbc.Col([
                    html.Label("Chart Type:", className="me-2"),
                    dcc.Dropdown(
                        id='chart-type-selector',
                        options=[
                            {'label': 'Candlestick', 'value': 'candlestick'},
                            {'label': 'Line', 'value': 'line'},
                            {'label': 'OHLC', 'value': 'ohlc'},
                            {'label': 'Heikin Ashi', 'value': 'heikin_ashi'}
                        ],
                        value='candlestick',
                        style={'width': '150px'},
                        clearable=False
                    )
                ], width=3),
                
                dbc.Col([
                    html.Label("Indicators:", className="me-2"),
                    dcc.Dropdown(
                        id='indicators-selector',
                        options=[
                            {'label': 'SMA', 'value': 'sma'},
                            {'label': 'EMA', 'value': 'ema'},
                            {'label': 'Bollinger Bands', 'value': 'bb'},
                            {'label': 'RSI', 'value': 'rsi'},
                            {'label': 'MACD', 'value': 'macd'},
                            {'label': 'Volume Profile', 'value': 'volume_profile'}
                        ],
                        value=['sma', 'bb'],
                        multi=True,
                        style={'width': '300px'}
                    )
                ], width=5),
                
                dbc.Col([
                    dbc.ButtonGroup([
                        dbc.Button("1D", id="range-1d", color="secondary", size="sm"),
                        dbc.Button("1W", id="range-1w", color="secondary", size="sm"),
                        dbc.Button("1M", id="range-1m", color="secondary", size="sm"),
                        dbc.Button("3M", id="range-3m", color="secondary", size="sm"),
                        dbc.Button("1Y", id="range-1y", color="secondary", size="sm"),
                        dbc.Button("All", id="range-all", color="secondary", size="sm")
                    ])
                ], width=4, className="text-end")
            ], className="mb-3"),
            
            # Chart container
            html.Div(id='main-chart-container')
        ])
    
    def create_candlestick_chart(self, df: pd.DataFrame, symbol: str, 
                               timeframe: str, indicators: Optional[List[str]] = None) -> go.Figure:
        """Create an advanced candlestick chart with indicators"""
        # Calculate indicators
        df_with_indicators = self._calculate_indicators(df)
        
        # Determine subplot configuration
        rows = 1
        row_heights = [0.7]
        
        if self.show_volume:
            rows += 1
            row_heights.append(0.3)
        
        # Check for additional indicator subplots
        subplot_indicators = []
        if indicators:
            if 'rsi' in indicators:
                subplot_indicators.append('rsi')
                rows += 1
                row_heights.append(0.2)
            if 'macd' in indicators:
                subplot_indicators.append('macd')
                rows += 1
                row_heights.append(0.2)
        
        # Normalize row heights
        total_height = sum(row_heights)
        row_heights = [h/total_height for h in row_heights]
        
        # Create subplots
        subplot_titles = [f"{symbol} - {timeframe}"]
        if self.show_volume:
            subplot_titles.append("Volume")
        subplot_titles.extend([ind.upper() for ind in subplot_indicators])
        
        fig = make_subplots(
            rows=rows, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=row_heights,
            subplot_titles=subplot_titles
        )
        
        # Add candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df_with_indicators.index,
                open=df_with_indicators['open'],
                high=df_with_indicators['high'],
                low=df_with_indicators['low'],
                close=df_with_indicators['close'],
                name='OHLC',
                increasing_line_color=self.candle_colors['up'],
                decreasing_line_color=self.candle_colors['down'],
                increasing_fillcolor=self.candle_colors['up'],
                decreasing_fillcolor=self.candle_colors['down']
            ),
            row=1, col=1
        )
        
        # Add main chart indicators
        current_row = 1
        if indicators:
            # Moving averages
            if 'sma' in indicators:
                for period in [20, 50, 200]:
                    col_name = f'sma_{period}'
                    if col_name in df_with_indicators.columns:
                        fig.add_trace(
                            go.Scatter(
                                x=df_with_indicators.index,
                                y=df_with_indicators[col_name],
                                mode='lines',
                                name=f'SMA {period}',
                                line=dict(width=1)
                            ),
                            row=1, col=1
                        )
            
            # Bollinger Bands
            if 'bb' in indicators and 'bb_upper' in df_with_indicators.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df_with_indicators.index,
                        y=df_with_indicators['bb_upper'],
                        mode='lines',
                        name='BB Upper',
                        line=dict(width=1, dash='dot'),
                        opacity=0.5
                    ),
                    row=1, col=1
                )
                
                fig.add_trace(
                    go.Scatter(
                        x=df_with_indicators.index,
                        y=df_with_indicators['bb_lower'],
                        mode='lines',
                        name='BB Lower',
                        line=dict(width=1, dash='dot'),
                        fill='tonexty',
                        fillcolor='rgba(128, 128, 128, 0.1)',
                        opacity=0.5
                    ),
                    row=1, col=1
                )
        
        # Add volume
        if self.show_volume:
            current_row += 1
            colors = [self.candle_colors['volume_up'] if close >= open_ 
                     else self.candle_colors['volume_down']
                     for close, open_ in zip(df_with_indicators['close'], 
                                           df_with_indicators['open'])]
            
            fig.add_trace(
                go.Bar(
                    x=df_with_indicators.index,
                    y=df_with_indicators['volume'],
                    name='Volume',
                    marker_color=colors
                ),
                row=current_row, col=1
            )
        
        # Add RSI
        if 'rsi' in subplot_indicators and 'rsi' in df_with_indicators.columns:
            current_row += 1
            fig.add_trace(
                go.Scatter(
                    x=df_with_indicators.index,
                    y=df_with_indicators['rsi'],
                    mode='lines',
                    name='RSI',
                    line=dict(color='#ffdd57', width=2)
                ),
                row=current_row, col=1
            )
            
            # Add RSI levels
            fig.add_hline(y=70, line_dash="dash", line_color="red", 
                         opacity=0.5, row=current_row, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", 
                         opacity=0.5, row=current_row, col=1)
        
        # Add MACD
        if 'macd' in subplot_indicators and 'macd' in df_with_indicators.columns:
            current_row += 1
            
            # MACD line
            fig.add_trace(
                go.Scatter(
                    x=df_with_indicators.index,
                    y=df_with_indicators['macd'],
                    mode='lines',
                    name='MACD',
                    line=dict(color='#00d4ff', width=2)
                ),
                row=current_row, col=1
            )
            
            # Signal line
            if 'macd_signal' in df_with_indicators.columns:
                fig.add_trace(
                    go.Scatter(
                        x=df_with_indicators.index,
                        y=df_with_indicators['macd_signal'],
                        mode='lines',
                        name='Signal',
                        line=dict(color='#ff3860', width=2)
                    ),
                    row=current_row, col=1
                )
            
            # Histogram
            if 'macd_histogram' in df_with_indicators.columns:
                colors = ['green' if val >= 0 else 'red' 
                         for val in df_with_indicators['macd_histogram']]
                
                fig.add_trace(
                    go.Bar(
                        x=df_with_indicators.index,
                        y=df_with_indicators['macd_histogram'],
                        name='MACD Histogram',
                        marker_color=colors,
                        opacity=0.5
                    ),
                    row=current_row, col=1
                )
        
        # Update layout
        fig.update_layout(
            title=f"{symbol} - {timeframe}",
            xaxis_rangeslider_visible=False,
            height=600 + (100 * len(subplot_indicators)),
            plot_bgcolor=self.colors['background'],
            paper_bgcolor=self.colors['background'],
            font={'color': self.colors['text']},
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # Update xaxis
        fig.update_xaxes(
            gridcolor=self.colors['grid'],
            showgrid=True,
            zeroline=False
        )
        
        # Update yaxis
        fig.update_yaxes(
            gridcolor=self.colors['grid'],
            showgrid=True,
            zeroline=False
        )
        
        return fig
    
    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators for the chart"""
        df_copy = df.copy()
        
        # Moving averages
        for period in [20, 50, 200]:
            if len(df_copy) >= period:
                df_copy[f'sma_{period}'] = df_copy['close'].rolling(window=period).mean()
                df_copy[f'ema_{period}'] = df_copy['close'].ewm(span=period, adjust=False).mean()
        
        # Bollinger Bands
        if len(df_copy) >= 20:
            df_copy['bb_middle'] = df_copy['close'].rolling(window=20).mean()
            bb_std = df_copy['close'].rolling(window=20).std()
            df_copy['bb_upper'] = df_copy['bb_middle'] + (bb_std * 2)
            df_copy['bb_lower'] = df_copy['bb_middle'] - (bb_std * 2)
        
        # RSI
        if len(df_copy) >= 14:
            df_copy['rsi'] = self.indicators.calculate_rsi(df_copy, period=14)
        
        # MACD
        if len(df_copy) >= 26:
            macd_result = self.indicators.calculate_macd(df_copy)
            df_copy['macd'] = macd_result['macd']
            df_copy['macd_signal'] = macd_result['signal']
            df_copy['macd_histogram'] = macd_result['histogram']
        
        # ATR
        if len(df_copy) >= 14:
            df_copy['atr'] = self.indicators.calculate_atr(df_copy, period=14)
        
        return df_copy
    
    def create_heikin_ashi_chart(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convert regular candles to Heikin Ashi candles"""
        ha_df = df.copy()
        
        # Calculate Heikin Ashi values
        ha_df['ha_close'] = (df['open'] + df['high'] + df['low'] + df['close']) / 4
        
        for i in range(len(ha_df)):
            if i == 0:
                ha_df.loc[i, 'ha_open'] = (df.loc[i, 'open'] + df.loc[i, 'close']) / 2
            else:
                ha_df.loc[i, 'ha_open'] = (ha_df.loc[i-1, 'ha_open'] + ha_df.loc[i-1, 'ha_close']) / 2
        
        ha_df['ha_high'] = ha_df[['high', 'ha_open', 'ha_close']].max(axis=1)
        ha_df['ha_low'] = ha_df[['low', 'ha_open', 'ha_close']].min(axis=1)
        
        # Replace original OHLC with Heikin Ashi
        ha_df['open'] = ha_df['ha_open']
        ha_df['high'] = ha_df['ha_high']
        ha_df['low'] = ha_df['ha_low']
        ha_df['close'] = ha_df['ha_close']
        
        return ha_df
    
    def create_volume_profile(self, df: pd.DataFrame, bins: int = 50) -> Tuple[List[float], List[float]]:
        """Create volume profile data"""
        price_range = df['high'].max() - df['low'].min()
        bin_size = price_range / bins
        
        volume_profile = {}
        
        for _, row in df.iterrows():
            # Distribute volume across the candle's range
            candle_low = row['low']
            candle_high = row['high']
            candle_volume = row['volume']
            
            # Find which bins this candle spans
            low_bin = int((candle_low - df['low'].min()) / bin_size)
            high_bin = int((candle_high - df['low'].min()) / bin_size)
            
            # Distribute volume equally across bins
            bins_spanned = max(1, high_bin - low_bin + 1)
            volume_per_bin = candle_volume / bins_spanned
            
            for bin_idx in range(low_bin, min(high_bin + 1, bins)):
                if bin_idx not in volume_profile:
                    volume_profile[bin_idx] = 0
                volume_profile[bin_idx] += volume_per_bin
        
        # Convert to price levels and volumes
        price_levels = []
        volumes = []
        
        for bin_idx, volume in sorted(volume_profile.items()):
            price = df['low'].min() + (bin_idx + 0.5) * bin_size
            price_levels.append(price)
            volumes.append(volume)
        
        return price_levels, volumes
    
    def add_support_resistance_levels(self, fig: go.Figure, df: pd.DataFrame, 
                                    levels: List[float], row: int = 1):
        """Add support and resistance levels to the chart"""
        for level in levels:
            fig.add_hline(
                y=level,
                line_dash="dash",
                line_color="yellow",
                opacity=0.5,
                annotation_text=f"S/R: {level:.2f}",
                annotation_position="right",
                row=row,
                col=1
            )
    
    def add_trade_markers(self, fig: go.Figure, trades: List[Dict], row: int = 1):
        """Add trade entry and exit markers to the chart"""
        buy_times = []
        buy_prices = []
        sell_times = []
        sell_prices = []
        
        for trade in trades:
            if trade['direction'] == 'long':
                buy_times.append(trade['entry_time'])
                buy_prices.append(trade['entry_price'])
                sell_times.append(trade['exit_time'])
                sell_prices.append(trade['exit_price'])
            else:  # short
                sell_times.append(trade['entry_time'])
                sell_prices.append(trade['entry_price'])
                buy_times.append(trade['exit_time'])
                buy_prices.append(trade['exit_price'])
        
        # Add buy markers
        if buy_times:
            fig.add_trace(
                go.Scatter(
                    x=buy_times,
                    y=buy_prices,
                    mode='markers',
                    name='Buy',
                    marker=dict(
                        symbol='triangle-up',
                        size=12,
                        color='green'
                    )
                ),
                row=row, col=1
            )
        
        # Add sell markers
        if sell_times:
            fig.add_trace(
                go.Scatter(
                    x=sell_times,
                    y=sell_prices,
                    mode='markers',
                    name='Sell',
                    marker=dict(
                        symbol='triangle-down',
                        size=12,
                        color='red'
                    )
                ),
                row=row, col=1
            )
    
    def create_multi_timeframe_chart(self, data_dict: Dict[str, pd.DataFrame], 
                                   symbol: str) -> go.Figure:
        """Create a multi-timeframe analysis chart"""
        timeframes = list(data_dict.keys())
        rows = len(timeframes)
        
        fig = make_subplots(
            rows=rows, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            subplot_titles=[f"{symbol} - {tf}" for tf in timeframes]
        )
        
        for i, (timeframe, df) in enumerate(data_dict.items(), 1):
            # Add candlestick for each timeframe
            fig.add_trace(
                go.Candlestick(
                    x=df.index,
                    open=df['open'],
                    high=df['high'],
                    low=df['low'],
                    close=df['close'],
                    name=f'OHLC {timeframe}',
                    increasing_line_color=self.candle_colors['up'],
                    decreasing_line_color=self.candle_colors['down'],
                    showlegend=False
                ),
                row=i, col=1
            )
            
            # Add SMA
            if len(df) >= 20:
                sma_20 = df['close'].rolling(window=20).mean()
                fig.add_trace(
                    go.Scatter(
                        x=df.index,
                        y=sma_20,
                        mode='lines',
                        name=f'SMA 20 {timeframe}',
                        line=dict(width=1),
                        showlegend=False
                    ),
                    row=i, col=1
                )
        
        fig.update_layout(
            height=300 * rows,
            plot_bgcolor=self.colors['background'],
            paper_bgcolor=self.colors['background'],
            font={'color': self.colors['text']},
            xaxis_rangeslider_visible=False
        )
        
        return fig
