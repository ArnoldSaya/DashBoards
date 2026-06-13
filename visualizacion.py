import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, no_update
import os

ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'
df = pd.read_csv(os.path.join(ruta, 'vector_final.csv'))
pc_cols = [c for c in df.columns if c.startswith('PC')]

wins  = df[df['radiant_win'] == 1]
loses = df[df['radiant_win'] == 0]

app = dash.Dash(__name__)

app.layout = html.Div([
    html.H2('Dota 2 — Espacio latente PCA', style={'fontFamily': 'sans-serif', 'padding': '1rem'}),

    html.Div([
        # Scatter izquierda
        html.Div([
            dcc.Graph(
                id='scatter',
                figure={
                    'data': [
                        go.Scatter(x=wins['PC1'], y=wins['PC2'], mode='markers', name='Radiant gana',
                                   marker=dict(color='#1D9E75', size=8, opacity=0.75),
                                   customdata=wins['match_id'],
                                   hovertemplate='Match %{customdata}<br>PC1: %{x:.2f}<br>PC2: %{y:.2f}<extra></extra>'),
                        go.Scatter(x=loses['PC1'], y=loses['PC2'], mode='markers', name='Radiant pierde',
                                   marker=dict(color='#E24B4A', size=8, opacity=0.75),
                                   customdata=loses['match_id'],
                                   hovertemplate='Match %{customdata}<br>PC1: %{x:.2f}<br>PC2: %{y:.2f}<extra></extra>')
                    ],
                    'layout': go.Layout(title='Haz clic en un punto', xaxis_title='PC1', yaxis_title='PC2',
                                        template='plotly_white', height=550)
                }
            )
        ], style={'width': '55%', 'display': 'inline-block', 'verticalAlign': 'top'}),

        # Panel derecha
        html.Div([
            html.Div(id='match-info', style={
                'fontFamily': 'sans-serif', 'padding': '1rem',
                'background': '#f9f9f9', 'borderRadius': '8px',
                'margin': '1rem 0.5rem', 'fontSize': '14px'
            }),
            dcc.Graph(id='bar-chart', style={'height': '460px'})
        ], style={'width': '43%', 'display': 'inline-block', 'verticalAlign': 'top'})

    ], style={'display': 'flex', 'gap': '1rem', 'padding': '0 1rem'})
])


@app.callback(
    Output('bar-chart', 'figure'),
    Output('match-info', 'children'),
    Input('scatter', 'clickData')
)
def update_bar(clickData):
    if clickData is None:
        empty = go.Figure()
        empty.update_layout(template='plotly_white',
                            annotations=[dict(text='Selecciona una partida', x=0.5, y=0.5,
                                              showarrow=False, font_size=16)])
        return empty, 'Haz clic en un punto del scatter para ver el detalle.'

    match_id = clickData['points'][0]['customdata']
    row = df[df['match_id'] == match_id].iloc[0]

    resultado = '✓ Radiant gana' if row['radiant_win'] == 1 else '✗ Radiant pierde'
    color_res = '#1D9E75' if row['radiant_win'] == 1 else '#E24B4A'

    vals   = [round(row[c], 2) for c in pc_cols]
    colors = ['#1D9E75' if v >= 0 else '#E24B4A' for v in vals]

    fig = go.Figure(go.Bar(
        x=pc_cols, y=vals,
        marker_color=colors,
        hovertemplate='%{x}: %{y:.2f}<extra></extra>'
    ))
    fig.update_layout(
        title=f'Match {match_id} — {resultado}',
        xaxis_title='Componente', yaxis_title='Valor',
        template='plotly_white',
        shapes=[dict(type='line', x0=-0.5, x1=len(pc_cols)-0.5,
                     y0=0, y1=0, line=dict(color='gray', width=1, dash='dot'))]
    )

    info = html.Div([
        html.Span(f'Match ID: {match_id}', style={'fontWeight': 'bold'}),
        html.Br(),
        html.Span(resultado, style={'color': color_res, 'fontWeight': 'bold'}),
        html.Br(),
        html.Span(f'PC1: {round(row["PC1"], 2)}  |  PC2: {round(row["PC2"], 2)}  |  PC3: {round(row["PC3"], 2)}')
    ])

    return fig, info


if __name__ == '__main__':
    app.run(debug=True)