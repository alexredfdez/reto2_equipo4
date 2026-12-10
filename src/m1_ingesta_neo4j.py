# Modulo de ingesta en neo4js -> Lucas

from neo4j import GraphDatabase

# Configuración de credenciales
URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "password") 

# Crear la instancia del driver
driver = GraphDatabase.driver(URI, auth=AUTH)

def conexion_neo4j():
    # Verificar que la conexión funciona correctamente
    try:
        driver.verify_connectivity()
        print("Conexión exitosa a Neo4j")
    except Exception as e:
        print(f"Error al conectar: {e}")

conexion_neo4j()

def borrar_todo():

    # Borra TODOS los nodos y relaciones (¡solo para entornos de pruebas!)
    driver.execute_query("MATCH (n) DETACH DELETE n", database_="neo4j")
    print("Base de datos vaciada.")

borrar_todo()