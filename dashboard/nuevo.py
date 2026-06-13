import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import os

# ── Ruta portable para PC y nube ─────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ruta_data = os.path.join(BASE_DIR, "data")

# ── Cargar datos ─────────────────────────────────────────────────
@st.cache_data
def cargar_datos():
    players_df = pd.read_csv(os.path.join(ruta_data, "players_final.csv"))
    matches_df = pd.read_csv(os.path.join(ruta_data, "matches_final.csv"))
    picks_bans_df = pd.read_csv(os.path.join(ruta_data, "picks_bans_final.csv"))
    
    players_df['team'] = players_df['player_slot'].apply(lambda x: 'radiant' if x < 128 else 'dire')
    players_df['kda'] = (players_df['kills'] + players_df['assists']) / players_df['deaths'].replace(0, 1)
    
    return players_df, matches_df, picks_bans_df

players, matches, picks_bans = cargar_datos()

# ── Mapeos globales ──────────────────────────────────────────────
match_ids_raw = sorted(matches['match_id'].unique())
match_id_a_label = {m: f'Partida {i+1}' for i, m in enumerate(match_ids_raw)}

# ── Colores y Configuraciones Estáticas ─────────────────────────
COLOR_RAD  = '#e03131'
COLOR_DIRE = '#1971c2'
BG_PANEL   = '#ffffff'
BG_CARD    = '#f1f3f5'
TEXT_COLOR = '#212529'
TEXT_MUTED = '#868e96'
ACCENT     = '#1971c2'
BORDER     = '#dee2e6'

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

# ════════════════════════════════════════════════════════════════
# HELPERS
# ════════════════════════════════════════════════════════════════

def get_match_options(filtro):
    if filtro == '🔴 Radiant':
        ids = matches[matches['radiant_win'] == 1]['match_id'].tolist()
    elif filtro == '🔵 Dire':
        ids = matches[matches['radiant_win'] == 0]['match_id'].tolist()
    else:
        ids = match_ids_raw
    return sorted(ids)

def get_jugadores_options(match_id):
    df   = players[players['match_id'] == match_id]
    rad  = df[df['team'] == 'radiant'].head(5).reset_index(drop=True)
    dire = df[df['team'] == 'dire'].head(5).reset_index(drop=True)
    
    opts_labels = ['Todos los jugadores']
    opts_values = ['Todos']
    
    for i, (_, row) in enumerate(rad.iterrows()):
        slot = int(row['player_slot'])
        opts_labels.append(f'🔴 Radiant — {SLOT_NOMBRES.get(slot, f"Slot {slot}")}')
        opts_values.append(f'Rad P{i+1}')
    for i, (_, row) in enumerate(dire.iterrows()):
        slot = int(row['player_slot'])
        opts_labels.append(f'🔵 Dire — {SLOT_NOMBRES.get(slot, f"Slot {slot}")}')
        opts_values.append(f'Dire P{i+1}')
        
    return opts_labels, opts_values

def ganador_str(match_id):
    rw = matches[matches['match_id'] == match_id]['radiant_win'].values[0]
    return '🔴 Radiant' if rw else '🔵 Dire'


