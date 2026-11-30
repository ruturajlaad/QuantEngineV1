
import pytest

import research.session as session


@pytest.fixture
def state(monkeypatch):
    session_state = {}
    monkeypatch.setattr(session.st, "session_state", session_state)
    session.initialize_session()
    return session_state


def test_initialize_session_creates_default_strategy(state):
    strategies = session.get_strategies()

    assert len(strategies) == 1

    strategy = next(iter(strategies.values()))

    assert strategy["name"] == "Strategy 1"
    assert strategy["status"] == "draft"
    assert strategy["output"] is None


def test_create_strategy(state):
    strategy_id = session.create_strategy("Momentum")

    strategy = session.get_strategies()[strategy_id]

    assert strategy["name"] == "Momentum"
    assert strategy["status"] == "draft"
    assert state["selected_strategy_id"] == strategy_id


def test_strategy_limit(state):
    for i in range(4):
        session.create_strategy(f"Strategy {i + 2}")

    with pytest.raises(ValueError):
        session.create_strategy("Extra Strategy")

    assert len(session.get_strategies()) == session.MAX_STRATEGIES


def test_update_strategy_config_is_independent(state):
    strategy_id = state["selected_strategy_id"]

    config = {"top_n": 20, "factor_weights": {"momentum": 0.5}}

    session.update_strategy_config(strategy_id, config)

    config["top_n"] = 50

    saved_config = session.get_strategies()[strategy_id]["config"]

    assert saved_config["top_n"] == 20


def test_rename_strategy(state):
    strategy_id = state["selected_strategy_id"]

    session.rename_strategy(strategy_id, "Value Strategy")

    assert session.get_strategies()[strategy_id]["name"] == "Value Strategy"


def test_save_strategy_output(state):
    strategy_id = state["selected_strategy_id"]

    output = {"result": "backtest result"}
    config = {"top_n": 20}

    session.save_strategy_output(strategy_id, output, config)

    strategy = session.get_strategies()[strategy_id]

    assert strategy["output"] == output
    assert strategy["last_run_config"] == config
    assert strategy["status"] == "completed"


def test_failed_run_preserves_previous_output(state):
    strategy_id = state["selected_strategy_id"]

    previous_output = {"result": "successful result"}

    session.save_strategy_output(
        strategy_id,
        previous_output,
        {"top_n": 20},
    )

    session.set_strategy_error(strategy_id, "Test failure")

    strategy = session.get_strategies()[strategy_id]

    assert strategy["output"] == previous_output
    assert strategy["status"] == "failed"
    assert strategy["error"] == "Test failure"


def test_delete_strategy_updates_selection(state):
    first_id = state["selected_strategy_id"]
    second_id = session.create_strategy("Second Strategy")

    session.delete_strategy(second_id)

    assert second_id not in session.get_strategies()
    assert state["selected_strategy_id"] == first_id


def test_cannot_delete_last_strategy(state):
    strategy_id = state["selected_strategy_id"]

    with pytest.raises(ValueError):
        session.delete_strategy(strategy_id)

    assert strategy_id in session.get_strategies()


def test_rename_rejects_empty_name(state):
    strategy_id = state["selected_strategy_id"]

    with pytest.raises(ValueError):
        session.rename_strategy(strategy_id, "   ")
