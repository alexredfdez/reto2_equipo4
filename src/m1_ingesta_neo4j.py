# Modulo de ingesta en neo4js -> Lucas
import pandas as pd
import json
import os
from neo4j import GraphDatabase
from dotenv import load_dotenv
from pathlib import Path

# Configuración de credenciales
load_dotenv(Path(__file__).resolve().parent.parent/ ".env")
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASS"))

# Crear la instancia del driver
driver = GraphDatabase.driver(URI, auth=AUTH)

# 1. Conectar a Neo4j
def conexion_neo4j():
    # Verificar que la conexión funciona correctamente
    try:
        driver.verify_connectivity()
        print("Conexión exitosa a Neo4j")
    except Exception as e:
        print(f"Error al conectar: {e}")


# 2. Borrar todo los datos para volver a cargarlos todos
def borrar_todo():
    # Borra todos los nodos y relaciones
    driver.execute_query("MATCH (n) DETACH DELETE n", database_="neo4j")
    print("Base de datos vaciada.")


# 3. Crear restricciones
def crear_restricciones():
    consultas = [
        # No puede haber dos Wallet con el mismo id
        "CREATE CONSTRAINT wallet_unico IF NOT EXISTS FOR (w:Wallet) REQUIRE w.id IS UNIQUE",
        # No puede haber dos Exchange con el mismo id
        "CREATE CONSTRAINT exchange_unico IF NOT EXISTS FOR (e:Exchange) REQUIRE e.id IS UNIQUE",
        # No puede haber dos Hashtag con el mismo nombre
        "CREATE CONSTRAINT hashtag_unico IF NOT EXISTS FOR (h:Hashtag) REQUIRE h.nombre IS UNIQUE"
    ]
    for query in consultas:
        driver.execute_query(query, database_="neo4j")
    print("Restricciones creadas correctamente.")


# 4. Cargar nodos (Wallets y Exchanges)
def cargar_nodos():
    df = pd.read_csv("data_test/nodos_carteras.csv")

    # Limpiar los datos
    df["kyc"] = df["kyc"].astype(str).str.lower() == "true"   # texto -> True o False
    df["pais_registro"] = df["pais_registro"].fillna("Desconocido")   # país vacío
    df["riesgo_previo"] = pd.to_numeric(df["riesgo_previo"], errors="coerce").fillna(0.0)   # riesgo vacío -> 0.0

    # Separar carteras y casas de cambio
    wallets = df[df["tipo"] == "Wallet"].to_dict("records")
    exchanges = df[df["tipo"] == "Exchange"].to_dict("records")

    consulta_wallets = """
    UNWIND $lista AS fila
    MERGE (w:Wallet {id: fila.wallet_id})
    SET w.tipo = fila.tipo,
        w.kyc = fila.kyc,
        w.pais_registro = fila.pais_registro,
        w.riesgo_previo = fila.riesgo_previo
    """

    consulta_exchanges = """
    UNWIND $lista AS fila
    MERGE (e:Exchange {id: fila.wallet_id})
    SET e.tipo = fila.tipo,
        e.kyc = fila.kyc,
        e.pais_registro = fila.pais_registro,
        e.riesgo_previo = fila.riesgo_previo
    """

    # Subir las carteras de 500 en 500
    for i in range(0, len(wallets), 500):
        lote = wallets[i:i + 500]
        driver.execute_query(consulta_wallets, lista=lote, database_="neo4j")

    # Subir las casas de cambio de 500 en 500
    for i in range(0, len(exchanges), 500):
        lote = exchanges[i:i + 500]
        driver.execute_query(consulta_exchanges, lista=lote, database_="neo4j")

    # Comprobar que todo se ha cargado
    registros, _, _ = driver.execute_query(
        "MATCH (n) RETURN count(n) AS total", database_="neo4j"
    )
    print("Cuentas enviadas:", len(wallets) + len(exchanges))
    print("Cuentas en Neo4j:", registros[0]["total"])


# 5. Cargar transferencias
def cargar_transferencias():
    with open("data_test/bloques_transacciones.json", encoding="utf-8") as f:
        bloques = json.load(f)

    # El archivo viene en bloques. Juntamos todas las transferencias en una sola lista
    transacciones = []
    for bloque in bloques:
        transacciones.extend(bloque["transacciones"])

    # El origen y el destino pueden ser Wallet o Exchange, por eso no ponemos etiqueta.
    # MERGE con tx_hash hace que cada transferencia sea única.
    consulta = """
    UNWIND $lista AS fila
    MATCH (origen {id: fila.origen})
    MATCH (destino {id: fila.destino})
    MERGE (origen)-[r:TRANSFIERE {tx_hash: fila.tx_hash}]->(destino)
    SET r.monto_btc = fila.monto_btc,
        r.fee_btc = fila.fee_btc,
        r.timestamp = datetime(fila.timestamp),
        r.bloque_idx = fila.bloque_idx
    """

    # Subir las transferencias de 1000 en 1000
    for i in range(0, len(transacciones), 1000):
        lote = transacciones[i:i + 1000]
        driver.execute_query(consulta, lista=lote, database_="neo4j")

    # Comprobar que todo se ha cargado
    registros, _, _ = driver.execute_query(
        "MATCH ()-[r:TRANSFIERE]->() RETURN count(r) AS total", database_="neo4j"
    )
    print("Transferencias enviadas:", len(transacciones))
    print("Transferencias en Neo4j:", registros[0]["total"])


# Ejecutar todo
def main():
    # 1. Conectar a Neo4j
    conexion_neo4j()
    # 2. Borrar todo los datos para volver a cargarlos todos
    borrar_todo()
    # 3. Crear restricciones
    crear_restricciones()
    # 4. Cargar nodos (Wallets y Exchanges)
    cargar_nodos()
    # 5. Cargar transferencias
    cargar_transferencias()

# Ejecutar todo
if __name__ == "__main__":
    main()
