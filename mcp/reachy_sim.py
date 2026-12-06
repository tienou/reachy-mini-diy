"""Connecteur MCP stdio pour l’Atelier Reachy déjà ouvert."""
import argparse
import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from enum import Enum

import httpx
import psutil
from mcp.server.fastmcp import FastMCP, Image
from mcp.types import ToolAnnotations

catalogue = Path(__file__).resolve().parents[1] / "simulation/atelier/emotions/catalogue.json"
commands = {"oui":"OUI", "dodo":"DODO", "reveil":"REVEIL"}
commands.update({r["command"].lower():r["command"] for r in json.loads(catalogue.read_text(encoding="utf-8"))})
Geste = Enum("Geste", {name:name for name in commands}, type=str)


def engine_port(engine):
    ports = []
    for proc in psutil.process_iter(["name"]):
        if proc.info["name"] != engine.name:
            continue
        try:
            if Path(proc.exe()) != engine or "--desktop" not in proc.cmdline():
                continue
            ports.extend(c.laddr.port for c in proc.net_connections(kind="tcp4")
                         if c.status == psutil.CONN_LISTEN and c.laddr.ip == "127.0.0.1")
        except psutil.NoSuchProcess:
            continue
    if not ports:
        raise ValueError("Ouvre l’Atelier Reachy sur ce PC puis réessaie.")
    if len(ports) != 1:
        raise ValueError("Plusieurs simulateurs sont ouverts. Choisis leur port avec --port.")
    return ports[0]


async def state(client):
    response = await client.get("/etat")
    response.raise_for_status()
    data = response.json()
    # La session audio interne et les données de capture restent dans l’Atelier.
    etat = {key: data[key] for key in ("mode", "pose", "contacts", "actifs", "couple", "vue", "micro")}
    if "chargesAppuisN" in data:
        etat["chargesAppuisN"] = data["chargesAppuisN"]
    etat["pollen"] = data.get("pollen", False)
    return etat


def create_server(engine=None, port=None):
    server = FastMCP("Atelier Reachy", log_level="WARNING")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    gesture_lock = asyncio.Lock()
    read_only = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

    @asynccontextmanager
    async def connection():
        target = port or await asyncio.to_thread(engine_port, engine)
        origin = f"http://127.0.0.1:{target}"
        try:
            async with httpx.AsyncClient(base_url=origin, headers={"Origin": origin},
                                         trust_env=False, follow_redirects=False, timeout=3) as client:
                yield client
        except httpx.HTTPError as error:
            raise ValueError(f"Communication interrompue avec l’Atelier local : {error}") from error

    @server.tool(annotations=read_only)
    async def lire_etat() -> dict:
        """Lire le mode, la pose [tangage, roulis, lacet] en degrés, les quatre charges d'appui en N si disponibles, les servos actifs, le couple maximal en N·m, la vue et le statut du micro."""
        async with connection() as client:
            return await state(client)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
    async def faire_geste(geste: Geste) -> dict:
        """Faire dormir, réveiller, hocher la tête ou jouer une émotion. Attendre la fin du mouvement et renvoyer l’état vérifié."""
        async with gesture_lock, connection() as client:
            geste = geste.value
            animation = geste not in ("dodo","reveil")
            observed = await state(client)
            if animation and observed["pollen"]:
                raise ValueError("Pour ce geste, sélectionne l’Atelier classique. Le prototype rejoue le dodo et le réveil.")
            def finished():
                if observed["pollen"]:
                    return observed["mode"] == ("endormi" if geste == "dodo" else "éveillé")
                if geste == "dodo":
                    return observed["mode"] == "endormi" and observed["contacts"] == 4 and observed["actifs"] == 0 and observed["couple"] == 0
                return observed["mode"] == "éveillé" and observed["actifs"] == 9

            if not animation and finished():
                return observed
            if animation and observed["mode"] != "éveillé":
                raise ValueError("Ce geste commence à l’état éveillé.")
            response = await client.post("/commander", content=commands[geste],
                                         headers={"Content-Type": "text/plain"})
            response.raise_for_status()
            started = False
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                observed = await state(client)
                started |= observed["mode"] == ("hochement" if geste == "oui" else commands[geste])
                if finished() and (not animation or started):
                    return observed
                await asyncio.sleep(.10)
            raise ValueError("Geste non confirmé. Dernier état : " + json.dumps(observed, ensure_ascii=False))

    @server.tool(annotations=read_only)
    async def voir_simulation() -> Image:
        """Obtenir une image JPEG de la scène 3D du simulateur."""
        async with connection() as client:
            response = await client.get("/scene.jpg")
            response.raise_for_status()
            if response.headers.get("content-type") != "image/jpeg" or not response.content.startswith(b"\xff\xd8"):
                raise ValueError("Le rendu JPEG du simulateur est indisponible.")
            return Image(data=response.content, format="jpeg")

    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    endpoint = parser.add_mutually_exclusive_group(required=True)
    endpoint.add_argument("--engine", type=Path, help="Chemin de l’exécutable reachy-engine du simulateur installé")
    endpoint.add_argument("--port", type=int, help="Port d’un simulateur explicitement lancé sur 127.0.0.1")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("--port doit être compris entre 1 et 65535")
    create_server(args.engine.resolve() if args.engine else None, args.port).run(transport="stdio")
