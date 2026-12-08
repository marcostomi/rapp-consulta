"""Simulador para testar o rApp Hello RAN so com Python (sem Docker, sem InfluxDB).

Faz o papel de:
  - InfluxDB do SMO (POST /api/v2/query): devolve usuarios por celula, com tag de PLMN;
  - API de configuracao (GET /config): devolve o PLMN da celula.
Os numeros de usuarios mudam a cada consulta, como numa rede real.

Uso:  python simulador_ran.py      (deixe rodando e abra outro terminal)
"""
import json
import random
from http.server import BaseHTTPRequestHandler, HTTPServer

CELULAS = {"CellId1": "72410", "CellId2": "72410"}
CONFIG = {"NRCellCU": {"id": "CellId1", "attributes": {
    "plmnInfoList": [{"plmnId": {"mcc": "724", "mnc": "10"}}]}}}


def csv_influx() -> str:
    linhas = [",result,table,_start,_stop,_time,_value,_field,_measurement,plmnId"]
    t = 0
    for cel, plmn in CELULAS.items():
        conn = random.randint(2, 40)
        valores = {"RRC.ConnMean": conn, "RRC.ConnMax": conn + random.randint(0, 8),
                   "DRB.MeanActiveUeDl": max(0, conn // 3), "DRB.MeanActiveUeUl": max(0, conn // 5)}
        for campo, valor in valores.items():
            linhas.append(f",_result,{t},s,e,now,{valor},{campo},{cel},{plmn}")
            t += 1
    return "\n".join(linhas) + "\n"


class Handler(BaseHTTPRequestHandler):
    def _enviar(self, corpo: bytes, tipo: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):  # consulta Flux do InfluxDB
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        print("rApp consultou o InfluxDB simulado")
        self._enviar(csv_influx().encode(), "text/csv")

    def do_GET(self):  # API de configuracao
        print("rApp consultou a API de configuracao simulada")
        self._enviar(json.dumps(CONFIG).encode(), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Simulador da RAN em http://localhost:8086  (Ctrl+C para parar)")
    HTTPServer(("0.0.0.0", 8086), Handler).serve_forever()
