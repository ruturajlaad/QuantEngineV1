
from copy import deepcopy
from uuid import uuid4

import streamlit as st


MAX_STRATEGIES = 5


def initialize_session():
    """Initialize strategy-related session state."""

    if "strategies" not in st.session_state:
        strategy_id = create_strategy_id()

        st.session_state["strategies"] = {
            strategy_id: {
                "id": strategy_id,
                "name": "Strategy 1",
                "config": {},
                "output": None,
                "last_run_config": None,
                "status": "draft",
                "error": None,
            }
        }

    if "selected_strategy_id" not in st.session_state:
        strategies = st.session_state["strategies"]
        st.session_state["selected_strategy_id"] = next(
            iter(strategies)
        )


def create_strategy_id():
    """Generate a unique strategy identifier."""
    return f"strategy_{uuid4().hex}"


def get_strategies():
    """Return all strategies."""
    initialize_session()
    return st.session_state["strategies"]


def create_strategy(name=None):
    """Create a new strategy, respecting the strategy limit."""

    strategies = get_strategies()

    if len(strategies) >= MAX_STRATEGIES:
        raise ValueError(
            f"You can create a maximum of {MAX_STRATEGIES} strategies."
        )

    strategy_id = create_strategy_id()

    if name is None:
        name = f"Strategy {len(strategies) + 1}"

    strategies[strategy_id] = {
        "id": strategy_id,
        "name": name,
        "config": {},
        "output": None,
        "last_run_config": None,
        "status": "draft",
        "error": None,
    }

    st.session_state["selected_strategy_id"] = strategy_id

    return strategy_id


def update_strategy_config(strategy_id, config):
    """Update a strategy's configuration."""

    strategies = get_strategies()

    if strategy_id not in strategies:
        raise KeyError(f"Unknown strategy: {strategy_id}")

    strategy = strategies[strategy_id]
    new_config = deepcopy(config)

    config_changed = strategy["config"] != new_config

    strategy["config"] = new_config

    if config_changed and strategy["status"] != "running":
        strategy["status"] = "draft"
        strategy["error"] = None

def rename_strategy(strategy_id, name):
    """Rename a strategy."""

    strategies = get_strategies()

    if strategy_id not in strategies:
        raise KeyError(f"Unknown strategy: {strategy_id}")

    name = name.strip()

    if not name:
        raise ValueError("Strategy name cannot be empty.")

    strategies[strategy_id]["name"] = name


def set_strategy_running(strategy_id):
    """Mark a strategy as currently running."""

    strategies = get_strategies()

    if strategy_id not in strategies:
        raise KeyError(f"Unknown strategy: {strategy_id}")

    strategies[strategy_id]["status"] = "running"
    strategies[strategy_id]["error"] = None


def save_strategy_output(strategy_id, output, config):
    """Save a successful run without affecting other strategies."""

    strategies = get_strategies()

    if strategy_id not in strategies:
        raise KeyError(f"Unknown strategy: {strategy_id}")

    strategy = strategies[strategy_id]

    strategy["output"] = output
    strategy["last_run_config"] = deepcopy(config)
    strategy["status"] = "completed"
    strategy["error"] = None


def set_strategy_error(strategy_id, error):
    """Record a failed run while preserving the last successful output."""

    strategies = get_strategies()

    if strategy_id not in strategies:
        raise KeyError(f"Unknown strategy: {strategy_id}")

    strategies[strategy_id]["status"] = "failed"
    strategies[strategy_id]["error"] = str(error)


def delete_strategy(strategy_id):
    """Delete a strategy and select another if necessary."""

    strategies = get_strategies()

    if strategy_id not in strategies:
        raise KeyError(f"Unknown strategy: {strategy_id}")

    if len(strategies) == 1:
        raise ValueError("At least one strategy must remain.")

    del strategies[strategy_id]

    if st.session_state["selected_strategy_id"] == strategy_id:
        st.session_state["selected_strategy_id"] = next(
            iter(strategies)
        )
