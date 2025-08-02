"""
Performance Dashboard - Comprehensive performance metrics and analytics
"""

import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objs as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json

from dashboard.widgets import BaseWidget, ChartWidget


class PerformanceDashboard(ChartWidget):
    """
    Dashboard for displaying trading performance metrics and analytics
    """
    
    def __init__(self, config: Dict):
        super().__init__(config)
        
        # Performance calculation settings
        self.risk_free_rate = config.get('risk_free_rate', 0.02)  # 2% annual
        self.benchmark_symbol = config.get('benchmark_symbol', 'BTC/USDT')
        self.performance_window = config.get('performance_window', 30)  # days
        
        # Display settings
        self.show_detailed_metrics = config.get('show_detailed_metrics', True)
        self.show_comparisons = config.get('show_comparisons', True)
        self.update_frequency = config.get('update_frequency', 5)  # seconds
    
    def create_layout(self) -> html.Div:
        """Create the performance dashboard layout"""
        return html.Div([
            # Summary metrics row
            html.Div(id="performance-summary-metrics"),
            
            html.Hr(),
            
            # Charts row
            dbc.Row([
                dbc.Col([
                    dcc.Graph(id="equity-curve-chart")
                ], width=8),
                dbc.Col([
                    dcc.Graph(id="returns-distribution-chart")
                ], width=4)
            ], className="mb-3"),
            
            # Additional metrics
            dbc.Row([
                dbc.Col([
                    dcc.Graph(id="drawdown-chart")
                ], width=6),
                dbc.Col([
                    dcc.Graph(id="monthly-returns-heatmap")
                ], width=6)
            ]),
            
            # Detailed statistics
            html.Hr(),
            html.H5("Detailed Statistics"),
            html.Div(id="detailed-statistics-table")
        ])
    
    def create_performance_display(self, performance_data: Dict) -> html.Div:
        """Create the main performance metrics display"""
        if not performance_data:
            return self.create_empty_state("No performance data available")
        
        # Extract key metrics
        metrics = self._calculate_key_metrics(performance_data)
        
        # Create metric cards
        metric_cards = dbc.Row([
            # Total Return
            dbc.Col(
                self.create_metric_card(
                    "Total Return",
                    metrics.get('total_return', 0),
                    change=metrics.get('daily_return', 0),
                    suffix="%"
                ),
                width=6, lg=3
            ),
            
            # Win Rate
            dbc.Col(
                self.create_metric_card(
                    "Win Rate",
                    metrics.get('win_rate', 0),
                    suffix="%"
                ),
                width=6, lg=3
            ),
            
            # Sharpe Ratio
            dbc.Col(
                self.create_metric_card(
                    "Sharpe Ratio",
                    metrics.get('sharpe_ratio', 0),
                    prefix="",
                    suffix=""
                ),
                width=6, lg=3
            ),
            
            # Max Drawdown
            dbc.Col(
                self.create_metric_card(
                    "Max Drawdown",
                    metrics.get('max_drawdown', 0),
                    suffix="%"
                ),
                width=6, lg=3
            )
        ], className="mb-3")
        
        # Additional metrics row
        additional_metrics = dbc.Row([
            # Profit Factor
            dbc.Col(
                self.create_metric_card(
                    "Profit Factor",
                    metrics.get('profit_factor', 0),
                    prefix="",
                    suffix=""
                ),
                width=6, lg=3
            ),
            
            # Average Trade
            dbc.Col(
                self.create_metric_card(
                    "Avg Trade",
                    metrics.get('avg_trade_return', 0),
                    suffix="%"
                ),
                width=6, lg=3
            ),
            
            # Total Trades
            dbc.Col(
                self.create_metric_card(
                    "Total Trades",
                    metrics.get('total_trades', 0),
                    prefix="",
                    suffix=""
                ),
                width=6, lg=3
            ),
            
            # Current Streak
            dbc.Col(
                self.create_metric_card(
                    f"{'Win' if metrics.get('current_streak', 0) > 0 else 'Loss'} Streak",
                    abs(metrics.get('current_streak', 0)),
                    prefix="",
                    suffix=""
                ),
                width=6, lg=3
            )
        ])
        
        return html.Div([metric_cards, additional_metrics])
    
    def _calculate_key_metrics(self, performance_data: Dict) -> Dict:
        """Calculate key performance metrics"""
        metrics = {}
        
        # Basic metrics from performance data
        metrics['total_return'] = performance_data.get('total_return', 0) * 100
        metrics['daily_return'] = performance_data.get('daily_return', 0) * 100
        metrics['win_rate'] = performance_data.get('win_rate', 0) * 100
        metrics['sharpe_ratio'] = performance_data.get('sharpe_ratio', 0)
        metrics['max_drawdown'] = performance_data.get('max_drawdown', 0) * 100
        metrics['profit_factor'] = performance_data.get('profit_factor', 0)
        metrics['total_trades'] = performance_data.get('total_trades', 0)
        metrics['avg_trade_return'] = performance_data.get('avg_trade_return', 0) * 100
        
        # Calculate current streak
        trades = performance_data.get('recent_trades', [])
        if trades:
            streak = 0
            last_result = None
            
            for trade in reversed(trades):
                is_win = trade.get('pnl', 0) > 0
                if last_result is None:
                    last_result = is_win
                    streak = 1 if is_win else -1
                elif is_win == last_result:
                    streak += 1 if is_win else -1
                else:
                    break
            
            metrics['current_streak'] = streak
        else:
            metrics['current_streak'] = 0
        
        return metrics
    
    def create_equity_curve_chart(self, equity_data: List[Dict]) -> go.Figure:
        """Create equity curve chart"""
        if not equity_data:
            return go.Figure()
        
        df = pd.DataFrame(equity_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        fig = go.Figure()
        
        # Equity curve
        fig.add_trace(go.Scatter(
            x=df['timestamp'],
            y=df['equity'],
            mode='lines',
            name='Equity',
            line=dict(color=self.colors['primary'], width=2)
        ))
        
        # Add balance line
        if 'balance' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['timestamp'],
                y=df['balance'],
                mode='lines',
                name='Cash Balance',
                line=dict(color=self.colors['info'], width=1, dash='dot')
            ))
        
        # Add benchmark if available
        if 'benchmark' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['timestamp'],
                y=df['benchmark'],
                mode='lines',
                name='Benchmark',
                line=dict(color=self.colors['warning'], width=1)
            ))
        
        fig.update_layout(
            title="Equity Curve",
            xaxis_title="Date",
            yaxis_title="Value ($)",
            hovermode='x unified',
            showlegend=True,
            height=400
        )
        
        return fig
    
    def create_returns_distribution_chart(self, trades: List[Dict]) -> go.Figure:
        """Create returns distribution histogram"""
        if not trades:
            return go.Figure()
        
        returns = [trade.get('return_pct', 0) * 100 for trade in trades]
        
        fig = go.Figure()
        
        # Histogram
        fig.add_trace(go.Histogram(
            x=returns,
            name='Returns',
            nbinsx=30,
            marker_color=self.colors['primary']
        ))
        
        # Add mean line
        mean_return = np.mean(returns)
        fig.add_vline(
            x=mean_return,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Mean: {mean_return:.2f}%"
        )
        
        # Add zero line
        fig.add_vline(
            x=0,
            line_dash="solid",
            line_color="white",
            opacity=0.5
        )
        
        fig.update_layout(
            title="Returns Distribution",
            xaxis_title="Return (%)",
            yaxis_title="Frequency",
            showlegend=False,
            height=400
        )
        
        return fig
    
    def create_drawdown_chart(self, equity_data: List[Dict]) -> go.Figure:
        """Create drawdown chart"""
        if not equity_data:
            return go.Figure()
        
        df = pd.DataFrame(equity_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Calculate drawdown
        df['peak'] = df['equity'].cummax()
        df['drawdown'] = (df['equity'] - df['peak']) / df['peak'] * 100
        
        fig = go.Figure()
        
        # Drawdown area
        fig.add_trace(go.Scatter(
            x=df['timestamp'],
            y=df['drawdown'],
            fill='tozeroy',
            mode='lines',
            name='Drawdown',
            line=dict(color=self.colors['danger'], width=1),
            fillcolor=self.colors['danger'] + '40'  # Add transparency
        ))
        
        # Mark maximum drawdown
        max_dd_idx = df['drawdown'].idxmin()
        max_dd_value = df.loc[max_dd_idx, 'drawdown']
        max_dd_date = df.loc[max_dd_idx, 'timestamp']
        
        fig.add_trace(go.Scatter(
            x=[max_dd_date],
            y=[max_dd_value],
            mode='markers',
            name='Max Drawdown',
            marker=dict(size=10, color='red')
        ))
        
        fig.update_layout(
            title="Drawdown Chart",
            xaxis_title="Date",
            yaxis_title="Drawdown (%)",
            showlegend=True,
            height=300
        )
        
        return fig
    
    def create_monthly_returns_heatmap(self, daily_returns: pd.Series) -> go.Figure:
        """Create monthly returns heatmap"""
        if daily_returns.empty:
            return go.Figure()
        
        # Resample to monthly returns
        monthly_returns = daily_returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
        
        # Create pivot table for heatmap
        returns_df = pd.DataFrame({
            'year': monthly_returns.index.year,
            'month': monthly_returns.index.month,
            'return': monthly_returns.values * 100
        })
        
        pivot_df = returns_df.pivot(index='year', columns='month', values='return')
        
        # Create heatmap
        fig = go.Figure(data=go.Heatmap(
            z=pivot_df.values,
            x=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
               'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
            y=pivot_df.index,
            colorscale='RdYlGn',
            zmid=0,
            text=[[f"{val:.1f}%" if not pd.isna(val) else "" 
                   for val in row] for row in pivot_df.values],
            texttemplate="%{text}",
            textfont={"size": 10},
            hovertemplate="Year: %{y}<br>Month: %{x}<br>Return: %{z:.2f}%<extra></extra>"
        ))
        
        fig.update_layout(
            title="Monthly Returns Heatmap",
            xaxis_title="Month",
            yaxis_title="Year",
            height=300
        )
        
        return fig
    
    def create_detailed_statistics_table(self, performance_data: Dict) -> dbc.Table:
        """Create detailed statistics table"""
        # Define statistics to display
        stats = [
            {'name': 'Total Return', 'field': 'total_return', 'format': 'percentage'},
            {'name': 'Annualized Return', 'field': 'annual_return', 'format': 'percentage'},
            {'name': 'Volatility', 'field': 'volatility', 'format': 'percentage'},
            {'name': 'Sharpe Ratio', 'field': 'sharpe_ratio', 'format': 'number'},
            {'name': 'Sortino Ratio', 'field': 'sortino_ratio', 'format': 'number'},
            {'name': 'Calmar Ratio', 'field': 'calmar_ratio', 'format': 'number'},
            {'name': 'Max Drawdown', 'field': 'max_drawdown', 'format': 'percentage'},
            {'name': 'Max Drawdown Duration', 'field': 'max_dd_duration', 'format': 'days'},
            {'name': 'Win Rate', 'field': 'win_rate', 'format': 'percentage'},
            {'name': 'Profit Factor', 'field': 'profit_factor', 'format': 'number'},
            {'name': 'Average Win', 'field': 'avg_win', 'format': 'currency'},
            {'name': 'Average Loss', 'field': 'avg_loss', 'format': 'currency'},
            {'name': 'Largest Win', 'field': 'largest_win', 'format': 'currency'},
            {'name': 'Largest Loss', 'field': 'largest_loss', 'format': 'currency'},
            {'name': 'Consecutive Wins', 'field': 'max_consecutive_wins', 'format': 'number'},
            {'name': 'Consecutive Losses', 'field': 'max_consecutive_losses', 'format': 'number'},
            {'name': 'Recovery Factor', 'field': 'recovery_factor', 'format': 'number'},
            {'name': 'Payoff Ratio', 'field': 'payoff_ratio', 'format': 'number'},
            {'name': 'Expectancy', 'field': 'expectancy', 'format': 'currency'},
            {'name': 'Total Trades', 'field': 'total_trades', 'format': 'number'}
        ]
        
        # Create table rows
        rows = []
        for stat in stats:
            value = performance_data.get(stat['field'], 0)
            
            # Format value
            if stat['format'] == 'percentage':
                formatted_value = f"{value * 100:.2f}%"
            elif stat['format'] == 'currency':
                formatted_value = f"${value:,.2f}"
            elif stat['format'] == 'number':
                formatted_value = f"{value:.2f}"
            elif stat['format'] == 'days':
                formatted_value = f"{int(value)} days"
            else:
                formatted_value = str(value)
            
            rows.append(html.Tr([
                html.Td(stat['name'], className="text-muted"),
                html.Td(formatted_value, className="text-end")
            ]))
        
        return dbc.Table([
            html.Tbody(rows)
        ], striped=True, hover=True, size="sm")
    
    def create_performance_comparison_chart(self, strategies_data: Dict[str, Dict]) -> go.Figure:
        """Create performance comparison chart for multiple strategies"""
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Returns', 'Sharpe Ratio', 'Win Rate', 'Profit Factor'),
            specs=[[{'type': 'bar'}, {'type': 'bar'}],
                   [{'type': 'bar'}, {'type': 'bar'}]]
        )
        
        strategies = list(strategies_data.keys())
        returns = [data.get('total_return', 0) * 100 for data in strategies_data.values()]
        sharpe_ratios = [data.get('sharpe_ratio', 0) for data in strategies_data.values()]
        win_rates = [data.get('win_rate', 0) * 100 for data in strategies_data.values()]
        profit_factors = [data.get('profit_factor', 0) for data in strategies_data.values()]
        
        # Returns
        fig.add_trace(
            go.Bar(x=strategies, y=returns, name='Returns'),
            row=1, col=1
        )
        
        # Sharpe Ratio
        fig.add_trace(
            go.Bar(x=strategies, y=sharpe_ratios, name='Sharpe'),
            row=1, col=2
        )
        
        # Win Rate
        fig.add_trace(
            go.Bar(x=strategies, y=win_rates, name='Win Rate'),
            row=2, col=1
        )
        
        # Profit Factor
        fig.add_trace(
            go.Bar(x=strategies, y=profit_factors, name='Profit Factor'),
            row=2, col=2
        )
        
        fig.update_layout(
            title="Strategy Performance Comparison",
            showlegend=False,
            height=600
        )
        
        return fig
    
    def calculate_rolling_metrics(self, returns: pd.Series, window: int = 30) -> pd.DataFrame:
        """Calculate rolling performance metrics"""
        rolling_metrics = pd.DataFrame(index=returns.index)
        
        # Rolling returns
        rolling_metrics['rolling_return'] = returns.rolling(window).apply(
            lambda x: (1 + x).prod() - 1
        )
        
        # Rolling volatility
        rolling_metrics['rolling_volatility'] = returns.rolling(window).std() * np.sqrt(252)
        
        # Rolling Sharpe ratio
        rolling_metrics['rolling_sharpe'] = (
            rolling_metrics['rolling_return'] * 252 / window - self.risk_free_rate
        ) / rolling_metrics['rolling_volatility']
        
        # Rolling max drawdown
        def calculate_max_dd(returns):
            cum_returns = (1 + returns).cumprod()
            running_max = cum_returns.cummax()
            drawdown = (cum_returns - running_max) / running_max
            return drawdown.min()
        
        rolling_metrics['rolling_max_dd'] = returns.rolling(window).apply(calculate_max_dd)
        
        return rolling_metrics
