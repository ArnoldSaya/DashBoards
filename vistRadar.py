import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import os

ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'
def p(nombre): return os.path.join(ruta, nombre)

players = pd.read_csv(p('players_final.csv'))
matches = pd.read_csv(p('matches_final.csv'))

# ── Seleccionar una partida ──────────────────────────────────────
match_id = matches['match_id'].iloc[0]
df = players[players['match_id'] == match_id].copy()
df['team'] = df['player_slot'].apply(
    lambda x: 'radiant' if x < 128 else 'dire')

# ── Métricas del radar (igual que Fig. 1f del paper) ─────────────
# kills, deaths, assists, gold_per_min, tower_damage, kda
dims = ['kills', 'deaths', 'assists',
        'gold_per_min', 'tower_damage', 'kda']
labels_radar = ['Kills', 'Deaths', 'Assists',
                'Gold/min', 'Tower dmg', 'KDA']
N = len(dims)

# Normalizar cada dimensión entre 0 y 1 sobre todos los jugadores
df_norm = df[dims].copy()
for col in dims:
    min_v = df_norm[col].min()
    max_v = df_norm[col].max()
    rng = max_v - min_v if max_v != min_v else 1
    df_norm[col] = (df_norm[col] - min_v) / rng

df_norm['team'] = df['team'].values
df_norm['player_slot'] = df['player_slot'].values

# ── Ángulos del radar ────────────────────────────────────────────
angulos = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
angulos += angulos[:1]  # cerrar el polígono

colores_rad  = ['#ff4444', '#ff7777', '#ff9999',
                '#ffaaaa', '#ffcccc']
colores_dire = ['#4444ff', '#7777ff', '#9999ff',
                '#aaaaff', '#ccccff']

# ── Figura con 2 radares (Radiant arriba, Dire abajo) ───────────
fig, (ax_rad, ax_dire) = plt.subplots(
    1, 2,
    figsize=(14, 7),
    subplot_kw=dict(polar=True)
)
fig.patch.set_facecolor('#1a1a2e')

def dibujar_radar(ax, jugadores_df, colores, titulo):
    ax.set_facecolor('#12122a')
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    # Etiquetas de los ejes
    ax.set_xticks(angulos[:-1])
    ax.set_xticklabels(labels_radar, color='white', fontsize=9)
    ax.set_yticklabels([])
    ax.set_ylim(0, 1)

    # Grilla
    ax.yaxis.grid(True, color='#444466', linewidth=0.5)
    ax.xaxis.grid(True, color='#444466', linewidth=0.5)
    ax.spines['polar'].set_color('#444466')

    # Dibujar cada jugador
    for idx, (i, row) in enumerate(jugadores_df.iterrows()):
        valores = [row[d] for d in dims]
        valores += valores[:1]
        color = colores[idx % len(colores)]
        ax.plot(angulos, valores,
                color=color, linewidth=2,
                linestyle='solid', alpha=0.9)
        ax.fill(angulos, valores,
                color=color, alpha=0.1)

        # Punto en cada vértice
        for ang, val in zip(angulos[:-1], valores[:-1]):
            ax.scatter(ang, val, color=color, s=20, zorder=5)

    ax.set_title(titulo, color='white',
                 fontsize=11, pad=20)

# Separar equipos
rad_players  = df_norm[df_norm['team'] == 'radiant'].head(5)
dire_players = df_norm[df_norm['team'] == 'dire'].head(5)

dibujar_radar(ax_rad,  rad_players,
              colores_rad,  'Players in RED camp (Radiant)')
dibujar_radar(ax_dire, dire_players,
              colores_dire, 'Players in BLUE camp (Dire)')

# Leyendas
for ax, jugadores, colores_eq, team in [
    (ax_rad,  rad_players,  colores_rad,  'R'),
    (ax_dire, dire_players, colores_dire, 'D')
]:
    handles = []
    for idx in range(len(jugadores)):
        from matplotlib.lines import Line2D
        handles.append(Line2D(
            [0], [0],
            color=colores_eq[idx % len(colores_eq)],
            linewidth=2,
            label=f'Player {team}{idx+1}'))
    ax.legend(handles=handles,
              loc='lower right',
              bbox_to_anchor=(1.3, -0.15),
              facecolor='#1a1a2e',
              labelcolor='white',
              fontsize=8)

plt.suptitle(f'(f) Vista Radar de Jugadores — Match {match_id}',
             color='white', fontsize=13, y=1.02)
plt.tight_layout()
plt.savefig(p('vista_radar_jugadores.png'), dpi=150,
            bbox_inches='tight', facecolor='#1a1a2e')
plt.show()
print("✓ vista_radar_jugadores.png guardado")