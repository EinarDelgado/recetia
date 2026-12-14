import pytest

from app import rules
from tests.conftest import make_recipe

PANTRY = ["sal", "pimienta", "aceite", "agua", "azúcar"]


@pytest.mark.parametrize(
    ("message", "topic"),
    [
        ("¿Cuántas calorías tiene?", "nutrición detallada"),
        ("dame la información nutricional", "nutrición detallada"),
        ("¿Dónde puedo comprar el pollo?", "compras en línea"),
        ("pídelo a domicilio", "compras en línea"),
        ("quiero registrarme", "registro de usuarios"),
        ("Hazla vegetariana", None),
        ("tengo arroz y huevo", None),
    ],
)
def test_detect_out_of_scope(message, topic):
    assert rules.detect_out_of_scope(message) == topic


@pytest.mark.parametrize(
    ("message", "expected"),
    [("Hazla vegetariana", True), ("con menos ingredientes", True), ("sin cebolla", True),
     ("hola", False), ("arroz", False)],
)
def test_looks_like_adjustment(message, expected):
    assert rules.looks_like_adjustment(message) is expected


def test_extract_constraints_dietas():
    assert rules.extract_constraints("Hazla vegetariana").diet == "vegetariano"
    assert rules.extract_constraints("versión VEGANA por favor").diet == "vegano"
    assert rules.extract_constraints("sin carne").diet == "vegetariano"
    assert rules.extract_constraints("más picante").diet is None


def test_extract_constraints_menos_ingredientes_exclusiones_y_porciones():
    c = rules.extract_constraints("con menos ingredientes, sin cebolla y sin ajo para 4 personas")
    assert c.fewer_ingredients
    assert c.exclusions == ["cebolla", "ajo"]
    assert c.servings == 4
    assert len(c.describe()) == 4


def test_receta_valida_no_tiene_incumplimientos():
    recipe = make_recipe(["arroz", "huevo", "sal"])
    assert rules.validate_recipe(recipe, ["arroz", "huevo"], PANTRY, {}) == []


def test_rn04_estructura_minima():
    recipe = make_recipe(["arroz"], steps=1, servings=0, time_minutes=1, title=" ")
    issues = rules.validate_recipe(recipe, ["arroz"], PANTRY, {})
    assert len([i for i in issues if i.startswith("RN-04")]) == 5


def test_rn02_maximo_un_ingrediente_faltante():
    one_missing = make_recipe(["arroz", "huevo", "queso"])
    two_missing = make_recipe(["arroz", "queso", "jamón"])
    assert rules.validate_recipe(one_missing, ["arroz", "huevo"], PANTRY, {}) == []
    issues = rules.validate_recipe(two_missing, ["arroz", "huevo"], PANTRY, {})
    assert any("RN-02" in i and "queso" in i for i in issues)


def test_rn02_debe_usar_algun_ingrediente_del_usuario():
    recipe = make_recipe(["sal", "agua"])
    issues = rules.validate_recipe(recipe, ["arroz"], PANTRY, {})
    assert any("ninguno de los ingredientes" in i for i in issues)


def test_rn02_sustitutos_permitidos_en_ajustes():
    recipe = make_recipe(["arroz", "tofu", "garbanzo"])
    assert rules.validate_recipe(recipe, ["arroz"], PANTRY, {}, allow_substitutes=True) == []


def test_coincidencia_por_palabras_no_por_subcadenas():
    # "sal" (despensa) no debe validar "salsa de soya"
    recipe = make_recipe(["arroz", "salsa de soya"])
    availability = rules.ingredient_availability(recipe, ["arroz"], PANTRY, {})
    assert availability == {"arroz": True, "salsa de soya": False}


def test_usa_mapa_canonico_de_mcp():
    recipe = make_recipe(["pechuga de pollo", "arroz"])
    canon = {"pechuga de pollo": "pollo"}
    assert rules.ingredient_availability(recipe, ["pollo", "arroz"], PANTRY, canon)["pechuga de pollo"]


def test_rn05_dieta():
    recipe = make_recipe(["arroz", "pollo"])
    c = rules.Constraints(diet="vegetariano")
    issues = rules.validate_recipe(recipe, ["arroz", "pollo"], PANTRY, {}, constraints=c,
                                   diet_violations=["pollo"])
    assert any(i.startswith("RN-05") for i in issues)


