import dash
import dash_bootstrap_components as dbc
from dash import html

from dashboard.graphique import GraphiqueWidget
from dashboard.indicateurs import IndicateursWidget
from dashboard.log_widget import LogWidget
from dashboard.performance_dashboard import PerformanceDashboard
from dashboard.positions_widget import PositionsWidget
from dashboard.strategy_config_widget import StrategyConfigWidget

# Config par défaut pour chaque widget (à adapter selon tes besoins)
widget_config = {}

graphique_widget = GraphiqueWidget(widget_config)
indicateurs_widget = IndicateursWidget(widget_config)
log_widget = LogWidget(widget_config)
performance_dashboard = PerformanceDashboard(widget_config)
positions_widget = PositionsWidget(widget_config)
strategy_config_widget = StrategyConfigWidget(widget_config)

# Layout principal du dashboard
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.DARKLY])

app.layout = dbc.Container([
    html.H1("Crypto Trading Dashboard", className="my-4 text-center"),
    dbc.Row([
        dbc.Col(graphique_widget.create_layout(), width=12),
    ], className="mb-4"),
    dbc.Row([
        dbc.Col(indicateurs_widget.create_layout(), width=6),
        dbc.Col(performance_dashboard.create_layout(), width=6),
    ], className="mb-4"),
    dbc.Row([
        dbc.Col(positions_widget.create_layout(), width=6),
        dbc.Col(strategy_config_widget.create_layout(), width=6),
    ], className="mb-4"),
    dbc.Row([
        dbc.Col(log_widget.create_layout(), width=12),
    ]),
], fluid=True)

if __name__ == "__main__":
    app.run(debug=True)
