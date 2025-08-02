"""
Base widget class and common utilities for dashboard components
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objs as go
import pandas as pd
from datetime import datetime


class BaseWidget(ABC):
    """
    Abstract base class for dashboard widgets
    """
    
    def __init__(self, config: Dict):
        self.config = config
        self.theme = config.get('theme', 'dark')
        self.colors = self._get_theme_colors()
    
    def _get_theme_colors(self) -> Dict[str, str]:
        """Get color scheme based on theme"""
        if self.theme == 'dark':
            return {
                'background': '#1e1e1e',
                'text': '#e0e0e0',
                'primary': '#00d4ff',
                'success': '#00ff88',
                'danger': '#ff3860',
                'warning': '#ffdd57',
                'info': '#3298dc',
                'grid': '#333333',
                'border': '#444444'
            }
        else:
            return {
                'background': '#ffffff',
                'text': '#2c3e50',
                'primary': '#3498db',
                'success': '#27ae60',
                'danger': '#e74c3c',
                'warning': '#f39c12',
                'info': '#3498db',
                'grid': '#ecf0f1',
                'border': '#bdc3c7'
            }
    
    @abstractmethod
    def create_layout(self) -> Any:
        """Create the widget layout"""
        pass
    
    def create_card(self, title: str, content: Any, 
                   card_id: Optional[str] = None) -> dbc.Card:
        """Create a styled card component"""
        return dbc.Card([
            dbc.CardHeader(html.H5(title, className="mb-0")),
            dbc.CardBody(content)
        ], id=card_id, className="shadow-sm")
    
    def create_metric_card(self, title: str, value: Any, 
                          change: Optional[float] = None,
                          prefix: str = "", suffix: str = "") -> dbc.Col:
        """Create a metric display card"""
        # Format value
        if isinstance(value, (int, float)):
            formatted_value = f"{prefix}{value:,.2f}{suffix}"
        else:
            formatted_value = f"{prefix}{value}{suffix}"
        
        # Create change indicator
        change_indicator = None
        if change is not None:
            if change > 0:
                change_indicator = html.Span([
                    html.I(className="fas fa-arrow-up me-1"),
                    f"{change:+.2f}%"
                ], className="text-success small")
            elif change < 0:
                change_indicator = html.Span([
                    html.I(className="fas fa-arrow-down me-1"),
                    f"{change:+.2f}%"
                ], className="text-danger small")
            else:
                change_indicator = html.Span("0.00%", className="text-muted small")
        
        return dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.P(title, className="text-muted small mb-1"),
                    html.H4(formatted_value, className="mb-0"),
                    change_indicator
                ])
            ], className="text-center shadow-sm")
        ])
    
    def create_progress_bar(self, value: float, max_value: float = 100,
                           label: Optional[str] = None,
                           color: str = "primary") -> dbc.Progress:
        """Create a progress bar"""
        percentage = (value / max_value) * 100 if max_value > 0 else 0
        
        return dbc.Progress(
            value=percentage,
            label=label or f"{percentage:.1f}%",
            color=color,
            className="mb-2"
        )
    
    def create_badge(self, text: str, color: str = "primary") -> dbc.Badge:
        """Create a badge component"""
        return dbc.Badge(text, color=color, className="me-1")
    
    def create_alert(self, message: str, alert_type: str = "info",
                    dismissable: bool = True) -> dbc.Alert:
        """Create an alert component"""
        return dbc.Alert(
            message,
            color=alert_type,
            dismissable=dismissable,
            className="mb-2"
        )
    
    def format_number(self, value: float, decimals: int = 2,
                     prefix: str = "", suffix: str = "") -> str:
        """Format a number for display"""
        if value is None:
            return "N/A"
        
        if abs(value) >= 1_000_000:
            return f"{prefix}{value/1_000_000:.{decimals}f}M{suffix}"
        elif abs(value) >= 1_000:
            return f"{prefix}{value/1_000:.{decimals}f}K{suffix}"
        else:
            return f"{prefix}{value:.{decimals}f}{suffix}"
    
    def format_percentage(self, value: float, decimals: int = 2) -> str:
        """Format a percentage for display"""
        if value is None:
            return "N/A"
        return f"{value:.{decimals}f}%"
    
    def format_currency(self, value: float, currency: str = "$") -> str:
        """Format a currency value"""
        return self.format_number(value, prefix=currency)
    
    def create_empty_state(self, message: str = "No data available") -> html.Div:
        """Create an empty state display"""
        return html.Div([
            html.I(className="fas fa-inbox fa-3x text-muted mb-3"),
            html.P(message, className="text-muted")
        ], className="text-center py-5")
    
    def create_loading_state(self) -> dbc.Spinner:
        """Create a loading spinner"""
        return dbc.Spinner(
            color="primary",
            size="lg",
            className="d-flex justify-content-center my-5"
        )
    
    def create_error_state(self, error_message: str) -> dbc.Alert:
        """Create an error state display"""
        return dbc.Alert([
            html.H5("Error", className="alert-heading"),
            html.P(error_message)
        ], color="danger")
    
    def get_plot_layout(self, title: str = "", 
                       xaxis_title: str = "", 
                       yaxis_title: str = "") -> Dict:
        """Get standard plotly layout configuration"""
        return {
            'title': title,
            'xaxis': {
                'title': xaxis_title,
                'gridcolor': self.colors['grid'],
                'zerolinecolor': self.colors['grid']
            },
            'yaxis': {
                'title': yaxis_title,
                'gridcolor': self.colors['grid'],
                'zerolinecolor': self.colors['grid']
            },
            'plot_bgcolor': self.colors['background'],
            'paper_bgcolor': self.colors['background'],
            'font': {'color': self.colors['text']},
            'hovermode': 'x unified',
            'margin': {'l': 40, 'r': 40, 't': 40, 'b': 40}
        }
    
    def create_time_selector(self, selector_id: str, 
                           default_value: str = "1h") -> dcc.Dropdown:
        """Create a time range selector"""
        return dcc.Dropdown(
            id=selector_id,
            options=[
                {'label': '5 minutes', 'value': '5m'},
                {'label': '15 minutes', 'value': '15m'},
                {'label': '1 hour', 'value': '1h'},
                {'label': '4 hours', 'value': '4h'},
                {'label': '1 day', 'value': '1d'},
                {'label': '1 week', 'value': '1w'},
                {'label': '1 month', 'value': '1M'}
            ],
            value=default_value,
            clearable=False,
            style={'width': '150px'}
        )
    
    def create_table(self, data: List[Dict], 
                    columns: List[Dict[str, str]],
                    table_id: Optional[str] = None,
                    striped: bool = True,
                    hover: bool = True,
                    responsive: bool = True) -> dbc.Table:
        """Create a formatted table"""
        # Create header
        header = html.Thead([
            html.Tr([
                html.Th(col['name']) for col in columns
            ])
        ])
        
        # Create body
        rows = []
        for row_data in data:
            cells = []
            for col in columns:
                value = row_data.get(col['field'], '')
                
                # Apply formatting if specified
                if 'format' in col:
                    if col['format'] == 'currency':
                        value = self.format_currency(value)
                    elif col['format'] == 'percentage':
                        value = self.format_percentage(value)
                    elif col['format'] == 'number':
                        value = self.format_number(value)
                
                # Apply color if specified
                if 'color_field' in col:
                    color_value = row_data.get(col['color_field'], 0)
                    if color_value > 0:
                        cells.append(html.Td(value, className="text-success"))
                    elif color_value < 0:
                        cells.append(html.Td(value, className="text-danger"))
                    else:
                        cells.append(html.Td(value))
                else:
                    cells.append(html.Td(value))
            
            rows.append(html.Tr(cells))
        
        body = html.Tbody(rows)
        
        return dbc.Table(
            [header, body],
            id=table_id,
            striped=striped,
            hover=hover,
            responsive=responsive,
            className="mb-0"
        )


class ChartWidget(BaseWidget):
    """Base class for chart widgets"""
    
    def create_line_chart(self, df: pd.DataFrame, 
                         y_columns: List[str],
                         x_column: str = 'timestamp',
                         title: str = "") -> go.Figure:
        """Create a line chart"""
        fig = go.Figure()
        
        colors = ['#00d4ff', '#00ff88', '#ff3860', '#ffdd57', '#3298dc']
        
        for i, col in enumerate(y_columns):
            fig.add_trace(go.Scatter(
                x=df[x_column],
                y=df[col],
                mode='lines',
                name=col,
                line=dict(color=colors[i % len(colors)], width=2)
            ))
        
        fig.update_layout(self.get_plot_layout(title=title))
        return fig
    
    def create_bar_chart(self, df: pd.DataFrame,
                        x_column: str,
                        y_column: str,
                        title: str = "") -> go.Figure:
        """Create a bar chart"""
        fig = go.Figure([
            go.Bar(
                x=df[x_column],
                y=df[y_column],
                marker_color=self.colors['primary']
            )
        ])
        
        fig.update_layout(self.get_plot_layout(title=title))
        return fig
    
    def create_pie_chart(self, labels: List[str],
                        values: List[float],
                        title: str = "") -> go.Figure:
        """Create a pie chart"""
        fig = go.Figure([
            go.Pie(
                labels=labels,
                values=values,
                hole=0.3  # Donut chart
            )
        ])
        
        fig.update_layout(self.get_plot_layout(title=title))
        return fig
