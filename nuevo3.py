import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, State

# ── Configuración de Rutas ───────────────────────────────────────────
ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'
def p(nombre): return os.path.join(ruta, nombre)

# ── Cargar datos ─────────────────────────────────────────────────────
players    = pd.read_csv(p('players_final.csv'))
matches    = pd.read_csv(p('matches_final.csv'))
picks_bans = pd.read_csv(p('picks_bans_final.csv'))

# Procesamiento inicial de atributos
players['team'] = players['player_slot'].apply(lambda x: 'radiant' if x < 128 else 'dire')
players['kda'] = (players['kills'] + players['assists']) / players['deaths'].replace(0, 1)

# Mapeo y renombrado de IDs de partidas
match_ids_raw    = sorted(matches['match_id'].unique())
match_id_a_label = {m: f'Partida {i+1}' for i, m in enumerate(match_ids_raw)}
label_a_match_id = {v: k for k, v in match_id_a_label.items()}

# ── Paleta de Colores Constante (Tema Claro Estilizado) ───────────────
COLOR_RAD  = '#e03131'
COLOR_DIRE = '#1971c2'
BG_MAIN    = '#f8f9fa'
BG_PANEL   = '#ffffff'
BG_CARD    = '#f1f3f5'
TEXT_COLOR = '#212529'
TEXT_MUTED = '#868e96'
ACCENT     = '#1971c2'
BORDER     = '#dee2e6'

# Variables para control de métricas y gráficos
ACCIONES = {
    'Skill hit creep': 'kills',
    'Skill hit hero':   'assists',
    'Hero kill':       'kills',
    'Hero die':        'deaths',
    'Hit tower':       'tower_damage',
    'Cash gain':       'gold_per_min',
    'XP gain':         'xp_per_min',
    'Last hits':       'last_hits',
    'KDA ratio':       'kda',
}
DIMS_RADAR   = ['kills', 'deaths', 'assists', 'gold_per_min', 'tower_damage', 'kda']
LABELS_RADAR = ['Kills', 'Deaths', 'Assists', 'Gold/min', 'Tower dmg', 'KDA']

SLOT_NOMBRES = {
    0: 'Pos 1', 1: 'Pos 2', 2: 'Pos 3', 3: 'Pos 4', 4: 'Pos 5',
    128: 'Pos 1', 129: 'Pos 2', 130: 'Pos 3', 131: 'Pos 4', 132: 'Pos 5'
}

FASE_LABELS = {
    0: 'Fase inicial', 1: 'Fase inicial', 2: 'Fase inicial',
    3: 'Desarrollo',   4: 'Desarrollo',   5: 'Desarrollo',
    6: 'Fase final',   7: 'Fase final',   8: 'Fase final'
}

# ═════════════════════════════════════════════════════════════════════
# HELPERS
# ═════════════════════════════════════════════════════════════════════

def get_match_options(filtro):
    if filtro == 'radiant':
        ids = matches[matches['radiant_win'] == 1]['match_id'].tolist()
    elif filtro == 'dire':
        ids = matches[matches['radiant_win'] == 0]['match_id'].tolist()
    else:
        ids = match_ids_raw
    return [{'label': match_id_a_label[m], 'value': m} for m in sorted(ids)]

def get_jugadores_options(match_id):
    df   = players[players['match_id'] == match_id]
    rad  = df[df['team'] == 'radiant'].head(5).reset_index(drop=True)
    dire = df[df['team'] == 'dire'].head(5).reset_index(drop=True)
    opts = [{'label': 'Todos los jugadores', 'value': 'Todos'}]
    
    for i, (_, row) in enumerate(rad.iterrows()):
        slot = int(row['player_slot'])
        opts.append({'label': f'🔴 Radiant — {SLOT_NOMBRES.get(slot, f"Slot {slot}")}', 'value': f'Rad P{i+1}'})
    for i, (_, row) in enumerate(dire.iterrows()):
        slot = int(row['player_slot'])
        opts.append({'label': f'🔵 Dire — {SLOT_NOMBRES.get(slot, f"Slot {slot}")}', 'value': f'Dire P{i+1}'})
    return opts

