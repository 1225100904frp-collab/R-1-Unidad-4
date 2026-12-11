from validar_ip import validar_ip


def test_ip_bien_formada():
    assert validar_ip("192.168.10.1") is True


def test_octeto_fuera_de_rango():
    assert validar_ip("10.0.12.260") is False


def test_cadena_sin_formato_ip():
    assert validar_ip("hola-red") is False
