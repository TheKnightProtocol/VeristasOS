"""Opt-in embedding shortlist for high-cardinality choice questions.

Choice options share one ``head_max_len`` budget, so a large label set leaves only a few
tokens per label. ``predict_shortlist`` embeds the state and each option with a
caller-supplied ``embed_fn``, keeps the top ``k``, and runs a single ``predict`` (or
``system_one``) on that reduced criteria set.

``Agent.predict`` and ``Agent.system_one`` are separate: they still score every criterion
they are given. This module does not change ``DecisionModel.forward`` and does not add a
second decision-model pass.

The coarse-to-fine pattern is the one the README recommends and the one reported in
https://github.com/NandhaKishorM/laya/issues/102. Ranking here is cosine similarity on
whatever vectors ``embed_fn`` returns. Issue #102's BANKING77 figures belong to that
report; this module does not measure them.
"""
# Is module ka kaam bahut saare choice options mein se relevant top-k shortlist karna hai.
# Ye ranking ke baad Agent se sirf ek prediction call karta hai; shortlist banana optional hai.

import json  # Standard library: non-string instructions ko JSON text mein serialize karne ke liye.
from typing import Any, Callable, Dict, List, Optional, Sequence  # Type hints; runtime dependencies nahi.

import numpy as np  # External numeric library: embedding arrays, cosine similarity aur sorting ke liye.

from .common import render_options, serialize_state  # Internal helpers: options/state ko model-compatible text banana.

DEFAULT_SHORTLIST_K = 20  # Caller k na de toh maximum 20 candidate options rakhe jaate hain.


# Public helper: criteria ko rank karke sirf top-k option labels return karta hai; Agent prediction nahi chalata.
def shortlist_choice(
    state: Any,
    criteria: Any,
    embed_fn: Callable[[Sequence[str]], Any],
    k: int = DEFAULT_SHORTLIST_K,
    *,
    instructions: Optional[str] = None,
) -> List[Any]:
    """Return the top-``k`` choice labels for ``state``.

    ``embed_fn`` maps a list of strings to an array of shape ``(len(texts), dim)``.
    It is called once, with the query text first and then one string per option in
    criteria order. Option strings match ``render_options`` for a choice question.

    When ``k`` is at least the number of labels, every label is returned in its
    original order and ``embed_fn`` is not called.

    Ties keep the earlier label. A zero vector scores 0 and does not outrank a
    label that came before it.
    """
    # Sirf ranked labels return karta hai; scores/passthrough details internal helper se discard hote hain.
    labels, _scores, _passthrough, _n = _rank(state, criteria, embed_fn, k, instructions)
    return labels


# End-to-end helper: choice questions shortlist karta hai, phir Agent/Router se answers ek baar predict karwata hai.
def predict_shortlist(
    agent: Any,
    state: Any,
    questions: Dict[str, Dict[str, Any]],
    embed_fn: Callable[[Sequence[str]], Any],
    k: int = DEFAULT_SHORTLIST_K,
    **predict_kwargs: Any,
) -> Dict[str, Any]:
    """Shortlist each choice question, then call ``predict`` or ``system_one`` once.

    Non-choice questions are forwarded unchanged. A choice whose label count is
    ``<= k`` is forwarded unchanged and does not call ``embed_fn``. The caller's
    ``questions`` dict is not mutated.

    The returned dict is the model result plus a ``shortlist`` entry. Probabilities
    on a shortlisted choice are over the kept labels only. ``shortlist[qid]`` holds
    ``labels`` (rank order), ``scores`` (cosine, or ``None`` when nothing was
    dropped), ``k``, ``n``, and ``passthrough``.

    Extra keyword arguments are forwarded to ``predict`` / ``system_one`` (for
    example ``model=`` on a ``Router``).
    """
    # Input shape validate karke caller ke original questions ko mutate kiye bina reduced copy banate hain.
    if not isinstance(questions, dict):
        raise TypeError("questions must be a dict of question id -> definition")
    checked = _check_k(k)
    reduced: Dict[str, Any] = {}
    meta: Dict[str, Dict[str, Any]] = {}
    for qid, qdef in questions.items():
        # Non-choice questions ko bilkul waise hi forward karte hain; shortlist sirf choice par apply hoti hai.
        if not isinstance(qdef, dict) or qdef.get("type") != "choice":
            reduced[qid] = qdef
            continue
        if "criteria" not in qdef:
            raise ValueError("question %r is a choice but has no criteria" % (qid,))
        labels, scores, passthrough, n = _rank(
            state, qdef["criteria"], embed_fn, checked, qdef.get("instructions")
        )
        meta[qid] = {
            # Metadata mein ranking order, cosine scores aur passthrough ki detail record hoti hai.
            "labels": list(labels),
            "scores": scores,
            "k": checked,
            "n": n,
            "passthrough": passthrough,
        }
        if passthrough:
            reduced[qid] = qdef
            continue
        updated = dict(qdef)
        # Sirf criteria subset hota hai; baaki question definition jaisi ki taisi copy hoti hai.
        updated["criteria"] = _subset_criteria(qdef["criteria"], labels)
        reduced[qid] = updated

    # Reduced questions ke saath Agent ko ek hi baar call karte hain.
    result = _call_predict(agent, state, reduced, **predict_kwargs)
    if not isinstance(result, dict):
        raise TypeError(
            "predict/system_one must return a dict, got %s" % type(result).__name__
        )
    out = dict(result)
    out["shortlist"] = meta
    return out


