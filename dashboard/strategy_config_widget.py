"""
Strategy Config Widget - Dynamic configuration interface for trading strategies
"""

import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback_context
import json
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import pandas as pd

from dashboard.widgets import BaseWidget


class StrategyConfigWidget(BaseWidget):
    """
    Widget for configuring and managing trading strategies
    """
    
    def __init__(self, config: Dict):
        super().__init__(config)
        
        # Configuration settings
        self.allow_live_updates = config.get('allow_live_updates', False)
        self.show_advanced_params = config.get('show_advanced_params', True)
        self.enable_backtesting = config.get('enable_backtesting', True)
        self.save_config_history = config.get('save_config_history', True)
        
        # Strategy parameter definitions
        self.strategy_parameters = {
            'AdvancedPumpDetectionStrategy': {
                'basic': {
                    'volume_threshold': {'type': 'float', 'min': 1.5, 'max': 5.0, 'default': 2.0, 'step': 0.1},
                    'price_change_threshold': {'type': 'float', 'min': 0.01, 'max': 0.1, 'default': 0.03, 'step': 0.01},
                    'lookback_periods': {'type': 'int', 'min': 5, 'max': 30, 'default': 10, 'step': 1},
                    'min_confidence': {'type': 'float', 'min': 0.5, 'max': 0.95, 'default': 0.7, 'step': 0.05}
                },
                'advanced': {
                    'volume_profile_bins': {'type': 'int', 'min': 20, 'max': 100, 'default': 50, 'step': 10},
                    'order_book_depth': {'type': 'int', 'min': 5, 'max': 50, 'default': 20, 'step': 5},
                    'social_sentiment_weight': {'type': 'float', 'min': 0, 'max': 1, 'default': 0.3, 'step': 0.1},
                    'momentum_weight': {'type': 'float', 'min': 0, 'max': 1, 'default': 0.5, 'step': 0.1}
                }
            },
            'DynamicSupportResistanceStrategy': {
                'basic': {
                    'lookback_period': {'type': 'int', 'min': 20, 'max': 200, 'default': 50, 'step': 10},
                    'min_touches': {'type': 'int', 'min': 2, 'max': 10, 'default': 3, 'step': 1},
                    'tolerance': {'type': 'float', 'min': 0.001, 'max': 0.01, 'default': 0.003, 'step': 0.001},
                    'breakout_confirmation': {'type': 'float', 'min': 0.001, 'max': 0.02, 'default': 0.005, 'step': 0.001}
                },
                'advanced': {
                    'volume_confirmation': {'type': 'bool', 'default': True},
                    'use_fibonacci': {'type': 'bool', 'default': False},
                    'pivot_method': {'type': 'select', 'options': ['standard', 'camarilla', 'woodie'], 'default': 'standard'},
                    'strength_calculation': {'type': 'select', 'options': ['touches', 'volume', 'combined'], 'default': 'combined'}
                }
            },
            'ScalpingAdaptiveStrategy': {
                'basic': {
                    'atr_period': {'type': 'int', 'min': 5, 'max': 20, 'default': 10, 'step': 1},
                    'tp_atr_multiplier': {'type': 'float', 'min': 0.5, 'max': 3.0, 'default': 1.5, 'step': 0.1},
                    'sl_atr_multiplier': {'type': 'float', 'min': 0.5, 'max': 2.0, 'default': 1.0, 'step': 0.1},
                    'min_spread_ratio': {'type': 'float', 'min': 0.0001, 'max': 0.01, 'default': 0.001, 'step': 0.0001}
                },
                'advanced': {
                    'order_book_imbalance': {'type': 'float', 'min': 0.5, 'max': 0.9, 'default': 0.7, 'step': 0.05},
                    'time_filter_start': {'type': 'time', 'default': '09:00'},
                    'time_filter_end': {'type': 'time', 'default': '16:00'},
                    'max_trades_per_day': {'type': 'int', 'min': 1, 'max': 50, 'default': 10, 'step': 1}
                }
            },
            'MeanReversionDynamicStrategy': {
                'basic': {
                    'ema_period': {'type': 'int', 'min': 10, 'max': 50, 'default': 20, 'step': 5},
                    'std_dev_multiplier': {'type': 'float', 'min': 1.5, 'max': 3.0, 'default': 2.0, 'step': 0.1},
                    'rsi_period': {'type': 'int', 'min': 10, 'max': 20, 'default': 14, 'step': 1},
                    'rsi_oversold': {'type': 'int', 'min': 20, 'max': 40, 'default': 30, 'step': 5},
                    'rsi_overbought': {'type': 'int', 'min': 60, 'max': 80, 'default': 70, 'step': 5}
                },
                'advanced': {
                    'volume_filter': {'type': 'bool', 'default': True},
                    'trend_filter': {'type': 'bool', 'default': True},
                    'use_kelly_criterion': {'type': 'bool', 'default': False},
                    'max_position_size': {'type': 'float', 'min': 0.01, 'max': 0.2, 'default': 0.05, 'step': 0.01}
                }
            },
            'BreakoutVolatilityStrategy': {
                'basic': {
                    'donchian_period': {'type': 'int', 'min': 10, 'max': 50, 'default': 20, 'step': 5},
                    'adx_period': {'type': 'int', 'min': 10, 'max': 20, 'default': 14, 'step': 1},
                    'adx_threshold': {'type': 'int', 'min': 20, 'max': 40, 'default': 25, 'step': 5},
                    'volume_multiplier': {'type': 'float', 'min': 1.0, 'max': 3.0, 'default': 1.5, 'step': 0.1}
                },
                'advanced': {
                    'min_breakout_percent': {'type': 'float', 'min': 0.001, 'max': 0.02, 'default': 0.005, 'step': 0.001},
                    'lookback_volume_periods': {'type': 'int', 'min': 20, 'max': 100, 'default': 50, 'step': 10},
                    'retest_tolerance': {'type': 'float', 'min': 0.001, 'max': 0.005, 'default': 0.002, 'step': 0.001},
                    'false_breakout_filter': {'type': 'bool', 'default': True}
                }
            }
        }
        
        # Risk management parameters (common to all strategies)
        self.risk_parameters = {
            'max_position_size': {'type': 'float', 'min': 0.01, 'max': 0.2, 'default': 0.1, 'step': 0.01},
            'stop_loss_percent': {'type': 'float', 'min': 0.01, 'max': 0.1, 'default': 0.02, 'step': 0.005},
            'take_profit_percent': {'type': 'float', 'min': 0.01, 'max': 0.2, 'default': 0.05, 'step': 0.005},
            'trailing_stop': {'type': 'bool', 'default': False},
            'trailing_stop_distance': {'type': 'float', 'min': 0.001, 'max': 0.05, 'default': 0.01, 'step': 0.001},
            'max_daily_loss': {'type': 'float', 'min': 0.01, 'max': 0.2, 'default': 0.05, 'step': 0.01}
        }
    
    def create_layout(self) -> html.Div:
        """Create the strategy configuration layout"""
        return html.Div([
            # Strategy selector
            dbc.Row([
                dbc.Col([
                    html.Label("Select Strategy:", className="fw-bold"),
                    dcc.Dropdown(
                        id='strategy-selector',
                        options=[
                            {'label': self._format_strategy_name(s), 'value': s}
                            for s in self.strategy_parameters.keys()
                        ],
                        value=list(self.strategy_parameters.keys())[0],
                        clearable=False
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Configuration Preset:", className="fw-bold"),
                    dcc.Dropdown(
                        id='config-preset-selector',
                        options=[
                            {'label': 'Conservative', 'value': 'conservative'},
                            {'label': 'Moderate', 'value': 'moderate'},
                            {'label': 'Aggressive', 'value': 'aggressive'},
                            {'label': 'Custom', 'value': 'custom'}
                        ],
                        value='moderate',
                        clearable=False
                    )
                ], width=6)
            ], className="mb-4"),
            
            # Configuration tabs
            dbc.Tabs([
                dbc.Tab(label="Strategy Parameters", tab_id="strategy-params"),
                dbc.Tab(label="Risk Management", tab_id="risk-mgmt"),
                dbc.Tab(label="Active Management", tab_id="active-mgmt"),
                dbc.Tab(label="Backtest Results", tab_id="backtest")
            ], id="config-tabs", active_tab="strategy-params"),
            
            # Tab content
            html.Div(id="config-tab-content", className="mt-3"),
            
            # Action buttons
            html.Hr(),
            dbc.Row([
                dbc.Col([
                    dbc.ButtonGroup([
                        dbc.Button(
                            "Save Configuration",
                            id="save-config-btn",
                            color="primary",
                            disabled=not self.allow_live_updates
                        ),
                        dbc.Button(
                            "Reset to Default",
                            id="reset-config-btn",
                            color="secondary"
                        ),
                        dbc.Button(
                            "Export Config",
                            id="export-config-btn",
                            color="info"
                        )
                    ])
                ], width=8),
                dbc.Col([
                    dbc.Button(
                        "Run Backtest",
                        id="run-backtest-btn",
                        color="success",
                        disabled=not self.enable_backtesting
                    )
                ], width=4, className="text-end")
            ])
        ])
    
    def create_config_form(self, strategies_config: Dict) -> html.Div:
        """Create the main configuration form"""
        # This would be called with the current strategy configuration
        # For now, return a placeholder
        return html.Div([
            dbc.Alert(
                "Strategy configuration will be loaded here",
                color="info"
            )
        ])
    
    def create_strategy_parameters_tab(self, strategy_name: str, 
                                     current_config: Dict) -> html.Div:
        """Create strategy-specific parameters configuration"""
        if strategy_name not in self.strategy_parameters:
            return html.Div("Unknown strategy")
        
        params = self.strategy_parameters[strategy_name]
        
        # Basic parameters
        basic_section = self._create_parameter_section(
            "Basic Parameters",
            params['basic'],
            current_config,
            "basic"
        )
        
        # Advanced parameters
        advanced_section = None
        if self.show_advanced_params and 'advanced' in params:
            advanced_section = self._create_parameter_section(
                "Advanced Parameters",
                params['advanced'],
                current_config,
                "advanced"
            )
        
        return html.Div([
            basic_section,
            html.Hr() if advanced_section else None,
            advanced_section
        ])
    
    def _create_parameter_section(self, title: str, parameters: Dict,
                                current_values: Dict, section_id: str) -> html.Div:
        """Create a section of parameter inputs"""
        inputs = []
        
        for param_name, param_config in parameters.items():
            current_value = current_values.get(param_name, param_config.get('default'))
            
            # Create appropriate input based on type
            if param_config['type'] == 'float':
                input_element = dbc.Input(
                    id={'type': 'param-input', 'param': param_name, 'section': section_id},
                    type='number',
                    min=param_config['min'],
                    max=param_config['max'],
                    step=param_config['step'],
                    value=current_value,
                    size="sm"
                )
            
            elif param_config['type'] == 'int':
                input_element = dbc.Input(
                    id={'type': 'param-input', 'param': param_name, 'section': section_id},
                    type='number',
                    min=param_config['min'],
                    max=param_config['max'],
                    step=param_config['step'],
                    value=current_value,
                    size="sm"
                )
            
            elif param_config['type'] == 'bool':
                input_element = dbc.Checkbox(
                    id={'type': 'param-input', 'param': param_name, 'section': section_id},
                    value=current_value
                )
            
            elif param_config['type'] == 'select':
                input_element = dcc.Dropdown(
                    id={'type': 'param-input', 'param': param_name, 'section': section_id},
                    options=[
                        {'label': opt, 'value': opt}
                        for opt in param_config['options']
                    ],
                    value=current_value,
                    clearable=False,
                    style={'fontSize': '0.875rem'}
                )
            
            elif param_config['type'] == 'time':
                input_element = dbc.Input(
                    id={'type': 'param-input', 'param': param_name, 'section': section_id},
                    type='time',
                    value=current_value,
                    size="sm"
                )
            
            else:
                continue
            
            # Create form group
            form_group = dbc.Col([
                dbc.Label(
                    self._format_parameter_name(param_name),
                    html_for={'type': 'param-input', 'param': param_name, 'section': section_id}
                ),
                input_element,
                html.Small(
                    self._get_parameter_description(param_name),
                    className="text-muted"
                )
            ], width=6, className="mb-3")
            
            inputs.append(form_group)
        
        return html.Div([
            html.H5(title),
            dbc.Row(inputs)
        ])
    
    def create_risk_management_tab(self, current_config: Dict) -> html.Div:
        """Create risk management configuration tab"""
        inputs = []
        
        for param_name, param_config in self.risk_parameters.items():
            current_value = current_config.get(param_name, param_config.get('default'))
            
            # Create input based on type
            if param_config['type'] == 'float':
                input_element = dbc.InputGroup([
                    dbc.Input(
                        id={'type': 'risk-input', 'param': param_name},
                        type='number',
                        min=param_config['min'],
                        max=param_config['max'],
                        step=param_config['step'],
                        value=current_value,
                        size="sm"
                    ),
                    dbc.InputGroupText("%")
                ], size="sm")
            
            elif param_config['type'] == 'bool':
                input_element = dbc.Checkbox(
                    id={'type': 'risk-input', 'param': param_name},
                    value=current_value
                )
            
            # Create form group
            form_group = dbc.Col([
                dbc.Label(self._format_parameter_name(param_name)),
                input_element,
                html.Small(
                    self._get_risk_parameter_description(param_name),
                    className="text-muted"
                )
            ], width=6, className="mb-3")
            
            inputs.append(form_group)
        
        # Add risk summary
        risk_summary = self._create_risk_summary(current_config)
        
        return html.Div([
            html.H5("Risk Management Settings"),
            dbc.Row(inputs),
            html.Hr(),
            risk_summary
        ])
    
    def create_active_management_tab(self, strategy_name: str, 
                                   active_positions: List[Dict]) -> html.Div:
        """Create active strategy management tab"""
        # Strategy status
        is_active = len(active_positions) > 0
        status_badge = dbc.Badge(
            "Active" if is_active else "Inactive",
            color="success" if is_active else "secondary"
        )
        
        # Control buttons
        controls = dbc.ButtonGroup([
            dbc.Button(
                "Start Strategy" if not is_active else "Pause Strategy",
                id="toggle-strategy-btn",
                color="success" if not is_active else "warning"
            ),
            dbc.Button(
                "Emergency Stop",
                id="emergency-stop-btn",
                color="danger",
                disabled=not is_active
            )
        ])
        
        # Active positions summary
        positions_summary = self._create_active_positions_summary(active_positions)
        
        # Performance metrics
        performance_metrics = self._create_strategy_performance_metrics(strategy_name)
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    html.H5("Strategy Status"),
                    html.Div([
                        html.Span("Current Status: ", className="me-2"),
                        status_badge
                    ])
                ], width=6),
                dbc.Col([
                    html.H5("Controls"),
                    controls
                ], width=6)
            ], className="mb-4"),
            
            html.Hr(),
            
            positions_summary,
            
            html.Hr(),
            
            performance_metrics
        ])
    
    def create_backtest_tab(self, strategy_name: str) -> html.Div:
        """Create backtesting configuration and results tab"""
        return html.Div([
            # Backtest configuration
            dbc.Row([
                dbc.Col([
                    html.Label("Start Date:"),
                    dbc.Input(
                        id="backtest-start-date",
                        type="date",
                        value=(datetime.now() - pd.Timedelta(days=30)).strftime('%Y-%m-%d')
                    )
                ], width=3),
                dbc.Col([
                    html.Label("End Date:"),
                    dbc.Input(
                        id="backtest-end-date",
                        type="date",
                        value=datetime.now().strftime('%Y-%m-%d')
                    )
                ], width=3),
                dbc.Col([
                    html.Label("Initial Capital:"),
                    dbc.InputGroup([
                        dbc.InputGroupText("$"),
                        dbc.Input(
                            id="backtest-capital",
                            type="number",
                            value=10000,
                            min=1000,
                            step=1000
                        )
                    ])
                ], width=3),
                dbc.Col([
                    html.Label("Commission:"),
                    dbc.InputGroup([
                        dbc.Input(
                            id="backtest-commission",
                            type="number",
                            value=0.1,
                            min=0,
                            max=1,
                            step=0.01
                        ),
                        dbc.InputGroupText("%")
                    ])
                ], width=3)
            ], className="mb-3"),
            
            # Results container
            html.Div(id="backtest-results-container")
        ])
    
    def _format_strategy_name(self, strategy_class_name: str) -> str:
        """Format strategy class name for display"""
        # Remove 'Strategy' suffix and add spaces before capitals
        name = strategy_class_name.replace('Strategy', '')
        formatted = ''
        for i, char in enumerate(name):
            if i > 0 and char.isupper():
                formatted += ' '
            formatted += char
        return formatted
    
    def _format_parameter_name(self, param_name: str) -> str:
        """Format parameter name for display"""
        return param_name.replace('_', ' ').title()
    
    def _get_parameter_description(self, param_name: str) -> str:
        """Get description for a parameter"""
        descriptions = {
            'volume_threshold': 'Minimum volume spike to trigger signal',
            'price_change_threshold': 'Minimum price change percentage',
            'lookback_periods': 'Number of periods to analyze',
            'min_confidence': 'Minimum confidence score to take position',
            'atr_period': 'Period for ATR calculation',
            'tp_atr_multiplier': 'Take profit distance in ATR multiples',
            'sl_atr_multiplier': 'Stop loss distance in ATR multiples',
            'donchian_period': 'Period for Donchian channel calculation',
            'adx_threshold': 'Minimum ADX value for trend strength',
            'ema_period': 'Exponential moving average period',
            'rsi_oversold': 'RSI oversold threshold',
            'rsi_overbought': 'RSI overbought threshold'
        }
        return descriptions.get(param_name, '')
    
    def _get_risk_parameter_description(self, param_name: str) -> str:
        """Get description for risk parameters"""
        descriptions = {
            'max_position_size': 'Maximum position size as % of capital',
            'stop_loss_percent': 'Default stop loss percentage',
            'take_profit_percent': 'Default take profit percentage',
            'trailing_stop': 'Enable trailing stop loss',
            'trailing_stop_distance': 'Trailing stop distance from peak',
            'max_daily_loss': 'Maximum allowed daily loss'
        }
        return descriptions.get(param_name, '')
    
    def _create_risk_summary(self, config: Dict) -> html.Div:
        """Create risk summary based on configuration"""
        max_position = config.get('max_position_size', 0.1)
        stop_loss = config.get('stop_loss_percent', 0.02)
        max_daily_loss = config.get('max_daily_loss', 0.05)
        
        # Calculate risk metrics
        max_risk_per_trade = max_position * stop_loss
        max_concurrent_positions = int(max_daily_loss / max_risk_per_trade)
        
        return dbc.Card([
            dbc.CardBody([
                html.H5("Risk Summary", className="card-title"),
                dbc.Row([
                    dbc.Col([
                        html.P("Max Risk per Trade:", className="mb-0 text-muted"),
                        html.H6(f"{max_risk_per_trade*100:.2f}%")
                    ], width=4),
                    dbc.Col([
                        html.P("Max Concurrent Positions:", className="mb-0 text-muted"),
                        html.H6(str(max_concurrent_positions))
                    ], width=4),
                    dbc.Col([
                        html.P("Risk Level:", className="mb-0 text-muted"),
                        html.H6(
                            self._get_risk_level(max_risk_per_trade),
                            className=self._get_risk_level_color(max_risk_per_trade)
                        )
                    ], width=4)
                ])
            ])
        ], color="light")
    
    def _get_risk_level(self, risk_per_trade: float) -> str:
        """Determine risk level based on risk per trade"""
        if risk_per_trade < 0.01:
            return "Conservative"
        elif risk_per_trade < 0.02:
            return "Moderate"
        elif risk_per_trade < 0.03:
            return "Aggressive"
        else:
            return "Very Aggressive"
    
    def _get_risk_level_color(self, risk_per_trade: float) -> str:
        """Get color for risk level"""
        if risk_per_trade < 0.01:
            return "text-success"
        elif risk_per_trade < 0.02:
            return "text-info"
        elif risk_per_trade < 0.03:
            return "text-warning"
        else:
            return "text-danger"
    
    def _create_active_positions_summary(self, positions: List[Dict]) -> html.Div:
        """Create summary of active positions for the strategy"""
        if not positions:
            return html.Div([
                html.H5("Active Positions"),
                self.create_empty_state("No active positions")
            ])
        
        # Calculate summary metrics
        total_pnl = sum(p.get('unrealized_pnl', 0) for p in positions)
        avg_duration = sum(
            (datetime.now() - datetime.fromisoformat(p.get('entry_time', str(datetime.now())))).total_seconds()
            for p in positions
        ) / len(positions) / 3600  # hours
        
        return html.Div([
            html.H5("Active Positions"),
            dbc.Row([
                dbc.Col([
                    self.create_metric_card(
                        "Active Positions",
                        len(positions)
                    )
                ], width=3),
                dbc.Col([
                    self.create_metric_card(
                        "Total Unrealized P&L",
                        total_pnl,
                        prefix="$"
                    )
                ], width=3),
                dbc.Col([
                    self.create_metric_card(
                        "Avg Duration",
                        f"{avg_duration:.1f}h"
                    )
                ], width=3),
                dbc.Col([
                    self.create_metric_card(
                        "Win Rate",
                        f"{sum(1 for p in positions if p.get('unrealized_pnl', 0) > 0) / len(positions) * 100:.0f}%"
                    )
                ], width=3)
            ])
        ])
    
    def _create_strategy_performance_metrics(self, strategy_name: str) -> html.Div:
        """Create performance metrics for the strategy"""
        # This would fetch actual performance data
        # For now, return placeholder
        return html.Div([
            html.H5("Strategy Performance (Last 30 Days)"),
            dbc.Row([
                dbc.Col([
                    self.create_metric_card("Total Return", "12.5%")
                ], width=3),
                dbc.Col([
                    self.create_metric_card("Sharpe Ratio", "1.85")
                ], width=3),
                dbc.Col([
                    self.create_metric_card("Win Rate", "65%")
                ], width=3),
                dbc.Col([
                    self.create_metric_card("Max Drawdown", "-4.2%")
                ], width=3)
            ])
        ])
    
    def export_configuration(self, strategy_name: str, config: Dict) -> str:
        """Export configuration to JSON format"""
        export_data = {
            'strategy': strategy_name,
            'timestamp': datetime.now().isoformat(),
            'parameters': config,
            'version': '1.0'
        }
        return json.dumps(export_data, indent=2)
    
    def import_configuration(self, json_str: str) -> Dict:
        """Import configuration from JSON"""
        try:
            data = json.loads(json_str)
            return {
                'strategy': data.get('strategy'),
                'parameters': data.get('parameters', {})
            }
        except Exception as e:
            raise ValueError(f"Invalid configuration format: {e}")