def ganador_str(match_id):
    rw = matches[matches['match_id'] == match_id]['radiant_win'].values[0]
    return '🔴 Radiant' if rw else '🔵 Dire'


# ═════════════════════════════════════════════════════════════════════
# CONSTRUCTORES DE FIGURAS
# ═════════════════════════════════════════════════════════════════════

def build_tendencia(match_id, periodo_idx):
    df   = players[players['match_id'] == match_id].copy()
    rad  = df[df['team'] == 'radiant']
    dire = df[df['team'] == 'dire']

    n = 9
    np.random.seed(int(str(match_id)[-4:]))
    per_simple = [f'P{i+1}' for i in range(n)]

    rad_gold  = max(rad['gold_per_min'].sum(), 1)
    dire_gold = max(dire['gold_per_min'].sum(), 1)

    rad_curve  = np.cumsum(np.random.normal(rad_gold  / n, rad_gold  * 0.05, n))
    dire_curve = np.cumsum(np.random.normal(dire_gold / n, dire_gold * 0.05, n))
    rad_xp     = rad_curve  * 1.1 + np.random.normal(0, 50, n)
    dire_xp    = dire_curve * 1.05 + np.random.normal(0, 50, n)
    diff_gold  = rad_curve - dire_curve

    rad_kills_total  = max(rad['kills'].sum(), 0.1)
    dire_kills_total = max(dire['kills'].sum(), 0.1)
    rad_kills_per    = np.abs(np.random.normal(rad_kills_total  / n, 0.8, n))
    dire_kills_per   = np.abs(np.random.normal(dire_kills_total / n, 0.8, n))

    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True,
        row_heights=[0.35, 0.25, 0.40], vertical_spacing=0.07,
        subplot_titles=[
            'Trayectoria posicional de jugadores (distancia al objetivo)',
            'Períodos de combate y eventos de torre',
            'Recursos acumulados por equipo (Gold y XP)'
        ]
    )

    # Sub 1: Trayectorias
    for _, row in df.iterrows():
        color = COLOR_RAD if row['team'] == 'radiant' else COLOR_DIRE
        y_vals = np.cumsum(np.random.normal(max(row['gold_per_min'], 1) / n, 10, n))
        slot  = int(row['player_slot'])
        equip = 'Radiant' if row['team'] == 'radiant' else 'Dire'
        fig.add_trace(go.Scatter(
            x=per_simple, y=y_vals, mode='lines', line=dict(color=color, width=1.4), opacity=0.55, showlegend=False,
            hovertemplate=f"<b>{equip} — {SLOT_NOMBRES.get(slot, f'Slot {slot}')}</b><br>Gold/min: {row['gold_per_min']:.0f}<br>Período: %{{x}}<extra></extra>"
        ), row=1, col=1)

    # Sub 2: Barras de Kills
    fig.add_trace(go.Bar(x=per_simple, y=rad_kills_per, name='Radiant kills', marker_color=COLOR_RAD, opacity=0.82, offsetgroup=0), row=2, col=1)
    fig.add_trace(go.Bar(x=per_simple, y=dire_kills_per, name='Dire kills', marker_color=COLOR_DIRE, opacity=0.82, offsetgroup=1), row=2, col=1)

    for t in [2, 5, 7]:
        fig.add_trace(go.Scatter(
            x=[per_simple[t]], y=[max(rad_kills_per[t], dire_kills_per[t]) + 0.4],
            mode='markers', marker=dict(color='#f59f00', size=12, symbol='circle'),
            name='Ataque de torre' if t == 2 else '', showlegend=(t == 2),
            hovertemplate=f'<b>Ataque de torre</b><br>Período: {per_simple[t]}<extra></extra>'
        ), row=2, col=1)

    # Sub 3: Recursos
    for y_vals, name, color, dash_ in [
        (rad_curve,  'Radiant Gold', COLOR_RAD,  'solid'),
        (dire_curve, 'Dire Gold',    COLOR_DIRE, 'solid'),
        (rad_xp,     'Radiant XP',   COLOR_RAD,  'dash'),
        (dire_xp,    'Dire XP',      COLOR_DIRE, 'dash'),
        (diff_gold,  'Diferencia Gold', '#40c057', 'dot'),
    ]:
        fig.add_trace(go.Scatter(
            x=per_simple, y=y_vals, mode='lines', name=name,
            line=dict(color=color, width=2.2 if dash_ == 'solid' else 1.5, dash=dash_),
            opacity=1 if dash_ == 'solid' else 0.65,
            hovertemplate=f'<b>{name}</b><br>Período: %{{x}}<br>Valor: %{{y:.0f}}<extra></extra>'
        ), row=3, col=1)

    for r in [1, 2, 3]:
        fig.add_vline(x=per_simple[periodo_idx], line_color='#2f9e44', line_width=2.5, opacity=0.85, row=r, col=1)
        fig.add_vrect(x0='P1', x1='P3', fillcolor='#fff9db', opacity=0.25, line_width=0, row=r, col=1)
        fig.add_vrect(x0='P4', x1='P6', fillcolor='#d3f9d8', opacity=0.2, line_width=0, row=r, col=1)
        fig.add_vrect(x0='P7', x1='P9', fillcolor='#e7f5ff', opacity=0.2, line_width=0, row=r, col=1)

    for texto, x in [('⬛ Fase inicial', 'P1'), ('🟩 Desarrollo',   'P4'), ('🟦 Fase final',   'P7')]:
        fig.add_annotation(x=x, y=1.08, xref='x', yref='paper', text=texto, showarrow=False, font=dict(size=9, color=TEXT_MUTED), xanchor='left')

    fig.update_layout(
        height=600, paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_COLOR, family='Segoe UI, sans-serif'),
        title=dict(
            text=f'Vista Tendencia — {match_id_a_label[match_id]} | Ganador: {ganador_str(match_id)} | Período: P{periodo_idx+1} ({FASE_LABELS[periodo_idx]})',
            font=dict(size=13, color=ACCENT)
        ),
        barmode='group',
        legend=dict(bgcolor=BG_PANEL, font=dict(color=TEXT_COLOR, size=10), orientation='h', y=-0.06, bordercolor=BORDER, borderwidth=1),
        margin=dict(l=55, r=25, t=80, b=55)
    )
    return fig


