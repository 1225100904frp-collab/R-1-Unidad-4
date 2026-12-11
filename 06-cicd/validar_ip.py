"""Función que valida una dirección IPv4 antes de configurarla."""
import ipaddress


def validar_ip(texto):
    """True si 'texto' es una IPv4 válida; False en cualquier otro caso."""
    try:
        ipaddress.IPv4Address(texto)
        return True
    except ValueError:
        return False
