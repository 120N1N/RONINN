#!/bin/sh
# Local-lab-only DVWA entrypoint. Credentials come from the lab .env and are
# written only into the container-local config.inc.php, never into repository
# files or experiment evidence.
set -eu

: "${DVWA_DB_HOST:=dvwa-db}"
: "${DVWA_DB_PORT:=3306}"
: "${DVWA_DB_NAME:=dvwa}"
: "${DVWA_DB_USER:=dvwa}"
: "${DVWA_DB_PASSWORD:?DVWA_DB_PASSWORD is required}"
: "${DVWA_DEFAULT_USER:=admin}"
: "${DVWA_DEFAULT_PASSWORD:?DVWA_DEFAULT_PASSWORD is required}"
: "${DVWA_SECURITY_LEVEL:=low}"
: "${DVWA_AUTO_SETUP:=1}"

php_escape() {
    printf '%s' "$1" | sed "s/\\\\/\\\\\\\\/g; s/'/\\\\'/g"
}

DB_PASSWORD_ESC=$(php_escape "$DVWA_DB_PASSWORD")
DEFAULT_PASSWORD_ESC=$(php_escape "$DVWA_DEFAULT_PASSWORD")
DEFAULT_USER_ESC=$(php_escape "$DVWA_DEFAULT_USER")
DB_NAME_ESC=$(php_escape "$DVWA_DB_NAME")
DB_USER_ESC=$(php_escape "$DVWA_DB_USER")
DB_HOST_ESC=$(php_escape "$DVWA_DB_HOST")
DB_PORT_ESC=$(php_escape "$DVWA_DB_PORT")
SECURITY_ESC=$(php_escape "$DVWA_SECURITY_LEVEL")

cat > /var/www/html/config/config.inc.php <<PHP
<?php
# Generated at container start from the local lab environment.
\$_DVWA = array();
\$_DVWA[ 'db_server' ]   = '${DB_HOST_ESC}';
\$_DVWA[ 'db_port' ]     = '${DB_PORT_ESC}';
\$_DVWA[ 'db_database' ] = '${DB_NAME_ESC}';
\$_DVWA[ 'db_user' ]     = '${DB_USER_ESC}';
\$_DVWA[ 'db_password' ] = '${DB_PASSWORD_ESC}';
\$_DVWA[ 'db_user' ]     = '${DB_USER_ESC}';
\$_DVWA[ 'default_user' ] = '${DEFAULT_USER_ESC}';
\$_DVWA[ 'default_password' ] = '${DEFAULT_PASSWORD_ESC}';
\$_DVWA[ 'default_security_level' ] = '${SECURITY_ESC}';
\$_DVWA[ 'recaptcha_public_key' ]  = '';
\$_DVWA[ 'recaptcha_private_key' ] = '';
\$_DVWA[ 'disable_authentication' ] = false;
?>
PHP
chown www-data:www-data /var/www/html/config/config.inc.php
chmod 0640 /var/www/html/config/config.inc.php

# Wait briefly for MariaDB even though compose already gates on its healthcheck.
i=0
while [ "$i" -lt 60 ]; do
    if MYSQL_PWD="$DVWA_DB_PASSWORD" mysqladmin ping -h "$DVWA_DB_HOST" -P "$DVWA_DB_PORT" -u "$DVWA_DB_USER" --silent >/dev/null 2>&1; then
        break
    fi
    i=$((i + 1))
    sleep 1
done

php -S 0.0.0.0:8080 -t /var/www/html >/tmp/dvwa-server.log 2>&1 &
SERVER_PID=$!

if [ "$DVWA_AUTO_SETUP" = "1" ]; then
    # Best-effort first-run schema setup through DVWA's own setup.php form.
    j=0
    while [ "$j" -lt 30 ]; do
        if curl -fsS http://127.0.0.1:8080/login.php >/dev/null 2>&1; then
            break
        fi
        j=$((j + 1))
        sleep 1
    done
    if curl -fsS http://127.0.0.1:8080/setup.php >/tmp/dvwa-setup.html 2>/dev/null; then
        TOKEN=$(sed -n "s/.*name=['\"]user_token['\"] value=['\"]\([^'\"]*\)['\"].*/\1/p" /tmp/dvwa-setup.html | head -n 1)
        if [ -n "$TOKEN" ]; then
            curl -fsS -c /tmp/dvwa-cookies -b /tmp/dvwa-cookies \
                --data-urlencode "create_db=1" \
                --data-urlencode "user_token=$TOKEN" \
                http://127.0.0.1:8080/setup.php >/dev/null 2>&1 || true
        fi
    fi
    rm -f /tmp/dvwa-setup.html /tmp/dvwa-cookies
fi

trap 'kill "$SERVER_PID" 2>/dev/null || true' TERM INT
wait "$SERVER_PID"