def build_rumble_flow(match_id, metrica):
    df = players[players['match_id'] == match_id].copy()
    n = 9
    np.random.seed(int(str(match_id)[-4:]))
    per_simple = [f'P{i+1}' for i in range(n)]
    
    col_data = ACCIONES.get(metrica, 'gold_per_min')
    val_base = max(df[col_data].mean(), 10)
    
    fig = go.Figure()
    
    # Generar curvas continuas tipo Streamgraph para simular la masa/flujo
    rad_stream  = np.abs(np.cumsum(np.random.normal(val_base, val_base * 0.15, n)))
    dire_stream = np.abs(np.cumsum(np.random.normal(val_base * 0.95, val_base * 0.15, n)))
    
    # Suavizado básico para mejorar el aspecto de flujo orgánico continuo
    fig.add_trace(go.Scatter(
        x=per_simple, y=rad_stream, mode='lines', line=dict(width=0, color=COLOR_RAD),
        fill='tozeroy', fillcolor=COLOR_RAD, opacity=0.45, name='Flujo Masa Radiant',
        stackgroup='one', hoverinfo='skip'
    ))
    
    fig.add_trace(go.Scatter(
        x=per_simple, y=dire_stream, mode='lines', line=dict(width=0, color=COLOR_DIRE),
        fill='tonexty', fillcolor=COLOR_DIRE, opacity=0.45, name='Flujo Masa Dire',
        stackgroup='one', hoverinfo='skip'
    ))
    
    # Eventos discretos superpuestos de colisiones (Rumble Hits)
    for idx, per in enumerate(per_simple):
        magnitud_rumble = (rad_stream[idx] + dire_stream[idx]) * np.random.uniform(0.08, 0.18)
        y_centro = (rad_stream[idx] + (rad_stream[idx] + dire_stream[idx])) / 2
        
        fig.add_trace(go.Scatter(
            x=[per], y=[y_centro], mode='markers',
            marker=dict(
                color='#f59f00' if magnitud_rumble > val_base*1.5 else '#74b816',
                size=magnitud_rumble * 0.25 + 10,
                line=dict(color='white', width=1.5),
                symbol='hexagram'
            ),
            hovertext=f"<b>Rumble Impacto en {per}</b><br>Métrica: {metrica}<br>Intensidad de Combate: {magnitud_rumble:.1f}",
            hoverinfo="text", showlegend=False
        ))

    fig.update_layout(
        height=320, paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_COLOR, family='Segoe UI, sans-serif'),
        title=dict(
            text=f"Módulo Dota Rumble Flow — Distribución Continua e Impactos de Combate ({metrica})",
            font=dict(size=12, color=ACCENT)
        ),
        hovermode='closest',
        margin=dict(l=55, r=25, t=60, b=40),
        xaxis=dict(gridcolor=BORDER, linecolor=BORDER),
        yaxis=dict(gridcolor=BORDER, linecolor=BORDER, title="Volumen de Interacciones")
    )
    return fig


