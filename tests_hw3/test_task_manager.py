from datetime import datetime, timedelta
import pytest
from tests_hw3.task_manager import create_task, tasks_db, projects_db, track_time, calculate_invoice, check_project_deadline, \
    send_task_notification


# Тесты к create_task

@pytest.fixture(autouse=True)
def clear_db():
    """очищает хранилище перед каждым тестом"""
    tasks_db.clear()
    projects_db.clear()


@pytest.fixture
def create_test_project():
    """создает тестовый проект"""
    project_id = 1
    projects_db[project_id] = {"deadline": datetime.now() + timedelta(days=30)}
    return project_id


@pytest.fixture
def valid_task_data(create_test_project):
    return {
        "project_id": create_test_project,
        "title": "Test task",
        "deadline": datetime.now() + timedelta(days=1)
    }


# позитивные тесты
def test_create_task_returns_int(valid_task_data):
    result = create_task(**valid_task_data)
    assert isinstance(result, int)


@pytest.mark.parametrize("title", ["Короткое название", "Название с пробелами в конце "])
def test_create_task_with_valid_title_saves_task(valid_task_data, title):
    valid_task_data["title"] = title
    task_id = create_task(**valid_task_data)

    assert task_id in tasks_db
    assert tasks_db[task_id]["title"] == title


# негативные тесты
@pytest.mark.parametrize("title,error_msg", [
    ("", "Title cannot be empty"),
    ("   ", "Title cannot be empty"),
])
def test_create_task_empty_title_raises_error(valid_task_data, title, error_msg):
    valid_task_data["title"] = title
    with pytest.raises(ValueError, match=error_msg):
        create_task(**valid_task_data)


def test_create_task_past_deadline_raises_error(valid_task_data):
    valid_task_data["deadline"] = datetime.now() - timedelta(days=1)
    with pytest.raises(ValueError, match="Deadline cannot be in the past"):
        create_task(**valid_task_data)


def test_create_task_non_existent_project_id_raises_error(valid_task_data):
    valid_task_data["project_id"] = 999
    with pytest.raises(ValueError, match="Project not found"):
        create_task(**valid_task_data)


# Тесты к track_time

@pytest.fixture
def created_task(create_test_project):
    """создает задачу и возвращает ее id"""
    task_data = {
        "project_id": create_test_project,
        "title": "Test task",
        "deadline": datetime.now() + timedelta(days=1)
    }
    return create_task(**task_data)


# позитивные тесты
@pytest.mark.parametrize("hours", [1.5, 8.0, 24.0])
def test_track_time_adds_hours(created_task, hours):
    initial_hours = tasks_db[created_task]["hours_logged"]
    result = track_time(created_task, hours)

    assert result == initial_hours + hours
    assert tasks_db[created_task]["hours_logged"] == initial_hours + hours


def test_track_time_returns_float(created_task):
    result = track_time(created_task, 2.5)
    assert isinstance(result, float)


# негативные тесты
@pytest.mark.parametrize("hours,error_msg", [
    (0, "Hours must be positive"),
    (-5, "Hours must be positive"),
])
def test_track_time_non_positive_hours_raises_error(created_task, hours, error_msg):
    with pytest.raises(ValueError, match=error_msg):
        track_time(created_task, hours)


def test_track_time_nonexistent_task_raises_error():
    with pytest.raises(ValueError, match="Task not found"):
        track_time(999, 2.5)



# Тесты к calculate_invoice

# позитивные тесты
@pytest.mark.parametrize("hours,rate,currency,expected", [
    (10, 20.5, "USD", 205.00),
    (0, 100, "EUR", 0.00),
    (40.5, 15, "RUB", 607.50),
])
def test_calculate_invoice_returns_correct_amount(hours, rate, currency, expected):
    result = calculate_invoice(hours, rate, currency)
    assert result == expected


