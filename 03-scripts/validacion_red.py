"""
validacion_red.py - Revisión matutina de equipos de red (Unidad IV)
Autor: Fabián Reyes Peralta - GTIR246

Qué hace:
  1. Lee el inventario de dispositivos desde inventario.json (ningún host fijo).
  2. Toma las credenciales de variables de entorno (.env con python-dotenv).
  3. Por cada equipo: valida la IP, entra por SSH (Netmiko) y ejecuta
     'show ip interface brief'.
  4. Consulta la API RESTCONF del IOS XE del DevNet Sandbox (Requests) y
     verifica el código HTTP antes de procesar la respuesta.
  5. Guarda un reporte JSON con fecha y hora, host, estado SSH y estado de
     interfaces. Si un equipo falla, se salta y queda registrado.
"""
import ipaddress
import json
import os
import sys
from datetime import datetime

import requests
import urllib3
from dotenv import load_dotenv
from netmiko import ConnectHandler
from requests.auth import HTTPBasicAuth

# El sandbox usa certificado autofirmado: ocultamos el aviso (solo laboratorio).
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()                      # carga el archivo .env si existe
INVENTARIO = os.getenv("INVENTARIO", "inventario.json")
REPORTE = "reporte.json"
TIMEOUT = 10                       # segundos máximos de espera por equipo


def ahora():
    """Fecha y hora actual en formato ISO (librería datetime)."""
    return datetime.now().isoformat(timespec="seconds")


def cargar_inventario(ruta):
    """Lee la lista de dispositivos desde un archivo JSON."""
    with open(ruta, encoding="utf-8") as archivo:
        return json.load(archivo)


def parsear_interfaces(salida):
    """Convierte el texto de 'show ip interface brief' en una lista de dicts."""
    interfaces = []
    for linea in salida.splitlines()[1:]:          # salta el encabezado
        partes = linea.split()
        if len(partes) >= 6:
            interfaces.append({
                "interfaz": partes[0],
                "ip": partes[1],
                "estado": " ".join(partes[4:-1]),  # up / administratively down
                "protocolo": partes[-1],
            })
    return interfaces


def revisar_ssh(equipo, usuario, password):
    """Conecta por SSH con Netmiko y regresa el resumen de interfaces."""
    conexion = ConnectHandler(
        device_type=equipo.get("tipo", "cisco_ios"),
        host=equipo["ip"],
        username=usuario,
        password=password,
        timeout=TIMEOUT,
        conn_timeout=TIMEOUT,
    )
    try:
        salida = conexion.send_command("show ip interface brief")
    finally:
        conexion.disconnect()                       # siempre cerramos la sesión
    detalle = parsear_interfaces(salida)
    arriba = sum(1 for i in detalle if i["estado"] == "up")
    return {"total": len(detalle), "up": arriba,
            "down": len(detalle) - arriba, "detalle": detalle}


def revisar_restconf(host, usuario, password):
    """Consulta GigabitEthernet1 por RESTCONF y verifica el código HTTP."""
    url = (f"https://{host}/restconf/data/"
           "ietf-interfaces:interfaces/interface=GigabitEthernet1")
    cabeceras = {"Accept": "application/yang-data+json"}
    try:
        r = requests.get(url, headers=cabeceras, timeout=TIMEOUT, verify=False,
                         auth=HTTPBasicAuth(usuario, password))
        if r.status_code != 200:                    # verificar ANTES de procesar
            return {"estado": "error", "codigo_http": r.status_code}
        interfaz = r.json()["ietf-interfaces:interface"]
        if isinstance(interfaz, list):              # el router la regresa en lista
            interfaz = interfaz[0]
        return {"estado": "ok", "codigo_http": 200,
                "interfaz": interfaz["name"],
                "habilitada": interfaz.get("enabled")}
    except (requests.RequestException, KeyError, IndexError, ValueError) as error:
        return {"estado": "error", "detalle": f"{type(error).__name__}: {error}"}


def main():
    ssh_user, ssh_pass = os.getenv("SSH_USER"), os.getenv("SSH_PASS")
    api_host = os.getenv("RESTCONF_HOST")
    api_user, api_pass = os.getenv("RESTCONF_USER"), os.getenv("RESTCONF_PASS")
    if not all([ssh_user, ssh_pass, api_host, api_user, api_pass]):
        sys.exit("Faltan variables de entorno. Revisa tu archivo .env")

    reporte = {
        "generado": ahora(),
        "restconf_sandbox": revisar_restconf(api_host, api_user, api_pass),
        "dispositivos": [],
    }

    for equipo in cargar_inventario(INVENTARIO):    # iteramos el inventario
        entrada = {
            "fecha_hora": ahora(),
            "host": equipo.get("ip", "desconocido"),
            "nombre": equipo.get("nombre"),
            "sucursal": equipo.get("sucursal"),
            "estado_ssh": None,
            "estado_interfaces": None,
            "error": None,
        }
        try:
            ipaddress.ip_address(equipo["ip"])      # IP inválida -> ValueError
            entrada["estado_interfaces"] = revisar_ssh(equipo, ssh_user, ssh_pass)
            entrada["estado_ssh"] = "ok"
        except Exception as error:                  # un fallo NO detiene el ciclo
            entrada["estado_ssh"] = "fallo"
            entrada["error"] = f"{type(error).__name__}: {error}"
            print(f"[SALTADO] {entrada['host']}: {entrada['error']}")
        reporte["dispositivos"].append(entrada)     # siempre dejamos constancia

    with open(REPORTE, "w", encoding="utf-8") as archivo:
        json.dump(reporte, archivo, indent=2, ensure_ascii=False)
    print(f"Reporte guardado en {REPORTE}")


if __name__ == "__main__":
    main()