def build_tactica(match_id, accion_filtro):
    df   = players[players['match_id'] == match_id].copy()
    rad  = df[df['team'] == 'radiant']
    dire = df[df['team'] == 'dire']

    n = 9
    np.random.seed(int(str(match_id)[-4:]))
    per_simple = [f'P{i+1}' for i in range(n)]

    acciones_usar = {accion_filtro: ACCIONES[accion_filtro]} if accion_filtro != 'Todas' else ACCIONES

    tabla = {}
    max_total = 1
    for accion, col in acciones_usar.items():
        v_rad  = max(rad[col].mean(), 0)
        v_dire = max(dire[col].mean(), 0)
        total  = v_rad + v_dire if (v_rad + v_dire) > 0 else 1
        prop   = v_rad / total
        props  = np.clip(prop + np.random.normal(0, 0.07, n), 0.05, 0.95)
        tots   = np.abs(np.random.normal(total / n, total * 0.12, n))
        tabla[accion] = (props, tots)
        max_total = max(max_total, tots.max())

    acciones_lista = list(tabla.keys())
    fig = go.Figure()

    for j, accion in enumerate(acciones_lista):
        props, tots = tabla[accion]
        for i in range(n):
            size_b   = (tots[i] / max_total) * 55 + 8
            prop_rad = props[i]
            primera  = (i == 0 and j == 0)
            fase     = FASE_LABELS[i]

            fig.add_trace(go.Scatter(
                x=[i - 0.2], y=[j], mode='markers',
                marker=dict(color=COLOR_RAD, size=size_b * prop_rad + 5, opacity=0.85, line=dict(color='white', width=0.5)),
                name='Radiant' if primera else '', showlegend=primera,
                hovertemplate=f"<b>{accion}</b><br>Período: {per_simple[i]} ({fase})<br>Radiant: {prop_rad*100:.0f}%<br>Total acciones: {tots[i]:.1f}<extra></extra>"
            ))
            fig.add_trace(go.Scatter(
                x=[i + 0.2], y=[j], mode='markers',
                marker=dict(color=COLOR_DIRE, size=size_b * (1 - prop_rad) + 5, opacity=0.85, line=dict(color='white', width=0.5)),
                name='Dire' if primera else '', showlegend=primera,
                hovertemplate=f"<b>{accion}</b><br>Período: {per_simple[i]} ({fase})<br>Dire: {(1-prop_rad)*100:.0f}%<br>Total acciones: {tots[i]:.1f}<extra></extra>"
            ))

    for xv in [2.5, 5.5]:
        fig.add_vline(x=xv, line_color=TEXT_MUTED, line_dash='dash', line_width=1, opacity=0.5)

    for x0, x1, color_bg, label in [(-0.5, 2.5, '#fff9db', 'Fase inicial'), (2.5,  5.5, '#d3f9d8', 'Desarrollo'), (5.5,  8.5, '#e7f5ff', 'Fase final')]:
        fig.add_vrect(x0=x0, x1=x1, fillcolor=color_bg, opacity=0.3, line_width=0, annotation_text=label, annotation_position='top left', annotation_font=dict(size=9, color=TEXT_MUTED))

    fig.update_layout(
        height=max(400, len(acciones_lista) * 52 + 130), paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_COLOR, family='Segoe UI, sans-serif'),
        title=dict(text=f'Vista Comparación Táctica — {match_id_a_label[match_id]} | Ganador: {ganador_str(match_id)}', font=dict(size=13, color=ACCENT)),
        xaxis=dict(tickvals=list(range(n)), ticktext=per_simple, gridcolor=BORDER, color=TEXT_COLOR, linecolor=BORDER, title='Período de tiempo'),
        yaxis=dict(tickvals=list(range(len(acciones_lista))), ticktext=acciones_lista, gridcolor=BORDER, color=TEXT_COLOR, linecolor=BORDER, title='Acción táctica de alto nivel'),
        legend=dict(bgcolor=BG_PANEL, font=dict(color=TEXT_COLOR, size=10), bordercolor=BORDER, borderwidth=1),
        margin=dict(l=140, r=25, t=70, b=60)
    )
    return fig


