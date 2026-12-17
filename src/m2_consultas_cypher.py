# Modulo de consultas en cypher -> Alejandro

import os
from neo4j import Driver, GraphDatabase
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent)

DATABASE = "neo4j"

CICLOS_QUERY = """
MATCH p=(w:Wallet)-[:TRANSFIERE*3..6]->(w)
WHERE ALL(r IN relationships(p) WHERE r.monto_btc > $min_btc)
RETURN w.id AS origen,
       length(p) AS saltos,
       [n IN nodes(p) | n.id] AS secuencia_nodos,
       reduce(total = 0.0, r IN relationships(p) | total + r.monto_btc)
           AS volumen_total
ORDER BY origen, saltos, secuencia_nodos
"""

SMURFING_QUERY = """
MATCH (src:Wallet)-[:TRANSFIERE]->(mula:Wallet)-[:TRANSFIERE]->(dst:Wallet)
WHERE src <> dst AND src <> mula AND dst <> mula
WITH src, dst, collect(DISTINCT mula.id) AS mulas
WHERE size(mulas) >= $min_mulas
RETURN src.id AS origen,
       dst.id AS destino,
       size(mulas) AS recuento,
       mulas
ORDER BY origen, destino
"""

def crear_driver() -> Driver:
    """Esto crea un driver con las variables de entorno"""
    uri = os.getenv("NEO4J_URI")
    usuario = os.getenv("NEO4J_USER")
    passwd = os.getenv("NEO4J_PASS")

    return GraphDatabase.driver(uri, auth=(usuario, passwd))

def _ejecutar_consulta(driver: Driver, consulta, parametros: dict[str, object], database) -> list[dict[str,object]]:
    with driver.session(database=database) as session:
        return [registro.data() for registro in session.run(consulta,parametros)]

def detectar_ciclos(driver: Driver, min_btc=1.0, database=DATABASE) -> list[dict[str,object]]:
    """Busca ciclos de 3 a 6 saltos si la transferencia supera min_btc"""

    if min_btc<0:
        raise ValueError("min_btc debe ser mayor o igual que 0")

    return _ejecutar_consulta(
        driver,
        CICLOS_QUERY,
        {"min_btc": min_btc},
        database
    )

def detectar_smurfing(driver: Driver,min_mulas = 5,database = DATABASE) -> list[dict[str, object]]:
    """Busca pares conectados mediante varias wallets/carteras"""
    if min_mulas<1:
        raise ValueError("min_mulas tiene que ser al menos 1")

    return _ejecutar_consulta(
        driver,
        SMURFING_QUERY,
        {"min_mulas": min_mulas},
        database
    )

def rutas_a_exchange(driver:Driver,sospechosas:list[str],max_saltos=8,database=DATABASE):
    """Busca la ruta más corta desde cada Waller a un Exchange q no tenga KYC"""
    if not 1<=max_saltos <=8:
        raise ValueError("max_saltos debe estar entre 1 y 8")
    if not sospechosas:
        return []

    consulta = f"""
    UNWIND $sospechosas AS id_origen
    MATCH (origen:Wallet {{id: id_origen}})
    CALL {{
      WITH origen
      MATCH (exchange:Exchange)
      WHERE exchange.kyc = false
      MATCH p=shortestPath(
          (origen)-[:TRANSFIERE*1..{max_saltos}]->(exchange)
      )
      RETURN exchange, p
      ORDER BY length(p)
      LIMIT 1
    }}
    RETURN origen.id AS origen,
           exchange.id AS exchange_destino,
           length(p) AS saltos,
           [n IN nodes(p) | n.id] AS camino
    ORDER BY origen
    """

    return _ejecutar_consulta(
        driver,
        consulta,
        {"sospechosas": sospechosas},
        database
    )

def main():
    driver = crear_driver()
    try:
        driver.verify_connectivity()
        print("Cypher Driver funcionado")

        print("Ciclos:")
        print(detectar_ciclos(driver))

        print("Smurfing:")
        print(detectar_smurfing(driver))

        print("Rutas a exchanges sin KYC")
        print(rutas_a_exchange(driver, sospechosas=["W_SMURF_DST"]))

    finally:
        driver.close()
if __name__=="__main__":
    main()