# ════════════════════════════════════════════════════════════════
# GRÁFICOS (Se mantienen tus funciones intactas)
# ════════════════════════════════════════════════════════════════
def build_tendencia(match_id, periodo_idx):
    df   = players[players['match_id'] == match_id].copy()
    rad  = df[df['team'] == 'radiant']
    dire = df[df['team'] == 'dire']

    n  = 9
    np.random.seed(int(str(match_id)[-4:]))

    per_labels = ['P1<br><sub>Inicio</sub>', 'P2<br><sub>Inicio</sub>', 'P3<br><sub>Inicio</sub>',
                  'P4<br><sub>Desarrollo</sub>', 'P5<br><sub>Desarrollo</sub>', 'P6<br><sub>Desarrollo</sub>',
                  'P7<br><sub>Final</sub>', 'P8<br><sub>Final</sub>', 'P9<br><sub>Final</sub>']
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
        rows=3, cols=1,
        shared_xaxes=True,
        row_heights=[0.35, 0.25, 0.40],
        vertical_spacing=0.07,
        subplot_titles=[
            'Trayectoria posicional de jugadores (distancia al objetivo)',
            'Períodos de combate y eventos de torre',
            'Recursos acumulados por equipo (Gold y XP)'
        ]
    )

    for _, row in df.iterrows():
        color = COLOR_RAD if row['team'] == 'radiant' else COLOR_DIRE
        y_vals = np.cumsum(np.random.normal(max(row['gold_per_min'], 1) / n, 10, n))
        slot  = int(row['player_slot'])
        equip = 'Radiant' if row['team'] == 'radiant' else 'Dire'
        fig.add_trace(go.Scatter(
            x=per_simple, y=y_vals, mode='lines',
            line=dict(color=color, width=1.4), opacity=0.55, showlegend=False,
            hovertemplate=(f"<b>{equip} — {SLOT_NOMBRES.get(slot, f'Slot {slot}')}</b><br>"
                           f"Gold/min: {row['gold_per_min']:.0f}<br>Período: %{{x}}<extra></extra>")
        ), row=1, col=1)

    fig.add_trace(go.Bar(
        x=per_simple, y=rad_kills_per, name='Radiant kills', marker_color=COLOR_RAD,
        opacity=0.82, offsetgroup=0, hovertemplate='<b>Radiant kills</b><br>Período: %{x}<br>Valor: %{y:.1f}<extra></extra>'
    ), row=2, col=1)
    fig.add_trace(go.Bar(
        x=per_simple, y=dire_kills_per, name='Dire kills', marker_color=COLOR_DIRE,
        opacity=0.82, offsetgroup=1, hovertemplate='<b>Dire kills</b><br>Período: %{x}<br>Valor: %{y:.1f}<extra></extra>'
    ), row=2, col=1)

    for t in [2, 5, 7]:
        fig.add_trace(go.Scatter(
            x=[per_simple[t]], y=[max(rad_kills_per[t], dire_kills_per[t]) + 0.4],
            mode='markers', marker=dict(color='#f59f00', size=12, symbol='circle'),
            name='Ataque de torre' if t == 2 else '', showlegend=(t == 2),
            hovertemplate=f'<b>Ataque de torre</b><br>Período: {per_simple[t]}<extra></extra>'
        ), row=2, col=1)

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

    for texto, x in [('⬛ Fase inicial', 'P1'), ('🟩 Desarrollo', 'P4'), ('🟦 Fase final', 'P7')]:
        fig.add_annotation(x=x, y=1.08, xref='x', yref='paper', text=texto, showarrow=False,
                           font=dict(size=9, color=TEXT_MUTED), xanchor='left')

    radiant_win = matches[matches['match_id'] == match_id]['radiant_win'].values[0]
    ganador = '🔴 Radiant' if radiant_win else '🔵 Dire'

    fig.update_layout(
        height=600, paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_COLOR, family='Segoe UI, sans-serif'),
        title=dict(
            text=(f'Vista Tendencia — {match_id_a_label[match_id]} | Ganador: {ganador} | '
                  f'Período seleccionado: P{periodo_idx+1} ({FASE_LABELS[periodo_idx]})'),
            font=dict(size=13, color=ACCENT)
        ),
        barmode='group',
        legend=dict(bgcolor=BG_PANEL, font=dict(color=TEXT_COLOR, size=10), orientation='h', y=-0.06, bordercolor=BORDER, borderwidth=1),
        margin=dict(l=55, r=25, t=80, b=55)
    )
    fig.update_xaxes(gridcolor=BORDER, color=TEXT_COLOR, linecolor=BORDER)
    fig.update_yaxes(gridcolor=BORDER, color=TEXT_COLOR, linecolor=BORDER)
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
                hovertemplate=(f"<b>{accion}</b><br>Período: {per_simple[i]} ({fase})<br>"
                               f"Radiant: {prop_rad*100:.0f}%<br>Total acciones: {tots[i]:.1f}<extra></extra>")
            ))
            fig.add_trace(go.Scatter(
                x=[i + 0.2], y=[j], mode='markers',
                marker=dict(color=COLOR_DIRE, size=size_b * (1 - prop_rad) + 5, opacity=0.85, line=dict(color='white', width=0.5)),
                name='Dire' if primera else '', showlegend=primera,
                hovertemplate=(f"<b>{accion}</b><br>Período: {per_simple[i]} ({fase})<br>"
                               f"Dire: {(1-prop_rad)*100:.0f}%<br>Total acciones: {tots[i]:.1f}<extra></extra>")
            ))

    for xv in [2.5, 5.5]:
        fig.add_vline(x=xv, line_color=TEXT_MUTED, line_dash='dash', line_width=1, opacity=0.5)

    for x0, x1, color_bg, label in [(-0.5, 2.5, '#fff9db', 'Fase inicial'), (2.5, 5.5, '#d3f9d8', 'Desarrollo'), (5.5, 8.5, '#e7f5ff', 'Fase final')]:
        fig.add_vrect(x0=x0, x1=x1, fillcolor=color_bg, opacity=0.3, line_width=0, annotation_text=label,
                      annotation_position='top left', annotation_font=dict(size=9, color=TEXT_MUTED))

    n_acc = len(acciones_lista)
    fig.update_layout(
        height=max(400, n_acc * 52 + 130), paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_COLOR, family='Segoe UI, sans-serif'),
        title=dict(text=f'Vista Comparación Táctica — {match_id_a_label[match_id]} | Ganador: {ganador_str(match_id)}', font=dict(size=13, color=ACCENT)),
        xaxis=dict(tickvals=list(range(n)), ticktext=per_simple, gridcolor=BORDER, color=TEXT_COLOR, linecolor=BORDER, title='Período de tiempo'),
        yaxis=dict(tickvals=list(range(n_acc)), ticktext=acciones_lista, gridcolor=BORDER, color=TEXT_COLOR, linecolor=BORDER, title='Acción táctica de alto nivel'),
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
        rng = mx - mn if mx != mn else 1
        df_norm[col] = (df_norm[col] - mn) / rng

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
            equip_label = 'Radiant' if equipo == 'radiant' else 'Dire'
            label = f'Rad P{idx+1}'  if equipo == 'radiant' else f'Dire P{idx+1}'

            nombre_legible = f"{'🔴' if equipo=='radiant' else '🔵'} {equip_label} — {pos}"
            resaltado = (jugador_resaltado == label)

            fig.add_trace(go.Scatterpolar(
                r=vals_c, theta=labs_c, fill='toself', name=nombre_legible,
                line=dict(color=colores_eq[idx], width=3.5 if resaltado else 1.2),
                fillcolor=colores_eq[idx], opacity=0.80 if resaltado else 0.15,
                hovertemplate=(f"<b>{nombre_legible}</b><br>" + '<br>'.join(f"{lbl}: {v:.2f}" for lbl, v in zip(LABELS_RADAR, valores)) + '<extra></extra>')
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


# ════════════════════════════════════════════════════════════════
# LAYOUT CON STREAMLIT (NATIVO)
# ════════════════════════════════════════════════════════════════

st.markdown("### Li et al. (IEEE TVCG 2017) — Snowballing & Comeback en juegos MOBA")

# ── Fila de Controles Globales ───────────────────────────────────
with st.container():
    st.markdown("#### 🛠 Controles Globales")
    col1, col2 = st.columns([1, 2])
    
    with col1:
        filtro_ganador = st.radio(
            "Filtrar partidas por ganador:",
            ["Todas", "🔴 Radiant", "🔵 Dire"],
            horizontal=True
        )
    
    with col2:
        lista_partidas_ids = get_match_options(filtro_ganador)
        match_seleccionado = st.selectbox(
            "Seleccionar partida para el análisis:",
            options=lista_partidas_ids,
            format_func=lambda x: match_id_a_label.get(x, f"ID: {x}")
        )

# ── Info box resumida de la partida ──────────────────────────────
row_info = matches[matches['match_id'] == match_seleccionado].iloc[0]
dur_seg = int(row_info['duration'])
njug = len(players[players['match_id'] == match_seleccionado])

st.info(
    f"🎮 **{match_id_a_label[match_seleccionado]}** │  "
    f"⏱ {dur_seg // 60}m {dur_seg % 60}s  │  "
    f"🏆 Ganador: **{ganador_str(match_seleccionado)}** │  "
    f"👥 Jugadores: {njug}"
)

# ── Vista (a): Tendencia y Slider ────────────────────────────────
st.markdown("---")
st.markdown("#### 📈 Línea de Tendencia del Juego")

periodo_slider = st.slider(
    "Mueve el slider para explorar el momento del juego (la línea verde en el gráfico marcará el período):",
    min_value=0, max_value=8, value=4,
    format_func=lambda x: f"P{x+1} - {FASE_LABELS[x]}"
)

fig_tendencia = build_tendencia(match_seleccionado, periodo_slider)
st.plotly_chart(fig_tendencia, use_container_width=True)

# ── Vistas Inferiores Interactivas (e) y (f) ──────────────────────
st.markdown("---")
col_izq, col_der = st.columns([1.1, 0.9])

with col_izq:
    st.markdown("#### 🎯 Comparación Táctica")
    filtro_accion = st.selectbox(
        "Filtrar acción táctica de alto nivel:",
        options=['Todas'] + list(ACCIONES.keys())
    )
    fig_tactica = build_tactica(match_seleccionado, filtro_accion)
    st.plotly_chart(fig_tactica, use_container_width=True)

with col_der:
    st.markdown("#### 🕸 Radar de Jugadores")
    
    # Obtener opciones para esta partida dinámicamente
    labels_jug, values_jug = get_jugadores_options(match_seleccionado)
    
    filtro_jugador_label = st.selectbox(
        "Selecciona un jugador para destacarlo en el radar:",
        options=labels_jug
    )
    # Conseguir el valor técnico ('Rad P1', etc.) según lo que eligió el usuario
    jugador_idx = labels_jug.index(filtro_jugador_label)
    jugador_tecnico = values_jug[jugador_idx]
    
    fig_radar = build_radar(match_seleccionado, jugador_tecnico)
    st.plotly_chart(fig_radar, use_container_width=True)