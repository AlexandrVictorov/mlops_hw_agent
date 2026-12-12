CREATE EXTENSION IF NOT EXISTS vector;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'agent_user', :'agent_password') WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname=:'agent_user') \gexec
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'nimbus_user', :'nimbus_password') WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname=:'nimbus_user') \gexec
CREATE SCHEMA IF NOT EXISTS agent AUTHORIZATION :"agent_user";
CREATE SCHEMA IF NOT EXISTS nimbusdesk AUTHORIZATION :"nimbus_user";
ALTER ROLE :"agent_user" SET search_path TO agent, public;
ALTER ROLE :"nimbus_user" SET search_path TO nimbusdesk, public;
