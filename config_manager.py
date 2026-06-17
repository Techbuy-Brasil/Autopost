import json
import os
from datetime import datetime

CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
CLIENTS_FILE = os.path.join(CONFIG_DIR, "clients.json")


def _load():
    if not os.path.exists(CLIENTS_FILE):
        return {}
    with open(CLIENTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data):
    with open(CLIENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def list_clients():
    data = _load()
    if not data:
        print("Nenhum cliente cadastrado.")
        return
    print(f"{'ID':<20} {'Nome':<25} {'Facebook':<12} {'Instagram':<12}")
    print("-" * 70)
    for cid, info in data.items():
        fb = "Sim" if info.get("page_id") else "Não"
        ig = "Sim" if info.get("instagram_id") else "Não"
        print(f"{cid:<20} {info.get('nome', '---'):<25} {fb:<12} {ig:<12}")


def add_client(client_id, nome, page_id, instagram_id, access_token):
    data = _load()
    if client_id in data:
        print(f"Cliente '{client_id}' já existe. Use 'update' para alterar.")
        return False
    data[client_id] = {
        "nome": nome,
        "page_id": page_id,
        "instagram_id": instagram_id,
        "access_token": access_token,
        "criado_em": datetime.now().isoformat(),
        "atualizado_em": datetime.now().isoformat(),
    }
    _save(data)
    print(f"Cliente '{client_id}' cadastrado com sucesso.")
    return True


def update_client(client_id, **kwargs):
    data = _load()
    if client_id not in data:
        print(f"Cliente '{client_id}' não encontrado.")
        return False
    allowed = {"nome", "page_id", "instagram_id", "access_token"}
    for k, v in kwargs.items():
        if k in allowed and v is not None:
            data[client_id][k] = v
    data[client_id]["atualizado_em"] = datetime.now().isoformat()
    _save(data)
    print(f"Cliente '{client_id}' atualizado com sucesso.")
    return True


def remove_client(client_id):
    data = _load()
    if client_id not in data:
        print(f"Cliente '{client_id}' não encontrado.")
        return False
    del data[client_id]
    _save(data)
    print(f"Cliente '{client_id}' removido com sucesso.")
    return True


def get_client(client_id):
    data = _load()
    return data.get(client_id)


def get_all_clients():
    return _load()
