import json
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

PASTA_SAIDA = Path("dados/landing")


def gerar_evento(id_viagem, data_hora):
    if random.random() < 0.05:
        olhos_fechados = random.uniform(1.5, 3.0)
    else:
        olhos_fechados = random.uniform(0.1, 0.4)

    evento = {
        "id_evento": str(uuid.uuid4()),
        "id_viagem": id_viagem,
        "data_hora": data_hora.isoformat(timespec="seconds"),
        "velocidade_kmh": round(random.gauss(80, 10), 1),
        "frenagem_brusca": random.random() < 0.02,
        "olhos_fechados_seg": round(olhos_fechados, 2),
        "rpm": random.randint(1200, 2000),
    }
    return evento


def simular_viagem(id_viagem, inicio, qtd_eventos, intervalo_seg):
    eventos = []
    data_hora = inicio
    for i in range(qtd_eventos):
        evento = gerar_evento(id_viagem, data_hora)
        eventos.append(evento)
        data_hora = data_hora + timedelta(seconds=intervalo_seg)
    return eventos


def salvar_jsonl(eventos, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as arquivo:
        for evento in eventos:
            arquivo.write(json.dumps(evento, ensure_ascii=False) + "\n")


inicio = datetime(2026, 12, 7, 20, 0, 0)
eventos = simular_viagem(id_viagem=7, inicio=inicio, qtd_eventos=20, intervalo_seg=30)

arquivo = PASTA_SAIDA / "viagem_7.jsonl"
salvar_jsonl(eventos, arquivo)

print(f"{len(eventos)} eventos salvos em {arquivo}")
