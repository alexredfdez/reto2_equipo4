# Main de la aplicación

while True:
    print("Menu sencillito para pruebas")
    print("Prueba Modulo 1: Ingesta en Neo4j (conexión, borrado, restricciones, carga de nodos y relaciones)")
    print("Prueba Modulo 2: Consultas con Cypher (buscar dinero en circulo, pitufeo, rutas de huida y validacion)")
    print("Prueba Modulo 3: Analiticas con Networkx (reconstruir mapa, medir importancia y movimiento, aplicar reglas y exportacion)")
    print("0. Salir")
    opcion = input("Seleccione una opción: ")

    if opcion == "1":
        from m1_ingesta_neo4j import main as ingesta_neo4j
        ingesta_neo4j()
        
    elif opcion == "2":
        import m2_consultas_cypher

    elif opcion == "3":
        import m3_analiticas_networkx

    elif opcion == "0":
        break
    else:
        print("Opción no válida. Intente de nuevo.")