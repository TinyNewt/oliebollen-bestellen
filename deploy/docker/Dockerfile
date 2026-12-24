# Apache + PHP in een container, bedoeld achter Traefik (of een andere reverse proxy).
# De bestaande .htaccess werkt hier ongewijzigd. Bouwen vanuit de hoofdmap van de repository:
#   docker build -f deploy/docker/Dockerfile -t oliebollen .
FROM php:8.3-apache

# msmtp: mail() van PHP heeft een sendmail-programma nodig; dit stuurt via uw SMTP-server.
RUN apt-get update \
 && apt-get install -y --no-install-recommends msmtp ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && a2enmod rewrite headers remoteip

COPY deploy/docker/apache-app.conf /etc/apache2/conf-available/app.conf
COPY deploy/docker/php-mail.ini    /usr/local/etc/php/conf.d/mail.ini
RUN a2enconf app

COPY . /var/www/html/
# data/ komt als volume van buiten (zie docker-compose.yml); eigenaar moet www-data (uid 33) zijn
RUN mkdir -p /var/www/html/data && chown -R www-data:www-data /var/www/html/data
