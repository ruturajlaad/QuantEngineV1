DEFAULT_SCORE_CONFIG = {
    "momentum_12_1": {
        "weight": 0.40,
        "direction": "higher",
    },
    "volatility_252": {
        "weight": 0.20,
        "direction": "lower",
    },
    "max_drawdown_252": {
        "weight": 0.20,
        "direction": "higher",
    },
    "price_to_sma_50": {
        "weight": 0.10,
        "direction": "higher",
    },
    "price_to_sma_200": {
        "weight": 0.10,
        "direction": "higher",
    },
}