-- Valida+ | Ambiente exclusivo do agente
--
-- O banco valida_estoque_agente foi criado previamente.
-- A criação de bancos pelo agente está desativada.
-- Alterações estruturais exigem autorização explícita.
-- Não utilizar credenciais administrativas.

SELECT
    current_database() AS banco,
    current_user AS usuario;
