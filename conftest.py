import pytest 
from fastapi.testclient import TestClient

import main

@pytest.fixture
def client(tmp_path , monkeypatch):
    '''Give each test a fresh , empty database in a temporary fiel'''
    monkeypatch.setattr(main,'DB_NAME',str(tmp_path/'test_todo.db'))
    main.init_db()
    with TestClient(main.app) as test_client:
        yield test_client