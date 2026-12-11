"""
detector_desviaciones.py - Detección de desviaciones (drift) - Unidad IV
Autor: Fabián Reyes Peralta - GTIR246
"""
import json
import sys

import yaml


def cargar_yaml(ruta):
    """Lee y VALIDA el YAML. Si es inválido, el script se detiene."""
    try:
        with open(ruta, encoding="utf-8") as archivo:
            deseado = yaml.safe_load(archivo)
    except yaml.YAMLError as error:
        sys.exit(f"YAML inválido, no se compara el estado: {error}")
    if not isinstance(deseado, dict) or not {"vlans", "interfaces"} <= deseado.keys():
        sys.exit("YAML sin las secciones 'vlans' e 'interfaces', no se compara.")
    return deseado


def consultar_estado_real():
    """Estado real simulado (en práctica: Netmiko o RESTCONF)."""
    return {
        "vlans": [{"id": 10, "nombre": "datos"}, {"id": 20, "nombre": "voz"},
                  {"id": 30, "nombre": "invitados"}],
        "interfaces": [
            {"nombre": "GigabitEthernet0/1", "modo": "acceso", "vlan": 10,
             "ip": "192.168.10.1/24"},
            {"nombre": "GigabitEthernet0/2", "modo": "trunk",
             "vlans_permitidas": [10, 20, 99]},
            {"nombre": "GigabitEthernet0/3", "estado": "shutdown"},
        ],
    }


def comparar(deseado, real):
    """Compara elemento por elemento y regresa la lista de diferencias."""
    difs = []

    def dif(elemento, esperado, encontrado, tipo):
        difs.append({"elemento": elemento, "esperado": esperado,
                     "encontrado": encontrado, "tipo": tipo})

    # --- VLANs ---
    vd = {v["id"]: v["nombre"] for v in deseado["vlans"]}
    vr = {v["id"]: v["nombre"] for v in real["vlans"]}
    for vid, nombre in vd.items():
        if vid not in vr:
            dif(f"VLAN {vid}", f"existe ({nombre})", "no existe", "faltante")
        elif vr[vid] != nombre:
            dif(f"VLAN {vid} nombre", nombre, vr[vid], "valor")
    for vid in sorted(vr.keys() - vd.keys()):       # extras en el equipo
        dif(f"VLAN {vid}", "no existe", f"existe ({vr[vid]})", "extra")

    # --- Interfaces ---
    idd = {i["nombre"]: i for i in deseado["interfaces"]}
    ird = {i["nombre"]: i for i in real["interfaces"]}
    for nombre, esp in idd.items():
        if nombre not in ird:
            dif(nombre, "existe", "no existe", "faltante")
            continue
        for campo, valor in esp.items():
            if campo == "nombre":
                continue
            enc = ird[nombre].get(campo)
            if enc != valor:
                dif(f"{nombre} {campo}", valor, enc, "valor")
    for nombre in sorted(ird.keys() - idd.keys()):  # extras en el equipo
        dif(nombre, "no existe en el YAML", ird[nombre].get("estado", "existe"),
            "extra")
    return difs


if __name__ == "__main__":
    deseado = cargar_yaml("estado_deseado.yaml")
    print(json.dumps(comparar(deseado, consultar_estado_real()),
                     indent=2, ensure_ascii=False))
