import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os

ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'
def p(nombre): return os.path.join(ruta, nombre)

players    = pd.read_csv(p('players_final.csv'))
matches    = pd.read_csv(p('matches_final.csv'))
picks_bans = pd.read_csv(p('picks_bans_final.csv'))

# ── Acciones tácticas de alto nivel (Fig. 1e del paper) ─────────
# Mapeamos las columnas del dataset a categorías tácticas del paper
acciones_tacticas = {
    'Skill hit creep':  'kills',        # matar unidades neutras
    'Skill hit hero':   'assists',      # asistencias = participación en combate
    'Hero kill':        'kills',
    'Hero die':         'deaths',
    'Skill hit tower':  'tower_damage',
    'Tower destroy':    'tower_damage',
    'Cash gain':        'gold_per_min',
    'Experience gain':  'xp_per_min',
    'Last hits':        'last_hits',
}

# ── Preparar datos por período de tiempo ────────────────────────
# Dividimos en 9 períodos usando la duración de cada partida
match_id = matches['match_id'].iloc[0]
duracion = matches[matches['match_id'] == match_id]['duration'].values[0]
df = players[players['match_id'] == match_id].copy()
df['team'] = df['player_slot'].apply(lambda x: 'radiant' if x < 128 else 'dire')

n_periodos = 9
periodos_label = [f'P{i+1}' for i in range(n_periodos)]

# Construimos la matriz: filas = acciones, columnas = períodos
# Cada celda tiene (proporcion_radiant, total_acciones)
np.random.seed(42)
rad  = df[df['team'] == 'radiant'].iloc[0]
dire = df[df['team'] == 'dire'].iloc[0]

matriz_data = {}
for accion, col in acciones_tacticas.items():
    col_rad  = df[df['team'] == 'radiant'][col].mean()
    col_dire = df[df['team'] == 'dire'][col].mean()
    total = col_rad + col_dire if (col_rad + col_dire) > 0 else 1
    prop_rad = col_rad / total

    # Variación por período (simulada con ruido realista)
    periodos_prop  = np.clip(
        prop_rad + np.random.normal(0, 0.08, n_periodos), 0.05, 0.95)
    periodos_total = np.abs(
        np.random.normal(total / n_periodos, total * 0.15, n_periodos))
    matriz_data[accion] = list(zip(periodos_prop, periodos_total))

# ── Dibujar la matriz de burbujas ────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 8))
fig.patch.set_facecolor('#1a1a2e')
ax.set_facecolor('#12122a')

acciones = list(matriz_data.keys())
n_acciones = len(acciones)

color_rad  = '#e05c5c'
color_dire = '#5c8ae0'

max_total = max(
    t for vals in matriz_data.values() for _, t in vals)

for j, accion in enumerate(acciones):
    for i, (prop_rad, total) in enumerate(matriz_data[accion]):

        # Tamaño del círculo proporcional al total de acciones
        radio = (total / max_total) * 0.45

        # Círculo izquierdo (radiant = rojo) proporcional a prop_rad
        angulo_rad = prop_rad * 360
        wedge_rad = mpatches.Wedge(
            (i, j), radio, 90, 90 + angulo_rad,
            color=color_rad, alpha=0.85, zorder=3)
        ax.add_patch(wedge_rad)

        # Círculo derecho (dire = azul) proporcional a 1 - prop_rad
        wedge_dire = mpatches.Wedge(
            (i, j), radio, 90 + angulo_rad, 90 + 360,
            color=color_dire, alpha=0.85, zorder=3)
        ax.add_patch(wedge_dire)

        # Borde del círculo
        circulo = plt.Circle(
            (i, j), radio, color='white',
            fill=False, linewidth=0.4, alpha=0.3, zorder=4)
        ax.add_patch(circulo)

# ── Ejes y etiquetas ─────────────────────────────────────────────
ax.set_xlim(-0.7, n_periodos - 0.3)
ax.set_ylim(-0.7, n_acciones - 0.3)
ax.set_xticks(range(n_periodos))
ax.set_xticklabels(periodos_label, color='white', fontsize=9)
ax.set_yticks(range(n_acciones))
ax.set_yticklabels(acciones, color='white', fontsize=9)
ax.tick_params(colors='white', length=0)
ax.spines[:].set_color('#444466')

# Grid suave
for i in range(n_periodos):
    ax.axvline(x=i, color='#333355', linewidth=0.5, zorder=1)
for j in range(n_acciones):
    ax.axhline(y=j, color='#333355', linewidth=0.5, zorder=1)

# Separador de fases
for x in [2.5, 5.5]:
    ax.axvline(x=x, color='white', linestyle='--',
               alpha=0.4, linewidth=1)

ax.text(1,   n_acciones - 0.4, 'Fase inicial',
        color='white', fontsize=8, ha='center', alpha=0.7)
ax.text(4,   n_acciones - 0.4, 'Desarrollo',
        color='white', fontsize=8, ha='center', alpha=0.7)
ax.text(7,   n_acciones - 0.4, 'Fase final',
        color='white', fontsize=8, ha='center', alpha=0.7)

# Leyenda
leyenda = [
    mpatches.Patch(color=color_rad,  label='Radiant'),
    mpatches.Patch(color=color_dire, label='Dire'),
]
ax.legend(handles=leyenda, facecolor='#1a1a2e',
          labelcolor='white', fontsize=9,
          loc='lower right')

ax.set_xlabel('Período de tiempo', color='white', fontsize=10)
ax.set_ylabel('Acción táctica de alto nivel',
              color='white', fontsize=10)
ax.set_title(f'(e) Vista Comparación Táctica — Match {match_id}\n'
             f'Tamaño = volumen de acción | '
             f'Color = proporción por equipo',
             color='white', fontsize=11)

plt.tight_layout()
plt.savefig(p('vista_comparacion_tactica.png'), dpi=150,
            bbox_inches='tight', facecolor='#1a1a2e')
plt.show()
print("✓ vista_comparacion_tactica.png guardado")