"""rApp de consulta: le usuarios conectados por celula e o PLMN (nao altera a RAN)."""
import csv, io, json, os, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

# ---- 1. Configuracao (vem de variaveis de ambiente; no cluster, do Helm) ----
INFLUX_URL = os.getenv("INFLUXDB_URL", "http://127.0.0.1:8086")
INFLUX_ORG = os.getenv("INFLUXDB_ORG", "est")
INFLUX_BUCKET = os.getenv("INFLUXDB_BUCKET", "pm-logg-bucket")
INFLUX_TOKEN = os.getenv("INFLUXDB_TOKEN", "")
KPIS = os.getenv("KPIS", "RRC.ConnMean,RRC.ConnMax").split(",")
INTERVALO = int(os.getenv("INTERVAL_SECONDS", "10"))

ultimo_resultado = {}   # o que a pagina /status mostra


# ---- 2. Consulta ao InfluxDB ----
def consultar():
    filtro = " or ".join(f'r._field == "{k}"' for k in KPIS)
    flux = (f'from(bucket: "{INFLUX_BUCKET}") |> range(start: -15m) '
            f'|> filter(fn: (r) => {filtro}) |> last()')
    pedido = urllib.request.Request(
        f"{INFLUX_URL}/api/v2/query?org={INFLUX_ORG}", data=flux.encode(), method="POST",
        headers={"Content-Type": "application/vnd.flux", "Accept": "application/csv",
                 "Authorization": f"Token {INFLUX_TOKEN}"})
    texto = urllib.request.urlopen(pedido, timeout=10).read().decode()
    celulas = {}
    for linha in csv.DictReader(l for l in io.StringIO(texto) if l.strip()):
        if linha.get("_field") in KPIS:
            cel = celulas.setdefault(linha["_measurement"], {"plmn": linha.get("plmnId", "-")})
            cel[linha["_field"]] = float(linha["_value"])
    return celulas


# ---- 3. Pagina web: /health (Kubernetes) e /status (resultado) ----
class Pagina(BaseHTTPRequestHandler):
    def do_GET(self):
        corpo = {"status": "ok"} if self.path == "/health" else ultimo_resultado
        dados = json.dumps(corpo, indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *args):
        pass


# ---- 4. Ciclo principal: consultar -> mostrar -> esperar ----
if __name__ == "__main__":
    threading.Thread(target=HTTPServer(("0.0.0.0", 8080), Pagina).serve_forever, daemon=True).start()
    print(f"rApp de consulta iniciado. InfluxDB: {INFLUX_URL} | KPIs: {KPIS}")
    while True:
        try:
            ultimo_resultado = consultar()
            for celula, dados in ultimo_resultado.items():
                print(f"{celula} | PLMN {dados['plmn']} | " +
                      ", ".join(f"{k}={dados[k]:g}" for k in KPIS if k in dados))
        except Exception as erro:
            print(f"Erro ao consultar o InfluxDB: {erro}")
        time.sleep(INTERVALO)