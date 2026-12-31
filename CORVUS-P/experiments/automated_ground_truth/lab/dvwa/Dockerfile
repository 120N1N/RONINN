FROM php:8.2.37-trixie@sha256:c920cf7866c427c21c203fb0e7b1b7996554761bd1c34e5ea646054723df2abb

ARG DVWA_COMMIT=3cd38c444249e3a016fc203c79ecb68052283f54
ARG DVWA_ARCHIVE_URL=https://github.com/digininja/DVWA/archive/${DVWA_COMMIT}.tar.gz

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates curl default-mysql-client libfreetype6-dev libjpeg62-turbo-dev libpng-dev libonig-dev \
    && docker-php-ext-configure gd --with-freetype --with-jpeg \
    && docker-php-ext-install mysqli pdo_mysql gd \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /var/www/html \
    && curl -fsSL "${DVWA_ARCHIVE_URL}" -o /tmp/dvwa.tar.gz \
    && tar -xzf /tmp/dvwa.tar.gz --strip-components=1 -C /var/www/html \
    && rm -f /tmp/dvwa.tar.gz \
    && chown -R www-data:www-data /var/www/html

COPY php.ini /usr/local/etc/php/conf.d/dvwa.ini
COPY dvwa-entrypoint.sh /usr/local/bin/dvwa-entrypoint.sh
RUN chmod 0755 /usr/local/bin/dvwa-entrypoint.sh

WORKDIR /var/www/html
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --retries=12 --start-period=20s \
    CMD php -r '$h=@file_get_contents("http://127.0.0.1:8080/login.php"); exit($h===false?1:0);'

ENTRYPOINT ["/usr/local/bin/dvwa-entrypoint.sh"]