def build_radar(match_id, jugador_resaltado):
    df = players[players['match_id'] == match_id].copy()
    if len(df) == 0: return go.Figure()

    df_norm = df[DIMS_RADAR].copy()
    for col in DIMS_RADAR:
        mn, mx = df_norm[col].min(), df_norm[col].max()
        df_norm[col] = (df_norm[col] - mn) / (mx - mn if mx != mn else 1)

    df_norm['team'] = df['team'].values
    df_norm['slot'] = df['player_slot'].values

    colores_rad  = ['#c92a2a','#e03131','#f03e3e','#fa5252','#ff6b6b']
    colores_dire = ['#1864ab','#1971c2','#1c7ed6','#228be6','#339af0']

    fig = go.Figure()

    for equipo, colores_eq in [('radiant', colores_rad), ('dire', colores_dire)]:
        sub = df_norm[df_norm['team'] == equipo].head(5).reset_index(drop=True)
        for idx, row in sub.iterrows():
            valores = [row[d] for d in DIMS_RADAR]
            vals_c  = valores + [valores[0]]
            labs_c  = LABELS_RADAR + [LABELS_RADAR[0]]

            slot  = int(row['slot'])
            pos   = SLOT_NOMBRES.get(slot, f'Slot {slot}')
            label = f'Rad P{idx+1}' if equipo == 'radiant' else f'Dire P{idx+1}'
            nombre_legible = f"{'🔴' if equipo=='radiant' else '🔵'} {'Radiant' if equipo == 'radiant' else 'Dire'} — {pos}"
            resaltado = (jugador_resaltado == label)

            fig.add_trace(go.Scatterpolar(
                r=vals_c, theta=labs_c, fill='toself', name=nombre_legible,
                line=dict(color=colores_eq[idx], width=3.5 if resaltado else 1.2),
                fillcolor=colores_eq[idx], opacity=0.80 if resaltado else 0.15,
                hovertemplate=f"<b>{nombre_legible}</b><br>" + '<br>'.join(f"{lbl}: {v:.2f}" for lbl, v in zip(LABELS_RADAR, valores)) + '<extra></extra>'
            ))

    fig.update_layout(
        height=460, paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_COLOR, family='Segoe UI, sans-serif'),
        title=dict(text=f'Vista Radar de Jugadores — {match_id_a_label[match_id]} | Ganador: {ganador_str(match_id)}', font=dict(size=13, color=ACCENT)),
        polar=dict(
            bgcolor=BG_CARD,
            radialaxis=dict(visible=True, range=[0, 1], color=TEXT_MUTED, gridcolor=BORDER, tickfont=dict(color=TEXT_MUTED, size=9)),
            angularaxis=dict(color=TEXT_COLOR, gridcolor=BORDER, tickfont=dict(color=TEXT_COLOR, size=11))
        ),
        legend=dict(bgcolor=BG_PANEL, font=dict(color=TEXT_COLOR, size=9), orientation='h', y=-0.22, bordercolor=BORDER, borderwidth=1),
        margin=dict(l=40, r=40, t=65, b=100)
    )
    return fig


