# Imagem base: Linux pequeno com Python 3.11
FROM python:3.11-slim

# Pasta de trabalho dentro do container
WORKDIR /app

# Copia o codigo do rApp para dentro do container
COPY rapp_consulta.py /app/

# Cria um usuario comum: o rApp nao roda como administrador (root)
RUN useradd -u 1001 -m rapp
USER rapp

# Porta da pagina /health e /status
EXPOSE 8080

# Comando que inicia o rApp quando o container sobe
CMD ["python", "rapp_consulta.py"]