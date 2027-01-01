import json
import random
import uuid
from datetime import datetime


def gerar_evento(id_viagem):
    evento = {
        "id_evento": str(uuid.uuid4()),
        "id_viagem": id_viagem,
        "data_hora": datetime.now().isoformat(timespec="seconds"),
        "velocidade_kmh": round(random.uniform(0, 110), 1),
        "frenagem_brusca": random.random() < 0.05,
        "olhos_fechados_seg": round(random.uniform(0, 2.5), 2),
    }
    return evento


for i in range(5):
    evento = gerar_evento(id_viagem=3)
    print(json.dumps(evento, ensure_ascii=False))
