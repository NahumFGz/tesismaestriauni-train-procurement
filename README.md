# tesismaestriauni-train-budget

CUDA 12.8 para serie 5000 ya está disponible -> pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
https://pytorch.org/get-started/locally/

## Descripción

Este repositorio contiene el código del agente conversacional especializado en consultas SQL para el sistema de transparencia gubernamental. El agente está diseñado para procesar consultas en lenguaje natural, convertirlas en consultas SQL y procesar las respuestas de PostgreSQL para presentarlas de manera clara y estructurada.

## Contexto del Proyecto

Este directorio específico se centra en el agente SQL que será utilizado para:

- Consulta de datos de contrataciones públicas (montos > S/250,000)
- Análisis de conducta parlamentaria (2006-2024)
- Procesamiento de respuestas de PostgreSQL para presentación al usuario

## Estructura del Proyecto

- `data/`: Datos de entrenamiento y ejemplos de consultas SQL
- `docs/`: Documentación técnica del agente SQL
- `notebooks/`: Experimentos y pruebas del agente
- `notebooks_messages/`: Pruebas de procesamiento de mensajes y prompts
- `notebooks_practice/`: Experimentos con diferentes configuraciones de consultas
- `scripts/`: Scripts de utilidad para el entrenamiento y evaluación
- `tools/`: Implementación y pruebas del MCP (Model Context Protocol)
- `validation/`: Métricas y validación del agente SQL
- `venv_budget/`: Entorno virtual de Python

## Requisitos del Sistema

- Python >= 3.11, < 3.12
- CUDA 12.8 (para procesamiento de lenguaje natural)
- PostgreSQL (para consultas a la base de datos)
- SQLAlchemy (para ORM y gestión de consultas)

## Configuración Inicial

### 1. Base de Datos

```bash
docker exec -it db-budget psql -U postgres
CREATE DATABASE "budget-mcp-db";
exit
```

### 2. Instalación de Dependencias

```bash
# Actualizar pip
python3 -m pip install --upgrade pip

# Instalar PyTorch con soporte CUDA 12.8
pip install --pre torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cu128

# Instalar dependencias para el agente SQL
pip install bert-score transformers
```

### 3. Gestión de Dependencias con Poetry

El proyecto utiliza Poetry para la gestión de dependencias. Las dependencias principales incluyen:

- LangChain para el procesamiento de lenguaje natural
- SQLAlchemy para interacción con PostgreSQL
- Herramientas de procesamiento de lenguaje natural
- Bibliotecas para manejo de consultas SQL

## Componentes Principales

- Agente conversacional para consultas SQL
- Sistema de procesamiento de lenguaje natural a SQL
- Procesamiento y formateo de respuestas de PostgreSQL
- Integración con MCP (Model Context Protocol)
