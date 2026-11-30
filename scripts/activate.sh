#!/usr/bin/env bash

# Uso: source scripts/activate.sh

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "Execute: source scripts/activate.sh"
    exit 1
fi

DOCFLOW_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$DOCFLOW_ROOT" || return 1

# Carregar variáveis do .env
if [[ ! -f .env ]]; then
    echo "ERRO: arquivo .env não encontrado."
    return 1
fi

set -a
source .env
set +a

export AWS_PROFILE="${AWS_PROFILE:-unifor-dev}"
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-2}"
export AWS_REGION="${AWS_REGION:-$AWS_DEFAULT_REGION}"
export CHALICE_STAGE="${CHALICE_STAGE:-dev}"

# Impedir que credenciais estáticas substituam o perfil
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN

# Ativar ambiente Python
VENV="$HOME/data-science/academic/unifor/venv310"

if [[ -f "$VENV/bin/activate" ]]; then
    source "$VENV/bin/activate"
else
    echo "AVISO: ambiente virtual não encontrado: $VENV"
fi

echo "======================================"
echo " DocFlow AI - Ambiente de desenvolvimento"
echo "======================================"
echo "Perfil AWS: $AWS_PROFILE"
echo "Região: $AWS_DEFAULT_REGION"
echo "Stage: $CHALICE_STAGE"
echo "Bucket: $DOCFLOW_BUCKET"
echo

# Confirmar identidade sem exibir credenciais
echo "Validando autenticação AWS..."

IDENTITY=$(aws sts get-caller-identity \
    --profile "$AWS_PROFILE" \
    --query 'Arn' \
    --output text 2>/dev/null)

if [[ -z "$IDENTITY" ]]; then
    echo "Sessão indisponível. Iniciando AWS Login..."

    if ! aws login --profile "$AWS_PROFILE"; then
        echo "Login convencional falhou. Tentando modo remoto..."

        if ! aws login --profile "$AWS_PROFILE" --remote; then
            echo "ERRO: não foi possível autenticar na AWS."
            return 1
        fi
    fi
fi

# Confirmar autenticação depois do login
if ! aws sts get-caller-identity \
    --profile "$AWS_PROFILE"; then

    echo "ERRO: não foi possível validar a identidade AWS."
    return 1
fi

echo
echo "Ambiente DocFlow AI configurado com sucesso."
echo
echo "Comandos disponíveis:"
echo "  chalice deploy --stage $CHALICE_STAGE"
echo "  chalice logs --name process_document"
echo "  aws s3 ls s3://$DOCFLOW_BUCKET/"