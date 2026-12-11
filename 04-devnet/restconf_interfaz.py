"""
restconf_interfaz.py - Laboratorio Cisco DevNet: API RESTCONF (Unidad IV)
Autor: Fabián Reyes Peralta - GTIR246
Consulta la interfaz GigabitEthernet1 del IOS XE del DevNet Sandbox.
"""
import os

import requests
import urllib3
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
load_dotenv()

# --- 1. Datos de conexión (desde variables de entorno, no en el código) ---
HOST = os.getenv("RESTCONF_HOST", "10.10.20.48")
USUARIO = os.getenv("RESTCONF_USER")
PASSWORD = os.getenv("RESTCONF_PASS")

# --- 2. Petición: URL, cabecera y autenticación básica ---
URL = (f"https://{HOST}/restconf/data/"
       "ietf-interfaces:interfaces/interface=GigabitEthernet1")
CABECERAS = {"Accept": "application/yang-data+json"}

r = requests.get(URL, headers=CABECERAS, timeout=15, verify=False,
                 auth=HTTPBasicAuth(USUARIO, PASSWORD))

# --- 3. Verificar el código de estado antes de procesar ---
print("Código HTTP:", r.status_code)
r.raise_for_status()          # si es 401, 404, 406... lanza HTTPError y se detiene

# --- 4. Extraer los tres campos del JSON ---
datos = r.json()["ietf-interfaces:interface"]
if isinstance(datos, list):      # el router regresa la interfaz dentro de una lista
    datos = datos[0]
nombre = datos["name"]
direcciones = datos.get("ietf-ip:ipv4", {}).get("address", [])
ip = direcciones[0]["ip"] if direcciones else "sin IP"
estado = "activa" if datos.get("enabled") else "inactiva"

print("Interfaz:", nombre)
print("Dirección IP:", ip)
print("Estado:", estado)
