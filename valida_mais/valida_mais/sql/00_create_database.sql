-- Execute this script connected to the maintenance database "postgres" in DBeaver.
-- Then reconnect to valida_estoque and run ../schema.sql.

SELECT 'Create the database valida_estoque if it does not exist' AS passo;

CREATE DATABASE valida_estoque
    WITH
    OWNER = postgres
    ENCODING = 'UTF8'
    TEMPLATE = template0;
