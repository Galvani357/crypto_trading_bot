"""
Positions Widget - Real-time display and management of open positions
"""

import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State
import pandas as pd
import plotly.graph_objs as go
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal

from dashboard.widgets import BaseWidget


class PositionsWidget(BaseWidget):
    """
    Widget for displaying and managing open trading positions
    """
    
    def __init__(self, config: Dict):
        super().__init__(config)
        
        # Display settings
        self.show_unrealized_pnl = config.get('show_unrealized_pnl', True)
        self.show_position_chart = config.get('show_position_chart', True)
        self.enable_quick_actions = config.get('enable_quick_actions', True)
        self.group_by_strategy = config.get('group_by_strategy', False)
        
        # Risk display thresholds
        self.pnl_warning_threshold = config.get('pnl_warning_threshold', -0.02)  # -2%
        self.pnl_danger_threshold = config.get('pnl_danger_threshold', -0.05)  # -5%
        self.position_size_warning = config.get('position_size_warning', 0.1)  # 10% of capital
    
    def create_layout(self) -> html.Div:
        """Create the positions widget layout"""
        return html.Div([
            # Summary header
            html.Div(id="positions-summary", className="mb-3"),
            
            # Positions table
            html.Div(id="positions-table-container"),
            
            # Position details modal
            dbc.Modal([
                dbc.ModalHeader(dbc.ModalTitle(id="position-modal-title")),
                dbc.ModalBody(id="position-modal-body"),
                dbc.ModalFooter([
                    dbc.Button("Close Position", id="close-position-btn", color="danger"),
                    dbc.Button("Update Stop Loss", id="update-sl-btn", color="warning"),
                    dbc.Button("Update Take Profit", id="update-tp-btn", color="info"),
                    dbc.Button("Close", id="close-modal-btn", color="secondary")
                ])
            ], id="position-modal", size="lg", is_open=False)
        ])
    
    def create_positions_table(self, positions_data: Dict[str, Dict]) -> html.Div:
        """Create the positions table display"""
        if not positions_data:
            return self.create_empty_state("No open positions")
        
        # Convert to list for table
        positions_list = []
        for symbol, position in positions_data.items():
            position_copy = position.copy()
            position_copy['symbol'] = symbol
            positions_list.append(position_copy)
        
        # Sort by P&L
        positions_list.sort(key=lambda x: x.get('unrealized_pnl', 0), reverse=True)
        
        # Create summary
        summary = self._create_positions_summary(positions_list)
        
        # Create table
        table = self._create_positions_table_component(positions_list)
        
        return html.Div([summary, table])
    
    def _create_positions_summary(self, positions: List[Dict]) -> html.Div:
        """Create positions summary metrics"""
        total_positions = len(positions)
        total_unrealized_pnl = sum(p.get('unrealized_pnl', 0) for p in positions)
        winning_positions = sum(1 for p in positions if p.get('unrealized_pnl', 0) > 0)
        losing_positions = sum(1 for p in positions if p.get('unrealized_pnl', 0) < 0)
        
        # Calculate total exposure
        total_exposure = sum(
            p.get('quantity', 0) * p.get('current_price', p.get('entry_price', 0))
            for p in positions
        )
        
        # Determine overall color
        if total_unrealized_pnl > 0:
            pnl_color = "success"
        elif total_unrealized_pnl < 0:
            pnl_color = "danger"
        else:
            pnl_color = "secondary"
        
        return dbc.Row([
            dbc.Col(
                self.create_metric_card(
                    "Open Positions",
                    total_positions,
                    prefix="",
                    suffix=""
                ),
                width=6, lg=3
            ),
            dbc.Col(
                self.create_metric_card(
                    "Unrealized P&L",
                    total_unrealized_pnl,
                    prefix="$",
                    suffix=""
                ),
                width=6, lg=3
            ),
            dbc.Col(
                self.create_metric_card(
                    "Win/Loss",
                    f"{winning_positions}/{losing_positions}",
                    prefix="",
                    suffix=""
                ),
                width=6, lg=3
            ),
            dbc.Col(
                self.create_metric_card(
                    "Total Exposure",
                    total_exposure,
                    prefix="$",
                    suffix=""
                ),
                width=6, lg=3
            )
        ], className="mb-3")
    
    def _create_positions_table_component(self, positions: List[Dict]) -> dbc.Table:
        """Create the actual positions table"""
        # Create table headers
        headers = [
            "Symbol", "Side", "Entry", "Current", "Quantity",
            "Unrealized P&L", "P&L %", "Duration", "Strategy"
        ]
        
        if self.enable_quick_actions:
            headers.append("Actions")
        
        # Create table rows
        rows = []
        for position in positions:
            row_cells = []
            
            # Symbol with direction indicator
            direction_icon = "fa-arrow-up text-success" if position.get('direction') == 'long' else "fa-arrow-down text-danger"
            row_cells.append(html.Td([
                html.I(className=f"fas {direction_icon} me-2"),
                position.get('symbol', 'N/A')
            ]))
            
            # Side
            side_badge = dbc.Badge(
                position.get('direction', 'N/A').upper(),
                color="success" if position.get('direction') == 'long' else "danger"
            )
            row_cells.append(html.Td(side_badge))
            
            # Entry price
            row_cells.append(html.Td(f"${position.get('entry_price', 0):.4f}"))
            
            # Current price
            current_price = position.get('current_price', position.get('entry_price', 0))
            row_cells.append(html.Td(f"${current_price:.4f}"))
            
            # Quantity
            row_cells.append(html.Td(f"{position.get('quantity', 0):.4f}"))
            
            # Unrealized P&L
            unrealized_pnl = position.get('unrealized_pnl', 0)
            pnl_class = "text-success" if unrealized_pnl > 0 else "text-danger" if unrealized_pnl < 0 else ""
            row_cells.append(html.Td(
                f"${unrealized_pnl:+.2f}",
                className=pnl_class
            ))
            
            # P&L percentage
            entry_value = position.get('entry_price', 1) * position.get('quantity', 0)
            pnl_pct = (unrealized_pnl / entry_value * 100) if entry_value > 0 else 0
            
            # Add warning/danger styling
            pnl_pct_class = pnl_class
            if pnl_pct <= self.pnl_danger_threshold * 100:
                pnl_pct_class += " fw-bold"
            
            row_cells.append(html.Td(
                f"{pnl_pct:+.2f}%",
                className=pnl_pct_class
            ))
            
            # Duration
            entry_time = position.get('entry_time')
            if isinstance(entry_time, str):
                entry_time = datetime.fromisoformat(entry_time)
            elif not isinstance(entry_time, datetime):
                entry_time = datetime.now()
            
            duration = datetime.now() - entry_time
            duration_str = self._format_duration(duration)
            row_cells.append(html.Td(duration_str))
            
            # Strategy
            strategy = position.get('strategy', 'Manual')
            row_cells.append(html.Td(
                dbc.Badge(strategy, color="info", pill=True)
            ))
            
            # Actions
            if self.enable_quick_actions:
                actions = dbc.ButtonGroup([
                    dbc.Button(
                        html.I(className="fas fa-chart-line"),
                        id={"type": "view-position-btn", "symbol": position.get('symbol')},
                        color="info",
                        size="sm",
                        title="View details"
                    ),
                    dbc.Button(
                        html.I(className="fas fa-edit"),
                        id={"type": "edit-position-btn", "symbol": position.get('symbol')},
                        color="warning",
                        size="sm",
                        title="Edit position"
                    ),
                    dbc.Button(
                        html.I(className="fas fa-times"),
                        id={"type": "close-position-btn", "symbol": position.get('symbol')},
                        color="danger",
                        size="sm",
                        title="Close position"
                    )
                ], size="sm")
                row_cells.append(html.Td(actions))
            
            # Add row with appropriate styling
            row_class = ""
            if pnl_pct <= self.pnl_danger_threshold * 100:
                row_class = "table-danger"
            elif pnl_pct <= self.pnl_warning_threshold * 100:
                row_class = "table-warning"
            
            rows.append(html.Tr(row_cells, className=row_class))
        
        return dbc.Table([
            html.Thead([html.Tr([html.Th(h) for h in headers])]),
            html.Tbody(rows)
        ], striped=True, hover=True, responsive=True, size="sm")
    
    def _format_duration(self, duration: timedelta) -> str:
        """Format duration in human-readable format"""
        days = duration.days
        hours = duration.seconds // 3600
        minutes = (duration.seconds % 3600) // 60
        
        if days > 0:
            return f"{days}d {hours}h"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"
    
    def create_position_details_modal(self, position: Dict) -> html.Div:
        """Create detailed view of a single position"""
        symbol = position.get('symbol', 'Unknown')
        
        # Calculate detailed metrics
        entry_price = position.get('entry_price', 0)
        current_price = position.get('current_price', entry_price)
        quantity = position.get('quantity', 0)
        direction = position.get('direction', 'long')
        
        # P&L calculations
        if direction == 'long':
            price_change = current_price - entry_price
            price_change_pct = (price_change / entry_price * 100) if entry_price > 0 else 0
        else:
            price_change = entry_price - current_price
            price_change_pct = (price_change / entry_price * 100) if entry_price > 0 else 0
        
        unrealized_pnl = price_change * quantity
        
        # Risk metrics
        stop_loss = position.get('stop_loss')
        take_profit = position.get('take_profit')
        
        if stop_loss:
            risk_amount = abs(entry_price - stop_loss) * quantity
            risk_pct = abs(entry_price - stop_loss) / entry_price * 100
        else:
            risk_amount = None
            risk_pct = None
        
        if take_profit:
            reward_amount = abs(take_profit - entry_price) * quantity
            reward_pct = abs(take_profit - entry_price) / entry_price * 100
            risk_reward_ratio = (reward_amount / risk_amount) if risk_amount else None
        else:
            reward_amount = None
            reward_pct = None
            risk_reward_ratio = None
        
        # Create content
        content = [
            # Position overview
            dbc.Row([
                dbc.Col([
                    html.H5("Position Details"),
                    html.Hr(),
                    dbc.Row([
                        dbc.Col([
                            html.P("Direction:", className="mb-1 text-muted"),
                            html.P(direction.upper(), className="fw-bold")
                        ], width=3),
                        dbc.Col([
                            html.P("Entry Price:", className="mb-1 text-muted"),
                            html.P(f"${entry_price:.4f}", className="fw-bold")
                        ], width=3),
                        dbc.Col([
                            html.P("Current Price:", className="mb-1 text-muted"),
                            html.P(f"${current_price:.4f}", className="fw-bold")
                        ], width=3),
                        dbc.Col([
                            html.P("Quantity:", className="mb-1 text-muted"),
                            html.P(f"{quantity:.4f}", className="fw-bold")
                        ], width=3)
                    ])
                ], width=12)
            ], className="mb-3"),
            
            # P&L metrics
            dbc.Row([
                dbc.Col([
                    html.H5("Profit & Loss"),
                    html.Hr(),
                    dbc.Row([
                        dbc.Col([
                            html.P("Unrealized P&L:", className="mb-1 text-muted"),
                            html.P(
                                f"${unrealized_pnl:+.2f}",
                                className=f"fw-bold {'text-success' if unrealized_pnl > 0 else 'text-danger'}"
                            )
                        ], width=4),
                        dbc.Col([
                            html.P("P&L %:", className="mb-1 text-muted"),
                            html.P(
                                f"{price_change_pct:+.2f}%",
                                className=f"fw-bold {'text-success' if price_change_pct > 0 else 'text-danger'}"
                            )
                        ], width=4),
                        dbc.Col([
                            html.P("Position Value:", className="mb-1 text-muted"),
                            html.P(f"${current_price * quantity:.2f}", className="fw-bold")
                        ], width=4)
                    ])
                ], width=12)
            ], className="mb-3"),
            
            # Risk management
            dbc.Row([
                dbc.Col([
                    html.H5("Risk Management"),
                    html.Hr(),
                    dbc.Row([
                        dbc.Col([
                            html.P("Stop Loss:", className="mb-1 text-muted"),
                            html.P(
                                f"${stop_loss:.4f}" if stop_loss else "Not Set",
                                className="fw-bold"
                            ),
                            html.Small(
                                f"Risk: ${risk_amount:.2f} ({risk_pct:.1f}%)" if risk_amount else "",
                                className="text-muted"
                            )
                        ], width=4),
                        dbc.Col([
                            html.P("Take Profit:", className="mb-1 text-muted"),
                            html.P(
                                f"${take_profit:.4f}" if take_profit else "Not Set",
                                className="fw-bold"
                            ),
                            html.Small(
                                f"Reward: ${reward_amount:.2f} ({reward_pct:.1f}%)" if reward_amount else "",
                                className="text-muted"
                            )
                        ], width=4),
                        dbc.Col([
                            html.P("Risk/Reward:", className="mb-1 text-muted"),
                            html.P(
                                f"1:{risk_reward_ratio:.2f}" if risk_reward_ratio else "N/A",
                                className="fw-bold"
                            )
                        ], width=4)
                    ])
                ], width=12)
            ], className="mb-3"),
            
            # Additional info
            dbc.Row([
                dbc.Col([
                    html.H5("Additional Information"),
                    html.Hr(),
                    dbc.Row([
                        dbc.Col([
                            html.P("Strategy:", className="mb-1 text-muted"),
                            html.P(position.get('strategy', 'Manual'), className="fw-bold")
                        ], width=3),
                        dbc.Col([
                            html.P("Entry Time:", className="mb-1 text-muted"),
                            html.P(
                                position.get('entry_time', 'Unknown'),
                                className="fw-bold"
                            )
                        ], width=3),
                        dbc.Col([
                            html.P("Duration:", className="mb-1 text-muted"),
                            html.P(
                                self._format_duration(
                                    datetime.now() - datetime.fromisoformat(position.get('entry_time', str(datetime.now())))
                                ),
                                className="fw-bold"
                            )
                        ], width=3),
                        dbc.Col([
                            html.P("Commission:", className="mb-1 text-muted"),
                            html.P(
                                f"${position.get('commission', 0):.2f}",
                                className="fw-bold"
                            )
                        ], width=3)
                    ])
                ], width=12)
            ])
        ]
        
        # Add position chart if enabled
        if self.show_position_chart:
            chart = self._create_position_chart(position)
            content.append(html.Hr())
            content.append(dcc.Graph(figure=chart, style={'height': '300px'}))
        
        return html.Div(content)
    
    def _create_position_chart(self, position: Dict) -> go.Figure:
        """Create a chart showing position entry, current price, SL, and TP"""
        fig = go.Figure()
        
        # Get price data
        entry_price = position.get('entry_price', 0)
        current_price = position.get('current_price', entry_price)
        stop_loss = position.get('stop_loss')
        take_profit = position.get('take_profit')
        
        # Determine price range
        prices = [entry_price, current_price]
        if stop_loss:
            prices.append(stop_loss)
        if take_profit:
            prices.append(take_profit)
        
        min_price = min(prices) * 0.98
        max_price = max(prices) * 1.02
        
        # Add entry line
        fig.add_hline(
            y=entry_price,
            line_dash="solid",
            line_color="blue",
            annotation_text=f"Entry: ${entry_price:.4f}",
            annotation_position="right"
        )
        
        # Add current price line
        fig.add_hline(
            y=current_price,
            line_dash="dash",
            line_color="white",
            annotation_text=f"Current: ${current_price:.4f}",
            annotation_position="right"
        )
        
        # Add stop loss if set
        if stop_loss:
            fig.add_hline(
                y=stop_loss,
                line_dash="dot",
                line_color="red",
                annotation_text=f"SL: ${stop_loss:.4f}",
                annotation_position="right"
            )
            
            # Add risk area
            fig.add_hrect(
                y0=min(entry_price, stop_loss),
                y1=max(entry_price, stop_loss),
                fillcolor="red",
                opacity=0.1,
                layer="below",
                line_width=0
            )
        
        # Add take profit if set
        if take_profit:
            fig.add_hline(
                y=take_profit,
                line_dash="dot",
                line_color="green",
                annotation_text=f"TP: ${take_profit:.4f}",
                annotation_position="right"
            )
            
            # Add profit area
            fig.add_hrect(
                y0=min(entry_price, take_profit),
                y1=max(entry_price, take_profit),
                fillcolor="green",
                opacity=0.1,
                layer="below",
                line_width=0
            )
        
        fig.update_layout(
            title=f"Position: {position.get('symbol', 'Unknown')}",
            yaxis_title="Price",
            yaxis_range=[min_price, max_price],
            xaxis_visible=False,
            showlegend=False,
            height=300,
            plot_bgcolor=self.colors['background'],
            paper_bgcolor=self.colors['background'],
            font={'color': self.colors['text']}
        )
        
        return fig
    
    def create_position_risk_analysis(self, positions: List[Dict]) -> html.Div:
        """Create risk analysis view for all positions"""
        # Calculate portfolio-level risk metrics
        total_risk = 0
        total_exposure = 0
        correlations = []
        
        for position in positions:
            # Calculate position risk
            if position.get('stop_loss'):
                position_risk = abs(
                    position.get('entry_price', 0) - position.get('stop_loss', 0)
                ) * position.get('quantity', 0)
                total_risk += position_risk
            
            # Calculate exposure
            position_exposure = position.get('current_price', position.get('entry_price', 0)) * position.get('quantity', 0)
            total_exposure += position_exposure
        
        # Create risk breakdown chart
        risk_chart = self._create_risk_breakdown_chart(positions)
        
        # Create correlation matrix if multiple positions
        correlation_matrix = None
        if len(positions) > 1:
            correlation_matrix = self._create_correlation_matrix(positions)
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    self.create_metric_card(
                        "Total Risk",
                        total_risk,
                        prefix="$"
                    )
                ], width=3),
                dbc.Col([
                    self.create_metric_card(
                        "Total Exposure",
                        total_exposure,
                        prefix="$"
                    )
                ], width=3),
                dbc.Col([
                    self.create_metric_card(
                        "Risk/Exposure",
                        (total_risk / total_exposure * 100) if total_exposure > 0 else 0,
                        suffix="%"
                    )
                ], width=3),
                dbc.Col([
                    self.create_metric_card(
                        "Positions at Risk",
                        sum(1 for p in positions if p.get('unrealized_pnl', 0) < 0),
                        suffix=f"/{len(positions)}"
                    )
                ], width=3)
            ], className="mb-3"),
            
            dcc.Graph(figure=risk_chart, style={'height': '400px'}),
            
            correlation_matrix if correlation_matrix else html.Div()
        ])
    
    def _create_risk_breakdown_chart(self, positions: List[Dict]) -> go.Figure:
        """Create risk breakdown pie chart"""
        # Calculate risk for each position
        symbols = []
        risks = []
        
        for position in positions:
            symbol = position.get('symbol', 'Unknown')
            
            if position.get('stop_loss'):
                risk = abs(
                    position.get('entry_price', 0) - position.get('stop_loss', 0)
                ) * position.get('quantity', 0)
            else:
                # Use 2% of position value as default risk if no stop loss
                risk = position.get('current_price', position.get('entry_price', 0)) * position.get('quantity', 0) * 0.02
            
            symbols.append(symbol)
            risks.append(risk)
        
        fig = go.Figure(data=[
            go.Pie(
                labels=symbols,
                values=risks,
                hole=0.3
            )
        ])
        
        fig.update_layout(
            title="Risk Distribution by Position",
            height=400
        )
        
        return fig
    
    def _create_correlation_matrix(self, positions: List[Dict]) -> dcc.Graph:
        """Create correlation matrix for positions"""
        # This would require historical price data to calculate actual correlations
        # For now, return a placeholder
        return html.Div(
            "Correlation analysis requires historical price data",
            className="text-center text-muted p-4"
        )
