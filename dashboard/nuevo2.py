import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
import os

# ── Configuración de la página (Solo si se usa de forma individual) ──
# Si este archivo se ejecuta dentro de st.navigation, puedes comentar la línea de abajo
st.set_page_config(page_title="Dota2 Rumble Flow", layout="wide")

# ── Ruta portable para PC y nube ─────────────────────────────────
# Detecta si está dentro de una subcarpeta (como /dashboards) o en la raíz
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(CURRENT_DIR) == "dashboards":
    BASE_DIR = os.path.dirname(CURRENT_DIR)
else:
    BASE_DIR = CURRENT_DIR

ruta_data = os.path.join(BASE_DIR, "data")

# ── Cargar datos con caché para optimizar rendimiento en la nube ──
@st.cache_data
def cargar_datasets():
    players_df = pd.read_csv(os.path.join(ruta_data, "players_final.csv"))
    matches_df = pd.read_csv(os.path.join(ruta_data, "matches_final.csv"))
    hero_stats_df = pd.read_csv(os.path.join(ruta_data, "hero_stats_final.csv"))
    picks_bans_df = pd.read_csv(os.path.join(ruta_data, "picks_bans_final.csv"))
    
    players_df['team'] = players_df['player_slot'].apply(lambda x: 'radiant' if x < 128 else 'dire')
    players_df['kda'] = (players_df['kills'] + players_df['assists']) / players_df['deaths'].replace(0, 1)
    
    return players_df, matches_df, hero_stats_df, picks_bans_df

try:
    players, matches, hero_stats, picks_bans = cargar_datasets()
except FileNotFoundError as e:
    st.error(f"❌ No se pudieron encontrar los archivos de datos en: {ruta_data}. Revisa la estructura de carpetas en GitHub.")
    st.stop()

match_ids_raw = sorted(matches['match_id'].unique())
match_id_a_label = {m: f'Partida {i+1}' for i, m in enumerate(match_ids_raw)}

# Roles disponibles en hero_stats
ROLE_COLS = [c for c in hero_stats.columns
             if c not in ['hero_id', 'hero_name', 'move_speed',
                          'attr_agi', 'attr_all', 'attr_int', 'attr_str',
                          'atk_Melee', 'atk_Ranged']]

# Colores de la paleta
COLOR_RAD = '#e03131'
COLOR_DIRE = '#1971c2'
BG_PANEL = '#ffffff'
BG_CARD = '#f8f9fa'
TEXT_COLOR = '#212529'
TEXT_MUTED = '#868e96'
BORDER = '#dee2e6'
ACCENT = '#1971c2'


# ════════════════════════════════════════════════════════════════
# LÓGICA DE PROCESAMIENTO Y GRAFOS
# ════════════════════════════════════════════════════════════════

def get_hero_name(hero_id):
    row = hero_stats[hero_stats['hero_id'] == hero_id]
    if len(row) > 0 and 'hero_name' in hero_stats.columns:
        return row['hero_name'].values[0]
    return f'Hero {hero_id}'

def get_hero_roles(hero_id):
    row = hero_stats[hero_stats['hero_id'] == hero_id]
    if len(row) == 0:
        return 'Desconocido'
    roles = [r for r in ROLE_COLS if row[r].values[0] == 1]
    return ', '.join(roles) if roles else 'Sin rol'

def get_hero_attr(hero_id):
    row = hero_stats[hero_stats['hero_id'] == hero_id]
    if len(row) == 0:
        return '?'
    for attr, label in [('attr_str', 'STR'), ('attr_agi', 'AGI'),
                        ('attr_int', 'INT'), ('attr_all', 'ALL')]:
        if attr in row.columns and row[attr].values[0] == 1:
            return label
    return '?'