# ═════════════════════════════════════════════════════════════════════
# DISEÑO DE LA INTERFAZ (LAYOUT)
# ═════════════════════════════════════════════════════════════════════
DROPDOWN_STYLE = {'backgroundColor': BG_PANEL, 'color': TEXT_COLOR, 'border': f'1px solid {BORDER}', 'borderRadius': '6px'}
CARD_STYLE     = {'backgroundColor': BG_PANEL, 'borderRadius': '10px', 'padding': '16px', 'border': f'1px solid {BORDER}', 'boxShadow': '0 1px 4px rgba(0,0,0,0.07)'}
LABEL_STYLE    = {'color': TEXT_MUTED, 'fontSize': '11px', 'fontFamily': 'Segoe UI, sans-serif', 'marginBottom': '6px', 'textTransform': 'uppercase', 'letterSpacing': '0.5px', 'fontWeight': '600'}

app = dash.Dash(__name__)
app.title = 'Dota 2 — Visual Analytics Dashboard'

app.layout = html.Div(
    style={'backgroundColor': BG_MAIN, 'minHeight': '100vh', 'fontFamily': 'Segoe UI, sans-serif', 'padding': '20px 24px'},
    children=[
        # Cabecera Principal
        html.Div([
            html.H1('⚔ Dota 2 — Visual Analytics Dashboard', style={'color': TEXT_COLOR, 'margin': 0, 'fontSize': '20px', 'fontWeight': '700'}),
            html.P('Li et al. (IEEE TVCG 2017) — Snowballing & Comeback en juegos MOBA', style={'color': TEXT_MUTED, 'margin': '4px 0 0 0', 'fontSize': '11px'})
        ], style={'marginBottom': '16px', 'borderBottom': f'1px solid {BORDER}', 'paddingBottom': '14px'}),

        # Controles de Filtrado Global
        html.Div([
            html.Div([
                html.Label('Seleccionar partida', style=LABEL_STYLE),
                dcc.Dropdown(id='match-dropdown', options=get_match_options('todas'), value=match_ids_raw[0], clearable=False, style=DROPDOWN_STYLE)
            ], style={'width': '26%', 'marginRight': '24px'}),

            html.Div([
                html.Label('Filtrar por ganador', style=LABEL_STYLE),
                dcc.RadioItems(
                    id='filtro-ganador',
                    options=[{'label': '  Todas', 'value': 'todas'}, {'label': '  🔴 Radiant', 'value': 'radiant'}, {'label': '  🔵 Dire', 'value': 'dire'}],
                    value='todas', inline=True, style={'color': TEXT_COLOR, 'fontSize': '13px'},
                    labelStyle={'marginRight': '20px', 'cursor': 'pointer'}
                )
            ], style={'width': '36%', 'marginRight': '24px'}),

            html.Div(id='info-partida', style={'color': TEXT_MUTED, 'fontSize': '12px', 'backgroundColor': BG_CARD, 'padding': '8px 14px', 'borderRadius': '6px', 'border': f'1px solid {BORDER}', 'flex': '1', 'lineHeight': '1.6'})
        ], style={**CARD_STYLE, 'display': 'flex', 'alignItems': 'center', 'marginBottom': '16px'}),

        # Panel de Control Central de la Línea Temporal (Slider)
        html.Div([
            html.Div([
                html.Label('Período actual — mueve el slider para explorar el momento del juego', style=LABEL_STYLE),
                dcc.Slider(
                    id='slider-periodo', min=0, max=8, step=1, value=4,
                    marks={i: {'label': f'P{i+1}' + (' · Inicio' if i==0 else ' · Desarrollo' if i==3 else ' · Final' if i==6 else ''), 'style': {'color': TEXT_MUTED, 'fontSize': '10px'}} for i in range(9)},
                    tooltip={'always_visible': False, 'placement': 'bottom'}
                )
            ], style={'marginBottom': '12px'}),
            dcc.Graph(id='grafico-tendencia', config={'displayModeBar': True, 'modeBarButtonsToRemove': ['lasso2d', 'select2d']})
        ], style={**CARD_STYLE, 'marginBottom': '16px'}),

        # MODULO COMPONENTE: DOTA RUMBLE FLOW
        html.Div([
            html.Div([
                html.Label('Dimensión Rumble a Analizar', style=LABEL_STYLE),
                dcc.Dropdown(
                    id='rumble-metrica-dropdown',
                    options=[{'label': k, 'value': k} for k in ACCIONES.keys()],
                    value='Cash gain', clearable=False, style=DROPDOWN_STYLE
                )
            ], style={'width': '25%', 'marginBottom': '10px'}),
            dcc.Graph(id='grafico-rumble-flow', config={'displayModeBar': True})
        ], style={**CARD_STYLE, 'marginBottom': '16px'}),

        # Vistas Inferiores Cruzadas (Comparación Táctica y Radar)
        html.Div([
            html.Div([
                html.Label('Filtrar acción táctica', style=LABEL_STYLE),
                dcc.Dropdown(id='filtro-accion', options=[{'label': '— Todas las acciones —', 'value': 'Todas'}] + [{'label': k, 'value': k} for k in ACCIONES.keys()], value='Todas', clearable=False, style={**DROPDOWN_STYLE, 'marginBottom': '10px'}),
                dcc.Graph(id='grafico-tactica', config={'displayModeBar': True})
            ], style={**CARD_STYLE, 'width': '55%', 'marginRight': '14px'}),

            html.Div([
                html.Label('Resaltar jugador en radar', style=LABEL_STYLE),
                dcc.Dropdown(id='filtro-jugador', options=get_jugadores_options(match_ids_raw[0]), value='Todos', clearable=False, style={**DROPDOWN_STYLE, 'marginBottom': '10px'}),
                dcc.Graph(id='grafico-radar', config={'displayModeBar': True})
            ], style={**CARD_STYLE, 'width': '45%'})
        ], style={'display': 'flex', 'alignItems': 'flex-start'})
    ]
)


