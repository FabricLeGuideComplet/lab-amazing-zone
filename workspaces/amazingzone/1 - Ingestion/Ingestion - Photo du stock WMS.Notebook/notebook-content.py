# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "jupyter",
# META     "jupyter_kernel_name": "python3.12"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "f6523eec-e450-401b-a672-cebe8d1ef2af",
# META       "default_lakehouse_name": "AmazingZoneLK",
# META       "default_lakehouse_workspace_id": "0875373d-96cd-4d0e-b4e7-5fc5cd327cb8",
# META       "known_lakehouses": [
# META         {
# META           "id": "f6523eec-e450-401b-a672-cebe8d1ef2af"
# META         }
# META       ]
# META     }
# META   }
# META }

# MARKDOWN ********************

# # Photo quotidienne du stock WMS
# Le WMS ne conserve que le stock courant : la table `wms.inventory` du Bronze (Copy job « Ingestion - WMS ») est
# mise à jour à chaque ingestion et ne garde aucune trace des jours passés. Ce notebook en ajoute chaque matin une
# copie datée dans `wms.inventory_jour`, toujours dans le Bronze :
# - une ligne par emplacement et par jour, toutes les colonnes de la source, plus `date_photo` (date de Paris) et
#   `date_extraction_utc` ;
# - une réexécution le même jour remplace la photo du jour (écrasement ciblé par prédicat, en une seule transaction) ;
# - la copie ne dépend pas de la transformation : si le job dbt échoue, la photo du jour existe quand même et la
#   table de faits `gold.FaitStockJour` pourra être reconstruite à partir de données réellement capturées.
# - Moteur : notebook **Python** (une seule machine), lecture et écriture avec `deltalake` (préinstallée).
# - Appelé par le pipeline « Orchestration - Ingestion », à 6 h, une fois l'ingestion du WMS réussie.

# PARAMETERS CELL ********************

SOURCE_SCHEMA = "wms"
SOURCE_TABLE = "inventory"
TARGET_TABLE = "inventory_jour"

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pyarrow as pa
from deltalake import DeltaTable, QueryBuilder, write_deltalake

storage_options = {"use_fabric_endpoint": "true", "allow_unsafe_rename": "true"}
source = f"/lakehouse/default/Tables/{SOURCE_SCHEMA}/{SOURCE_TABLE}"
cible = f"/lakehouse/default/Tables/{SOURCE_SCHEMA}/{TARGET_TABLE}"

extraction_utc = datetime.now(timezone.utc)
date_photo = extraction_utc.astimezone(ZoneInfo("Europe/Paris")).date()

# La table source, alimentée par fusion, porte des vecteurs de suppression (deletion vectors), que to_pyarrow_table
# ne sait pas lire : la lecture passe par le moteur de requête de deltalake (DataFusion), qui les prend en compte.
# Les types de la source (décimaux, horodatages) sont conservés tels quels.
lecture = QueryBuilder().register("source", DeltaTable(source, storage_options=storage_options))
stock = pa.table(lecture.execute("SELECT * FROM source").read_all())
n = stock.num_rows
stock = stock.append_column("date_photo", pa.array([date_photo] * n, pa.date32()))
stock = stock.append_column("date_extraction_utc", pa.array([extraction_utc] * n, pa.timestamp("us", tz="UTC")))
print(f"{n} lignes de stock lues, photo du {date_photo}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }

# CELL ********************

os.makedirs(cible, exist_ok=True)
if DeltaTable.is_deltatable(cible, storage_options=storage_options):
    # Remplace uniquement la photo du jour : rejouable sans doublon, les jours précédents ne sont pas touchés
    write_deltalake(cible, stock, mode="overwrite", predicate=f"date_photo = '{date_photo.isoformat()}'",
                    storage_options=storage_options)
    mode = "photo du jour remplacée"
else:
    write_deltalake(cible, stock, mode="overwrite", storage_options=storage_options)
    mode = "création"

jours = DeltaTable(cible, storage_options=storage_options).to_pyarrow_table(columns=["date_photo"])
nb_jours = len(set(jours.column("date_photo").to_pylist()))
print(mode, f"- {jours.num_rows} lignes, {nb_jours} jour(s) photographié(s)")

notebookutils.notebook.exit(json.dumps({"mode": mode, "date_photo": date_photo.isoformat(), "lignes": n,
                                        "jours": nb_jours}))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "jupyter_python"
# META }