def build_grafo(match_id):
    df = players[players['match_id'] == match_id].copy()

    picks_match = picks_bans[
        (picks_bans['match_id'] == match_id) & (picks_bans['is_pick'] == 1)
    ].copy()
    picks_match['team_name'] = picks_match['team'].map({0: 'radiant', 1: 'dire'})

    rad_df = df[df['team'] == 'radiant'].reset_index(drop=True)
    dire_df = df[df['team'] == 'dire'].reset_index(drop=True)

    nodos = []
    for _, row in rad_df.iterrows():
        slot = int(row['player_slot'])
        pick_row = picks_match[picks_match['team_name'] == 'radiant'].reset_index(drop=True)
        idx = slot
        hero_id = pick_row.iloc[idx]['hero_id'] if idx < len(pick_row) else -1

        nodos.append({
            'id': f'R{slot}', 'label': get_hero_name(hero_id), 'hero_id': hero_id,
            'team': 'radiant', 'kills': row['kills'], 'deaths': row['deaths'],
            'assists': row['assists'], 'hero_damage': row['hero_damage'],
            'net_worth': row['net_worth'], 'kda': row['kda'],
            'roles': get_hero_roles(hero_id), 'attr': get_hero_attr(hero_id),
        })

    for _, row in dire_df.iterrows():
        slot = int(row['player_slot'])
        pick_row = picks_match[picks_match['team_name'] == 'dire'].reset_index(drop=True)
        idx = slot - 128
        hero_id = pick_row.iloc[idx]['hero_id'] if idx < len(pick_row) else -1

        nodos.append({
            'id': f'D{slot}', 'label': get_hero_name(hero_id), 'hero_id': hero_id,
            'team': 'dire', 'kills': row['kills'], 'deaths': row['deaths'],
            'assists': row['assists'], 'hero_damage': row['hero_damage'],
            'net_worth': row['net_worth'], 'kda': row['kda'],
            'roles': get_hero_roles(hero_id), 'attr': get_hero_attr(hero_id),
        })

    nodos_df = pd.DataFrame(nodos)
    enlaces = []

    for _, atacante in nodos_df.iterrows():
        equipo_rival = 'dire' if atacante['team'] == 'radiant' else 'radiant'
        rivales = nodos_df[nodos_df['team'] == equipo_rival]

        total_deaths = rivales['deaths'].sum()
        pesos = np.ones(len(rivales)) / len(rivales) if total_deaths == 0 else rivales['deaths'].values / total_deaths
        dmg_total = atacante['hero_damage']

        for i, (_, rival) in enumerate(rivales.iterrows()):
            dmg = dmg_total * pesos[i]
            if dmg > 50:
                enlaces.append({
                    'source': atacante['id'], 'target': rival['id'], 'damage': dmg,
                    'source_team': atacante['team'], 'source_label': atacante['label'],
                    'target_label': rival['label'],
                })

    return nodos_df, pd.DataFrame(enlaces)

def layout_circular(nodos_df):
    pos = {}
    rad_nodes = nodos_df[nodos_df['team'] == 'radiant'].reset_index(drop=True)
    dire_nodes = nodos_df[nodos_df['team'] == 'dire'].reset_index(drop=True)

    n_rad, n_dire = len(rad_nodes), len(dire_nodes)

    for i, row in rad_nodes.iterrows():
        angle = np.pi / 2 + (np.pi / (n_rad + 1)) * (i + 1)
        pos[row['id']] = (1.8 * np.cos(angle) - 1.2, 1.8 * np.sin(angle))

    for i, row in dire_nodes.iterrows():
        angle = np.pi / 2 - (np.pi / (n_dire + 1)) * (i + 1)
        pos[row['id']] = (1.8 * np.cos(angle) + 1.2, 1.8 * np.sin(angle))

    return pos

