"""Extrae cuerpo y adjuntos de los correos .eml a ref/.

Los correos traen los informes y documentos de trabajo (borrador de
necesidades de formacion, guia de busqueda de recursos, marco de competencias).
Nada de lo extraido se versiona.
"""
from __future__ import annotations

import email
import re
from email import policy
from pathlib import Path

import pandas as pd

from . import config


def _nombre_seguro(nombre: str) -> str:
    return re.sub(r"[^\w.\- ]", "_", Path(nombre).name).strip() or "adjunto"


def extraer(origen: Path | None = None, destino: Path | None = None) -> pd.DataFrame:
    origen = origen or config.CORREOS
    destino = destino or config.REF
    filas = []
    for ruta in sorted(origen.glob("*.eml")):
        with open(ruta, "rb") as f:
            msg = email.message_from_binary_file(f, policy=policy.default)
        carpeta = destino / _nombre_seguro(ruta.stem)
        carpeta.mkdir(parents=True, exist_ok=True)
        cuerpo = msg.get_body(preferencelist=("plain",))
        if cuerpo is not None:
            (carpeta / "_cuerpo.txt").write_text(cuerpo.get_content(), encoding="utf-8")
        for parte in msg.iter_attachments():
            nombre = parte.get_filename()
            if not nombre:
                continue
            datos = parte.get_payload(decode=True) or b""
            (carpeta / _nombre_seguro(nombre)).write_bytes(datos)
            filas.append(
                {
                    "correo": ruta.name,
                    "fecha": str(msg["Date"]),
                    "asunto": str(msg["Subject"]),
                    "adjunto": _nombre_seguro(nombre),
                    "tipo": parte.get_content_type(),
                    "bytes": len(datos),
                }
            )
    return pd.DataFrame(filas, columns=["correo", "fecha", "asunto", "adjunto", "tipo", "bytes"])
