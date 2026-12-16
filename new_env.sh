#!/usr/bin/env bash
echo "DEBUG=false" > .env
for k in ADMIN_PASSWORD DB_PASSWORD JWT_SECRET USER_PASSWORD; do
  echo "$k=$(openssl rand -hex 32)" >> .env
done
chmod 600 .env
