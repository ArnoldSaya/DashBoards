import pandas as pd
import ast
import os

# ── Ruta donde están los CSVs originales ────────────────────────
ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'

def p(nombre):
    return os.path.join(ruta, nombre)


# ── Cargar originales ────────────────────────────────────────────
matches    = pd.read_csv(p('data/matches.csv'))
picks_bans = pd.read_csv(p('data/picks_bans.csv'))
players    = pd.read_csv(p('data/players.csv'))
hero_stats = pd.read_csv(p('data/hero_stats.csv'))


# ════════════════════════════════════════════════════════════════
# MATCHES  →  limpieza + transformación
# ════════════════════════════════════════════════════════════════
matches = matches[matches['game_mode'] == 2].copy().reset_index(drop=True)
matches['start_time']  = pd.to_datetime(matches['start_time'], unit='s')
matches['radiant_win'] = matches['radiant_win'].astype('int')


# ════════════════════════════════════════════════════════════════
# PICKS_BANS  →  transformación (no tiene nulos)
# ════════════════════════════════════════════════════════════════
picks_bans['is_pick'] = picks_bans['is_pick'].astype('int')


# ════════════════════════════════════════════════════════════════
# PLAYERS  →  limpieza + transformación
# ════════════════════════════════════════════════════════════════
players = players.copy()

# limpieza: imputar nulos
for col in ['hero_damage', 'tower_damage', 'hero_healing']:
    players[col] = players[col].fillna(players[col].median())

for col in ['lane', 'lane_role']:
    players[col] = players[col].fillna(players[col].mode()[0]).astype('int')

players['is_roaming'] = players['is_roaming'].fillna(False).astype('int')

# transformación: nueva columna KDA
players['kda'] = (players['kills'] + players['assists']) / players['deaths'].replace(0, 1)


# ════════════════════════════════════════════════════════════════
# HERO_STATS  →  transformación (no tiene nulos)
# ════════════════════════════════════════════════════════════════
hero_stats = hero_stats.copy()

attr_dummies  = pd.get_dummies(hero_stats['primary_attr'], prefix='attr').astype('int')
atk_dummies   = pd.get_dummies(hero_stats['attack_type'],  prefix='atk').astype('int')

hero_stats['roles'] = hero_stats['roles'].apply(ast.literal_eval)
roles_dummies = hero_stats['roles'].str.join('|').str.get_dummies()

hero_stats = pd.concat(
    [hero_stats[['hero_id', 'hero_name', 'move_speed']],
     attr_dummies, atk_dummies, roles_dummies],
    axis=1
)


# ── Guardar los 4 CSVs finales ───────────────────────────────────
matches.to_csv(p('matches_final.csv'),    index=False)
picks_bans.to_csv(p('picks_bans_final.csv'), index=False)
players.to_csv(p('players_final.csv'),    index=False)
hero_stats.to_csv(p('hero_stats_final.csv'), index=False)

print("✓ matches_final:",    matches.shape)
print("✓ picks_bans_final:", picks_bans.shape)
print("✓ players_final:",    players.shape)
print("✓ hero_stats_final:", hero_stats.shape)
print("Nulos en players:",   players.isnull().sum().sum())