def build_figura(match_id, dmg_min, filtro_equipo):
    nodos_df, enlaces_df = build_grafo(match_id)
    pos = layout_circular(nodos_df)

    if len(enlaces_df) == 0:
        fig = go.Figure()
        fig.update_layout(title='Sin datos de interacción', paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD)
        return fig

    # Filtrar por daño y equipo
    enlaces_df = enlaces_df[enlaces_df['damage'] >= dmg_min]
    if filtro_equipo != 'ambos':
        enlaces_df = enlaces_df[enlaces_df['source_team'] == filtro_equipo]

    max_dmg = enlaces_df['damage'].max() if len(enlaces_df) > 0 else 1
    fig = go.Figure()

    # ── Dibujar enlaces ───────────────────────────────────────────
    for _, enlace in enlaces_df.iterrows():
        src, tgt = enlace['source'], enlace['target']
        if src not in pos or tgt not in pos:
            continue

        x0, y0 = pos[src]
        x1, y1 = pos[tgt]
        grosor = 1 + (enlace['damage'] / max_dmg) * 7
        color_linea = COLOR_RAD if enlace['source_team'] == 'radiant' else COLOR_DIRE

        cx = (x0 + x1) / 2 + np.random.uniform(-0.15, 0.15)
        cy = (y0 + y1) / 2 + np.random.uniform(-0.1, 0.1)

        t = np.linspace(0, 1, 25)
        bx = (1-t)**2 * x0 + 2*(1-t)*t * cx + t**2 * x1
        by = (1-t)**2 * y0 + 2*(1-t)*t * cy + t**2 * y1

        fig.add_trace(go.Scatter(
            x=bx, y=by, mode='lines',
            line=dict(color=color_linea, width=grosor, shape='spline'),
            opacity=0.55, showlegend=False,
            hovertemplate=f"<b>{enlace['source_label']} → {enlace['target_label']}</b><br>Daño: {enlace['damage']:,.0f}<br><extra></extra>"
        ))

        # Etiquetas de daño estáticas
        mid_idx = len(bx) // 2
        fig.add_annotation(
            x=bx[mid_idx], y=by[mid_idx], text=f"{enlace['damage']:,.0f}",
            showarrow=False, font=dict(size=8, color=TEXT_MUTED),
            bgcolor='rgba(255,255,255,0.7)', borderpad=1
        )

    # ── Dibujar nodos ────────────────────────────────────────────
    for _, nodo in nodos_df.iterrows():
        if nodo['id'] not in pos:
            continue

        x, y = pos[nodo['id']]
        color = COLOR_RAD if nodo['team'] == 'radiant' else COLOR_DIRE

        max_nw, min_nw = nodos_df['net_worth'].max(), nodos_df['net_worth'].min()
        rng_nw = max_nw - min_nw if max_nw != min_nw else 1
        size = 24 + ((nodo['net_worth'] - min_nw) / rng_nw) * 24

        sym_map = {'STR': 'square', 'AGI': 'diamond', 'INT': 'circle', 'ALL': 'star', '?': 'circle'}
        simbolo = sym_map.get(nodo['attr'], 'circle')

        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode='markers+text',
            marker=dict(color=color, size=size, symbol=simbolo, line=dict(color='white', width=2)),
            text=nodo['label'], textposition='bottom center',
            textfont=dict(size=9, color=TEXT_COLOR), showlegend=False,
            hovertemplate=(
                f"<b>{nodo['label']}</b> ({nodo['attr']})<br>"
                f"K/D/A: {nodo['kills']:.0f}/{nodo['deaths']:.0f}/{nodo['assists']:.0f}<br>"
                f"Daño: {nodo['hero_damage']:,.0f}<br>NW: {nodo['net_worth']:,.0f}<extra></extra>"
            )
        ))

    # Configuración de leyendas globales fijas en Plotly
    for team, color in [('Radiant', COLOR_RAD), ('Dire', COLOR_DIRE)]:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', marker=dict(color=color, size=10), name=f'⚔ {team}'))
    for sym, label in [('square', '■ Fuerza (STR)'), ('diamond', '◆ Agilidad (AGI)'), ('circle', '● Intel (INT)')]:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', marker=dict(color='#868e96', size=9, symbol=sym), name=label))

    rw = matches[matches['match_id'] == match_id]['radiant_win'].values[0]
    ganador = '🔴 Radiant' if rw else '🔵 Dire'
    dur = int(matches[matches['match_id'] == match_id]['duration'].values[0])

    fig.update_layout(
        height=620, paper_bgcolor=BG_PANEL, plot_bgcolor=BG_CARD,
        title=dict(text=f'Dota2 Rumble Flow — Ganador: {ganador} ({dur//60}m {dur%60}s)', font=dict(size=14, color=ACCENT)),
        xaxis=dict(visible=False, range=[-4, 4]), yaxis=dict(visible=False, range=[-3, 3], scaleanchor='x'),
        legend=dict(bgcolor=BG_PANEL, font=dict(size=10), bordercolor=BORDER, borderwidth=1, x=0.01, y=0.01),
        margin=dict(l=10, r=10, t=50, b=10), hovermode='closest'
    )

    # Línea divisoria central
    fig.add_shape(type='line', x0=0, y0=-2.3, x1=0, y1=2.3, line=dict(color=BORDER, width=1, dash='dot'))
    return fig


