from database import query
print(query("SELECT current_database() AS base, current_user AS usuario, inet_server_port() AS puerto"))
for r in query("SELECT table_schema, table_name, column_name FROM information_schema.columns WHERE column_name IN ('activo','solo_recepcion','lote_manual') AND table_name IN ('tipos_produccion','productos') ORDER BY 1,2,3"):
    print(r)