def test_rn06_menos_ingredientes():
    original = make_recipe(["arroz", "huevo", "cebolla"])
    same = make_recipe(["arroz", "huevo", "cebolla"])
    fewer = make_recipe(["arroz", "huevo"])
    c = rules.Constraints(fewer_ingredients=True)
    avail = ["arroz", "huevo", "cebolla"]
    assert any(i.startswith("RN-06") for i in
               rules.validate_recipe(same, avail, PANTRY, {}, constraints=c, original=original))
    assert rules.validate_recipe(fewer, avail, PANTRY, {}, constraints=c, original=original) == []


def test_rn08_exclusiones():
    recipe = make_recipe(["arroz", "cebolla morada"])
    c = rules.Constraints(exclusions=["cebolla"])
    issues = rules.validate_recipe(recipe, ["arroz", "cebolla"], PANTRY, {}, constraints=c)
    assert any(i.startswith("RN-08") for i in issues)


def test_rn09_porciones():
    recipe = make_recipe(["arroz", "huevo"], servings=2)
    c = rules.Constraints(servings=4)
    issues = rules.validate_recipe(recipe, ["arroz", "huevo"], PANTRY, {}, constraints=c)
    assert any(i.startswith("RN-09") for i in issues)


def test_rn03_titulos_duplicados():
    recipes = [
        make_recipe(["a", "b"], title="Pollo al Ajillo"),
        make_recipe(["a", "b"], title="Pollo al Ajillo con Arroz"),
        make_recipe(["a", "b"], title="Sopa de Tomate"),
    ]
    assert rules.duplicate_titles(recipes) == {1: "Pollo al Ajillo"}


def test_rn11_hereda_dieta_de_la_receta_de_origen():
    c = rules.inherit_diet(rules.extract_constraints("con menos ingredientes"), ["rápido", "vegetariano"],
                           "con menos ingredientes")
    assert c.diet == "vegetariano"
    vegan = rules.inherit_diet(rules.Constraints(), ["vegano", "vegetariano"], "más picante")
    assert vegan.diet == "vegano"


def test_rn11_no_hereda_si_el_usuario_pide_carne():
    c = rules.inherit_diet(rules.Constraints(), ["vegetariano"], "agrégale pollo")
    assert c.diet is None


def test_rn11_pedido_explicito_tiene_prioridad():
    c = rules.inherit_diet(rules.extract_constraints("hazla vegana"), ["vegetariano"], "hazla vegana")
    assert c.diet == "vegano"


def test_autocorrect_dieta_reemplaza_en_ingredientes_pasos_y_titulo():
    recipe = make_recipe(["pollo", "arroz"], title="Arroz con pollo")
    recipe.steps = ["Dora el pollo", "Agrega el arroz", "Sirve"]
    changes = rules.autocorrect(recipe, rules.Constraints(diet="vegetariano"), None,
                                {"pollo": "tofu"}, PANTRY)
    assert [i.name for i in recipe.ingredients] == ["tofu", "arroz"]
    assert recipe.steps[0] == "Dora el tofu"
    assert recipe.title == "Arroz con tofu"
    assert changes == ["pollo → tofu"]


def test_autocorrect_sin_sustituto_quita_el_ingrediente():
    recipe = make_recipe(["jamón", "queso", "pan"])
    rules.autocorrect(recipe, rules.Constraints(diet="vegetariano"), None, {"jamón": None}, PANTRY)
    assert [i.name for i in recipe.ingredients] == ["queso", "pan"]


def test_autocorrect_menos_ingredientes_quita_despensa():
    original = make_recipe(["arroz", "huevo", "sal", "aceite"])
    recipe = make_recipe(["arroz", "huevo", "sal", "aceite"])
    rules.autocorrect(recipe, rules.Constraints(fewer_ingredients=True), original, {}, PANTRY)
    assert len(recipe.ingredients) == 3
    assert [i.name for i in recipe.ingredients][:2] == ["arroz", "huevo"]


def test_autocorrect_exclusiones_y_porciones():
    recipe = make_recipe(["arroz", "cebolla", "tomate"], servings=2)
    changes = rules.autocorrect(recipe, rules.Constraints(exclusions=["cebolla"], servings=4), None, {}, PANTRY)
    assert "cebolla" not in [i.name for i in recipe.ingredients]
    assert recipe.servings == 4
    assert changes == ["sin cebolla", "4 porciones"]