# ════════════════════════════════════════════════════════════════
# INTERFAZ DE USUARIO CON STREAMLIT
# ════════════════════════════════════════════════════════════════

st.title("⚔ Dota2 Rumble Flow")
st.caption("Grafo de interacciones de daño entre héroes — Basado en: Weixelbaum (CESCG 2021)")

# Bloque de Controles (Diseño en columnas estructuradas)
col1, col2, col3 = st.columns([1.2, 1.8, 1.5])

with col1:
    match_selec = st.selectbox(
        "Seleccionar partida",
        options=match_ids_raw,
        format_func=lambda x: match_id_a_label[x]
    )

with col2:
    dmg_min = st.slider(
        "Daño mínimo por enlace (Filtro)",
        min_value=0, max_value=5000, value=500, step=100
    )

with col3:
    filtro_equipo = st.radio(
        "Filtrar equipo atacante",
        options=['ambos', 'radiant', 'dire'],
        format_func=lambda x: " Ambos" if x == 'ambos' else (" 🔴 Radiant" if x == 'radiant' else " 🔵 Dire"),
        horizontal=True
    )

# Cuadro informativo del caso analítico
st.info(
    "💡 **Cómo leer el grafo:** Cada nodo representa un héroe. Los enlaces curvos proyectan la estimación "
    "de daño distribuida hacia el rival. El **grosor** mapea la intensidad de daño, el **tamaño del nodo** "
    "indica su bonificación económica (*Net Worth*) y la **forma geométrica** define su atributo principal."
)

# Renderizado del Grafo Plotly
figura_grafo = build_figura(match_selec, dmg_min, filtro_equipo)
st.plotly_chart(figura_grafo, use_container_width=True)

# ── Sección de Indicadores Analíticos Básicos ───────────────────
st.subheader("📊 Estadísticas de Rendimiento Global")

df_partida = players[players['match_id'] == match_selec]
rw_partida = matches[matches['match_id'] == match_selec]['radiant_win'].values[0]

rad_team = df_partida[df_partida['team'] == 'radiant']
dire_team = df_partida[df_partida['team'] == 'dire']

# Cálculo de Métricas
m_rad_kills, m_dire_kills = int(rad_team['kills'].sum()), int(dire_team['kills'].sum())
m_rad_dmg, m_dire_dmg = int(rad_team['hero_damage'].sum()), int(dire_team['hero_damage'].sum())
m_rad_gpm, m_dire_gpm = int(rad_team['gold_per_min'].sum()), int(dire_team['gold_per_min'].sum())

# Encontrar MVP
mvp_row = df_partida.loc[df_partida['kda'].idxmax()]
picks_m = picks_bans[(picks_bans['match_id'] == match_selec) & (picks_bans['is_pick'] == 1)]
picks_m['team_name'] = picks_m['team'].map({0: 'radiant', 1: 'dire'})
picks_m_team = picks_m[picks_m['team_name'] == mvp_row['team']]
idx_mvp = int(mvp_row['player_slot']) if mvp_row['team'] == 'radiant' else int(mvp_row['player_slot']) - 128
mvp_hero = get_hero_name(picks_m_team.iloc[idx_mvp]['hero_id']) if idx_mvp < len(picks_m_team) else 'Desconocido'

# Renderizado de Tarjetas de Métricas (Múltiples Columnas)
metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

with metric_col1:
    st.metric(label="Resultado Ganador", value="🔴 Radiant" if rw_partida else "🔵 Dire")
    st.metric(label="Héroe MVP (KDA)", value=mvp_hero)

with metric_col2:
    st.metric(label="Kills Radiant", value=m_rad_kills)
    st.metric(label="Kills Dire", value=m_dire_kills)

with metric_col3:
    st.metric(label="Daño Total Radiant", value=f"{m_rad_dmg:,}")
    st.metric(label="Daño Total Dire", value=f"{m_dire_dmg:,}")

with metric_col4:
    st.metric(label="GPM Acumulado Radiant", value=f"{m_rad_gpm:,}")
    st.metric(label="GPM Acumulado Dire", value=f"{m_dire_gpm:,}")