@pytest.mark.parametrize("hours,rate,currency,expected", [
    (7.5, 25, "USD", 187.5),
    (23, 30.75, "EUR", 707.25),
])
def test_calculate_invoice_rounds_to_two_decimals(hours, rate, currency, expected):
    result = calculate_invoice(hours, rate, currency)
    assert result == expected
    assert isinstance(result, float)


# негативные тесты
@pytest.mark.parametrize("hours,rate,currency,error_msg", [
    (-5, 20, "USD", "Hours cannot be negative"),
    (10, 0, "EUR", "Rate must be positive"),
    (10, -10, "RUB", "Rate must be positive"),
])
def test_calculate_invoice_invalid_input_raises_error(hours, rate, currency, error_msg):
    with pytest.raises(ValueError, match=error_msg):
        calculate_invoice(hours, rate, currency)


@pytest.mark.parametrize("currency", ["GBP", "JPY", "CNY"])
def test_calculate_invoice_unsupported_currency_raises_error(currency):
    with pytest.raises(ValueError, match="Unsupported currency"):
        calculate_invoice(10, 20, currency)



# Тесты к check_project_deadline

@pytest.fixture
def project_with_deadline():
    """создает проект с заданным дедлайном"""
    def _create_project(days_offset):
        project_id = 2
        # устанавливаем конкретное время, чтобы избежать погрешности
        deadline = datetime.now().replace(hour=23, minute=59, second=59) + timedelta(days=days_offset)
        projects_db[project_id] = {"deadline": deadline}
        return project_id
    return _create_project


# позитивные тесты
def test_check_project_deadline_returns_true_for_future_deadline(project_with_deadline):
    project_id = project_with_deadline(5)
    result = check_project_deadline(project_id)
    assert result is True


@pytest.mark.parametrize("days_offset", [0, 1])
def test_check_project_deadline_returns_true_for_today_and_tomorrow(project_with_deadline, days_offset):
    project_id = project_with_deadline(days_offset)
    result = check_project_deadline(project_id)
    assert result is True


# негативные тесты
@pytest.mark.parametrize("days_offset", [-1, -10])
def test_check_project_deadline_returns_false_for_past_deadline(project_with_deadline, days_offset):
    project_id = project_with_deadline(days_offset)
    result = check_project_deadline(project_id)
    assert result is False


def test_check_project_deadline_nonexistent_project_raises_error():
    with pytest.raises(ValueError, match="Project not found"):
        check_project_deadline(999)


# Тесты к send_task_notification


# позитивные тесты
@pytest.mark.parametrize("email,task_info", [
    ("test@mail.com", {"id": 1, "status": "created"}),
    ("user@gmail.com", {"id": 2, "status": "completed", "title": "Task 2"}),
])
def test_send_task_notification_returns_true_for_valid_input(email, task_info):
    result = send_task_notification(email, task_info)
    assert result is True


def test_send_task_notification_accepts_different_task_states():
    task_states = [
        {"id": 1, "status": "created"},
        {"id": 2, "status": "completed", "completed_at": "2024-01-01"},
        {"id": 3, "status": "overdue", "deadline": "2024-01-01"}
    ]

    for task_info in task_states:
        result = send_task_notification("test@mail.com", task_info)
        assert result is True


# негативные тесты
@pytest.mark.parametrize("email,error_msg", [
    ("", "Invalid email"),
    ("test.mail.com", "Invalid email"),
    ("test@", "Invalid email"),
])
def test_send_task_notification_invalid_email_raises_error(email, error_msg):
    task_info = {"id": 1, "status": "created"}
    with pytest.raises(ValueError, match=error_msg):
        send_task_notification(email, task_info)


@pytest.mark.parametrize("task_info", [None, {}])
def test_send_task_notification_empty_task_info_raises_error(task_info):
    with pytest.raises(ValueError, match="Task info cannot be empty"):
        send_task_notification("test@mail.com", task_info)