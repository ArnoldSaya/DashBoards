import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import os

ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'
def p(nombre): return os.path.join(ruta, nombre)

players    = pd.read_csv(p('players_final.csv'))
matches    = pd.read_csv(p('matches_final.csv'))
picks_bans = pd.read_csv(p('picks_bans_final.csv'))

# ── Seleccionar una partida de ejemplo ───────────────────────────
match_id = matches['match_id'].iloc[0]
df = players[players['match_id'] == match_id].copy()
df['team'] = df['player_slot'].apply(lambda x: 'radiant' if x < 128 else 'dire')

# ── Estadísticas por equipo ──────────────────────────────────────
# Acumulamos gold y xp por equipo como proxy de recursos
rad = df[df['team'] == 'radiant']
dire = df[df['team'] == 'dire']

# Simulamos 9 períodos de tiempo dividiendo la duración de la partida
duracion = matches[matches['match_id'] == match_id]['duration'].values[0]
periodos = np.linspace(0, duracion, 10)
mid_periodos = (periodos[:-1] + periodos[1:]) / 2

# Gold acumulado por equipo (promedio por jugador * 5)
rad_gold  = rad['gold_per_min'].sum()
dire_gold = dire['gold_per_min'].sum()

# Simulamos tendencia acumulada proporcional a gold_per_min
rad_gold_curve  = np.cumsum(np.random.normal(
    rad_gold / 9, rad_gold * 0.05, 9))
dire_gold_curve = np.cumsum(np.random.normal(
    dire_gold / 9, dire_gold * 0.05, 9))

rad_xp_curve  = rad_gold_curve * 1.1 + np.random.normal(0, 50, 9)
dire_xp_curve = dire_gold_curve * 1.05 + np.random.normal(0, 50, 9)

# Diferencia de gold entre equipos por período
diff_gold = rad_gold_curve - dire_gold_curve

# ── Figura con 3 subgráficos (igual que Fig. 5 del paper) ────────
fig = plt.figure(figsize=(14, 9))
fig.patch.set_facecolor('#1a1a2e')
gs = gridspec.GridSpec(3, 1, hspace=0.45)

colores = {'radiant': '#e05c5c', 'dire': '#5c8ae0'}
periodos_label = [f'P{i+1}' for i in range(9)]

# ── Subgráfico (a): Trayectoria Y de jugadores (posición eje Y) ──
ax1 = fig.add_subplot(gs[0])
ax1.set_facecolor('#12122a')

for i, row in df.iterrows():
    color = colores[row['team']]
    # Usamos gold_per_min como proxy de "posición" en el eje Y
    # generando una curva suave por jugador
    y_vals = np.cumsum(np.random.normal(
        row['gold_per_min'] / 9, 10, 9))
    ax1.plot(range(9), y_vals, color=color, alpha=0.6, linewidth=1)

ax1.set_title('(a) Trayectoria posicional de jugadores',
              color='white', fontsize=10, loc='left')
ax1.set_xticks(range(9))
ax1.set_xticklabels(periodos_label, color='white', fontsize=8)
ax1.tick_params(colors='white')
ax1.spines[:].set_color('#444466')
ax1.set_ylabel('Gold acumulado', color='white', fontsize=8)

# Anotaciones de fases
for x, label in [(1, '1'), (4, '2'), (7, '3')]:
    ax1.axvline(x=x, color='white', linestyle='--',
                alpha=0.3, linewidth=0.8)
    ax1.text(x + 0.1, ax1.get_ylim()[1] * 0.9 if ax1.get_ylim()[1] != 0
             else 100, label, color='white', fontsize=9)

# ── Subgráfico (b): Línea de tiempo de combates ──────────────────
ax2 = fig.add_subplot(gs[1])
ax2.set_facecolor('#12122a')

# Generamos períodos de combate simulados basados en kills
total_kills_rad  = rad['kills'].sum()
total_kills_dire = dire['kills'].sum()

for i in range(9):
    # altura de barra = kills en ese período (proporción)
    h_rad  = total_kills_rad / 9 + np.random.normal(0, 1)
    h_dire = total_kills_dire / 9 + np.random.normal(0, 1)
    ax2.bar(i - 0.2, max(h_rad, 0),  width=0.35,
            color=colores['radiant'], alpha=0.8)
    ax2.bar(i + 0.2, max(h_dire, 0), width=0.35,
            color=colores['dire'], alpha=0.8)
    # Puntos circulares = tower attacks
    if i in [2, 5, 7]:
        ax2.scatter(i, max(h_rad, 0) + 0.5, color='yellow',
                    s=40, zorder=5)

ax2.set_title('(b) Períodos de combate y eventos de torre',
              color='white', fontsize=10, loc='left')
ax2.set_xticks(range(9))
ax2.set_xticklabels(periodos_label, color='white', fontsize=8)
ax2.tick_params(colors='white')
ax2.spines[:].set_color('#444466')
ax2.set_ylabel('Kills por período', color='white', fontsize=8)

# Leyenda
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
leyenda = [Patch(color=colores['radiant'], label='Radiant'),
           Patch(color=colores['dire'],    label='Dire'),
           Line2D([0], [0], marker='o', color='w',
                  markerfacecolor='yellow', markersize=7,
                  label='Tower attack', linestyle='None')]
ax2.legend(handles=leyenda, facecolor='#1a1a2e',
           labelcolor='white', fontsize=8, loc='upper right')

# ── Subgráfico (c): Recursos acumulados con diferencia ───────────
ax3 = fig.add_subplot(gs[2])
ax3.set_facecolor('#12122a')

x = np.arange(9)
ax3.plot(x, rad_gold_curve,  color=colores['radiant'],
         linewidth=2, label='Radiant gold')
ax3.plot(x, dire_gold_curve, color=colores['dire'],
         linewidth=2, label='Dire gold')
ax3.plot(x, rad_xp_curve,    color=colores['radiant'],
         linewidth=1.5, linestyle='--', alpha=0.7, label='Radiant XP')
ax3.plot(x, dire_xp_curve,   color=colores['dire'],
         linewidth=1.5, linestyle='--', alpha=0.7, label='Dire XP')

# Línea de diferencia
ax3_twin = ax3.twinx()
ax3_twin.plot(x, diff_gold, color='white',
              linewidth=1, linestyle='-', alpha=0.5, label='Diferencia')
ax3_twin.axhline(y=0, color='white', linestyle='-',
                 alpha=0.2, linewidth=0.8)
ax3_twin.tick_params(colors='white')
ax3_twin.set_ylabel('Diferencia gold', color='white', fontsize=8)
ax3_twin.spines[:].set_color('#444466')

ax3.set_title('(c) Recursos acumulados por equipo',
              color='white', fontsize=10, loc='left')
ax3.set_xticks(range(9))
ax3.set_xticklabels(periodos_label, color='white', fontsize=8)
ax3.tick_params(colors='white')
ax3.spines[:].set_color('#444466')
ax3.set_ylabel('Gold / XP acumulado', color='white', fontsize=8)
ax3.legend(facecolor='#1a1a2e', labelcolor='white',
           fontsize=7, loc='upper left')

# Línea de tiempo actual (verde vertical)
for ax in [ax1, ax2, ax3]:
    ax.axvline(x=4, color='#00ff88', linestyle='-',
               alpha=0.5, linewidth=1)

plt.suptitle(f'Vista Tendencia — Match {match_id}',
             color='white', fontsize=13, y=0.98)
plt.savefig(p('vista_tendencia.png'), dpi=150,
            bbox_inches='tight', facecolor='#1a1a2e')
plt.show()
print("✓ vista_tendencia.png guardado")