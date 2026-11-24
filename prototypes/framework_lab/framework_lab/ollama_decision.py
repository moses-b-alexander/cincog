"""Run an open System One checkpoint through Ollama on the local machine."""
import base64
from http.client import HTTPConnection, HTTPException
import json

from .jev import JevChoice


def local_request(path, body=None, timeout=180):
    connection = HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        if body is None:
            connection.request("GET", path)
        else:
            connection.request("POST", path, json.dumps(body).encode("utf8"),
                               {"Content-Type": "application/json"})
        response = connection.getresponse()
        data = response.read()
        try:
            return {"status": response.status, "response": data.decode("utf8")}
        except UnicodeDecodeError:
            return {"status": response.status, "response_base64": base64.b64encode(data).decode("ascii")}
    finally:
        connection.close()


def native_choice(body):
    try:
        return local_request("/v1/systemone", body)
    except (OSError, HTTPException) as exc:
        return {"transport_error": type(exc).__name__}


class OllamaDecision(JevChoice):
    """Use the shared choice contract, vector checks and B admission with a local transport."""
    def __init__(self, model, *, selection="argmax", seed=61101, transport=native_choice):
        super().__init__(model, selection=selection, seed=seed, transport=transport)

    def identity(self):
        return {**super().identity(), "provider": "local_ollama_systemone"}

    def criteria(self, catalog):
        # In a single string field the literal choice already names its complete value.
        # Ollama accepts null descriptions. Numeric or compound options still need their mapping.
        if (len({cmd["action"] for cmd in catalog.values()}) == 1
                and all(list(cmd["args"].values()) == [label] for label, cmd in catalog.items())):
            return dict.fromkeys(catalog)
        return super().criteria(catalog)
