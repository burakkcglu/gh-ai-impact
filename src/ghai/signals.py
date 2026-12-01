"""AI imzası ve hesap sınıfı için Spark ifadeleri. Kurallar configs/ altındaki YAML'lardan gelir."""
from __future__ import annotations

from functools import reduce
from pathlib import Path

import yaml
from pyspark.sql import Column, functions as F

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def load(name: str) -> dict:
    return yaml.safe_load((CONFIGS / name).read_text())


def commit_flags(message: Column) -> dict[str, Column]:
    """Araç bazında boolean sütunlar (ai_claude, ai_copilot, ...) ve ai_any."""
    sigs = load("ai_signatures.yaml")["commit_message"]
    flags = {
        f"ai_{tool}": F.coalesce(reduce(lambda a, b: a | b, [message.rlike(p) for p in pats]), F.lit(False))
        for tool, pats in sigs.items()
    }
    return flags | {"ai_any": reduce(lambda a, b: a | b, flags.values())}


def author_tool(name: Column) -> Column:
    """Commit yazar adından AI aracı (tam eşleşme); değilse null."""
    expr: Column | None = None
    for tool, names in load("ai_signatures.yaml")["commit_author_names"].items():
        cond = F.lower(name).isin(names)
        expr = F.when(cond, tool) if expr is None else expr.when(cond, tool)
    assert expr is not None
    return expr


def branch_tool(ref: Column) -> Column:
    """Dal önekinden araç adı; eşleşme yoksa null."""
    expr: Column | None = None
    for tool, prefixes in load("ai_signatures.yaml")["pr_branch_prefixes"].items():
        cond = reduce(lambda a, b: a | b, [F.lower(ref).startswith(p) for p in prefixes])
        expr = F.when(cond, tool) if expr is None else expr.when(cond, tool)
    assert expr is not None
    return expr


def agent_tool(login: Column) -> Column:
    """Hesap adından AI ajanı aracı; ajan değilse null."""
    expr: Column | None = None
    for tool, names in load("bots.yaml")["ai_agents"].items():
        cond = F.lower(login).isin([n.lower() for n in names])
        expr = F.when(cond, tool) if expr is None else expr.when(cond, tool)
    assert expr is not None
    return expr


def account_class(login: Column) -> Column:
    """ai_agent / automation / other_bot / human. login null ise null."""
    cfg = load("bots.yaml")
    low = F.lower(login)
    return (
        F.when(login.isNull(), None)
        .when(agent_tool(login).isNotNull(), "ai_agent")
        .when(low.isin([n.lower() for n in cfg["automation"]]), "automation")
        .when(low.endswith(cfg["other_bot_suffix"]), "other_bot")
        .otherwise("human")
    )
