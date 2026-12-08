#!/bin/sh
# Backup diário do Postgres de produção (pg_dump compactado), mantendo os
# últimos DIAS_RETENCAO dias. Rode da raiz do repositório ou pelo cron:
#   0 3 * * * /home/ubuntu/MedStock-AI/deploy/backup.sh >> /home/ubuntu/backups/backup.log 2>&1
#
# Cópia fora da máquina: com BUCKET_BACKUP definido (no topo do crontab, para
# valer também no backup que o atualizar.sh faz antes de cada deploy), o arquivo
# é enviado ao S3 em s3://$BUCKET_BACKUP/diario/. A credencial vem da função IAM
# da EC2, e a retenção no bucket é feita por uma regra de ciclo de vida. Sem a
# variável, o backup continua só local.
set -eu

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
DESTINO="${DESTINO_BACKUP:-$HOME/backups}"
DIAS_RETENCAO="${DIAS_RETENCAO:-7}"
BUCKET_BACKUP="${BUCKET_BACKUP:-}"
REGIAO_BACKUP="${REGIAO_BACKUP:-us-east-2}"
# O cron não tem /snap/bin no PATH, onde o snap instala a AWS CLI.
AWS_CLI="${AWS_CLI:-/snap/bin/aws}"
ARQUIVO="$DESTINO/medstock_$(date +%Y-%m-%d_%H%M).sql.gz"

mkdir -p "$DESTINO"
cd "$RAIZ"
docker compose -f docker-compose.prod.yml exec -T db \
	pg_dump -U postgres --clean --if-exists medstock | gzip > "$ARQUIVO"

# Um dump vazio indica falha; não deixa ele substituir os bons na rotação.
if [ ! -s "$ARQUIVO" ] || [ "$(gzip -cd "$ARQUIVO" | head -c 1 | wc -c)" -eq 0 ]; then
	rm -f "$ARQUIVO"
	echo "$(date '+%F %T') ERRO: backup vazio" >&2
	exit 1
fi

find "$DESTINO" -name 'medstock_*.sql.gz' -mtime +"$DIAS_RETENCAO" -delete
echo "$(date '+%F %T') OK: $ARQUIVO ($(du -h "$ARQUIVO" | cut -f1))"

# A falha no envio não derruba o script: o backup local já está feito e o
# atualizar.sh cancelaria o deploy por causa do S3. A linha com "ERRO" cai no
# filtro FalhasDeploy do CloudWatch e dispara o alarme.
if [ -n "$BUCKET_BACKUP" ]; then
	if "$AWS_CLI" s3 cp "$ARQUIVO" "s3://$BUCKET_BACKUP/diario/" \
		--region "$REGIAO_BACKUP" --only-show-errors; then
		echo "$(date '+%F %T') S3 enviado: s3://$BUCKET_BACKUP/diario/$(basename "$ARQUIVO")"
	else
		echo "$(date '+%F %T') ERRO: envio do backup ao S3 falhou" >&2
	fi
fi
