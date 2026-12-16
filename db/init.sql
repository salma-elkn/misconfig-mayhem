CREATE TABLE users (id SERIAL PRIMARY KEY, username TEXT, email TEXT);
INSERT INTO users (username, email) VALUES
  ('alice', 'alice@example.test'),
  ('bob', 'bob@example.test');
