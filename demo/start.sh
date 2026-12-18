set -eu
# Use the original gateway with Compose DNS and one extra uncached route.
sed -e 's/host.docker.internal:8000/backend:8000/' \
    -e '/server host.docker.internal:800[12]/d' \
    -e '/location \/v1\//i\        location /demo/ { proxy_pass http://price_service_backend; access_log off; }' \
    /base.conf > /etc/nginx/nginx.conf
exec nginx -g 'daemon off;'