# Factory helper: loaded Agent ke tokenizer + encoder se reusable text-embedding function banata hai.
def embed_fn_from_agent(
    agent: Any,
    max_length: int = 512,
    batch_size: int = 32,
) -> Callable[[Sequence[str]], np.ndarray]:
    """Mean-pool the checkpoint encoder already loaded on ``agent``.

    The callable embeds a list of strings with ``agent.tok`` and ``agent.model.encoder``.
    It does not run the decision head and does not download weights. A dedicated
    bi-encoder passed as ``embed_fn`` will usually shortlist better; this helper is
    for callers who only have the Laya checkpoint in memory.

    Padding positions are excluded from the mean. The encoder's train/eval flag is
    left as the caller set it (a loaded ``Agent`` is already in eval).
    Each call uses the current ``agent.device``, including after CPU fallback.
    """
    # Token length aur batch size ko pehle validate karte hain; bool Python mein int subclass hai,
    # isliye bool ko explicitly reject kiya gaya hai.
    if isinstance(max_length, bool) or not isinstance(max_length, int) or max_length < 1:
        raise ValueError("max_length must be a positive integer, got %r" % (max_length,))
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be a positive integer, got %r" % (batch_size,))

    import torch  # External ML library: encoder inference aur tensors/device movement ke liye.

    tok = agent.tok
    encoder = agent.model.encoder

    def embed_fn(texts: Sequence[str]) -> np.ndarray:
        # Returned callable input strings ko encoder embeddings mein badalta hai.
        rows = ["" if text is None else str(text) for text in texts]
        hidden = _hidden_size(encoder)
        if not rows:
            return np.zeros((0, hidden), dtype=np.float32)
        device = agent.device
        parts: List[np.ndarray] = []
        for start in range(0, len(rows), batch_size):
            # Memory bounded rakhne ke liye strings ko chhote batches mein tokenize/encode karte hain.
            chunk = rows[start : start + batch_size]
            encoded = tok(
                chunk,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            input_ids = encoded["input_ids"].to(device)
            attention_mask = encoded["attention_mask"].to(device)
            with torch.inference_mode():
                # Padding tokens ko mean pooling se exclude karke har text ka ek vector banate hain.
                hidden_states = encoder(
                    input_ids=input_ids, attention_mask=attention_mask
                ).last_hidden_state
                mask = attention_mask.unsqueeze(-1).to(dtype=hidden_states.dtype)
                pooled = (hidden_states * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1.0)
            parts.append(pooled.float().cpu().numpy())
        return np.concatenate(parts, axis=0)

    return embed_fn


# Internal pipeline: options validate/render karta hai, embedding similarity rank karta hai aur shortlist metadata deta hai.
def _rank(state, criteria, embed_fn, k, instructions):
    # Main ranking pipeline: validate -> text render -> embed -> cosine score -> top-k labels.
    checked = _check_k(k)
    items = _criteria_items(criteria)
    n = len(items)
    keys = [key for key, _value in items]
    if checked >= n:
        # Saare options hi shortlist mein aa rahe hon toh embeddings chalane ki zaroorat nahi.
        return list(keys), None, True, n
    query = _query_text(state, instructions)
    matrix = _embeddings(embed_fn, [query] + _option_texts(items))
    sims = _cosine(matrix[0], matrix[1:])
    # Stable sort se equal scores par pehle wala criterion pehle hi rehta hai.
    order = np.argsort(-sims, kind="mergesort")[:checked]
    labels = [keys[int(i)] for i in order]
    scores = [float(sims[int(i)]) for i in order]
    return labels, scores, False, n


# Internal validator: k ko positive integer banaye rakhta hai; bool aur invalid values reject hoti hain.
def _check_k(k: int) -> int:
    # k positive integer hona chahiye; bool ko integer jaisa accept nahi karna.
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer, got %r" % (k,))
    return k


# Internal normalizer: dict/list criteria ko ek consistent list of (label, description) pairs mein badalta hai.
def _criteria_items(criteria):
    # Dict criteria ko (label, description) pairs mein; list criteria ko (label, None) pairs mein normalize karta hai.
    if isinstance(criteria, dict):
        items = list(criteria.items())
    elif isinstance(criteria, list):
        items = [(item, None) for item in criteria]
    else:
        raise TypeError(
            "choice criteria must be a dict or list, got %s" % type(criteria).__name__
        )
    if not items:
        raise ValueError("choice criteria must contain at least one option")
    seen = set()
    for key, _value in items:
        if key in seen:
            raise ValueError("choice criteria label %r is duplicated" % (key,))
        seen.add(key)
    return items


# Internal formatter: choice criteria ko Laya prompt wale exact text options mein badalta hai.
def _option_texts(items) -> List[str]:
    # Existing render_options() reuse karke wahi option strings banate hain jo Laya prompt mein dekhega.
    crit = {key: value for key, value in items}
    rendered = render_options({"t": "choice", "ins": "", "crit": crit})
    texts = [piece if isinstance(piece, str) else str(piece) for piece in rendered]
    if len(texts) != len(items):
        raise ValueError("could not render every choice option")
    return texts


# Internal query builder: state aur optional instructions ko ek embedding query string mein jodta hai.
def _query_text(state, instructions) -> str:
    # Similarity query mein optional instructions ke saath serialized state use hota hai.
    body = serialize_state(state)
    if instructions is None or instructions == "":
        return body
    if not isinstance(instructions, str):
        instructions = json.dumps(instructions, ensure_ascii=False)
    return "%s\n%s" % (instructions, body)


# Internal subsetter: ranked labels ke descriptions ko preserve karke reduced criteria return karta hai.
def _subset_criteria(criteria, labels):
    # Top-k labels ke criteria original order of ranking mein preserve karke return karta hai.
    if isinstance(criteria, dict):
        return {label: criteria[label] for label in labels}
    return list(labels)


# Internal adapter/validator: embed_fn ka output NumPy 2D finite array mein normalize karta hai.
def _embeddings(embed_fn, texts: Sequence[str]) -> np.ndarray:
    # Caller ke embedding function ko validate karke consistent finite 2D NumPy array return karta hai.
    if not callable(embed_fn):
        raise TypeError("embed_fn must be callable")
    raw = embed_fn(list(texts))
    if hasattr(raw, "detach"):
        raw = raw.detach().float().cpu().numpy()
    arr = np.asarray(raw, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] != len(texts) or arr.shape[1] < 1:
        raise ValueError(
            "embed_fn must return an array of shape (%d, dim), got %s"
            % (len(texts), tuple(arr.shape))
        )
    return np.nan_to_num(arr, copy=True, nan=0.0, posinf=0.0, neginf=0.0)


# Similarity helper: query vector aur har option vector ke beech cosine score nikalta hai.
def _cosine(query: np.ndarray, docs: np.ndarray) -> np.ndarray:
    # Query vector aur option vectors ke cosine similarities; zero vectors ko score 0 dete hain.
    qn = float(np.linalg.norm(query))
    if qn == 0.0 or docs.shape[0] == 0:
        return np.zeros(docs.shape[0], dtype=np.float64)
    dn = np.linalg.norm(docs, axis=1)
    denom = dn * qn
    ok = denom > 0.0
    sims = np.zeros(docs.shape[0], dtype=np.float64)
    if np.any(ok):
        sims[ok] = np.clip(np.dot(docs[ok], query) / denom[ok], -1.0, 1.0)
    return sims


# Compatibility helper: agent ka predict method, ya uske na hone par system_one, invoke karta hai.
def _call_predict(agent, state, questions, **predict_kwargs):
    # Agent.predict preferred hai; agar nahi ho toh compatible system_one method use hota hai.
    fn = getattr(agent, "predict", None)
    if fn is None:
        fn = getattr(agent, "system_one", None)
    if fn is None:
        raise TypeError("agent must provide predict or system_one")
    return fn(state, questions, **predict_kwargs)


# Encoder config se embedding dimension deta hai; unusable config par 0 return karta hai.
def _hidden_size(encoder) -> int:
    # Encoder config se embedding dimension safely read karta hai; invalid config par 0 return hota hai.
    size = getattr(getattr(encoder, "config", None), "hidden_size", None)
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        return 0
    return size