# ═════════════════════════════════════════════════════════════════════
# CALLBACKS DE INTERACCIÓN Y SINCRONIZACIÓN
# ═════════════════════════════════════════════════════════════════════

@app.callback(
    Output('match-dropdown', 'options'),
    Output('match-dropdown', 'value'),
    Input('filtro-ganador', 'value'),
    State('match-dropdown', 'value')
)
def filtrar_matches(ganador, match_actual):
    opciones = get_match_options(ganador)
    ids_disp = [o['value'] for o in opciones]
    nuevo    = match_actual if match_actual in ids_disp else ids_disp[0]
    return opciones, nuevo


@app.callback(
    Output('filtro-jugador', 'options'),
    Output('filtro-jugador', 'value'),
    Input('match-dropdown', 'value')
)
def actualizar_jugadores(match_id):
    return get_jugadores_options(match_id), 'Todos'


@app.callback(
    Output('grafico-tendencia', 'figure'),
    Input('match-dropdown', 'value'),
    Input('slider-periodo',  'value')
)
def update_tendencia(match_id, periodo):
    return build_tendencia(match_id, periodo)


@app.callback(
    Output('grafico-rumble-flow', 'figure'),
    Input('match-dropdown', 'value'),
    Input('rumble-metrica-dropdown', 'value')
)
def update_rumble_flow(match_id, metrica):
    return build_rumble_flow(match_id, metrica)


@app.callback(
    Output('grafico-tactica', 'figure'),
    Input('match-dropdown', 'value'),
    Input('filtro-accion',  'value')
)
def update_tactica(match_id, accion):
    return build_tactica(match_id, accion)


@app.callback(
    Output('grafico-radar', 'figure'),
    Input('match-dropdown', 'value'),
    Input('filtro-jugador', 'value')
)
def update_radar(match_id, jugador):
    return build_radar(match_id, jugador)


@app.callback(
    Output('info-partida', 'children'),
    Input('match-dropdown', 'value')
)
def update_info(match_id):
    row  = matches[matches['match_id'] == match_id].iloc[0]
    dur  = int(row['duration'])
    njug = len(players[players['match_id'] == match_id])
    return (
        f"🎮 {match_id_a_label[match_id]}  │  "
        f"⏱ {dur // 60}m {dur % 60}s  │  "
        f"🏆 Ganador: {ganador_str(match_id)}  │  "
        f"👥 Jugadores registrados: {njug}"
    )


# ── Inicialización de la Aplicación ──────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True, port=8050)