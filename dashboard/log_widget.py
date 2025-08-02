"""
Log Widget - Real-time log display and filtering component
"""

import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State, callback_context
import plotly.graph_objs as go
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json

from dashboard.widgets import BaseWidget


class LogWidget(BaseWidget):
    """
    Widget for displaying and filtering system logs
    """
    
    def __init__(self, config: Dict):
        super().__init__(config)
        
        # Log settings
        self.max_logs = config.get('max_logs', 1000)
        self.auto_scroll = config.get('auto_scroll', True)
        self.show_timestamp = config.get('show_timestamp', True)
        self.show_source = config.get('show_source', True)
        
        # Log levels with colors
        self.log_levels = {
            'DEBUG': {'color': 'secondary', 'icon': 'fa-bug'},
            'INFO': {'color': 'info', 'icon': 'fa-info-circle'},
            'WARNING': {'color': 'warning', 'icon': 'fa-exclamation-triangle'},
            'ERROR': {'color': 'danger', 'icon': 'fa-times-circle'},
            'CRITICAL': {'color': 'danger', 'icon': 'fa-bomb'}
        }
        
        # Log sources
        self.log_sources = [
            'System', 'Strategy', 'DataCollection', 'OrderExecution',
            'RiskManager', 'Performance', 'WebSocket', 'API'
        ]
    
    def create_layout(self) -> html.Div:
        """Create the log widget layout"""
        return html.Div([
            # Controls
            dbc.Row([
                dbc.Col([
                    dbc.InputGroup([
                        dbc.InputGroupText(html.I(className="fas fa-search")),
                        dbc.Input(
                            id="log-search",
                            placeholder="Search logs...",
                            type="text"
                        )
                    ], size="sm")
                ], width=4),
                
                dbc.Col([
                    dcc.Dropdown(
                        id="log-level-filter",
                        options=[
                            {'label': 'All Levels', 'value': 'all'}
                        ] + [
                            {'label': level, 'value': level}
                            for level in self.log_levels.keys()
                        ],
                        value='all',
                        clearable=False,
                        style={'fontSize': '0.875rem'}
                    )
                ], width=2),
                
                dbc.Col([
                    dcc.Dropdown(
                        id="log-source-filter",
                        options=[
                            {'label': 'All Sources', 'value': 'all'}
                        ] + [
                            {'label': source, 'value': source}
                            for source in self.log_sources
                        ],
                        value='all',
                        clearable=False,
                        style={'fontSize': '0.875rem'}
                    )
                ], width=2),
                
                dbc.Col([
                    dbc.ButtonGroup([
                        dbc.Button(
                            html.I(className="fas fa-download"),
                            id="export-logs-btn",
                            color="secondary",
                            size="sm",
                            title="Export logs"
                        ),
                        dbc.Button(
                            html.I(className="fas fa-trash"),
                            id="clear-logs-btn",
                            color="secondary",
                            size="sm",
                            title="Clear logs"
                        ),
                        dbc.Button(
                            html.I(className="fas fa-pause" if self.auto_scroll else "fas fa-play"),
                            id="auto-scroll-btn",
                            color="primary" if self.auto_scroll else "secondary",
                            size="sm",
                            title="Toggle auto-scroll"
                        )
                    ])
                ], width=4, className="text-end")
            ], className="mb-3"),
            
            # Log display area
            html.Div(
                id="log-display",
                style={
                    'height': '400px',
                    'overflowY': 'auto',
                    'backgroundColor': '#1a1a1a',
                    'border': '1px solid #333',
                    'borderRadius': '4px',
                    'padding': '10px',
                    'fontFamily': 'Consolas, Monaco, monospace',
                    'fontSize': '0.875rem'
                }
            ),
            
            # Status bar
            dbc.Row([
                dbc.Col([
                    html.Small(id="log-count", className="text-muted")
                ], width=6),
                dbc.Col([
                    html.Small(id="last-update", className="text-muted text-end")
                ], width=6)
            ], className="mt-2")
        ])
    
    def create_logs_display(self, logs: List[Dict]) -> List[html.Div]:
        """Create the log entries display"""
        if not logs:
            return [self.create_empty_state("No logs to display")]
        
        log_entries = []
        
        for log in logs:
            # Parse log data
            timestamp = log.get('timestamp', '')
            level = log.get('level', 'INFO')
            message = log.get('message', '')
            source = log.get('source', 'System')
            
            # Get level styling
            level_config = self.log_levels.get(level, self.log_levels['INFO'])
            
            # Create log entry
            entry_parts = []
            
            # Timestamp
            if self.show_timestamp and timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    formatted_time = dt.strftime('%H:%M:%S.%f')[:-3]
                except:
                    formatted_time = timestamp
                
                entry_parts.append(
                    html.Span(f"[{formatted_time}]", className="text-muted me-2")
                )
            
            # Level badge
            entry_parts.append(
                html.Span([
                    html.I(className=f"fas {level_config['icon']} me-1"),
                    level
                ], className=f"badge bg-{level_config['color']} me-2")
            )
            
            # Source
            if self.show_source and source:
                entry_parts.append(
                    html.Span(f"[{source}]", className="text-info me-2")
                )
            
            # Message
            entry_parts.append(
                html.Span(message, className="text-light")
            )
            
            # Combine into log entry
            log_entry = html.Div(
                entry_parts,
                className="log-entry mb-1",
                style={'lineHeight': '1.6'}
            )
            
            log_entries.append(log_entry)
        
        return log_entries
    
    def filter_logs(self, logs: List[Dict], search_term: str = "", 
                   level_filter: str = "all", source_filter: str = "all") -> List[Dict]:
        """Filter logs based on criteria"""
        filtered_logs = logs
        
        # Filter by level
        if level_filter != "all":
            filtered_logs = [
                log for log in filtered_logs
                if log.get('level') == level_filter
            ]
        
        # Filter by source
        if source_filter != "all":
            filtered_logs = [
                log for log in filtered_logs
                if log.get('source') == source_filter
            ]
        
        # Filter by search term
        if search_term:
            search_lower = search_term.lower()
            filtered_logs = [
                log for log in filtered_logs
                if search_lower in log.get('message', '').lower() or
                   search_lower in log.get('source', '').lower()
            ]
        
        return filtered_logs
    
    def export_logs(self, logs: List[Dict], format: str = "json") -> str:
        """Export logs to specified format"""
        if format == "json":
            return json.dumps(logs, indent=2)
        
        elif format == "csv":
            df = pd.DataFrame(logs)
            return df.to_csv(index=False)
        
        elif format == "txt":
            lines = []
            for log in logs:
                timestamp = log.get('timestamp', '')
                level = log.get('level', 'INFO')
                source = log.get('source', 'System')
                message = log.get('message', '')
                
                line = f"[{timestamp}] [{level}] [{source}] {message}"
                lines.append(line)
            
            return '\n'.join(lines)
        
        return ""
    
    def create_log_statistics(self, logs: List[Dict]) -> html.Div:
        """Create statistics summary for logs"""
        if not logs:
            return html.Div()
        
        # Count by level
        level_counts = {}
        for log in logs:
            level = log.get('level', 'INFO')
            level_counts[level] = level_counts.get(level, 0) + 1
        
        # Count by source
        source_counts = {}
        for log in logs:
            source = log.get('source', 'System')
            source_counts[source] = source_counts.get(source, 0) + 1
        
        # Create statistics cards
        stats_cards = []
        
        # Level distribution
        level_badges = []
        for level, count in sorted(level_counts.items()):
            level_config = self.log_levels.get(level, self.log_levels['INFO'])
            level_badges.append(
                html.Span([
                    html.I(className=f"fas {level_config['icon']} me-1"),
                    f"{level}: {count}"
                ], className=f"badge bg-{level_config['color']} me-2")
            )
        
        stats_cards.append(
            dbc.Card([
                dbc.CardBody([
                    html.H6("Log Levels", className="card-title"),
                    html.Div(level_badges)
                ])
            ], className="mb-2")
        )
        
        # Source distribution
        source_items = []
        for source, count in sorted(source_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
            source_items.append(
                html.Div([
                    html.Span(source, className="me-2"),
                    html.Span(str(count), className="badge bg-secondary")
                ], className="d-flex justify-content-between mb-1")
            )
        
        stats_cards.append(
            dbc.Card([
                dbc.CardBody([
                    html.H6("Top Sources", className="card-title"),
                    html.Div(source_items)
                ])
            ], className="mb-2")
        )
        
        # Time distribution
        try:
            # Parse timestamps and group by hour
            time_counts = {}
            for log in logs:
                timestamp = log.get('timestamp', '')
                if timestamp:
                    dt = datetime.fromisoformat(timestamp)
                    hour = dt.hour
                    time_counts[hour] = time_counts.get(hour, 0) + 1
            
            # Find busiest hour
            if time_counts:
                busiest_hour = max(time_counts.items(), key=lambda x: x[1])
                stats_cards.append(
                    dbc.Card([
                        dbc.CardBody([
                            html.H6("Busiest Hour", className="card-title"),
                            html.Div([
                                html.H4(f"{busiest_hour[0]:02d}:00", className="mb-0"),
                                html.Small(f"{busiest_hour[1]} logs", className="text-muted")
                            ])
                        ])
                    ])
                )
        except:
            pass
        
        return dbc.Row([dbc.Col(card, width=4) for card in stats_cards])
    
    def create_real_time_log_chart(self, logs: List[Dict], 
                                  window_minutes: int = 60) -> go.Figure:
        """Create a real-time chart of log frequency"""
        import plotly.graph_objs as go
        
        # Parse logs into time bins
        now = datetime.now()
        start_time = now - timedelta(minutes=window_minutes)
        
        # Create minute bins
        bins = {}
        current = start_time
        while current <= now:
            bins[current.strftime('%H:%M')] = {level: 0 for level in self.log_levels}
            current += timedelta(minutes=1)
        
        # Count logs per bin
        for log in logs:
            try:
                timestamp = log.get('timestamp', '')
                if timestamp:
                    dt = datetime.fromisoformat(timestamp)
                    if dt >= start_time:
                        bin_key = dt.strftime('%H:%M')
                        level = log.get('level', 'INFO')
                        if bin_key in bins and level in bins[bin_key]:
                            bins[bin_key][level] += 1
            except:
                continue
        
        # Create traces for each level
        fig = go.Figure()
        
        times = list(bins.keys())
        for level, config in self.log_levels.items():
            values = [bins[time][level] for time in times]
            
            fig.add_trace(go.Scatter(
                x=times,
                y=values,
                mode='lines',
                name=level,
                line=dict(width=2),
                stackgroup='one'
            ))
        
        fig.update_layout(
            title="Log Activity (Last Hour)",
            xaxis_title="Time",
            yaxis_title="Log Count",
            hovermode='x unified',
            showlegend=True,
            height=300
        )
        
        return fig
    
    def highlight_important_logs(self, logs: List[Dict]) -> List[Dict]:
        """Identify and highlight important log entries"""
        important_keywords = [
            'error', 'failed', 'exception', 'critical', 'warning',
            'stopped', 'crashed', 'timeout', 'rejected', 'invalid'
        ]
        
        highlighted_logs = []
        
        for log in logs:
            message = log.get('message', '').lower()
            level = log.get('level', 'INFO')
            
            # Check if log is important
            is_important = (
                level in ['ERROR', 'CRITICAL', 'WARNING'] or
                any(keyword in message for keyword in important_keywords)
            )
            
            if is_important:
                log_copy = log.copy()
                log_copy['highlighted'] = True
                highlighted_logs.append(log_copy)
        
        return highlighted_logs
