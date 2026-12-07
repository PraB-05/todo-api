import pytest

VALID_TODO = {
    "title": "Buy milk",
    "description": "2 litres",
    "due_date": "2026-12-20",
}

def create_todo(client, **overrides):
    return client.post('/todos',json = {**VALID_TODO , **overrides})

# Smoke Testing


def test_smoke_main_endpoints_respond(client):
    """Quick check that every main endpoint responds before deeper testing."""
    assert client.post("/todos", json={"title": "Smoke", "due_date": "2026-12-20"}).status_code == 201
    assert client.get("/todos").status_code == 200
    assert client.get("/todos/1").status_code == 200
    assert client.patch("/todos/1", json={"is_completed": True}).status_code == 200
    assert client.delete("/todos/1").status_code == 204


# CREATE::

def test_create_todo_returns_201_with_saved_data(client):

    response = create_todo(client)

    assert response.status_code == 201
    body = response.json()

    assert body['id'] == 1
    assert body['title'] == 'Buy milk'
    assert body['description'] == '2 litres'
    assert body['due_date'] == '2026-12-20'
    assert body['is_completed'] is False

def test_create_todo_without_description_is_allowed(client):
    response = client.post('/todos' , json = {'title':'walk dog' , 'due_date':'2026-12-10'})

    assert response.status_code == 201
    assert response.json()['description'] is None

def test_create_strip_whitespaces_from_title(client):
    response = create_todo(client,json = {'title':'   Buy milk    '})
    assert response.json()['title'] == 'Buy milk'

# Parameterized testing

@pytest.mark.parametrize('title',['','  '])
def test_create_reject_blank_title(client,title):
    # assert create_todo(client,title).status_code == 201 is wrong due to position arugment(title)
    
    # this one is correct because it is giving keyword argument(title = title) which will convert it to kwargs , 'title':title
    assert create_todo(client,title = title).status_code == 422


def test_create_rejects_missing_title(client):
    response = client.post('/todos' , json={'description':'shfbrf' , 'due_date':'2026-12-5'})

    assert response.status_code == 422

def test_title_atmax_length_is_accepted(client):
    response = create_todo(client,title = 'a'*200)
    assert response.status_code == 201

def test_title_over_maxlength_is_rejected(client):
    assert create_todo(client,title = 'a' * 500).status_code == 422

def test_create_rejects_missing_due_date(client):
    response = client.post("/todos", json={"title": "Buy milk"})

    assert response.status_code == 422

@pytest.mark.parametrize('due_date' , ['2026-02-30','30-02-2026','Tommmorow','',' '])
def test_create_reject_invalid_due_dates(client,due_date):
    assert create_todo(client , due_date=due_date).status_code == 422


# READ

def test_list_todos_returns_empty_list_when_no_todos(client):
    response = client.get('/todos')

    assert response.status_code == 200
    assert response.json() == []

def test_get_list_in_creation_order(client):
    create_todo(client,title = 'First')
    create_todo(client,title = 'Second')

    titles = [todo['title'] for todo in client.get('/todos').json()]

    assert titles == ['First' , 'Second']

def test_get_todo_by_id(client):
    create_todo(client)
    response = client.get('./todos/1')
    assert response.status_code == 200
    assert response.json()['id'] == 1

def test_get_missing_todos_return_404(client):
    assert client.get('/todos/999').status_code == 404

@pytest.mark.parametrize('bad_id' , ['0','-1','abc'])
def test_get_todo_by_bad_id_return_422(client,bad_id):
    assert client.get(f'/todos/{bad_id}').status_code == 422

def test_filter_by_partial_title(client):
    create_todo(client, title="Buy milk")
    create_todo(client, title="Walk dog")

    response = client.get('/todos',params = {'title':'milk'})
    # assert [t['title'] for t in response.json()] == ['Buy milk']
    assert response.json()[0]['title'] == 'Buy milk'

def test_title_filter_treats_percent_as_literal_character(client):
    create_todo(client, title="50% OFF")
    create_todo(client, title="Walk dog")

    response = client.get('/todos',params = {'title':'%'})
    # assert [t['title'] for t in response.json()] == ['Buy milk']
    assert response.json()[0]['title'] == '50% OFF'


def test_title_filter_treats_underscore_as_literal_character(client):
    create_todo(client, title="a_b")
    create_todo(client, title="axb")

    response = client.get("/todos", params={"title": "_"})

    assert [t["title"] for t in response.json()] == ["a_b"]

def test_filter_by_completed_status(client):
    create_todo(client,title = 'done one')
    create_todo(client,title = 'pending one')

    client.patch('./todos/1' , json = {'is_completed':True})

    done = client.get('./todos' , params = {'is_completed':True})
    pending = client.get('./todos' , params = {'is_completed':False})

    assert done.json()[0]['title'] == 'done one'
    assert pending.json()[0]['title'] == 'pending one'

def test_filter_reject_non_boolean_status(client):
    assert client.get('./todos' , params = {'is_completed':'maybe'}).status_code == 422


## UPDATE  

def test_patch_changes_only_the_provided_field(client):
    create_todo(client)
    response = client.patch('./todos/1',json = {'is_completed':True})
    assert response.status_code == 200
    body = response.json()
    assert body['title'] == 'Buy milk'
    assert body['description'] == '2 litres'
    assert body['due_date'] == '2026-12-20'
    assert body['is_completed'] is True

def test_patch_with_empty_body_returns_400(client):
    create_todo(client)

    assert client.patch("/todos/1", json={}).status_code == 400


def test_patch_rejects_null_title(client):
    create_todo(client)

    assert client.patch("/todos/1", json={"title": None}).status_code == 422


def test_patch_rejects_invalid_due_date(client):
    create_todo(client)

    assert client.patch("/todos/1", json={"due_date": "2026-13-01"}).status_code == 422

def test_patch_missing_todo_returns_404(client):
    assert client.patch("/todos/999", json={"is_completed": True}).status_code == 404


#### DELETE

def test_delete_removes_todo(client):
    create_todo(client)

    assert client.delete("/todos/1").status_code == 204
    assert client.get("/todos/1").status_code == 404

def test_delete_missing_todo_returns_404(client):
    assert client.delete("/todos/999").status_code == 404