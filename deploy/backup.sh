#!/bin/bash
# 배달도서관 DB를 압축해 S3에 올린다. cron이 매일 실행한다 (deploy/README.md 6번)
set -euo pipefail
cd "$(dirname "$0")"
source .env

latest="$HOME/library_latest.sql.gz"  # 서버에는 가장 최근 것 하나만 덮어써서 남긴다
docker compose -f ../capston_design/docker-compose.yml exec -T db sh -c \
  'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump -ulibrary --single-transaction --no-tablespaces delivery_library' \
  | gzip > "$latest"
aws s3 cp "$latest" "s3://$BACKUP_BUCKET/library_$(date +%F).sql.gz"
