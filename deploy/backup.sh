#!/bin/bash
# 배달도서관 DB를 압축해 S3에 올린다. cron이 매일 실행한다 (deploy/README.md 6번)
set -euo pipefail
cd "$(dirname "$0")"
source .env

file="library_$(date +%F).sql.gz"
trap 'rm -f "/tmp/$file"' EXIT
docker compose -f ../capston_design/docker-compose.yml exec -T db sh -c \
  'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump -ulibrary --single-transaction --no-tablespaces delivery_library' \
  | gzip > "/tmp/$file"
aws s3 cp "/tmp/$file" "s3://$BACKUP_BUCKET/$file"
