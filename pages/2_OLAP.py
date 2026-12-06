"""Page OLAP : cube atoti sur le Data Warehouse (roll-up, drill-down, slice, dice, pivot)."""
import streamlit as st

from core import olap
from core.db_connection import get_engine

st.set_page_config(page_title="OLAP", page_icon="🧊", layout="wide")
st.title("🧊 Analyse OLAP")
st.write("Cube atoti construit sur le Data Warehouse : choisissez une ou plusieurs mesures, "
         "naviguez dans les hiérarchies (roll-up / drill-down) et filtrez les données (slice / dice).")


@st.cache_resource(show_spinner="Construction du cube OLAP (atoti)…")
def get_cube():
    return olap.build_cube(get_engine())


top_left, top_right = st.columns([4, 1])
with top_right:
    if st.button("🔄 Recharger le cube"):
        try:
            olap.close(get_cube()[0])
        except Exception:
            pass
        get_cube.clear()
        st.rerun()

try:
    session, cube = get_cube()
except ValueError as e:
    st.warning(str(e))
    st.stop()
except Exception as e:
    st.error(f"Impossible de démarrer le cube atoti : {e}. Atoti a besoin d'une connexion Internet "
             "(vérification de licence) et d'une horloge système correcte.")
    st.stop()

# ------------------------------------------------------------ 1. mesures et niveaux
st.subheader("1. Mesures et niveaux de dimension")
measures = st.multiselect("Mesures", list(olap.MEASURE_LABELS), default=["contributors.COUNT", "Mean prevalence"],
                          format_func=lambda k: olap.MEASURE_LABELS[k])
if not measures:
    st.info("Choisissez au moins une mesure.")
    st.stop()

row_h = st.selectbox("Hiérarchie en lignes", list(olap.HIERARCHIES), format_func=lambda h: olap.HIERARCHY_LABELS[h])

state_key = f"olap_depth_{row_h}"
depth = st.session_state.get(state_key, 1)
b1, b2, b3 = st.columns([1, 1, 4])
if b1.button("⬆️ Roll-up"):
    depth = olap.roll_up(row_h, depth)
if b2.button("⬇️ Drill-down"):
    depth = olap.drill_down(row_h, depth)
st.session_state[state_key] = depth
rows = olap.level_names(row_h, depth)
b3.write("**Niveaux affichés :** " + " → ".join(olap.LEVEL_LABELS[x] for x in rows))

col_options = [None] + [lvls[0] for h, lvls in olap.HIERARCHIES.items() if h != row_h]
col_level = st.selectbox("Dimension en colonnes (tableau croisé)", col_options,
                         format_func=lambda x: "Aucune" if x is None else olap.LEVEL_LABELS[x])

# ------------------------------------------------------------ 2. slice et dice
st.subheader("2. Filtres : slice et dice")
all_levels = [lvl for lvls in olap.HIERARCHIES.values() for lvl in lvls]
c1, c2 = st.columns(2)
slice_, dice_ = {}, {}
with c1:
    st.markdown("**Slice** : fixer une seule valeur")
    slice_level = st.selectbox("Niveau du slice", [None] + all_levels, key="slice_level",
                               format_func=lambda x: "Aucun" if x is None else olap.LEVEL_LABELS[x])
    if slice_level:
        value = st.selectbox("Valeur", olap.members(cube, slice_level), key="slice_value")
        slice_ = {slice_level: value}
with c2:
    st.markdown("**Dice** : garder plusieurs valeurs")
    dice_level = st.selectbox("Niveau du dice", [None] + all_levels, key="dice_level",
                              format_func=lambda x: "Aucun" if x is None else olap.LEVEL_LABELS[x])
    if dice_level:
        values = st.multiselect("Valeurs", olap.members(cube, dice_level), key="dice_values")
        if values:
            dice_ = {dice_level: values}

# ------------------------------------------------------------ 3. résultat
st.subheader("3. Tableau croisé")
steps = [f"lignes : {' → '.join(olap.LEVEL_LABELS[x] for x in rows)}"]
if col_level:
    steps.append(f"colonnes : {olap.LEVEL_LABELS[col_level]}")
if slice_:
    steps.append("slice : " + ", ".join(f"{olap.LEVEL_LABELS[k]} = {v}" for k, v in slice_.items()))
if dice_:
    steps.append("dice : " + ", ".join(f"{olap.LEVEL_LABELS[k]} ∈ {len(v)} valeur(s)" for k, v in dice_.items()))
st.caption(" | ".join(steps))

try:
    result = olap.query(cube, measures, rows, [col_level] if col_level else None, slice_, dice_)
except Exception as e:
    st.error(f"La requête OLAP a échoué : {e}")
    st.stop()

if result.empty:
    st.info("Aucune donnée pour cette combinaison de filtres.")
else:
    st.dataframe(result.round(2))
    st.download_button("⬇️ Exporter en CSV", result.round(2).to_csv().encode("utf-8-sig"),
                       file_name="olap_resultat.csv", mime="text/csv")

st.caption("La prévalence n'est pas additive : la « prévalence globale » est recalculée comme "
           "cas ÷ personnes examinées × 1 000, et la « prévalence moyenne » est la moyenne des études.")