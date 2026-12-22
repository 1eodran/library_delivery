# AWS 배포 안내

EC2 서버 한 대에 배달도서관과 [CNC 고장 예측](https://github.com/1eodran/cnc_milling_machine)을 함께 올립니다. 아직 실제 AWS에는 올리지 않았고, 내 PC의 Docker에서 실행 · HTTPS 연결 · DB 백업과 복구를 확인했습니다.

```text
인터넷 ─ 443 ─ Caddy (HTTPS) ┬─ 127.0.0.1:5500  배달도서관 ─ MySQL
                             └─ 127.0.0.1:8501  CNC 화면 ─ CNC 예측 API
```

## 비용

서버를 켜 두는 동안 계속 나갑니다. 서울 리전 t3.small 기준 한 달 약 24달러입니다(세금 제외, 2026.12 확인. 올리기 전에 [AWS 요금 계산기](https://calculator.aws)로 다시 확인).

| 항목 | 한 달 |
|---|---|
| EC2 t3.small (메모리 2GB), 시간당 0.026달러 | 약 19달러 |
| 공인 IP 1개, 시간당 0.005달러 | 약 3.7달러 |
| 디스크 20GB | 약 2달러 |

컨테이너 5개가 쓰는 메모리는 내 PC에서 약 600MB였습니다. 운영체제와 이미지 빌드까지 생각하면 1GB(t3.micro)는 빠듯해 2GB를 씁니다.

## 1. 예산 알림

AWS 콘솔 → Billing → Budgets에서 월 예산(예: 30달러)과 이메일 알림을 먼저 만듭니다.

## 2. 서버 만들기 (EC2, 서울 리전)

| 항목 | 값 |
|---|---|
| 운영체제 | Ubuntu 24.04 LTS (x86) |
| 인스턴스 유형 | t3.small |
| 디스크 | gp3 20GB |
| 보안 그룹 | 22번은 **내 IP만**, 80 · 443번은 모두 허용. 나머지는 열지 않음 |

탄력적 IP를 하나 만들어 서버에 연결합니다. 서버를 껐다 켜도 주소가 바뀌지 않습니다.

## 3. 도메인

카메라와 위치 기능은 HTTPS에서만 동작하므로 도메인이 필요합니다. [DuckDNS](https://www.duckdns.org)에서 무료 주소 2개(배달도서관, CNC)를 만들고 탄력적 IP를 넣습니다.

카카오 개발자 콘솔의 JavaScript SDK 도메인에 `https://배달도서관 주소`를 등록합니다. 등록하지 않으면 지도가 나오지 않습니다.

## 4. 서버 준비

SSH로 접속해 Docker를 설치하고, 메모리가 모자랄 때 쓸 스왑 2GB를 만듭니다.

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
exit
```

다시 접속해 저장소를 받고 `.env`를 만듭니다.

```bash
git clone https://github.com/1eodran/library_delivery.git
git clone https://github.com/1eodran/cnc_milling_machine.git
cp library_delivery/capston_design/.env.example library_delivery/capston_design/.env
cp library_delivery/deploy/.env.example library_delivery/deploy/.env
cp cnc_milling_machine/.env.example cnc_milling_machine/.env
```

`nano`로 세 파일을 열어 실제 값을 넣습니다. `MYSQL_PASSWORD`는 영문자와 숫자로 길게 만들고, `DATABASE_URL`은 Compose가 알아서 만드니 그대로 둡니다.

## 5. 실행

```bash
docker compose -f ~/library_delivery/capston_design/docker-compose.yml up -d --build
docker compose -f ~/cnc_milling_machine/docker-compose.yml up -d --build
docker compose -f ~/library_delivery/deploy/docker-compose.yml up -d
```

두 주소에 `https://`로 접속해 확인합니다.

- 배달도서관: 지도 표시, 로그인, 책 검색, 휴대폰에서 바코드 촬영과 위치
- CNC: 고장 예측 결과, AI 질의응답

처음 실행하면 테스트용 가상 회원과 기록이 들어갑니다. MySQL 비밀번호는 첫 실행 때 정해지므로, 나중에 `.env`만 바꾸면 접속되지 않습니다.

## 6. 매일 백업

1. S3에 비공개 버킷을 만들고, 수명 주기 규칙으로 14일 지난 파일을 지우게 합니다.
2. 그 버킷에 `s3:PutObject`만 허용하는 IAM 역할을 만들어 EC2에 연결합니다. 서버에 AWS 키를 저장하지 않습니다.
3. 서버에서 AWS CLI를 설치하고 한 번 실행해 봅니다. 버킷 이름은 `deploy/.env`의 `BACKUP_BUCKET`에 넣습니다.

```bash
sudo snap install aws-cli --classic
bash ~/library_delivery/deploy/backup.sh
```

4. `crontab -e`에 아래 한 줄을 넣으면 매일 새벽 4시(한국 시간, 서버 시계는 UTC)에 백업합니다.

```text
0 19 * * * PATH=/snap/bin:/usr/bin:/bin bash $HOME/library_delivery/deploy/backup.sh >> $HOME/backup.log 2>&1
```

**복구:** 백업 파일을 서버에 두고 실행합니다. 지금 DB의 내용이 백업 시점으로 바뀝니다.

```bash
cd ~/library_delivery/capston_design
gunzip -c ~/library_latest.sql.gz | docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -ulibrary delivery_library'
```

## 7. 코드를 고친 뒤 다시 올리기

```bash
cd ~/library_delivery && git pull
docker compose -f capston_design/docker-compose.yml up -d --build
```

## 8. 그만둘 때

EC2를 **중지**만 하면 디스크와 공인 IP 요금은 계속 나갑니다. 완전히 끝내려면 인스턴스를 종료(삭제)하고 탄력적 IP를 해제합니다.
