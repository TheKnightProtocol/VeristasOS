"""Laya: Fast, non-autoregressive System 1 decision engine with calibrated probabilities."""

# Is file ka kaam hai package ka public API expose karna.
# Jab hum `import laya` karte hain, toh Python sabse pehle is file ko load karta hai.
# Isliye yahan hum internal modules se important classes/functions ko re-export karte hain.
# Matlab: user ko `laya.Agent`, `laya.load()`, `laya.Router` jaise names milne chahiye.

# 1) Core model runtime: yahan se actual decision model load aur predict hota hai.
# `Agent` = main runtime class.
# `RLAgent` = same runtime ka alias (same logic, different naming).
# `load()` = helper function jo model ko initialize karta hai.
from .agent import Agent, RLAgent, load

# 2) Common utilities: question types, confidence logic, calibration metrics, option rendering.
# In project-wide context, ye helper functions har module use karta hai.
# Example: model answer ko probability se confidence mein convert karna, question format banana.
from .common import (
    QTYPES,
    QTYPE_NAMES,
    confidence_from_probs,
    ece_score,
    proper_reward,
    render_options,
    td_lambda_targets,
)

# 3) Email processing helpers: email text ko clean karna aur structured email state banana.
# Iska use routing/triage workflows mein hota hai, jab input email body ho.
from .email import clean_email_body, email_state

# 4) Language detection helpers: text ka language detect karna, script detect karna, English check.
# Ye utilities project-wide use hote hain jab model ko input language ko samajhna ho.
from .lang import analyse as detect_language
from .lang import detect_script, is_english

# 5) Prebuilt question schemas: ready-made questions for common tasks.
# In project, ye questions har type of workflow ke liye standardized templates provide karte hain.
# Example: email triage, moderation, routing, guardrail checks.
from .presets import (
    email_questions,
    guard_questions,
    moderation_questions,
    router_questions,
    triage_questions,
)

# 6) Routing system: different models ke beech route karna aur default model configs define karna.
# Iska use project mein hota hai jab single request ko sahi model/model family tak route karna ho.
from .router import DEFAULT_MODELS, RouteDecision, Router

# 7) Shortlist / candidate ranking helpers: embedding-based shortlisting and best choice selection.
# Ye utility routing aur recommendation flows mein useful hai.
from .shortlist import embed_fn_from_agent, predict_shortlist, shortlist_choice

# Package version: external users ko yeh pata lagta rahe ki kis version ka code use ho raha hai.
__version__ = "0.3.7"

# Public API list: ye wahi names hain jo package ke bahar accessible hone chahiye.
# Yaani `import laya` ke baad `laya.Agent`, `laya.load()`, `laya.Router` etc. milne chahiye.
__all__ = [
    "Agent",
    "RLAgent",
    "load",
    "Router",
    "RouteDecision",
    "DEFAULT_MODELS",
    "shortlist_choice",
    "predict_shortlist",
    "embed_fn_from_agent",
    "detect_language",
    "detect_script",
    "is_english",
    "clean_email_body",
    "email_questions",
    "email_state",
    "guard_questions",
    "moderation_questions",
    "router_questions",
    "triage_questions",
    "proper_reward",
    "td_lambda_targets",
    "ece_score",
    "confidence_from_probs",
    "render_options",
    "QTYPES",
    "QTYPE_NAMES",
    "__version__",
]
