import pytest

from mcp_server.knowledge import get_knowledge_base, normalize_text


@pytest.fixture(scope="module")
def kb():
    return get_knowledge_base()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2 huevos", "huevo"),
        ("Arroz blanco", "arroz"),
        ("cebollas", "cebolla"),
        ("pechuga de pollo", "pollo"),
        ("1 lata de atún", "atún"),
        ("champiñones", "champiñón"),
        ("caldo de pollo", "caldo de pollo"),
        ("aceite de oliva", "aceite"),
        ("ñame", "ñame"),
        ("TOMATES PICADOS", "tomate"),
    ],
)
def test_lookup_normaliza_sinonimos_cantidades_y_plurales(kb, raw, expected):
    assert kb.lookup(raw).name == expected


def test_lookup_desconocido_devuelve_none(kb):
    assert kb.lookup("piedra") is None
    assert kb.lookup("   ") is None


def test_normalize_separa_reconocidos_y_desconocidos_sin_duplicados(kb):
    result = kb.normalize(["huevo", "2 huevos", "zapato", "", "arroz"])
    assert [r["name"] for r in result["recognized"]] == ["huevo", "arroz"]
    assert result["unknown"] == ["zapato"]


def test_normalize_text_quita_tildes_y_signos():
    assert normalize_text("  Champiñón, ¡Fresco! ") == "champinon fresco"


def test_despensa_basica(kb):
    assert kb.pantry == ["sal", "pimienta", "aceite", "agua", "azúcar"]
    assert kb.is_pantry("sal de mesa")
    assert not kb.is_pantry("arroz")


@pytest.mark.parametrize(
    ("ingredient", "vegetariano", "vegano"),
    [
        ("pollo", True, True),
        ("jamón", True, True),
        ("camarones", True, True),
        ("caldo de pollo", True, True),
        ("huevo", False, True),
        ("queso", False, True),
        ("miel", False, True),
        ("arroz", False, False),
        ("leche de coco", False, False),
        ("carne de soya", False, False),
    ],
)
def test_violates_diet(kb, ingredient, vegetariano, vegano):
    assert kb.violates_diet(ingredient, "vegetariano") is vegetariano
    assert kb.violates_diet(ingredient, "vegano") is vegano


def test_violates_diet_respaldo_para_no_catalogados(kb):
    assert kb.violates_diet("carne mechada especial", "vegetariano")
    assert not kb.violates_diet("quinoa roja", "vegano")


def test_dieta_no_soportada(kb):
    with pytest.raises(ValueError):
        kb.violates_diet("arroz", "keto")


def test_check_diet(kb):
    result = kb.check_diet(["pollo", "arroz", "queso"], "vegetariano")
    assert result == {"diet": "vegetariano", "compliant": False, "violations": ["pollo"]}


def test_substitutions(kb):
    assert "tofu" in kb.substitutions("pechuga de pollo", "vegetariano")
    assert kb.substitutions("arroz", "vegetariano") == []
    assert kb.substitutions("inexistente", "vegano") == []


def test_search(kb):
    assert kb.search("pa", limit=3)[0].startswith("pa")
    assert len(kb.search("", limit=5)) == 5
