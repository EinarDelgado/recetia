"""Fixtures compartidos. Los imports se hacen dentro de cada fixture para que cada
módulo pueda probarse de forma independiente."""

import pytest


@pytest.fixture
def kb():
    from app.kb_client import LocalKnowledgeClient

    return LocalKnowledgeClient()


@pytest.fixture
def storage():
    from app.storage import Storage

    s = Storage(":memory:")
    yield s
    s.close()


@pytest.fixture
def fake_llm():
    from app.fake_responses import default_fake_llm

    return default_fake_llm()


@pytest.fixture
def client(fake_llm, kb, storage):
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    settings = Settings(llm_provider="fake", use_mcp=False)
    app = create_app(settings=settings, llm=fake_llm, kb=kb, storage=storage)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def session_id(client):
    return client.post("/api/sessions").json()["session_id"]


def make_recipe(names, steps=3, **kw):
    from app.models import Recipe, RecipeIngredient

    return Recipe(
        title=kw.pop("title", "Receta de prueba"),
        ingredients=[RecipeIngredient(name=n, quantity="1") for n in names],
        steps=[f"Paso {i + 1}" for i in range(steps)],
        **kw,
    )
